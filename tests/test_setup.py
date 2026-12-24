"""Regression checks run in temporary homes; no real installs or desktop writes."""

import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('merge_settings', ROOT / 'scripts/merge-settings.py')
merge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(merge)


class Sandbox(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='dotfiles-test-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.user_home = self.root / "user's home"
        self.user_home.mkdir()
        tmux_runtime = self.root / 'tmux-runtime'
        tmux_runtime.mkdir(mode=0o700)
        self.env = {
            **os.environ,
            'HOME': str(self.user_home),
            'XDG_CONFIG_HOME': str(self.user_home / '.config'),
            'XDG_DATA_HOME': str(self.user_home / '.local/share'),
            'XDG_STATE_HOME': str(self.user_home / '.local/state'),
            'XDG_CACHE_HOME': str(self.user_home / '.cache'),
            'GIT_CONFIG_NOSYSTEM': '1',
            'TMUX_TMPDIR': str(tmux_runtime),
        }
        for key in ['GIT_CONFIG_GLOBAL', 'GIT_CONFIG', 'DBUS_SESSION_BUS_ADDRESS', 'TMUX', 'TMUX_PANE']:
            self.env.pop(key, None)

    def setup(self, *args, success=True):
        result = subprocess.run(['bash', str(ROOT / 'setup.sh'), *args],
                                env=self.env, cwd=self.root, input='',
                                capture_output=True, text=True, timeout=30)
        if success:
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        else:
            self.assertNotEqual(result.returncode, 0)
        return result


class SettingsTests(Sandbox):
    def test_jsonc_comments_strings_and_trailing_commas(self):
        actual = merge.read_jsonc(r'''{
            // comment
            "url": "https://example.com/a//b", /* block */
            "literal": "/*keep*/ // \"quoted\" ,}",
            "nested": {"array": [1, 2,],},
        }''')
        self.assertEqual(actual['url'], 'https://example.com/a//b')
        self.assertEqual(actual['literal'], '/*keep*/ // "quoted" ,}')
        self.assertEqual(actual['nested'], {'array': [1, 2]})

    def test_merge_backup_permissions_and_repeat(self):
        source = self.root / 'defaults.json'
        source.write_text('{"window.autoDetectColorScheme": true}')
        target = self.root / 'settings.json'
        original = '// mine\n{"editor.fontSize": 16,}\n'
        target.write_text(original)
        target.chmod(0o640)
        backups = self.root / 'backups'
        self.assertTrue(merge.merge_settings(source, target, backups))
        self.assertEqual(json.loads(target.read_text())['editor.fontSize'], 16)
        self.assertEqual((backups / str(target).lstrip('/')).read_text(), original)
        self.assertEqual(target.stat().st_mode & 0o777, 0o640)
        self.assertFalse(merge.merge_settings(source, target, self.root / 'second-backup'))
        self.assertFalse((self.root / 'second-backup').exists())

    def test_invalid_json_leaves_original_untouched(self):
        source = self.root / 'defaults.json'
        source.write_text('{"ok": true}')
        target = self.root / 'settings.json'
        target.write_text('{ invalid }')
        with self.assertRaises(ValueError):
            merge.merge_settings(source, target, self.root / 'backups')
        self.assertEqual(target.read_text(), '{ invalid }')
        self.assertFalse((self.root / 'backups').exists())

    def test_dry_run_does_not_create_settings_or_backup(self):
        source = self.root / 'defaults.json'
        source.write_text('{"ok": true}')
        merge.merge_settings(source, self.root / 'new/settings.json', self.root / 'backups', True)
        self.assertFalse((self.root / 'new').exists())
        self.assertFalse((self.root / 'backups').exists())

    def test_existing_settings_symlink_is_preserved(self):
        source = self.root / 'defaults.json'
        source.write_text('{"ok": true}')
        original = self.root / 'original.json'
        original.write_text('{}')
        target = self.root / 'settings.json'
        target.symlink_to(original)
        merge.merge_settings(source, target, self.root / 'backups')
        self.assertTrue(target.is_symlink())
        self.assertTrue(json.loads(original.read_text())['ok'])


@unittest.skipIf(os.geteuid() == 0, 'The installer intentionally refuses root')
class ConfigTests(Sandbox):
    def test_config_links_backups_existing_git_and_repeat(self):
        config = self.user_home / '.config'
        (config / 'nvim/.git').mkdir(parents=True)
        (config / 'nvim/init.lua').write_text('-- personal configuration\n')
        (self.user_home / '.tmux.conf').write_text('# personal tmux\n')
        git = self.user_home / '.gitconfig'
        original_git = '[user]\n name = Existing User\n email = existing@example.org\n[alias]\n st = status\n'
        git.write_text(original_git)
        settings = config / 'Code/User/settings.json'
        settings.parent.mkdir(parents=True)
        settings.write_text('{// comment\n"editor.fontSize": 17,}')
        self.setup('--only', 'config')
        self.assertEqual((config / 'nvim').resolve(), ROOT / 'config/nvim')
        self.assertEqual((self.user_home / '.tmux.conf').resolve(), ROOT / 'config/tmux/tmux.conf')
        self.assertEqual(git.read_text(), original_git)
        self.assertEqual(json.loads(settings.read_text())['editor.fontSize'], 17)
        backups = self.user_home / '.local/state/dotfiles/backups'
        saved = list(backups.rglob('init.lua'))
        self.assertEqual(len(saved), 1)
        self.assertEqual(saved[0].read_text(), '-- personal configuration\n')
        self.assertTrue((saved[0].parent / '.git').is_dir())
        first_backup_count = len(list(backups.iterdir()))
        self.setup('--only', 'config')
        self.assertEqual(len(list(backups.iterdir())), first_backup_count)

    def test_dry_run_has_no_home_changes(self):
        self.setup('--only', 'config', '--dry-run')
        self.assertEqual(list(self.user_home.iterdir()), [])

    def test_bad_settings_fail_before_moving_nvim(self):
        settings = self.user_home / '.config/Code/User/settings.json'
        settings.parent.mkdir(parents=True)
        settings.write_text('{oops')
        nvim = self.user_home / '.config/nvim'
        nvim.mkdir()
        self.setup('--only', 'config', success=False)
        self.assertFalse(nvim.is_symlink())
        self.assertEqual(settings.read_text(), '{oops')

    def test_git_defaults_keep_aliases_and_snap_glow_gets_config(self):
        git = self.user_home / '.gitconfig'
        git.write_text('[alias]\n st = status\n')
        snap = self.user_home / 'snap/glow/current/.config/glow/glow.yml'
        snap.parent.mkdir(parents=True)
        snap.write_text('width: 60\n')
        self.setup('--only', 'config')
        self.assertIn('st = status', git.read_text())
        self.assertIn('marius', git.read_text())
        expected = (ROOT / 'config/glow/glow.yml').read_text().replace('style: "auto"', 'style: "dark"')
        self.assertEqual(snap.read_text(), expected)
        self.assertTrue((snap.parent / 'light-orange.json').is_file())
        self.assertTrue(any(p.read_text() == 'width: 60\n' for p in
                            (self.user_home / '.local/state/dotfiles/backups').rglob('glow.yml')))

    def test_invalid_step_and_help_make_no_changes(self):
        self.setup('--only', 'invalid', success=False)
        self.setup('--help')
        self.assertEqual(list(self.user_home.iterdir()), [])


@unittest.skipIf(os.geteuid() == 0, 'The installer intentionally refuses root')
class PackageTests(Sandbox):
    def setUp(self):
        super().setUp()
        bindir = self.root / 'bin'
        bindir.mkdir()
        self.env['PATH'] = str(bindir)
        self.log = self.root / 'commands.jsonl'
        self.env['TEST_COMMAND_LOG'] = str(self.log)
        for command in ['bash', 'dirname', 'date', 'sed', 'mktemp', 'rm', 'dpkg', 'apt-get', 'python3']:
            (bindir / command).symlink_to(shutil.which(command))
        stub = '''#!/usr/bin/python3
import json, os, pathlib, sys
name = pathlib.Path(sys.argv[0]).name
args = sys.argv[1:]
with open(os.environ['TEST_COMMAND_LOG'], 'a') as stream:
    stream.write(json.dumps([name, *args]) + '\\n')
if name == 'snap' and args[0] == 'list': sys.exit(1)
if name == 'sudo' and args == ['apt-get', 'update'] and os.environ.get('TEST_FAIL_UPDATE'): sys.exit(42)
if name == 'sudo' and args[:3] == ['apt-get', 'install', '-y'] and 'tailscale' in args:
    target = pathlib.Path(sys.argv[0]).parent / 'tailscale'
    target.write_text(pathlib.Path(sys.argv[0]).read_text())
    target.chmod(0o755)
if name == 'systemctl' and args[0] in ('is-enabled', 'is-active'):
    sys.exit(0 if os.environ.get('TEST_TAILSCALE_READY') else 1)
if name == 'tailscale':
    print(json.dumps({'BackendState': 'Running' if os.environ.get('TEST_TAILSCALE_READY') else 'NeedsLogin'}))
if name in ('curl', 'gpg'):
    pathlib.Path(args[args.index('--output') + 1]).write_text('fake download')
'''
        for command in ['sudo', 'curl', 'gpg', 'snap', 'systemctl']:
            path = bindir / command
            path.write_text(stub)
            path.chmod(0o755)

    def commands(self):
        return [json.loads(line) for line in self.log.read_text().splitlines()]

    def test_apps_install_blender_with_apt_and_skip_empty_snap_list(self):
        self.setup('--only', 'apps')
        commands = self.commands()
        self.assertEqual(commands[0], ['sudo', 'apt-get', 'update'])
        self.assertEqual(commands[1][:4], ['sudo', 'apt-get', 'install', '-y'])
        self.assertIn('curl', commands[1])
        self.assertIn(['sudo', 'apt-get', 'install', '-y', 'blender'], commands)
        self.assertFalse(any({'snap', 'snapd'} & set(command) for command in commands))

    def test_default_packages_and_apps_skip_firefox_spotify_and_todoist(self):
        self.setup('--only', 'packages,apps')
        for command in self.commands():
            self.assertNotRegex(' '.join(command).lower(), r'firefox|spotify|todoist')

    def test_failed_bootstrap_stops_before_downloads(self):
        self.env['TEST_FAIL_UPDATE'] = '1'
        self.setup('--only', 'apps', success=False)
        self.assertEqual(self.commands(), [['sudo', 'apt-get', 'update']])

    def test_dry_run_never_invokes_sudo_or_downloads(self):
        result = self.setup('--only', 'apps', '--dry-run')
        self.assertIn('apt-get install -y blender', result.stdout)
        self.assertFalse(self.log.exists())

    def test_tailscale_installs_official_repository_and_service_without_logging_in(self):
        result = self.setup('--only', 'tailscale')
        commands = self.commands()
        urls = [arg for command in commands for arg in command if arg.startswith('https://')]
        self.assertTrue(any(url.startswith('https://pkgs.tailscale.com/stable/') and url.endswith('.noarmor.gpg') for url in urls))
        self.assertTrue(any(url.endswith('.tailscale-keyring.list') for url in urls))
        self.assertIn(['sudo', 'apt-get', 'install', '-y', 'tailscale'], commands)
        self.assertIn(['sudo', 'systemctl', 'enable', '--now', 'tailscaled'], commands)
        self.assertIn('sudo tailscale up', result.stdout)
        self.assertNotIn(['sudo', 'tailscale', 'up'], commands)
        self.assertNotIn(['tailscale', 'up'], commands)
        self.log.unlink()
        self.env['TEST_TAILSCALE_READY'] = '1'
        again = self.setup('--only', 'tailscale')
        self.assertFalse(any(command[0] in ('sudo', 'curl') for command in self.commands()))
        self.assertIn('installert og tilkoblet', again.stdout)

    def test_tailscale_preview_never_installs_or_logs_in(self):
        result = self.setup('--only', 'tailscale', '--dry-run')
        self.assertIn('apt-get install -y tailscale', result.stdout)
        self.assertIn('systemctl enable --now tailscaled', result.stdout)
        self.assertTrue(all(command[0] == 'systemctl' for command in self.commands()))


class GnomeTests(Sandbox):
    def test_wallpaper_paths_and_missing_wallpaper_preservation(self):
        wallpaper = self.user_home / '.local/share/backgrounds/Wallpaper-nord/WhiteSur-nord-light.png'
        wallpaper.parent.mkdir(parents=True)
        wallpaper.touch()
        output = self.root / 'prepared'
        output.mkdir()
        source = self.root / 'gnome'
        shutil.copytree(ROOT / 'gnome', source)
        # Wallpaper conversion still supports older snapshots; Ubuntu Rice owns
        # the actual wallpaper pair in current installations.
        with (source / 'desktop.dconf').open('a') as stream:
            stream.write("\n[background]\npicture-uri='Wallpaper-nord/WhiteSur-nord-light.png'\n"
                         "picture-uri-dark='Wallpaper-nord/WhiteSur-nord-dark.png'\n")
        subprocess.run(['/usr/bin/python3', str(ROOT / 'scripts/prepare-gnome.py'),
                        str(source), str(output)], env=self.env, check=True, capture_output=True)
        desktop = (output / 'desktop.dconf').read_text()
        self.assertIn(wallpaper.as_uri(), desktop)
        self.assertNotIn('picture-uri-dark=', desktop)
        self.assertNotIn('/home/marius', desktop)
        shell = (output / 'shell.dconf').read_text()
        self.assertNotIn('enabled-extensions=', shell)
        self.assertNotIn('disabled-extensions=', shell)


if __name__ == '__main__':
    unittest.main()
