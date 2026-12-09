#!/usr/bin/env python3
"""Apply the saved light/dark palettes without modifying the dotfiles repository."""

import argparse
import ast
import configparser
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import tempfile

LIGHT_PROFILE = 'b1dcc9dd-5262-4d8d-a863-c897e6d979b9'
DARK_PROFILE = '827f2c9d-19ea-4fc6-b87b-e0a0927944bf'
AUTO_PROFILE = '2e9c20d1-b2cc-5073-8b64-530735c455ca'
LIGHT_PALETTE = '1b8cc18a-5c4a-534a-8977-2aa99eeee771'
DARK_PALETTE = '7208dfe6-50bf-572d-8fe2-8afc19eb37c9'
# Keep old profile IDs alive: existing tabs retain their profile and shell.
AUTO_PROFILES = (AUTO_PROFILE, LIGHT_PROFILE, DARK_PROFILE)
TERMINAL_STYLE_KEYS = {
    'background-color', 'background-transparency-percent', 'foreground-color',
    'bold-color', 'bold-color-same-as-fg', 'bold-is-bright', 'palette',
    'cursor-background-color', 'cursor-foreground-color', 'cursor-blink-mode',
    'cursor-colors-set', 'cursor-shape', 'highlight-background-color',
    'highlight-foreground-color', 'highlight-colors-set', 'use-theme-colors',
    'use-theme-transparency', 'use-transparent-background', 'font', 'use-system-font',
    'cell-height-scale', 'cell-width-scale', 'text-blink-mode',
}


def sync_terminal(mode):
    if not os.environ.get('DBUS_SESSION_BUS_ADDRESS') or not shutil.which('gsettings'):
        return
    schema = 'org.gnome.Terminal.ProfilesList'
    profiles = subprocess.run(['gsettings', 'get', schema, 'list'], capture_output=True, text=True)
    if profiles.returncode != 0:
        return  # GNOME Terminal is optional for the glow/btop watcher.
    ids = ast.literal_eval(profiles.stdout.removeprefix('@as ').strip())
    # Palette sources have their own IDs and are never changed by the watcher.
    # Reading an old live profile here would lose its original colours after
    # the first switch, since those profiles now follow the system too.
    source = DARK_PALETTE if mode == 'dark' else LIGHT_PALETTE
    if source not in ids or AUTO_PROFILE not in ids:
        return
    base = '/org/gnome/terminal/legacy/profiles:/'
    settings = subprocess.check_output([
        'gsettings', 'list-recursively', f'org.gnome.Terminal.Legacy.Profile:{base}:{source}/',
    ], text=True)
    # Read effective values, including defaults, so switching back to light also
    # clears colours only explicitly set in the dark profile. Only copy styling;
    # commands, scrolling and unrelated profiles belong to the user.
    desired = {}
    for line in settings.splitlines():
        _, key, value = line.split(' ', 2)
        if key in TERMINAL_STYLE_KEYS:
            desired[key] = value
    for identifier in AUTO_PROFILES:
        if identifier not in ids:
            continue
        target = f'{base}:{identifier}/'
        current = configparser.ConfigParser(interpolation=None)
        current.read_string(subprocess.check_output(['dconf', 'dump', target], text=True))
        changes = {key: value for key, value in desired.items()
                   if current.get('/', key, fallback=None) != value}
        if changes:
            data = '[/]\n' + ''.join(f'{key}={value}\n' for key, value in changes.items())
            subprocess.run(['dconf', 'load', target], input=data, text=True, check=True)
    # New windows use the automatic profile; old windows keep their profile ID
    # and receive the same colours without restarting their running commands.
    default = subprocess.check_output(['gsettings', 'get', schema, 'default'], text=True)
    if ast.literal_eval(default.strip()) != AUTO_PROFILE:
        subprocess.run(['gsettings', 'set', schema, 'default', AUTO_PROFILE], check=True)


def current_mode():
    if not os.environ.get('DBUS_SESSION_BUS_ADDRESS') or not shutil.which('gsettings'):
        return 'dark'
    result = subprocess.run(['gsettings', 'get', 'org.gnome.desktop.interface', 'color-scheme'],
                            capture_output=True, text=True, check=True)
    return 'dark' if 'prefer-dark' in result.stdout else 'light'


