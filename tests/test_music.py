"""Use a local Git remote; never install packages or touch the real Music app."""
import subprocess

from test_setup import ROOT, Sandbox


class MusicUpdateTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.upstream = self.root / 'music-source'
        self.upstream.mkdir()
        self.git(self.upstream, 'init', '-b', 'main')
        self.installer = self.upstream / 'install.sh'
        self.installer.write_text('#!/bin/bash\nprintf first > "$HOME/result"\n')
        self.git(self.upstream, 'add', '.')
        self.git(self.upstream, 'commit', '-m', 'First Music installer')
        self.target = self.root / 'dotfiles'
        self.checkout = self.target / '.app-repos/gnome-music'
        self.env.update(DOTFILES_DIR=str(self.target),
                        DOTFILES_MUSIC_REPOSITORY=self.upstream.as_uri(), DRY_RUN='false')
        self.command = ['bash', '-euc', 'source "$1"; source "$2"; setup_music', 'music-test',
                        str(ROOT / 'scripts/common.sh'), str(ROOT / 'scripts/music.sh')]

    def git(self, directory, *args):
        return subprocess.run(['git', '-C', str(directory), '-c', 'user.name=Test',
                               '-c', 'user.email=test@example.invalid', *args],
                              env=self.env, check=True, capture_output=True, text=True)

    def update(self, success=True):
        result = subprocess.run(self.command, env=self.env, capture_output=True,
                                text=True, timeout=30)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)
        return result

    def test_installs_and_tracks_latest_main_without_editing_dotfiles(self):
        self.update()
        self.assertEqual((self.user_home / 'result').read_text(), 'first')
        self.assertEqual(self.git(self.checkout, 'branch', '--show-current').stdout.strip(), 'main')
        for version in ('second', 'third'):
            self.installer.write_text(f'#!/bin/bash\nprintf {version} > "$HOME/result"\n')
            self.git(self.upstream, 'commit', '-am', version)
            self.update()
            self.assertEqual((self.user_home / 'result').read_text(), version)
            self.assertEqual(self.git(self.checkout, 'rev-parse', 'HEAD').stdout,
                             self.git(self.upstream, 'rev-parse', 'HEAD').stdout)
        # The installer still runs on an unchanged revision to repair missing files.
        (self.user_home / 'result').unlink()
        self.update()
        self.assertEqual((self.user_home / 'result').read_text(), 'third')

    def test_local_edits_are_preserved(self):
        self.update()
        local = self.checkout / 'install.sh'
        local.write_text('# personal work\n')
        self.assertIn('Lokale endringer', self.update(success=False).stderr)
        self.assertEqual(local.read_text(), '# personal work\n')

    def test_music_includes_terminal_on_first_install_and_update(self):
        self.installer.write_text('printf "%s\\n" "$@" >> "$HOME/args"\n')
        self.git(self.upstream, 'commit', '-am', 'Record installer arguments')
        self.update()
        self.update()
        self.assertEqual((self.user_home / 'args').read_text().splitlines(),
                         ['--with-terminal', '--with-terminal'])

    def test_unpublished_commits_are_preserved_and_not_installed(self):
        self.update()
        (self.checkout / 'install.sh').write_text('exit 99\n')
        self.git(self.checkout, 'commit', '-am', 'Local work')
        commit = self.git(self.checkout, 'rev-parse', 'HEAD').stdout
        self.assertIn('Lokale commits', self.update(success=False).stderr)
        self.assertEqual(self.git(self.checkout, 'rev-parse', 'HEAD').stdout, commit)
        self.assertEqual((self.user_home / 'result').read_text(), 'first')

    def test_other_branch_is_preserved(self):
        self.update()
        self.git(self.checkout, 'switch', '-c', 'my-work')
        self.assertIn('må stå på main', self.update(success=False).stderr)
        self.assertEqual(self.git(self.checkout, 'branch', '--show-current').stdout.strip(), 'my-work')

    def test_unexpected_remote_is_not_used(self):
        self.update()
        self.git(self.checkout, 'remote', 'set-url', 'origin', '/nonexistent/other-music')
        self.assertIn('Uventet origin', self.update(success=False).stderr)

    def test_install_failure_is_reported(self):
        self.installer.write_text('exit 17\n')
        self.git(self.upstream, 'commit', '-am', 'Failing installer')
        self.assertEqual(self.update(success=False).returncode, 17)
        self.assertFalse((self.user_home / 'result').exists())

    def test_dry_run_needs_no_network_session_or_files(self):
        self.env['DRY_RUN'] = 'true'
        self.env['DOTFILES_MUSIC_REPOSITORY'] = '/nonexistent/music'
        self.assertIn('main', self.update().stdout)
        self.assertFalse(self.target.exists())
        self.setup('--only', 'music', '--dry-run')
        result = subprocess.run(['bash', str(ROOT / 'update.sh'), '--dry-run'],
                                env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(result.stdout.index('--- music ---'), result.stdout.index('--- dock ---'))
