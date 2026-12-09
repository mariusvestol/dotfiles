"""Cover targeted updates, runtime themes and the Ubuntu Dock handover."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
from unittest import mock

from test_setup import ROOT, Sandbox


def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


theme = load('theme_sync', 'config/bin/desktop-theme-sync.py')
dock = load('install_dock', 'scripts/install-dock.py')
profiles = load('terminal_profiles', 'scripts/install-terminal-profiles.py')


class TargetedUpdateTests(Sandbox):
    def test_nvim_only_does_not_touch_other_apps(self):
        settings = self.user_home / '.config/Code/User/settings.json'
        settings.parent.mkdir(parents=True)
        settings.write_text('{ invalid JSON should not affect nvim-only updates }')
        self.setup('--only', 'nvim')
        self.assertTrue((self.user_home / '.config/nvim').is_symlink())
        self.assertFalse((self.user_home / '.config/glow').exists())
        self.assertFalse((self.user_home / '.config/btop').exists())
        self.assertFalse((self.user_home / '.gitconfig').exists())

    def test_update_preview_does_not_write_or_require_desktop_session(self):
        result = subprocess.run(['bash', str(ROOT / 'update.sh'), '--dry-run'], env=self.env,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(list(self.user_home.iterdir()), [])
        self.assertNotIn('apt-get', result.stdout)

    def test_glow_migration_and_mode_switch_do_not_write_to_repo(self):
        fixture = self.root / 'old-repo-glow'
        shutil.copytree(ROOT / 'config/glow', fixture)
        old_bytes = (fixture / 'glow.yml').read_bytes()
        config = self.user_home / '.config'
        config.mkdir()
        (config / 'glow').symlink_to(fixture, target_is_directory=True)
        snap = self.user_home / 'snap/glow/current/.config/glow'
        snap.mkdir(parents=True)
        self.setup('--only', 'glow,btop')
        self.assertFalse((config / 'glow').is_symlink())
        self.assertTrue((snap / 'light-orange.json').is_file())
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(theme, 'reload_btop'):
            theme.sync('light')
            for directory in [config / 'glow', snap]:
                self.assertIn(str(directory / 'light-orange.json'), (directory / 'glow.yml').read_text())
            self.assertIn('nvim-orange-light', (config / 'btop/btop.conf').read_text())
            modified = (config / 'glow/glow.yml').stat().st_mtime_ns
            theme.sync('light')
            self.assertEqual((config / 'glow/glow.yml').stat().st_mtime_ns, modified)
            theme.sync('dark')
            self.assertIn('style: "dark"', (config / 'glow/glow.yml').read_text())
        self.assertEqual((fixture / 'glow.yml').read_bytes(), old_bytes)

    def test_theme_paths_escape_quotes_and_backslashes(self):
        directory = Path('/tmp/space and "quote" and \\slash')
        rendered = theme.render('glow', 'style: "auto"\nwidth: 80\n', directory, 'light')
        value = rendered.splitlines()[0].split(': ', 1)[1]
        self.assertEqual(json.loads(value), str(directory / 'light-orange.json'))

    def test_old_btop_is_not_signalled_and_custom_config_is_preserved(self):
        config = self.user_home / '.config/btop/btop.conf'
        config.parent.mkdir(parents=True)
        config.touch()
        binary = self.root / 'btop'
        binary.touch()
        proc = self.root / 'proc/12345'
        proc.mkdir(parents=True)
        (proc / 'exe').symlink_to(binary)
        (proc / 'cmdline').write_bytes(b'btop\0')
        (proc / 'environ').write_bytes(b'HOME=' + os.fsencode(self.user_home) + b'\0')
        (proc / 'status').write_text('SigCgt:\t00000000\n')
        with mock.patch.object(theme.shutil, 'which', return_value=str(binary)), mock.patch.object(theme.os, 'kill') as kill:
            theme.reload_btop(config, proc.parent)
            kill.assert_not_called()
            (proc / 'status').write_text(f'SigCgt:\t{1 << (signal.SIGUSR2 - 1):x}\n')
            theme.reload_btop(config, proc.parent)
            kill.assert_called_once_with(12345, signal.SIGUSR2)
            kill.reset_mock()
            (proc / 'cmdline').write_bytes(b'btop\0--config=/tmp/other\0')
            theme.reload_btop(config, proc.parent)
            kill.assert_not_called()


class DockTests(Sandbox):
    def activation(self, active):
        state = {'enabled-extensions': ['other@example.com', dock.UBUNTU],
                 'disabled-extensions': [dock.DASH, 'disabled@example.com']}
        def read(key): return list(state[key])
        def write(key, desired, current): state[key] = desired
        with mock.patch.object(dock, 'read_array', side_effect=read), \
             mock.patch.object(dock, 'set_array', side_effect=write), \
             mock.patch.object(dock, 'is_active', return_value=active), \
             mock.patch.object(dock.subprocess, 'run'):
            self.assertEqual(dock.activate(), active)
        self.assertIn('other@example.com', state['enabled-extensions'])
        self.assertIn('disabled@example.com', state['disabled-extensions'])
        self.assertIn(dock.DASH, state['enabled-extensions'])
        self.assertIn(dock.BLUR, state['enabled-extensions'])
        return state

    def test_ubuntu_dock_survives_until_replacement_is_active(self):
        state = self.activation(False)
        self.assertIn(dock.UBUNTU, state['enabled-extensions'])
        self.assertNotIn(dock.UBUNTU, state['disabled-extensions'])

    def test_ubuntu_dock_is_disabled_after_successful_activation(self):
        state = self.activation(True)
        self.assertNotIn(dock.UBUNTU, state['enabled-extensions'])
        self.assertIn(dock.UBUNTU, state['disabled-extensions'])

    def test_existing_compatible_extension_does_not_download(self):
        extension = self.user_home / '.local/share/gnome-shell/extensions' / dock.DASH
        extension.mkdir(parents=True)
        (extension / 'metadata.json').write_text(json.dumps({
            'uuid': dock.DASH, 'shell-version': ['46'], 'version': 111,
        }))
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(dock, 'urlopen') as network:
            dock.install_missing(dock.DASH, '46', self.root / 'backup')
            network.assert_not_called()

    def test_targeted_dock_import_excludes_keyboard_and_background(self):
        destination = self.root / 'prepared'
        destination.mkdir()
        subprocess.run(['python3', str(ROOT / 'scripts/prepare-gnome.py'), str(ROOT / 'gnome'),
                        str(destination), '--dock-only'], env=self.env, check=True)
        content = (destination / 'dock.dconf').read_text()
        self.assertIn('[extensions/dash-to-dock]', content)
        self.assertIn('pipelines=', content)
        self.assertNotIn('[input-sources]', content)
        self.assertNotIn('[background]', content)
        self.assertFalse((destination / 'desktop.dconf').exists())


class TerminalProfileTests(Sandbox):
    def test_existing_profile_ids_are_kept(self):
        backup = self.root / 'backup'
        def output(command, **kwargs):
            if command[0] == 'gsettings': return "['personal-profile']\n"
            return b'[/]\ntheme-variant=\'system\'\n'
        with mock.patch.object(profiles.subprocess, 'check_output', side_effect=output), \
             mock.patch.object(profiles.subprocess, 'run') as run:
            profiles.install(ROOT / 'gnome/terminal.dconf', backup)
        self.assertEqual((backup / 'terminal.dconf').read_bytes(), b'[/]\ntheme-variant=\'system\'\n')
        value = run.call_args_list[-1].args[0][-1]
        self.assertIn('personal-profile', value)
        self.assertIn(theme.LIGHT_PROFILE, value)
        self.assertIn(theme.DARK_PROFILE, value)

    def test_matching_profiles_do_not_write_or_create_backups(self):
        source = ROOT / 'gnome/terminal.dconf'
        def output(command, **kwargs):
            if command[0] == 'gsettings': return repr([theme.LIGHT_PROFILE, theme.DARK_PROFILE])
            return source.read_bytes()
        with mock.patch.object(profiles.subprocess, 'check_output', side_effect=output), \
             mock.patch.object(profiles.subprocess, 'run') as run:
            profiles.install(source, self.root / 'backup')
        run.assert_not_called()
        self.assertFalse((self.root / 'backup').exists())
