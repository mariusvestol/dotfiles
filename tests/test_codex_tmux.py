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
    def bundle(self, architecture):
        binary = f'codex-{architecture}-unknown-linux-musl'
        data = io.BytesIO()
        executable = b'#!/bin/sh\nprintf "codex-cli 1.2.3\\n"\n'
        with tarfile.open(fileobj=data, mode='w:gz') as archive:
            entry = tarfile.TarInfo(binary)
            entry.size = len(executable)
            entry.mode = 0o755
            archive.addfile(entry, io.BytesIO(executable))
        payload = data.getvalue()
        metadata = {'assets': [{
            'name': binary + '.tar.gz',
            'browser_download_url': codex.RELEASE_PREFIX + 'rust-v1.2.3/' + binary + '.tar.gz',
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
                self.assertEqual(subprocess.check_output([str(destination), '--version'], text=True).strip(),
                                 'codex-cli 1.2.3')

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
