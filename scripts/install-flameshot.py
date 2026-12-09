#!/usr/bin/env python3
"""Set up physical left Alt+Shift+S using the user's Alt/Ctrl swap in GNOME."""
import ast
import configparser
import io
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

MEDIA_PATH = '/org/gnome/settings-daemon/plugins/media-keys/'
MEDIA_SCHEMA = 'org.gnome.settings-daemon.plugins.media-keys'
CUSTOM_SCHEMA = MEDIA_SCHEMA + '.custom-keybinding'
MANAGED_PATH = MEDIA_PATH + 'custom-keybindings/dotfiles-flameshot/'
BINDING = '<Control><Shift>s'
INPUT_SCHEMA = 'org.gnome.desktop.input-sources'
ALT_CTRL_SWAP = 'ctrl:swap_lalt_lctl'


def read(schema, key):
    value = subprocess.check_output(['gsettings', 'get', schema, key], text=True)
    return ast.literal_eval(value.removeprefix('@as ').strip())


def is_capture_binding(value):
    modifiers = {name.lower() for name in re.findall(r'<([^>]+)>', value)}
    modifiers = {'control' if name in ('ctrl', 'primary') else name for name in modifiers}
    return modifiers == {'control', 'shift'} and re.sub(r'<[^>]+>', '', value).lower() == 's'


def install_shortcut(launcher, backup):
    # The physical left Alt key sends Control after this swap. Keep the GNOME
    # accelerator as Control+Shift+S and retain all other keyboard options.
    options = read(INPUT_SCHEMA, 'xkb-options')
    if ALT_CTRL_SWAP not in options:
        saved = subprocess.check_output(['dconf', 'dump', '/org/gnome/desktop/input-sources/'])
        destination = backup / 'gnome/input-sources.dconf'
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(saved)
        subprocess.run(['gsettings', 'set', INPUT_SCHEMA, 'xkb-options', repr(options + [ALT_CTRL_SWAP])], check=True)
    paths = read(MEDIA_SCHEMA, 'custom-keybindings')
    records = {path: {key: read(CUSTOM_SCHEMA + ':' + path, key)
                      for key in ('name', 'command', 'binding')} for path in paths}
    command = shlex.quote(str(launcher))
    # Reuse the old manually created Flameshot entry instead of duplicating it.
    candidates = [path for path, values in records.items()
                  if values['command'].strip() in ('flameshot gui', command)]
    target = MANAGED_PATH if MANAGED_PATH in paths else next(iter(candidates), MANAGED_PATH)
    desired = {'name': 'Flameshot', 'command': command, 'binding': BINDING}
    changes = [(CUSTOM_SCHEMA + ':' + target, key, value) for key, value in desired.items()
               if records.get(target, {}).get(key) != value]
    # The requested chord must have only one owner; keep other shortcuts intact.
    for path, values in records.items():
        if path != target and is_capture_binding(values['binding']):
            changes.append((CUSTOM_SCHEMA + ':' + path, 'binding', ''))
            print(f"Frigjør Ctrl+Shift+S fra {values['name']!r}; lagrer sikkerhetskopi.")
    if target not in paths:
        changes.append((MEDIA_SCHEMA, 'custom-keybindings', paths + [target]))
    if not changes:
        return
    saved = subprocess.check_output(['dconf', 'dump', MEDIA_PATH])
    destination = backup / 'gnome/media-keys.dconf'
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(saved)
    for schema, key, value in changes:
        subprocess.run(['gsettings', 'set', schema, key, repr(value)], check=True)


def install_config(source, target, backup):
    current = configparser.ConfigParser(interpolation=None)
    current.optionxform = str  # Qt's option names are case-sensitive.
    if target.exists():
        current.read(target)
    template = configparser.ConfigParser(interpolation=None)
    template.optionxform = str
    template.read(source)
    changed = False
    for section in template.sections():
        if not current.has_section(section):
            current.add_section(section)
        for key, value in template[section].items():
            if current.get(section, key, fallback=None) != value:
                current.set(section, key, value)
                changed = True
    if not changed:
        return
    if target.exists():
        destination = backup / target.relative_to(target.anchor)
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, destination)
    output = io.StringIO()
    current.write(output, space_around_delimiters=False)
    # Detach a previous file symlink rather than writing through it into Git.
    if target.is_symlink():
        target.unlink()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(output.getvalue())


if __name__ == '__main__':
    source, backup = map(Path, sys.argv[1:])
    config = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    install_config(source, config / 'flameshot/flameshot.ini', backup)
    if os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
        install_shortcut(Path.home() / '.local/bin/flameshot-capture', backup)
        print('Flameshot: venstre Alt+Shift+S på tastaturet (Ctrl+Shift+S i GNOME etter Alt/Ctrl-bytte).')
    else:
        print('Snarveien må aktiveres fra GNOME-sesjonen: ./update.sh --only flameshot', file=sys.stderr)
