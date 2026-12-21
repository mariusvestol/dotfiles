"""Install a verified user-local build. Keep device keys and choices out of Git."""
import getpass
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile

VERSION = '1.19.1'
BUILDS = {
    'x86_64': ('x86-64', 'da61fe11af4ce680082206cd8b59dcad214a960dd2336956fea04a7145b8a28e'),
    'aarch64': ('arm-64', '1a264c9a762c039803fbf422f57a93448cc4ebf0a58a69dda87e652de6bf34d0'),
}


def install_app(root):
    arch, digest = BUILDS[platform.machine()]
    version_dir = root / VERSION
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        if not (version_dir / 'localsend_app').is_file():
            url = (f'https://github.com/localsend/localsend/releases/download/v{VERSION}/'
                   f'LocalSend-{VERSION}-linux-{arch}.tar.gz')
            archive = Path(tmp) / 'localsend.tar.gz'
            if 'LOCALSEND_ARCHIVE' in os.environ:
                archive = Path(os.environ['LOCALSEND_ARCHIVE'])
            else:
                subprocess.run(['curl', '-fLsS', '--retry', '3', '--connect-timeout', '20',
                                '-o', archive, url], check=True)
            with archive.open('rb') as source:
                if hashlib.file_digest(source, 'sha256').hexdigest() != digest:
                    raise ValueError('LocalSend SHA-256 mismatch')
                source.seek(0)
                with tarfile.open(fileobj=source) as tar:
                    tar.extractall(Path(tmp) / 'app', filter='data')
            (Path(tmp) / 'app').rename(version_dir)
        link = Path(tmp) / 'current'
        link.symlink_to(VERSION)
        link.replace(root / 'current')


def seed_preferences(data, pictures):
    path = data / 'org.localsend.localsend_app' / 'shared_preferences.json'
    if path.exists():
        return
    dest = pictures / 'iPhone'
    dest.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    prefs = {
        'version': 4, 'alias': f'{getpass.getuser().capitalize()} Ubuntu',
        'theme': 'system', 'color': 'custom', 'custom_color': '007aff',
        'quick_save': 'paired', 'https': True, 'minimize_to_tray': True,
        'auto_finish': True, 'destination': str(dest), 'whats_new': VERSION,
    }
    with os.fdopen(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600), 'w') as out:
        json.dump({'flutter.ls_' + k: v for k, v in prefs.items()}, out)


def activate():
    from gi.repository import Gio
    settings = Gio.Settings.new('org.gnome.shell')
    uuid = 'control-center@dotfiles'
    data = Path(os.getenv('XDG_DATA_HOME') or Path.home() / '.local/share')
    schemas = data / 'gnome-shell/extensions' / uuid / 'schemas'
    source = Gio.SettingsSchemaSource.new_from_directory(str(schemas), None, False)
    schema = source.lookup('org.gnome.shell.extensions.dotfiles-control-center', False)
    center = Gio.Settings.new_full(schema, None, None)
    if center.get_user_value('layout') is None:
        layout = Path(__file__).resolve().parents[1] / 'config/localsend/layout.json'
        center.set_strv('layout', json.loads(layout.read_text()))
    for key, wanted in [('disabled-extensions', False), ('enabled-extensions', True)]:
        values = settings.get_strv(key)
        if (uuid in values) != wanted:
            settings.set_strv(key, values + [uuid] if wanted else [v for v in values if v != uuid])
    Gio.Settings.sync()


if __name__ == '__main__':
    os.umask(0o077)
    if sys.argv[1:] == ['install']:
        install_app(Path.home() / '.local/opt/localsend')
        pictures = subprocess.check_output(['xdg-user-dir', 'PICTURES'], text=True).strip()
        data = Path(os.getenv('XDG_DATA_HOME') or Path.home() / '.local/share')
        seed_preferences(data, Path(pictures) if pictures else Path.home() / 'Pictures')
    elif sys.argv[1:] == ['activate']:
        activate()
    else:
        sys.exit('Usage: install-localsend.py install|activate')
