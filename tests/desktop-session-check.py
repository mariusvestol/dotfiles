"""Real GSettings regression checks, launched only in a temporary HOME and D-Bus session."""
import ast
import os
from pathlib import Path
import shlex
import subprocess
from unittest import mock

from test_desktop_update import ROOT, flameshot, profiles, theme


def get(schema, key):
    return subprocess.check_output(['gsettings', 'get', schema, key], text=True).strip()


def put(schema, key, value):
    subprocess.run(['gsettings', 'set', schema, key, repr(value)], check=True)


def seed_music():
    subprocess.run(['bash', '-euc', 'DOTFILES_DIR=$1; source "$1/scripts/music.sh"; seed_music_settings',
                    'music-settings', str(ROOT)], check=True)


music = '/org/gnome/Music/Mod/'
seed_music()
assert subprocess.check_output(['dconf', 'read', music + 'accent-color-light'], text=True).strip() == "'#ffbe6f'"
assert subprocess.check_output(['dconf', 'read', music + 'equalizer-enabled'], text=True).strip() == 'true'
subprocess.run(['dconf', 'write', music + 'accent-color-light', "'#123456'"], check=True)
seed_music()
assert subprocess.check_output(['dconf', 'read', music + 'accent-color-light'], text=True).strip() == "'#123456'"

for name in ('shell.dconf', 'dock.dconf'):
    snapshot = (ROOT / 'gnome' / name).read_bytes()
    subprocess.run(['dconf', 'load', '/org/gnome/shell/'], input=snapshot, check=True)
    blur = '/org/gnome/shell/extensions/blur-my-shell/'
    for key, value in [('settings-version', '15'), ('dash-to-dock/style-dash-to-dock', '2'),
                       ('popup/preserve-shell-theme', 'true')]:
        assert subprocess.check_output(['dconf', 'read', blur + key], text=True).strip() == value


def profile(identifier):
    return f'org.gnome.Terminal.Legacy.Profile:/org/gnome/terminal/legacy/profiles:/:{identifier}/'


def dump(path):
    return subprocess.check_output(['dconf', 'dump', path])


def values(identifier):
    output = subprocess.check_output(['gsettings', 'list-recursively', profile(identifier)], text=True)
    return {key: value for _, key, value in (line.split(' ', 2) for line in output.splitlines())}


backup = Path.home() / 'backups'
schema = 'org.gnome.Terminal.ProfilesList'
personal = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
put(schema, 'list', [personal])
put(profile(personal), 'visible-name', 'My own terminal')
profiles.install(ROOT / 'gnome/terminal.dconf', backup / 'terminal')
ids = ast.literal_eval(get(schema, 'list'))
assert set(ids) == {personal, *theme.AUTO_PROFILES, theme.LIGHT_PALETTE, theme.DARK_PALETTE}
# Non-colour settings in the old profiles must survive migration and switching.
put(profile(theme.LIGHT_PROFILE), 'custom-command', 'my-shell --keep-this')
put(profile(theme.DARK_PROFILE), 'scrollback-lines', 12345)
fixed_before = {key: dump(f'/org/gnome/terminal/legacy/profiles:/:{key}/')
                for key in (personal, theme.LIGHT_PALETTE, theme.DARK_PALETTE)}
for mode, source in [('dark', theme.DARK_PALETTE), ('light', theme.LIGHT_PALETTE), ('dark', theme.DARK_PALETTE)]:
    theme.sync_terminal(mode)
    assert ast.literal_eval(get(schema, 'default')) == theme.AUTO_PROFILE
    expected = values(source)
    actual = {identifier: values(identifier) for identifier in theme.AUTO_PROFILES}
    for identifier in theme.AUTO_PROFILES:
        for key in ('background-color', 'foreground-color', 'palette', 'font', 'use-system-font', 'bold-color'):
            assert actual[identifier][key] == expected[key], (mode, identifier, key)
    assert ast.literal_eval(actual[theme.LIGHT_PROFILE]['custom-command']) == 'my-shell --keep-this'
    assert ast.literal_eval(actual[theme.DARK_PROFILE]['scrollback-lines']) == 12345
    for key, value in fixed_before.items():
        assert dump(f'/org/gnome/terminal/legacy/profiles:/:{key}/') == value

# Running the installer or the watcher again must not rewrite unchanged settings.
profiles.install(ROOT / 'gnome/terminal.dconf', backup / 'terminal-again')
assert not (backup / 'terminal-again').exists()
with mock.patch.object(theme.subprocess, 'run', wraps=subprocess.run) as run:
    theme.sync_terminal('dark')
    assert not any(call.args[0][1] in ('load', 'set', 'reset') for call in run.call_args_list)

media = flameshot.MEDIA_SCHEMA
# gsettings booleans use lowercase GVariant syntax, unlike Python literals.
for value in ('true', 'false'):
    subprocess.run(['gsettings', 'set', 'org.gnome.desktop.interface', 'enable-animations', value], check=True)
    assert flameshot.read('org.gnome.desktop.interface', 'enable-animations') is (value == 'true')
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

# Reproduce the old dotfiles Alt/Windows swap and a disabled overview key.
# Exercise the actual shell entry point, preserving unrelated keyboard settings.
put(flameshot.INPUT_SCHEMA, 'xkb-options', ['caps:escape', flameshot.ALT_CTRL_SWAP, 'altwin:swap_alt_win'])
put(flameshot.INPUT_SCHEMA, 'sources', [('xkb', 'no'), ('xkb', 'us')])
put('org.gnome.mutter', 'overlay-key', '')
before_input = dump('/org/gnome/desktop/input-sources/')
before_mutter = dump('/org/gnome/mutter/')
before_shortcuts = dump(base)
before_shell_keys = dump('/org/gnome/shell/keybindings/')
sources = get(flameshot.INPUT_SCHEMA, 'sources')
subprocess.run(['bash', str(ROOT / 'update.sh'), '--only', 'keyboard'], check=True)
assert ast.literal_eval(get(flameshot.INPUT_SCHEMA, 'xkb-options')) == ['caps:escape', flameshot.ALT_CTRL_SWAP]
assert ast.literal_eval(get('org.gnome.mutter', 'overlay-key')) == 'Super_L'
assert get(flameshot.INPUT_SCHEMA, 'sources') == sources
assert dump(base) == before_shortcuts
assert dump('/org/gnome/shell/keybindings/') == before_shell_keys
state = Path(os.environ['XDG_STATE_HOME']) / 'dotfiles/backups'
assert [p.read_bytes() for p in state.rglob('keyboard-input-sources.dconf')] == [before_input]
assert [p.read_bytes() for p in state.rglob('mutter.dconf')] == [before_mutter]
subprocess.run(['bash', str(ROOT / 'update.sh'), '--only', 'keyboard'], check=True)
assert len(list(state.iterdir())) == 1
flameshot.install_shortcut(launcher, backup / 'after-keyboard')
assert ast.literal_eval(get(flameshot.INPUT_SCHEMA, 'xkb-options')) == ['caps:escape', flameshot.ALT_CTRL_SWAP]
print('Isolated terminal, Flameshot and Super-key settings checks passed.')
