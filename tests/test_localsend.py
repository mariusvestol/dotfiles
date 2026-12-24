"""LocalSend tests use disposable homes and never start a receiver."""
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
CONFIG = ROOT / 'config/localsend'
EXT = CONFIG / 'control-center@dotfiles'
spec = importlib.util.spec_from_file_location('installer', ROOT / 'scripts/install-localsend.py')
installer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(installer)


class LocalSendTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)
        self.data = self.home / 'data'
        self.prefs = self.data / 'org.localsend.localsend_app/shared_preferences.json'

    def test_dry_run_without_session(self):
        env = {'PATH': os.environ['PATH'], 'HOME': str(self.home)}
        result = subprocess.run([ROOT / 'setup.sh', '--only', 'localsend', '--dry-run'],
                                env=env, capture_output=True, text=True, check=True)
        self.assertIn('Control Center', result.stdout)
        self.assertEqual(list(self.home.iterdir()), [])

    def test_private_paired_only_and_preserve_user_choices(self):
        photos = self.home / 'Mine bilder'
        installer.seed_preferences(self.data, photos)
        prefs = json.loads(self.prefs.read_text())
        self.assertEqual(prefs['flutter.ls_quick_save'], 'paired')
        self.assertTrue(prefs['flutter.ls_https'])
        self.assertTrue(prefs['flutter.ls_minimize_to_tray'])
        self.assertEqual(prefs['flutter.ls_destination'], str(photos / 'iPhone'))
        self.assertTrue((photos / 'iPhone').is_dir())
        self.assertEqual(self.prefs.stat().st_mode & 0o077, 0)
        self.prefs.write_text('{"flutter.ls_quick_save":"off","test_key":"unchanged"}')
        before = self.prefs.read_bytes()
        installer.seed_preferences(self.data, self.home / 'Elsewhere')
        self.assertEqual(before, self.prefs.read_bytes())
        self.assertFalse((self.home / 'Elsewhere').exists())

    def test_received_files_opens_current_destination_as_a_single_argument(self):
        folder = self.home / 'A & B'
        self.prefs.parent.mkdir(parents=True)
        self.prefs.write_text(json.dumps({'flutter.ls_destination': str(folder)}))
        opener = self.home / 'xdg-open'
        opener.write_text('#!/bin/sh\ntest "$#" = 1 && echo "$1"\n')
        opener.chmod(0o700)
        env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(self.data),
                   PATH=str(self.home) + ':' + os.environ['PATH'])
        result = subprocess.run([CONFIG / 'localsend', '--received'], env=env, check=True,
                                capture_output=True, text=True)
        self.assertEqual(result.stdout.strip(), str(folder))
        self.assertTrue(folder.is_dir())

    def test_corrupt_archive_cannot_replace_installed_release(self):
        opt = self.home / 'opt'
        opt.mkdir()
        (opt / 'current').symlink_to('previous')
        archive = self.home / 'bad.tar.gz'
        archive.write_bytes(b'not a release')
        with patch.dict(os.environ, LOCALSEND_ARCHIVE=str(archive)):
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                installer.install_app(opt)
        self.assertEqual((opt / 'current').readlink(), Path('previous'))
        self.assertFalse((opt / installer.VERSION).exists())

    @unittest.skipUnless(shutil.which('glib-compile-schemas') and shutil.which('gsettings'),
                         'GLib tools unavailable')
    def test_control_layout_is_seeded_only_once(self):
        schemas = self.data / 'gnome-shell/extensions' / EXT.name / 'schemas'
        shutil.copytree(EXT / 'schemas', schemas)
        subprocess.run(['glib-compile-schemas', '--strict', schemas], check=True)
        env = dict(os.environ, HOME=str(self.home), XDG_DATA_HOME=str(self.data),
                   XDG_CONFIG_HOME=str(self.home / 'config'), GSETTINGS_BACKEND='keyfile',
                   GSETTINGS_SCHEMA_DIR=str(schemas))
        schema = json.loads((EXT / 'metadata.json').read_text())['settings-schema']
        activate = ['/usr/bin/python3', installer.__file__, 'activate']
        subprocess.run(activate, env=env, check=True)
        read = ['gsettings', 'get', schema, 'layout']
        saved = json.loads((CONFIG / 'layout.json').read_text())
        self.assertIn('clock', saved)
        self.assertEqual(subprocess.check_output(read, env=env, text=True).strip(), repr(saved))
        custom = "['screenshot', 'settings:wide', 'lock']"
        subprocess.run(['gsettings', 'set', schema, 'layout', custom], env=env, check=True)
        subprocess.run(activate, env=env, check=True)
        self.assertEqual(subprocess.check_output(read, env=env, text=True).strip(), custom)

    def test_schema_and_first_row(self):
        meta = json.loads((EXT / 'metadata.json').read_text())
        self.assertEqual(meta['uuid'], EXT.name)
        schema = ElementTree.parse(EXT / 'schemas' / (meta['settings-schema'] + '.gschema.xml'))
        self.assertEqual(schema.find('schema').get('id'), meta['settings-schema'])
        layout = schema.findtext('schema/key[@name="layout"]/default')
        self.assertTrue(layout.startswith("['wifi', 'bluetooth', 'drop', 'airplane',"))
        if shutil.which('glib-compile-schemas'):
            subprocess.run(['glib-compile-schemas', '--strict', '--dry-run', EXT / 'schemas'],
                           check=True)
        if shutil.which('desktop-file-validate'):
            subprocess.run(['desktop-file-validate', CONFIG / 'org.localsend.localsend_app.desktop'],
                           check=True)