def render(app, text, directory, mode):
    if app == 'glow':
        style = str(directory / 'light-orange.json') if mode == 'light' else 'dark'
        replacement = 'style: ' + json.dumps(style, ensure_ascii=False)
        pattern = r'^style:.*$'
    else:
        theme = 'nvim-orange-light' if mode == 'light' else 'nvim-wave-dark'
        replacement = f'color_theme = "{theme}"'
        pattern = r'^color_theme\s*=.*$'
    updated, count = re.subn(pattern, lambda _: replacement, text, flags=re.MULTILINE)
    return updated if count else text.rstrip('\n') + '\n' + replacement + '\n'


def write_changed(path, text):
    # Resolve a file symlink, but installers keep mutable configs outside Git.
    path = path.resolve()
    if path.read_text() == text:
        return False
    descriptor, pending = tempfile.mkstemp(prefix='.theme-', dir=path.parent)
    try:
        with os.fdopen(descriptor, 'w') as stream:
            stream.write(text)
            os.fchmod(stream.fileno(), stat.S_IMODE(path.stat().st_mode))
        os.replace(pending, path)
    finally:
        if os.path.exists(pending): os.unlink(pending)
    return True


def reload_btop(config, proc_root=Path('/proc')):
    executable = shutil.which('btop')
    if not executable or not proc_root.is_dir(): return
    binary = Path(executable).resolve()
    for process in proc_root.iterdir():
        if not process.name.isdecimal(): continue
        try:
            if process.stat().st_uid != os.getuid() or (process / 'exe').resolve() != binary: continue
            args = (process / 'cmdline').read_bytes().split(b'\0')
            if any(arg in (b'-c', b'--config') or arg.startswith(b'--config=') for arg in args): continue
            env = dict(item.split(b'=', 1) for item in (process / 'environ').read_bytes().split(b'\0') if b'=' in item)
            config_home = env.get(b'XDG_CONFIG_HOME') or env.get(b'HOME', b'') + b'/.config'
            if (Path(os.fsdecode(config_home)) / 'btop/btop.conf').resolve() != config.resolve(): continue
            caught = re.search(r'^SigCgt:\s*([0-9a-fA-F]+)$', (process / 'status').read_text(), re.MULTILINE)
            # Older btop versions have no reload handler; SIGUSR2 would terminate them.
            if caught and int(caught[1], 16) & (1 << (signal.SIGUSR2 - 1)):
                os.kill(int(process.name), signal.SIGUSR2)
        except (OSError, ValueError):
            continue


def sync(mode):
    config_home = Path(os.environ.get('XDG_CONFIG_HOME') or Path.home() / '.config')
    for directory in [config_home / 'glow', Path.home() / 'snap/glow/current/.config/glow']:
        settings = directory / 'glow.yml'
        if settings.is_file() and (mode == 'dark' or (directory / 'light-orange.json').is_file()):
            write_changed(settings, render('glow', settings.read_text(), directory, mode))
    btop = config_home / 'btop/btop.conf'
    theme = 'nvim-orange-light' if mode == 'light' else 'nvim-wave-dark'
    if btop.is_file() and (btop.parent / 'themes' / f'{theme}.theme').is_file():
        if write_changed(btop, render('btop', btop.read_text(), btop.parent, mode)):
            reload_btop(btop)
    sync_terminal(mode)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=['light', 'dark'])
    parser.add_argument('--watch', action='store_true')
    parser.add_argument('--render', choices=['glow', 'btop'])
    parser.add_argument('--template', type=Path)
    parser.add_argument('--directory', type=Path)
    args = parser.parse_args()
    mode = args.mode or current_mode()
    if args.render:
        if not args.template or not args.directory: parser.error('--render requires --template and --directory')
        print(render(args.render, args.template.read_text(), args.directory, mode), end='')
        return
    if not args.watch:
        sync(mode)
        return
    # Start the monitor before the initial read so an appearance change is not missed.
    with subprocess.Popen(['gsettings', 'monitor', 'org.gnome.desktop.interface', 'color-scheme'],
                          stdout=subprocess.PIPE, text=True) as monitor:
        sync(current_mode())
        for _ in monitor.stdout: sync(current_mode())
        raise SystemExit(monitor.wait() or 1)


if __name__ == '__main__':
    main()
