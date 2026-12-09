"""Real GSettings regression checks, launched only in a temporary HOME and D-Bus session."""
import ast
from pathlib import Path
import shlex
import subprocess
from unittest import mock

from test_desktop_update import ROOT, flameshot, profiles, theme


def get(schema, key):
    return subprocess.check_output(['gsettings', 'get', schema, key], text=True).strip()


def put(schema, key, value):
    subprocess.run(['gsettings', 'set', schema, key, repr(value)], check=True)


def profile(identifier):
    return f'org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:{identifier}/'


def dump(path):
    return subprocess.check_output(['dconf', 'dump', path])


backup = Path.home() / 'backups'
schema = 'org.gnome.Terminal.ProfilesList'
personal = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
put(schema, 'list', [personal])
put(profile(personal), 'visible-name', 'My own terminal')
profiles.install(ROOT / 'gnome/terminal.dconf', backup / 'terminal')
ids = ast.literal_eval(get(schema, 'list'))
assert set(ids) == {personal, theme.LIGHT_PROFILE, theme.DARK_PROFILE, theme.AUTO_PROFILE}
fixed_before = {key: dump(f'/org/gnome/terminal/legacy/profiles:/:{key}/')
                for key in (personal, theme.LIGHT_PROFILE, theme.DARK_PROFILE)}
for mode, source in [('dark', theme.DARK_PROFILE), ('light', theme.LIGHT_PROFILE), ('dark', theme.DARK_PROFILE)]:
    theme.sync_terminal(mode)
    assert ast.literal_eval(get(schema, 'default')) == theme.AUTO_PROFILE
    for key in ('background-color', 'foreground-color', 'palette', 'font', 'use-system-font', 'bold-color'):
        assert get(profile(theme.AUTO_PROFILE), key) == get(profile(source), key), (mode, key)
    for key, value in fixed_before.items():
        assert dump(f'/org/gnome/terminal/legacy/profiles:/:{key}/') == value

# Running the installer or the watcher again must not rewrite unchanged settings.
profiles.install(ROOT / 'gnome/terminal.dconf', backup / 'terminal-again')
assert not (backup / 'terminal-again').exists()
with mock.patch.object(theme.subprocess, 'run', wraps=subprocess.run) as run:
    theme.sync_terminal('dark')
    assert not any(call.args[0][1] in ('load', 'set') for call in run.call_args_list)

media = flameshot.MEDIA_SCHEMA
base = flameshot.MEDIA_PATH
old = base + 'custom-keybindings/custom0/'
other = base + 'custom-keybindings/custom1/'
conflict = base + 'custom-keybindings/custom2/'
put(media, 'custom-keybindings', [old, other, conflict])
for path, name, command, binding in [
    (old, 'flameshit', 'flameshot gui', '<Shift><Control>s'),
    (other, 'Keep this', 'my-command', '<Super>k'),
    (conflict, 'Duplicate binding', 'another-command', '<Shift><Primary>S'),
]:
    for key, value in {'name': name, 'command': command, 'binding': binding}.items():
        put(flameshot.CUSTOM_SCHEMA + ':' + path, key, value)
saved = dump(base)
put(flameshot.INPUT_SCHEMA, 'xkb-options', ['caps:escape'])
saved_keyboard = dump('/org/gnome/desktop/input-sources/')
launcher = Path.home() / '.local/bin/flameshot-capture'
flameshot.install_shortcut(launcher, backup / 'keys')
assert ast.literal_eval(get(flameshot.INPUT_SCHEMA, 'xkb-options')) == ['caps:escape', flameshot.ALT_CTRL_SWAP]
assert (backup / 'keys/gnome/input-sources.dconf').read_bytes() == saved_keyboard
assert ast.literal_eval(get(media, 'custom-keybindings')) == [old, other, conflict]
assert shlex.split(ast.literal_eval(get(flameshot.CUSTOM_SCHEMA + ':' + old, 'command'))) == [str(launcher)]
assert ast.literal_eval(get(flameshot.CUSTOM_SCHEMA + ':' + old, 'binding')) == flameshot.BINDING
assert ast.literal_eval(get(flameshot.CUSTOM_SCHEMA + ':' + other, 'binding')) == '<Super>k'
assert ast.literal_eval(get(flameshot.CUSTOM_SCHEMA + ':' + conflict, 'binding')) == ''
assert (backup / 'keys/gnome/media-keys.dconf').read_bytes() == saved
flameshot.install_shortcut(launcher, backup / 'keys-again')
assert not (backup / 'keys-again').exists()

# A fresh install with no old Flameshot shortcut must register a new path.
put(media, 'custom-keybindings', [other])
flameshot.install_shortcut(launcher, backup / 'fresh')
assert ast.literal_eval(get(media, 'custom-keybindings')) == [other, flameshot.MANAGED_PATH]
print('Isolated terminal mode switching and Flameshot shortcut checks passed.')
