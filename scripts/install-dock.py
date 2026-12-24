#!/usr/bin/env python3
"""Install compatible GNOME dock extensions and safely activate them."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlencode, quote
from urllib.request import urlopen
from zipfile import ZipFile

DASH = 'dash-to-dock@micxgx.gmail.com'
BLUR = 'blur-my-shell@aunetx'
UBUNTU = 'ubuntu-dock@ubuntu.com'
# Versions of the saved settings; newer compatible installations are preserved.
MINIMUM = {DASH: 111, BLUR: 80}
BASE = 'https://extensions.gnome.org'


def extension_roots():
    data = Path(os.environ.get('XDG_DATA_HOME') or Path.home() / '.local/share')
    return [data / 'gnome-shell/extensions'] + [
        Path(directory) / 'gnome-shell/extensions'
        for directory in os.environ.get('XDG_DATA_DIRS', '/usr/local/share:/usr/share').split(':') if directory
    ]


def compatible_metadata(uuid, shell, minimum=None):
    if minimum is None:
        minimum = MINIMUM[uuid]
    for root in extension_roots():
        file = root / uuid / 'metadata.json'
        if file.is_file():
            metadata = json.loads(file.read_text())
            # A user extension shadows the system copy, even if incompatible.
            return metadata.get('uuid') == uuid and shell in metadata.get('shell-version', []) \
                and metadata.get('version', 0) >= minimum
    return False


def install_missing(uuid, shell, backup, minimum=None):
    if minimum is None:
        minimum = MINIMUM[uuid]
    if compatible_metadata(uuid, shell, minimum):
        print(f'Beholder installert {uuid}')
        return
    query = urlencode({'uuid': uuid, 'shell_version': shell})
    with urlopen(BASE + '/extension-info/?' + query, timeout=30) as response:
        info = json.load(response)
    release = info.get('shell_version_map', {}).get(shell)
    if info.get('uuid') != uuid or not release or release['version'] < minimum:
        raise RuntimeError(f'Ingen kompatibel utgave av {uuid} for de lagrede innstillingene på GNOME {shell}.')
    url = BASE + '/download-extension/' + quote(uuid) + '.shell-extension.zip?' + urlencode({'version_tag': release['pk']})
    with tempfile.TemporaryDirectory(prefix='dotfiles-extension-') as temporary:
        bundle = Path(temporary) / 'extension.zip'
        with urlopen(url, timeout=30) as response, bundle.open('wb') as stream:
            shutil.copyfileobj(response, stream)
        with ZipFile(bundle) as archive:
            metadata = json.loads(archive.read('metadata.json'))
        if metadata.get('uuid') != uuid or shell not in metadata.get('shell-version', []):
            raise RuntimeError(f'Feil metadata i nedlastingen for {uuid}.')
        existing = extension_roots()[0] / uuid
        if existing.exists():
            destination = backup / 'extensions' / uuid
            shutil.copytree(existing, destination, symlinks=True)
        subprocess.run(['gnome-extensions', 'install', '--force', str(bundle)], check=True)


def patch_blur(backup):
    """Apply only to unmodified files from the user-local Blur my Shell v80."""
    root = extension_roots()[0] / BLUR
    metadata = root / 'metadata.json'
    if not metadata.is_file() or root.is_symlink():
        return
    info = json.loads(metadata.read_text())
    if info.get('uuid') != BLUR or info.get('version') != 80:
        return

    def update(name, digest, changes):
        path = root / name
        if not path.is_file() or path.resolve() != root.resolve() / name:
            return
        content = path.read_bytes()
        if hashlib.sha256(content).hexdigest() != digest:
            return  # Already fixed or locally modified.
        text = content.decode()
        for before, after in changes:
            if text.count(before) != 1:
                raise ValueError(f'Uventet innhold i {path}')
            text = text.replace(before, after)
        saved = backup / 'blur-my-shell-80' / name
        saved.parent.mkdir(parents=True, exist_ok=True)
        if not saved.exists():
            shutil.copy2(path, saved)
        with tempfile.TemporaryDirectory(dir=path.parent) as stage:
            new = Path(stage) / path.name
            new.write_text(text)
            shutil.copymode(path, new)
            new.replace(path)
        print(f'Oppdaterte Blur my Shell 80 i {name}')

    # A popup's pipeline can change after its monitor has disappeared.
    update('render/static_blur/static_blur.js',
           '139fc94abd68ab003aed658b32f392d456328fc0c51b6c2581eea441233070d9', [
               ('    updateBackground(rebuild = false) {\n',
                '    updateBackground(rebuild = false) {\n'
                '        if (!Main.layoutManager.monitors[this.monitorIndex]) {\n'
                '            this.releaseBackground();\n'
                '            return;\n'
                '        }\n'),
           ])
    # Upstream fixes aunetx/blur-my-shell#1375 and #1395 for stale panel regions.
    update('components/panel/panel_background.js',
           '567d806cccf665fc201f7fc2f2b06f59386aa983d0d999c3acaca95254ab20dd', [
               ('    panel_box.insert_child_at_index(background_group, 0);',
                "    background.connect('notify::mapped', () => background_group.invalidate_paint_volume());\n\n"
                '    panel_box.insert_child_at_index(background_group, 0);'),
               ('const { panel_box, wrapper, background } = actors.widgets;',
                'const { panel_box, wrapper, background, background_group } = actors.widgets;'),
               ('    return true;\n}', '    background_group.invalidate_paint_volume();\n    return true;\n}'),
           ])


def read_array(key):
    result = subprocess.check_output(['gsettings', 'get', 'org.gnome.shell', key], text=True)
    return ast.literal_eval(result.removeprefix('@as ').strip())


def set_array(key, desired, current):
    if desired != current:
        subprocess.run(['gsettings', 'set', 'org.gnome.shell', key, repr(desired)], check=True)


def is_active(uuid):
    result = subprocess.run(['gnome-extensions', 'info', uuid], capture_output=True, text=True,
                            env={**os.environ, 'LC_ALL': 'C'})
    return result.returncode == 0 and re.search(r'^\s*State:\s*(ACTIVE|ENABLED)\s*$', result.stdout, re.MULTILINE) is not None


def activate():
    # Merge with the user's other enabled extensions; never replace the list.
    enabled, disabled = read_array('enabled-extensions'), read_array('disabled-extensions')
    set_array('disabled-extensions', [uuid for uuid in disabled if uuid not in MINIMUM], disabled)
    set_array('enabled-extensions', list(dict.fromkeys(enabled + list(MINIMUM))), enabled)
    for uuid in MINIMUM:
        subprocess.run(['gnome-extensions', 'enable', uuid], capture_output=True, text=True)
    if is_active(DASH):
        enabled, disabled = read_array('enabled-extensions'), read_array('disabled-extensions')
        set_array('enabled-extensions', [uuid for uuid in enabled if uuid != UBUNTU], enabled)
        set_array('disabled-extensions', list(dict.fromkeys(disabled + [UBUNTU])), disabled)
    ready = is_active(DASH) and is_active(BLUR)
    if ready:
        print('Dash to Dock og Blur my Shell er aktive.')
    else:
        print('Dock-utvidelsene er klargjort. Logg ut og inn for å laste dem; Ubuntu Dock beholdes til Dash to Dock kjører.')
    return ready


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--backup-dir', type=Path)
    parser.add_argument('--activate-only', action='store_true')
    args = parser.parse_args()
    if args.activate_only:
        raise SystemExit(0 if activate() else 1)
    if args.backup_dir is None: parser.error('--backup-dir is required when installing')
    version = subprocess.check_output(['gnome-shell', '--version'], text=True)
    shell = re.search(r'\d+', version)[0]
    for uuid in MINIMUM:
        install_missing(uuid, shell, args.backup_dir)
    patch_blur(args.backup_dir)
    activate()


if __name__ == '__main__':
    main()
