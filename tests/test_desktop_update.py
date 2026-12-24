"""Cover targeted updates, runtime themes and the Ubuntu Dock handover."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import unittest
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
flameshot = load('install_flameshot', 'scripts/install-flameshot.py')
cmf = load('cmf', 'config/bin/cmf-media-keys.py')
background = load('first_background', 'scripts/first-background.py')


class FreshDesktopTests(Sandbox):
    def test_cmf_only_disconnects_paired_target_playback_controls(self):
        device = mock.Mock()
        props = mock.Mock()
        for name, paired, connected in [('Headphones', True, True),
                                        ('CMF Buds 2 Plus', False, True),
                                        ('CMF Buds 2 Plus', True, False),
                                        ('CMF Buds 2 Plus', True, True)]:
            props.GetAll.return_value = {'Name': name, 'Paired': paired}
            props.Get.return_value = connected
            cmf.disable_controls(device, props)
        self.assertEqual(device.method_calls, [mock.call.DisconnectProfile(
            '0000110e-0000-1000-8000-00805f9b34fb',
            dbus_interface='org.bluez.Device1', timeout=5)])

    def test_cmf_update_does_not_reenable_disabled_service(self):
        for name, command in [('systemctl', 'echo "$*" >> "$HOME/commands"'),
                              ('dpkg-query', 'printf installed')]:
            tool = self.root / name
            tool.write_text('#!/bin/bash\n' + command + '\n')
            tool.chmod(0o755)
        self.env['PATH'] = str(self.root) + os.pathsep + self.env['PATH']
        self.setup('--only', 'cmf')
        self.setup('--only', 'cmf')
        script = self.user_home / '.local/lib/cmf-media-keys.py'
        script.write_text('old')
        self.setup('--only', 'cmf')
        self.assertEqual(script.read_bytes(), (ROOT / 'config/bin/cmf-media-keys.py').read_bytes())
        self.assertEqual((self.user_home / 'commands').read_text().splitlines(), [
            '--user daemon-reload', '--user enable --now cmf-media-keys.service',
            '--user daemon-reload', '--user try-restart cmf-media-keys.service'])

    def test_background_requires_both_files_and_unchanged_default_pair(self):
        folder = self.user_home
        settings = mock.Mock()
        values = {key: (folder / f'WhiteSur-nord-{mode}.png').as_uri()
                  for key, mode in [('picture-uri', 'light'), ('picture-uri-dark', 'dark')]}
        settings.get_string.side_effect = values.get
        light = folder / 'Kobberspor-ultrawide-light.png'
        dark = folder / 'Kobberspor-ultrawide-dark.png'
        light.touch()
        background.select_pair(folder, settings)
        dark.touch()
        with mock.patch.dict(values, {'picture-uri-dark': 'file:///custom.png'}):
            background.select_pair(folder, settings)
        settings.set_string.assert_not_called()
        background.select_pair(folder, settings)
        self.assertEqual(settings.set_string.call_args_list, [
            mock.call('picture-uri', light.as_uri()), mock.call('picture-uri-dark', dark.as_uri())])
        settings.apply.assert_called_once()

    def test_cursor_install_repairs_partial_copy_and_keeps_symlinks(self):
        target = self.user_home / '.local/share/icons/WhiteSur-cursors'
        target.mkdir(parents=True)
        (target / 'index.theme').write_text('incomplete')
        command = r'''
            DRY_RUN=false
            source scripts/common.sh
            source scripts/dock.sh
            trap cleanup EXIT
            git() {
                if [[ $1 == init ]]; then mkdir -p "$3/dist/cursors"; fi
                if [[ $3 == checkout ]]; then
                    echo ok > "$2/dist/index.theme"
                    echo cursor > "$2/dist/cursors/left_ptr"
                    ln -s left_ptr "$2/dist/cursors/default"
                fi
            }
            install_whitesur_cursors
            git() { exit 42; }
            install_whitesur_cursors
        '''
        subprocess.run(['bash', '-ec', command], cwd=ROOT, env=self.env, check=True)
        self.assertTrue((target / 'cursors/default').is_symlink())
        backups = self.user_home / '.local/state/dotfiles/backups'
        self.assertEqual([p.read_text() for p in backups.rglob('index.theme')], ['incomplete'])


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
        self.assertNotIn('snap install', result.stdout)
        self.assertNotIn('build-essential', result.stdout)
        self.assertIn('Windows/Super', result.stdout)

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
    def test_blur_fix_preserves_custom_sources_and_newer_versions(self):
        root = self.user_home / 'extensions'
        extension = root / dock.BLUR
        relative = 'render/static_blur/static_blur.js'
        source = extension / relative
        source.parent.mkdir(parents=True)
        original = '    updateBackground(rebuild = false) {\n        this.acquire();\n    }\n'
        source.write_text(original)
        backup = self.user_home / 'backup'
        metadata = extension / 'metadata.json'
        with mock.patch.object(dock, 'extension_roots', return_value=[root]):
            metadata.write_text(json.dumps({'uuid': dock.BLUR, 'version': 80}))
            dock.patch_blur(backup)
            self.assertEqual(source.read_text(), original)
            self.assertFalse(backup.exists())
            with mock.patch.object(dock.hashlib, 'sha256') as digest:
                digest.return_value.hexdigest.return_value = (
                    '139fc94abd68ab003aed658b32f392d456328fc0c51b6c2581eea441233070d9')
                metadata.write_text(json.dumps({'uuid': dock.BLUR, 'version': 81}))
                dock.patch_blur(backup)
                self.assertEqual(source.read_text(), original)
                metadata.write_text(json.dumps({'uuid': dock.BLUR, 'version': 80}))
                dock.patch_blur(backup)
            dock.patch_blur(backup)
        self.assertEqual(source.read_text().count('!Main.layoutManager.monitors[this.monitorIndex]'), 1)
        self.assertEqual((backup / 'blur-my-shell-80' / relative).read_text(), original)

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
        self.assertIn(theme.AUTO_PROFILE, value)
        self.assertIn(theme.LIGHT_PALETTE, value)
        self.assertIn(theme.DARK_PALETTE, value)
        self.assertNotIn("'/'", value)

    def test_matching_profiles_do_not_write_or_create_backups(self):
        source = ROOT / 'gnome/terminal.dconf'
        def output(command, **kwargs):
            if command[0] == 'gsettings': return repr([*theme.AUTO_PROFILES, theme.DARK_PALETTE, theme.LIGHT_PALETTE])
            return source.read_bytes()
        with mock.patch.object(profiles.subprocess, 'check_output', side_effect=output), \
             mock.patch.object(profiles.subprocess, 'run') as run:
            profiles.install(source, self.root / 'backup')
        run.assert_not_called()
        self.assertFalse((self.root / 'backup').exists())


class FlameshotTests(Sandbox):
    def test_preferences_merge_without_losing_save_path_or_history(self):
        target = self.user_home / '.config/flameshot/flameshot.ini'
        target.parent.mkdir(parents=True)
        original = ('[General]\nsavePath=/my pictures\nuploadHistoryMax=24\nuiColor=#ffffff\n'
                    'saveAfterCopy=true\ncopyOnDoubleClick=true\n')
        target.write_text(original)
        backup = self.root / 'backup'
        flameshot.install_config(ROOT / 'config/flameshot/flameshot.ini', target, backup)
        self.assertIn('savePath=/my pictures', target.read_text())
        self.assertIn('uiColor=#ff9129', target.read_text())
        self.assertIn('uploadHistoryMax=24', target.read_text())
        self.assertIn('saveAfterCopy=false', target.read_text())
        self.assertIn('copyOnDoubleClick=false', target.read_text())
        saved = backup / target.relative_to(target.anchor)
        self.assertEqual(saved.read_text(), original)
        stamp = target.stat().st_mtime_ns
        flameshot.install_config(ROOT / 'config/flameshot/flameshot.ini', target, self.root / 'second-backup')
        self.assertEqual(target.stat().st_mtime_ns, stamp)
        self.assertFalse((self.root / 'second-backup').exists())

    def test_flash_fix_leaves_x11_and_other_desktops_unchanged(self):
        for desktop, session in [('ubuntu:GNOME', 'x11'), ('KDE', 'wayland'), ('', '')]:
            with mock.patch.dict(os.environ, {**self.env, 'XDG_CURRENT_DESKTOP': desktop,
                                             'XDG_SESSION_TYPE': session, 'WAYLAND_DISPLAY': ''}, clear=True), \
                 mock.patch.object(flameshot, 'extension_installer') as installer:
                flameshot.install_wayland_feedback(self.root / 'backup')
                installer.assert_not_called()
        self.assertFalse((self.root / 'backup').exists())

    def test_flash_fix_preserves_extensions_and_backs_up_only_changes(self):
        state = {'enabled-extensions': [dock.DASH, 'keep@example.com'],
                 'disabled-extensions': [flameshot.NO_FLASH, 'keep-disabled@example.com']}
        helper = mock.Mock()
        helper.read_array.side_effect = lambda key: list(state[key])
        helper.set_array.side_effect = lambda key, desired, current: state.update({key: desired})
        helper.is_active.return_value = False  # First install needs a new GNOME login.
        def output(command, **kwargs):
            return 'GNOME Shell 46.0\n' if command[0] == 'gnome-shell' else b'[/]\nenabled-extensions=[\'keep@example.com\']\n'
        backup = self.root / 'backup'
        with mock.patch.dict(os.environ, {**self.env, 'XDG_CURRENT_DESKTOP': 'ubuntu:GNOME',
                                         'XDG_SESSION_TYPE': 'wayland'}, clear=True), \
             mock.patch.object(flameshot, 'extension_installer', return_value=helper), \
             mock.patch.object(flameshot, 'read', return_value=False), \
             mock.patch.object(flameshot.subprocess, 'check_output', side_effect=output), \
             mock.patch.object(flameshot.subprocess, 'run') as run, \
             mock.patch('builtins.print') as message:
            flameshot.install_wayland_feedback(backup)
            helper.install_missing.assert_called_once_with(flameshot.NO_FLASH, '46', backup, minimum=1)
            self.assertEqual(state['enabled-extensions'], [dock.DASH, 'keep@example.com', flameshot.NO_FLASH])
            self.assertEqual(state['disabled-extensions'], ['keep-disabled@example.com'])
            self.assertTrue((backup / 'gnome/flameshot-extensions.dconf').is_file())
            self.assertIn('Logg ut og inn', message.call_args.args[0])
            run.assert_called_once_with(['gnome-extensions', 'enable', flameshot.NO_FLASH], capture_output=True, text=True)
            helper.is_active.return_value = True
            flameshot.install_wayland_feedback(self.root / 'second')
            self.assertFalse((self.root / 'second').exists())
            self.assertEqual(helper.set_array.call_count, 2)
            self.assertIn('er aktiv', message.call_args.args[0])

    def test_existing_flash_extension_does_not_download_or_modify_dock_requirements(self):
        extension = self.user_home / '.local/share/gnome-shell/extensions' / flameshot.NO_FLASH
        extension.mkdir(parents=True)
        (extension / 'metadata.json').write_text(json.dumps({
            'uuid': flameshot.NO_FLASH, 'shell-version': ['46'], 'version': 1,
        }))
        helper = flameshot.extension_installer()
        with mock.patch.dict(os.environ, self.env, clear=True), mock.patch.object(helper, 'urlopen') as network:
            helper.install_missing(flameshot.NO_FLASH, '46', self.root / 'backup', minimum=1)
            network.assert_not_called()
        self.assertEqual(helper.MINIMUM, {dock.DASH: 111, dock.BLUR: 80})

    @unittest.skipUnless(Path('/usr/share/applications/org.flameshot.Flameshot.desktop').is_file(),
                         'Flameshot desktop entry is needed for the installation check')
    def test_only_missing_flameshot_package_is_installed(self):
        bindir = self.root / 'bin'
        bindir.mkdir()
        commands = self.root / 'install.log'
        for name, script in {
            'dpkg-query': '#!/bin/bash\n[[ "${@: -1}" == flameshot ]] && exit 1\nprintf installed\n',
            'sudo': '#!/bin/bash\nprintf "%s\\n" "$*" >> "$TEST_INSTALL_LOG"\n',
        }.items():
            target = bindir / name
            target.write_text(script)
            target.chmod(0o755)
        self.env['PATH'] = str(bindir) + os.pathsep + self.env['PATH']
        self.env['TEST_INSTALL_LOG'] = str(commands)
        self.setup('--only', 'flameshot')
        self.assertEqual(commands.read_text().splitlines(), ['apt-get update', 'apt-get install -y flameshot'])
        self.assertTrue((self.user_home / '.local/bin/flameshot-capture').is_symlink())
        self.assertTrue((self.user_home / '.config/flameshot/flameshot.ini').is_file())
        self.assertFalse((self.user_home / '.config/nvim').exists())

    def test_wrapper_selects_wayland_only_in_a_wayland_session(self):
        bindir = self.root / 'bin'
        bindir.mkdir()
        capture = bindir / 'flameshot'
        capture.write_text('#!/bin/bash\nprintf "%s|%s\\n" "${QT_QPA_PLATFORM:-}" "$*"\n')
        capture.chmod(0o755)
        env = {**self.env, 'PATH': str(bindir) + os.pathsep + self.env['PATH']}
        env.pop('WAYLAND_DISPLAY', None)
        env.pop('QT_QPA_PLATFORM', None)
        for session, expected in [('wayland', 'wayland|gui --clipboard'), ('x11', '|gui --clipboard')]:
            result = subprocess.run([str(ROOT / 'config/bin/flameshot-capture.sh'), '--clipboard'],
                                    env={**env, 'XDG_SESSION_TYPE': session}, capture_output=True, text=True, check=True)
            self.assertEqual(result.stdout.strip(), expected)

    def test_menu_and_shortcut_use_the_same_app_id_without_losing_arguments(self):
        bindir = self.root / 'bin'
        bindir.mkdir()
        runner = bindir / 'systemd-run'
        runner.write_text('#!/usr/bin/python3\nimport json, os, sys\n'
                          'print(json.dumps([os.environ.get("QT_QPA_PLATFORM"), sys.argv[1:]]))\n')
        runner.chmod(0o755)
        env = {**self.env, 'PATH': str(bindir) + os.pathsep + self.env['PATH'],
               'DBUS_SESSION_BUS_ADDRESS': 'test-only', 'XDG_CURRENT_DESKTOP': 'ubuntu:GNOME',
               'XDG_SESSION_TYPE': 'wayland'}
        for arguments, expected in [(['--clipboard'], ['gui', '--clipboard']),
                                    (['--run', 'gui', '--delay', '500'], ['gui', '--delay', '500']),
                                    (['--run'], []),
                                    (['--run', 'config'], ['config'])]:
            result = subprocess.run([str(ROOT / 'config/bin/flameshot-capture.sh'), *arguments],
                                    env=env, capture_output=True, text=True, check=True)
            platform, argv = json.loads(result.stdout)
            self.assertEqual(platform, 'wayland')
            self.assertEqual(argv[:4], ['--user', '--scope', '--quiet', '--collect'])
            self.assertRegex(argv[4], r'^--unit=app-org\.flameshot\.Flameshot-\d+\.scope$')
            self.assertEqual(argv[5:], ['--', 'flameshot', *expected])

    @unittest.skipUnless(shutil.which('dbus-run-session') and Path('/usr/libexec/xdg-permission-store').is_file(),
                         'Portal permission store is needed for the isolated permission check')
    def test_scoped_permission_in_real_isolated_portal(self):
        code = '''
import json, os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from test_desktop_update import flameshot
backup = Path.home() / 'backup'
call = flameshot.portal_call
app = flameshot.APP_ID
# First install: the screenshot table does not even exist yet.
flameshot.install_permission(backup)
assert json.loads((backup / 'gnome/flameshot-permission.json').read_text())['permissions'] is None
assert (backup / 'gnome/flameshot-permission.json').stat().st_mode & 0o777 == 0o600
assert call('Lookup', '(ss)', ('screenshot', 'screenshot'))[0] == {app: ['yes']}
flameshot.install_permission(Path.home() / 'no-change')
assert not (Path.home() / 'no-change').exists()
# Existing denial, another app, and an anonymous denial must all be handled independently.
for name in [app, 'org.example.KeepMe', '']:
    call('SetPermission', '(sbssas)', ('screenshot', True, 'screenshot', name, ['no']))
second = Path.home() / 'second'
flameshot.install_permission(second)
assert json.loads((second / 'gnome/flameshot-permission.json').read_text())['permissions'] == ['no']
assert call('Lookup', '(ss)', ('screenshot', 'screenshot'))[0] == {
    app: ['yes'], 'org.example.KeepMe': ['no'], '': ['no']}
'''
        result = subprocess.run(['dbus-run-session', '--', '/usr/bin/python3', '-c', code, str(ROOT / 'tests')],
                                env=self.env, capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_permission_failure_does_not_report_success(self):
        with mock.patch.object(flameshot, 'portal_call', side_effect=RuntimeError('portal unavailable')):
            with self.assertRaisesRegex(RuntimeError, 'portal unavailable'):
                flameshot.install_permission(self.root / 'backup')

    def test_desktop_actions_backup_and_quoting_with_real_gio(self):
        launcher = self.user_home / 'path $special %test \\ "quotes"' / 'capture'
        launcher.parent.mkdir()
        launcher.write_text('#!/bin/bash\nexec /usr/bin/python3 - "$@" <<\'PY\'\n'
                            'import json, os, sys\nfrom pathlib import Path\n'
                            'Path(os.environ["CAPTURE_LOG"]).write_text(json.dumps(sys.argv[1:]))\nPY\n')
        launcher.chmod(0o755)
        source = self.root / 'source.desktop'
        source.write_text('[Desktop Entry]\nType=Application\nName=Flameshot\nExec=flameshot\n'
                          'StartupWMClass=flameshot\nActions=Capture;\nDBusActivatable=true\n'
                          '[Desktop Action Capture]\nName=Capture\nExec=flameshot gui --delay 500\n')
        target = self.user_home / '.local/share/applications/org.flameshot.Flameshot.desktop'
        target.parent.mkdir(parents=True)
        previous = self.root / 'personal.desktop'
        previous.write_text('keep old entry\n')
        target.symlink_to(previous)
        backup = self.root / 'backup'
        flameshot.install_desktop(launcher, target, backup, source)
        self.assertFalse(target.is_symlink())
        self.assertTrue((backup / target.relative_to(target.anchor)).is_symlink())
        self.assertEqual(previous.read_text(), 'keep old entry\n')
        flameshot.install_desktop(launcher, target, self.root / 'second', source)
        self.assertFalse((self.root / 'second').exists())
        code = '''
import json, os, sys, time
from pathlib import Path
from gi.repository import Gio
app = Gio.DesktopAppInfo.new_from_filename(sys.argv[1])
assert app.get_startup_wm_class() == 'flameshot'
log = Path(os.environ['CAPTURE_LOG'])
for action, expected in [(None, ['--run']), ('Capture', ['--run', 'gui', '--delay', '500'])]:
    if action: app.launch_action(action, None)
    else: app.launch([], None)
    for _ in range(200):
        if log.exists(): break
        time.sleep(.01)
    assert json.loads(log.read_text()) == expected
    log.unlink()
'''
        result = subprocess.run(['dbus-run-session', '--', '/usr/bin/python3', '-c', code, str(target)],
                                env={**self.env, 'CAPTURE_LOG': str(self.root / 'arguments.json')},
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class DesktopSessionTests(Sandbox):
    @unittest.skipUnless(shutil.which('dbus-run-session') and shutil.which('dconf') and shutil.which('gsettings'),
                         'GNOME tools are needed for the isolated session test')
    def test_real_settings_in_an_isolated_dbus_session(self):
        schemas = subprocess.check_output(['gsettings', 'list-schemas'], text=True)
        if 'org.gnome.Terminal.ProfilesList' not in schemas:
            self.skipTest('GNOME Terminal schemas are not installed')
        runtime = self.root / 'runtime'
        runtime.mkdir(mode=0o700)
        env = {**self.env, 'XDG_RUNTIME_DIR': str(runtime), 'GSETTINGS_BACKEND': 'dconf'}
        env.pop('DCONF_PROFILE', None)
        result = subprocess.run(['dbus-run-session', '--', 'python3', str(ROOT / 'tests/desktop-session-check.py')],
                                env=env, capture_output=True, text=True, timeout=120)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    @unittest.skipUnless(all(shutil.which(command) for command in
                            ('xvfb-run', 'Xvfb', 'gnome-terminal', 'dbus-run-session')),
                         'Xvfb and GNOME Terminal are needed for the live window test')
    def test_open_terminal_windows_follow_system_without_restarting(self):
        runtime = self.root / 'runtime'
        runtime.mkdir(mode=0o700)
        env = {**self.env, 'XDG_RUNTIME_DIR': str(runtime), 'GSETTINGS_BACKEND': 'dconf',
               'GDK_BACKEND': 'x11', 'NO_AT_BRIDGE': '1'}
        for key in ('DCONF_PROFILE', 'WAYLAND_DISPLAY', 'GNOME_TERMINAL_SCREEN',
                    'GNOME_TERMINAL_SERVICE', 'DESKTOP_STARTUP_ID'):
            env.pop(key, None)
        result = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 1280x900x24',
                                 'dbus-run-session', '--', 'python3', str(ROOT / 'tests/terminal-live-check.py')],
                                env=env, capture_output=True, text=True, timeout=180)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn('all child PIDs and personal colours preserved', result.stdout)


class RiceUpdateTests(Sandbox):
    def fixture(self, branch='main'):
        upstream = self.root / 'theme-source'
        upstream.mkdir()
        def git(*args):
            return subprocess.run(['git', '-C', str(upstream), '-c', 'user.name=Test',
                                   '-c', 'user.email=test@example.invalid', *args],
                                  env=self.env, check=True, capture_output=True, text=True)
        git('init', '-b', branch)
        (upstream / 'rice').mkdir()
        installer = upstream / 'rice/install.sh'
        installer.write_text('#!/bin/bash\nprintf first > "$HOME/result"\n')
        git('add', '.')
        git('commit', '-m', 'First installer')
        target = self.root / 'dotfiles'
        target.mkdir()
        (target / 'scripts').mkdir()
        shutil.copy(ROOT / 'scripts/first-background.py', target / 'scripts')
        env = {**self.env, 'DOTFILES_DIR': str(target), 'DOTFILES_RICE_REPOSITORY': upstream.as_uri(),
               'DBUS_SESSION_BUS_ADDRESS': 'unused-in-fixture', 'DRY_RUN': 'false'}
        command = ['bash', '-euc', 'source "$1"; source "$2"; setup_rice', 'rice-test',
                   str(ROOT / 'scripts/common.sh'), str(ROOT / 'scripts/rice.sh')]
        return git, installer, target / '.theme-repos/whitesur-rice', env, command

    def test_remote_updates_are_used_and_local_edits_are_protected(self):
        git, installer, checkout, env, command = self.fixture()
        first = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(first.returncode, 0, first.stderr)
        self.assertEqual((self.user_home / 'result').read_text(), 'first')
        installer.write_text('#!/bin/bash\nprintf updated > "$HOME/result"\n')
        git('commit', '-am', 'Update installer without editing dotfiles')
        second = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(second.returncode, 0, second.stderr)
        self.assertEqual((self.user_home / 'result').read_text(), 'updated')
        local = checkout / 'rice/install.sh'
        local.write_text('# personal edits\n')
        third = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertNotEqual(third.returncode, 0)
        self.assertIn('Lokale endringer', third.stderr)
        self.assertEqual(local.read_text(), '# personal edits\n')

    def test_legacy_shallow_clone_migrates_to_main_and_tracks_updates(self):
        git, installer, checkout, env, command = self.fixture('ubuntu-rice')
        subprocess.run(command, env={**env, 'DOTFILES_RICE_BRANCH': 'ubuntu-rice'},
                       check=True, capture_output=True, text=True)
        self.assertTrue((checkout / '.git/shallow').is_file())
        git('switch', '-c', 'main')
        installer.write_text('#!/bin/bash\nprintf main-fix > "$HOME/result"\n')
        git('commit', '-am', 'Publish fixes on main')
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual((self.user_home / 'result').read_text(), 'main-fix')
        branch = subprocess.check_output(['git', '-C', str(checkout), 'branch', '--show-current'], text=True).strip()
        self.assertEqual(branch, 'main')
        upstream = subprocess.check_output(['git', '-C', str(checkout), 'rev-parse', '--abbrev-ref', '@{upstream}'], text=True).strip()
        self.assertEqual(upstream, 'origin/main')
        installer.write_text('#!/bin/bash\nprintf newer-main > "$HOME/result"\n')
        git('commit', '-am', 'Next main update')
        subprocess.run(command, env=env, check=True, capture_output=True, text=True)
        self.assertEqual((self.user_home / 'result').read_text(), 'newer-main')

    def test_migration_keeps_unpublished_legacy_commits(self):
        git, _, checkout, env, command = self.fixture('ubuntu-rice')
        subprocess.run(command, env={**env, 'DOTFILES_RICE_BRANCH': 'ubuntu-rice'},
                       check=True, capture_output=True, text=True)
        git('switch', '-c', 'main')
        local = checkout / 'rice/install.sh'
        local.write_text('# my committed changes\n')
        subprocess.run(['git', '-C', str(checkout), '-c', 'user.name=Test', '-c',
                        'user.email=test@example.invalid', 'commit', '-am', 'Keep my work'],
                       check=True, capture_output=True, text=True)
        result = subprocess.run(command, env=env, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Lokale commits', result.stderr)
        self.assertEqual(local.read_text(), '# my committed changes\n')
        branch = subprocess.check_output(['git', '-C', str(checkout), 'branch', '--show-current'], text=True).strip()
        self.assertEqual(branch, 'ubuntu-rice')
