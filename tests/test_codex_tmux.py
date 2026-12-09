"""Validate Codex downloads and tmux reloads without touching real user sessions."""
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import unittest
from unittest import mock

from test_setup import ROOT, Sandbox

spec = importlib.util.spec_from_file_location('install_codex', ROOT / 'scripts/install-codex.py')
codex = importlib.util.module_from_spec(spec)
spec.loader.exec_module(codex)


class CodexTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.environment = mock.patch.dict(os.environ, self.env, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def bundle(self, architecture, missing=None, unsafe=False, version='1.2.3'):
        target = f'{architecture}-unknown-linux-musl'
        asset = f'codex-package-{target}.tar.gz'
        data = io.BytesIO()
        executable = b'#!/bin/sh\nprintf "codex-cli 1.2.3\\n"\n'
        files = {name: executable for name in ('bin/codex', 'bin/codex-code-mode-host',
                 'bin/codex-exec-server', 'codex-path/rg', 'codex-resources/bwrap')}
        files['codex-resources/voice/NOTICE.md'] = b'Keep additional package resources too.'
        files['codex-package.json'] = json.dumps({
            'layoutVersion': 1, 'version': version, 'target': target, 'variant': 'codex',
            'entrypoint': 'bin/codex', 'execServer': 'bin/codex-exec-server',
            'resourcesDir': 'codex-resources', 'pathDir': 'codex-path',
        }).encode()
        if missing:
            del files[missing]
        if unsafe:
            files['../escape'] = b'must not be extracted'
        with tarfile.open(fileobj=data, mode='w:gz') as archive:
            for name, contents in files.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(contents)
                entry.mode = 0o755 if contents == executable else 0o644
                archive.addfile(entry, io.BytesIO(contents))
        payload = data.getvalue()
        metadata = {'tag_name': 'rust-v1.2.3', 'assets': [{
            'name': asset,
            'browser_download_url': codex.RELEASE_PREFIX + 'rust-v1.2.3/' + asset,
            'digest': 'sha256:' + hashlib.sha256(payload).hexdigest(),
        }]}
        return metadata, payload

    def test_verified_install_for_both_linux_architectures(self):
        for architecture in ('x86_64', 'aarch64'):
            with self.subTest(architecture=architecture):
                metadata, payload = self.bundle(architecture)
                destination = self.user_home / architecture / 'codex'
                with mock.patch.object(codex, 'fetch', side_effect=[
                        io.BytesIO(json.dumps(metadata).encode()), io.BytesIO(payload)]):
                    codex.install(destination, architecture)
                self.assertTrue(os.access(destination, os.X_OK))
                self.assertTrue(destination.is_symlink())
                package = destination.resolve().parent.parent
                self.assertEqual((package / 'codex-resources/voice/NOTICE.md').read_text(),
                                 'Keep additional package resources too.')
                self.assertEqual(subprocess.check_output([str(destination), '--version'], text=True).strip(),
                                 'codex-cli 1.2.3')
                with mock.patch.object(codex, 'fetch') as network:
                    codex.install(destination, architecture)
                    network.assert_not_called()
        self.assertFalse((self.user_home / '.codex').exists())

    def legacy(self):
        destination = self.user_home / '.local/bin/codex'
        destination.parent.mkdir(parents=True)
        destination.write_text('#!/bin/sh\nprintf "codex-cli 0.175.0\\n"\n')
        destination.chmod(0o755)
        return destination

    def test_legacy_executable_repaired_with_backup_and_login_untouched(self):
        destination = self.legacy()
        original = destination.read_bytes()
        login = self.user_home / '.codex/auth.json'
        login.parent.mkdir()
        login.write_text('leave private login data alone')
        metadata, payload = self.bundle('x86_64')
        with mock.patch.object(codex, 'fetch', side_effect=[
                io.BytesIO(json.dumps(metadata).encode()), io.BytesIO(payload)]):
            codex.install(destination, 'x86_64')
        self.assertTrue(destination.is_symlink())
        backups = list((self.user_home / '.local/state/dotfiles/backups').glob('codex-*/codex'))
        self.assertEqual([item.read_bytes() for item in backups], [original])
        self.assertEqual(login.read_text(), 'leave private login data alone')

    def test_invalid_packages_leave_legacy_command_untouched(self):
        destination = self.legacy()
        original = destination.read_bytes()
        for kwargs in ({'missing': 'codex-package.json'}, {'missing': 'codex-resources/bwrap'},
                       {'missing': 'bin/codex-exec-server'}, {'unsafe': True}, {'version': '9.9.9'}):
            with self.subTest(kwargs=kwargs):
                metadata, payload = self.bundle('x86_64', **kwargs)
                with mock.patch.object(codex, 'fetch', side_effect=[
                        io.BytesIO(json.dumps(metadata).encode()), io.BytesIO(payload)]), \
                     self.assertRaises((ValueError, FileNotFoundError)):
                    codex.install(destination, 'x86_64')
                self.assertFalse(destination.is_symlink())
                self.assertEqual(destination.read_bytes(), original)
                self.assertFalse((self.user_home / '.local/state/dotfiles/backups').exists())

    def test_missing_managed_helper_is_repaired(self):
        destination = self.user_home / '.local/bin/codex'
        for attempt in range(2):
            metadata, payload = self.bundle('x86_64')
            with mock.patch.object(codex, 'fetch', side_effect=[
                    io.BytesIO(json.dumps(metadata).encode()), io.BytesIO(payload)]):
                codex.install(destination, 'x86_64')
            helper = destination.resolve().parent / 'codex-code-mode-host'
            self.assertTrue(helper.is_file())
            if attempt == 0:
                helper.unlink()

    def test_unmanaged_symlink_is_preserved_without_network(self):
        destination = self.user_home / 'codex'
        destination.symlink_to(self.user_home / 'npm/bin/codex')
        with mock.patch.object(codex, 'fetch') as network:
            codex.install(destination, 'x86_64')
            network.assert_not_called()
        self.assertEqual(os.readlink(destination), str(self.user_home / 'npm/bin/codex'))

    def test_shell_does_not_skip_legacy_executable_on_path(self):
        destination = self.legacy()
        # A fake Python captures dispatch without running an installer or a download.
        bindir = self.root / 'bin'
        bindir.mkdir()
        python = bindir / 'python3'
        python.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$HOME/installer-call"\n')
        python.chmod(0o755)
        self.env['PATH'] = os.pathsep.join([str(destination.parent), str(bindir), '/usr/bin', '/bin'])
        self.setup('--only', 'codex')
        self.assertIn('scripts/install-codex.py', (self.user_home / 'installer-call').read_text())

    def test_bad_checksum_does_not_install_a_binary(self):
        metadata, payload = self.bundle('x86_64')
        metadata['assets'][0]['digest'] = 'sha256:' + '0' * 64
        destination = self.user_home / '.local/bin/codex'
        with mock.patch.object(codex, 'fetch', side_effect=[
                io.BytesIO(json.dumps(metadata).encode()), io.BytesIO(payload)]), \
             self.assertRaisesRegex(ValueError, 'SHA-256'):
            codex.install(destination, 'x86_64')
        self.assertFalse(destination.parent.exists())

    def test_unknown_architecture_does_not_download(self):
        with mock.patch.object(codex, 'fetch') as fetch, self.assertRaisesRegex(ValueError, 'supports Linux'):
            codex.install(self.user_home / 'codex', 'unsupported')
        fetch.assert_not_called()

    def test_existing_command_is_kept_without_a_second_installation(self):
        bindir = self.root / 'bin'
        bindir.mkdir()
        installed = bindir / 'codex'
        installed.write_text('#!/bin/sh\nexit 99\n')
        installed.chmod(0o755)
        self.env['PATH'] = str(bindir) + os.pathsep + self.env['PATH']
        result = self.setup('--only', 'codex')
        self.assertIn(str(installed), result.stdout)
        self.assertEqual(list(self.user_home.iterdir()), [])

    def test_preview_does_not_download_or_create_files(self):
        self.env['PATH'] = '/usr/bin:/bin'
        self.setup('--only', 'codex', '--dry-run')
        self.assertEqual(list(self.user_home.iterdir()), [])


@unittest.skipUnless(shutil.which('tmux'), 'tmux is needed for the isolated server test')
class TmuxTests(Sandbox):
    def test_mouse_and_colors_reload_without_restarting_the_pane(self):
        socket = self.root / 'test-tmux.sock'

        def tmux(*args):
            return subprocess.check_output(['tmux', '-S', str(socket), *args],
                                           env=self.env, text=True, stderr=subprocess.STDOUT).strip()

        tmux('-f', '/dev/null', 'new-session', '-d', '-s', 'test', 'sleep 120')
        self.addCleanup(lambda: subprocess.run(['tmux', '-S', str(socket), 'kill-server'],
                                               env=self.env, capture_output=True))
        self.env['TMUX'] = f'{socket},{tmux("display-message", "-p", "#{pid}")},0'
        before = tmux('display-message', '-p', '#{pane_pid}')
        mouse_bindings = tmux('list-keys', '-T', 'root')
        tmux('set-option', '-g', 'mouse', 'off')
        original = self.user_home / '.tmux.conf'
        original.write_text('set -g mouse off\n')
        self.setup('--only', 'nvim,tmux')
        self.assertEqual(original.read_text(), (ROOT / 'config/tmux/tmux.conf').read_text())
        self.assertTrue(original.is_symlink())
        self.assertEqual(tmux('show-options', '-gv', 'mouse'), 'on')
        self.assertIn('xterm-256color:RGB', tmux('show-options', '-s', 'terminal-features'))
        self.assertEqual(tmux('display-message', '-p', '#{pane_pid}'), before)
        self.assertEqual(tmux('list-keys', '-T', 'root'), mouse_bindings)
        backups = list((self.user_home / '.local/state/dotfiles/backups').rglob('.tmux.conf'))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), 'set -g mouse off\n')
