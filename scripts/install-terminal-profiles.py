#!/usr/bin/env python3
"""Merge saved and automatic profiles without dropping existing terminal profiles."""
import ast
import configparser
from pathlib import Path
import subprocess
import sys


def install(source, backup):
    config = configparser.ConfigParser(interpolation=None)
    config.read(source)
    desired_ids = [name.removeprefix('profiles:/:') for name in config.sections()
                   if name.startswith('profiles:/:')]
    schema = 'org.gnome.Terminal.ProfilesList'
    existing = ast.literal_eval(subprocess.check_output(['gsettings', 'get', schema, 'list'], text=True).removeprefix('@as ').strip())
    saved = subprocess.check_output(['dconf', 'dump', '/org/gnome/terminal/legacy/'])
    current = configparser.ConfigParser(interpolation=None)
    current.read_string(saved.decode())
    changed = any(current.get(section, key, fallback=None) != value
                  for section in config.sections() for key, value in config[section].items())
    merged = list(dict.fromkeys(existing + desired_ids))
    if not changed and merged == existing:
        return
    backup.mkdir(parents=True, exist_ok=True)
    (backup / 'terminal.dconf').write_bytes(saved)
    if changed:
        subprocess.run(['dconf', 'load', '/org/gnome/terminal/legacy/'], input=source.read_bytes(), check=True)
    if merged != existing:
        subprocess.run(['gsettings', 'set', schema, 'list', repr(merged)], check=True)


if __name__ == '__main__':
    install(Path(sys.argv[1]), Path(sys.argv[2]) / 'gnome')
