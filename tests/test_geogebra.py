"""Exercise GeoGebra with a disposable home and a local fork."""
import importlib.util
import io
import subprocess
from unittest.mock import patch

from test_setup import ROOT, Sandbox


spec = importlib.util.spec_from_file_location('geogebra', ROOT / 'scripts/build-geogebra.py')
geo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(geo)


class GeoGebraTests(Sandbox):
    def test_both_installers_preview_the_fork_without_a_checkout(self):
        self.env['DOTFILES_GEOGEBRA_REPOSITORY'] = '/nonexistent/geogebra'
        for script in ('setup.sh', 'update.sh'):
            result = subprocess.run([ROOT / script, '--dry-run'], env=self.env, check=True,
                                    capture_output=True, text=True, timeout=30)
            self.assertIn('master i /nonexistent/geogebra', result.stdout)
        self.assertEqual(list(self.user_home.iterdir()), [])

    def test_desktop_repair_keeps_existing_java_profile_and_backs_up_launcher(self):
        command = ['bash', '-euc', '''
            source scripts/common.sh
            source scripts/geogebra.sh
            update-mime-database() { test -s "$2/packages/geogebra-discovery.xml"; }
            update-desktop-database() { test -s "$1/io.github.mariusvestol.Geogebra.desktop"; }
            setup_geogebra_desktop
        ''']
        env = dict(self.env, DOTFILES_DIR=str(ROOT), DRY_RUN='false')
        apps = self.user_home / '.local/share/applications'
        launcher = apps / 'io.github.mariusvestol.Geogebra.desktop'
        apps.mkdir(parents=True)
        launcher.write_text('old launcher')
        subprocess.run(command, env=env, cwd=ROOT, check=True)
        self.assertIn('Exec=/usr/bin/geogebra-discovery %F', launcher.read_text())
        self.assertIn('Hidden=true', (apps / 'geogebra-discovery.desktop').read_text())
        prefs = self.user_home / '.java/.userPrefs/geogebra50/prefs.xml'
        self.assertIn('user_login_skip', prefs.read_text())
        self.assertEqual(prefs.stat().st_mode & 0o077, 0)
        prefs.write_text('private settings')
        launcher.unlink()
        subprocess.run(command, env=env, cwd=ROOT, check=True)
        self.assertIn('application/vnd.geogebra.tool', launcher.read_text())
        self.assertEqual(prefs.read_text(), 'private settings')
        backups = self.user_home / '.local/state/dotfiles/backups'
        self.assertEqual([p.read_text() for p in backups.rglob(launcher.name)], ['old launcher'])

    def test_fork_additions_and_edits_are_built_but_deletions_stop_the_update(self):
        remote = self.root / 'fork'
        remote.mkdir()

        def git(*args):
            return subprocess.check_output(['git', '-C', remote, '-c', 'user.name=Test',
                                            '-c', 'user.email=test@example.invalid', *args],
                                           env=self.env, text=True).strip()

        git('init', '-b', 'master')
        java = remote / 'desktop/src/main/java'
        java.mkdir(parents=True)
        (java / 'Input.java').write_text('old')
        (java / 'Unchanged.java').write_text('same')
        git('add', '.')
        git('commit', '-m', 'Upstream')
        base = git('rev-parse', 'HEAD')
        for filename in ['flatpak/gd-512.png', 'packaging/geogebra-discovery']:
            (remote / filename).parent.mkdir()
            (remote / filename).write_text('custom')
        (java / 'Input.java').write_text('updated')
        (java / 'Powers.java').write_text('new')
        git('add', '.')
        git('commit', '-m', 'Fork')
        with patch.object(geo, 'BASE_COMMIT', base):
            files = geo.sources(self.root / 'source', remote.as_uri(), git('rev-parse', 'HEAD'))
            self.assertEqual({p.read_text() for p in files}, {'updated', 'new'})
            (java / 'Input.java').unlink()
            git('commit', '-am', 'Remove class')
            with self.assertRaisesRegex(SystemExit, 'Input.java'):
                geo.sources(self.root / 'second', remote.as_uri(), git('rev-parse', 'HEAD'))

    def test_reject_corrupt_base_before_extraction(self):
        with patch.object(geo.urllib.request, 'urlopen', return_value=io.BytesIO(b'bad download')):
            with self.assertRaisesRegex(SystemExit, 'SHA-256'):
                geo.unpack(self.root, 'amd64')
        self.assertFalse((self.root / 'geogebra-package').exists())

    def test_reference_package_and_new_builds_skip_only_matching_revisions(self):
        package = f'installed {geo.BASE}+mv2'
        newer = 'f' * 40
        self.assertTrue(geo.current(geo.MV2, package))
        self.assertFalse(geo.current(newer, package))
        self.assertTrue(geo.current(newer, package + '.git123.' + newer[:12]))
        self.assertFalse(geo.current(newer, package + '.git123.' + 'e' * 12))
        self.assertFalse(geo.current(geo.MV2, f'config-files {geo.BASE}+mv2'))
