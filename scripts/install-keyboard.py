#!/usr/bin/env python3
"""Match the reference PC's Super key without resetting unrelated shortcuts."""
import ast
from pathlib import Path
import subprocess
import sys


def read(schema, key):
    value = subprocess.check_output(['gsettings', 'get', schema, key], text=True).strip()
    return ast.literal_eval(value.removeprefix('@as '))


def install(backup):
    schema = 'org.gnome.desktop.input-sources'
    options = read(schema, 'xkb-options')
    desired = [item for item in options if item != 'altwin:swap_alt_win']
    if 'ctrl:swap_lalt_lctl' not in desired:
        desired.append('ctrl:swap_lalt_lctl')
    changes = []
    if desired != options:
        changes.append((schema, 'xkb-options', desired, '/org/gnome/desktop/input-sources/', 'keyboard-input-sources'))
    if read('org.gnome.mutter', 'overlay-key') != 'Super_L':
        changes.append(('org.gnome.mutter', 'overlay-key', 'Super_L', '/org/gnome/mutter/', 'mutter'))
    for schema, key, value, branch, name in changes:
        destination = backup / 'gnome' / (name + '.dconf')
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            destination.write_bytes(subprocess.check_output(['dconf', 'dump', branch]))
        subprocess.run(['gsettings', 'set', schema, key, repr(value)], check=True)
    print('Windows/Super åpner aktivitetsoversikten. Venstre Alt/Ctrl er byttet som på referanse-PC-en.')


if __name__ == '__main__':
    install(Path(sys.argv[1]))
