#!/usr/bin/env python3
"""Set up physical left Alt+Shift+S using the user's Alt/Ctrl swap in GNOME."""
import ast
import configparser
import importlib.util
import io
import json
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
APP_ID = 'org.flameshot.Flameshot'
NO_FLASH = 'disable-flash@dev.gafert.org'


def extension_installer():
    # Reuse compatible downloads and metadata checks without installing or
    # activating the dock extensions from this targeted Flameshot update.
    spec = importlib.util.spec_from_file_location('dotfiles_extensions', Path(__file__).with_name('install-dock.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def install_wayland_feedback(backup):
    desktop = os.environ.get('XDG_CURRENT_DESKTOP', '').lower().split(':')
    wayland = os.environ.get('XDG_SESSION_TYPE') == 'wayland' or os.environ.get('WAYLAND_DISPLAY')
    if 'gnome' not in desktop or not wayland:
        return
    extensions = extension_installer()
    version = subprocess.check_output(['gnome-shell', '--version'], text=True)
    shell = re.search(r'\d+', version)[0]
    # GNOME's non-interactive Screenshot API flashes before Flameshot opens
    # its editor. This extension changes only that API's flash argument;
    # screenshot permissions and the normal GNOME screenshot UI stay intact.
    extensions.install_missing(NO_FLASH, shell, backup, minimum=1)
    enabled = extensions.read_array('enabled-extensions')
    disabled = extensions.read_array('disabled-extensions')
    desired_enabled = list(dict.fromkeys(enabled + [NO_FLASH]))
    desired_disabled = [uuid for uuid in disabled if uuid != NO_FLASH]
    if enabled != desired_enabled or disabled != desired_disabled:
        saved = backup / 'gnome/flameshot-extensions.dconf'
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_bytes(subprocess.check_output(['dconf', 'dump', '/org/gnome/shell/']))
        extensions.set_array('disabled-extensions', desired_disabled, disabled)
        extensions.set_array('enabled-extensions', desired_enabled, enabled)
    subprocess.run(['gnome-extensions', 'enable', NO_FLASH], capture_output=True, text=True)
    disabled_globally = read('org.gnome.shell', 'disable-user-extensions')
    if disabled_globally:
        print('Blink-fiksen er installert, men GNOME-utvidelser er slått av globalt. Aktiver dem i Utvidelser.')
    elif extensions.is_active(NO_FLASH):
        print('Flameshot: markering uten GNOMEs forhåndsblink og kameralyd er aktiv.')
    else:
        print('Flameshot: blink-fiksen er installert. Logg ut og inn én gang for å laste den nye GNOME-utvidelsen.')


def portal_call(method, signature, arguments):
    from gi.repository import Gio, GLib
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    try:
        return bus.call_sync('org.freedesktop.impl.portal.PermissionStore',
                             '/org/freedesktop/impl/portal/PermissionStore',
                             'org.freedesktop.impl.portal.PermissionStore', method,
                             GLib.Variant(signature, arguments), None,
                             Gio.DBusCallFlags.NONE, 10000, None).unpack()
    except GLib.Error as error:
        if method == 'Lookup' and Gio.DBusError.get_remote_error(error) == 'org.freedesktop.portal.Error.NotFound':
            return ({}, None)
        raise RuntimeError(f'Kunne ikke sette opp Flameshots skjermbildetillatelse: {error}') from error


def install_permission(backup):
    # SetPermission changes only Flameshot. In particular, do not grant the
    # empty app ID: that would authorize every unidentified native application.
    previous = portal_call('Lookup', '(ss)', ('screenshot', 'screenshot'))[0].get(APP_ID)
    if previous == ['yes']:
        return
    destination = backup / 'gnome/flameshot-permission.json'
    destination.parent.mkdir(parents=True, exist_ok=True)
    with destination.open('x') as saved:
        os.chmod(destination, 0o600)
        json.dump({'table': 'screenshot', 'id': 'screenshot', 'app': APP_ID, 'permissions': previous}, saved)
        saved.write('\n')
    portal_call('SetPermission', '(sbssas)', ('screenshot', True, 'screenshot', APP_ID, ['yes']))
    actual = portal_call('Lookup', '(ss)', ('screenshot', 'screenshot'))[0].get(APP_ID)
    if actual != ['yes']:
        raise RuntimeError('Flameshots skjermbildetillatelse ble ikke lagret.')


def install_desktop(launcher, target, backup, source=Path('/usr/share/applications') / (APP_ID + '.desktop')):
    if not source.is_file():
        raise RuntimeError(f'Mangler Flameshots appstarter: {source}')
    # Desktop Exec uses both string escaping and argv escaping, not shell quoting.
    quoted = str(launcher).replace('%', '%%')
    for character in ('\\', '"', '`', '$'):
        quoted = quoted.replace(character, '\\' + character)
    quoted = '"' + quoted.replace('\\', '\\\\') + '"'
    lines = []
    for line in source.read_text().splitlines(keepends=True):
        match = re.match(r'Exec=(?:/usr/bin/)?flameshot(?=\s|$)(.*)', line)
        if match:
            line = f'Exec=/usr/bin/bash {quoted} --run{match[1]}\n'
        elif line.startswith('DBusActivatable='):
            line = 'DBusActivatable=false\n'
        lines.append(line)
    desired = ''.join(lines)
    if target.is_file() and not target.is_symlink() and target.read_text() == desired:
        return
    if target.exists() or target.is_symlink():
        saved = backup / target.relative_to(target.anchor)
        saved.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, saved, follow_symlinks=False)
    target.parent.mkdir(parents=True, exist_ok=True)
    pending = target.with_name('.dotfiles-' + target.name)
    pending.unlink(missing_ok=True)
    pending.write_text(desired)
    pending.replace(target)
    if shutil.which('update-desktop-database'):
        subprocess.run(['update-desktop-database', str(target.parent)], check=True)


def read(schema, key):
    value = subprocess.check_output(['gsettings', 'get', schema, key], text=True).strip()
    if value in ('true', 'false'):
        return value == 'true'
    return ast.literal_eval(value.removeprefix('@as '))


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
    launcher = Path.home() / '.local/bin/flameshot-capture'
    data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    install_desktop(launcher, data / 'applications' / (APP_ID + '.desktop'), backup)
    if os.environ.get('DBUS_SESSION_BUS_ADDRESS'):
        install_shortcut(launcher, backup)
        if 'gnome' in os.environ.get('XDG_CURRENT_DESKTOP', '').lower().split(':'):
            install_permission(backup)
            install_wayland_feedback(backup)
        print('Flameshot: venstre Alt+Shift+S på tastaturet (Ctrl+Shift+S i GNOME etter Alt/Ctrl-bytte).')
        if subprocess.run(['pgrep', '-u', str(os.getuid()), '-x', 'flameshot'], stdout=subprocess.DEVNULL).returncode == 0:
            print('Flameshot kjører allerede. Avslutt via systemstatusikonet én gang for å ta i bruk ny oppstart.')
    else:
        print('Snarveien må aktiveres fra GNOME-sesjonen: ./update.sh --only flameshot', file=sys.stderr)
