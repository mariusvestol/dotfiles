"""Run the update entry point against a local remote and a harmless installer."""
import os
import shutil
import subprocess
import unittest

from test_setup import ROOT, Sandbox


@unittest.skipIf(os.geteuid() == 0, 'Real updates refuse root')
class UpdateTests(Sandbox):
    def setUp(self):
        super().setUp()
        self.remote = self.root / 'remote'
        self.repo = self.root / 'local dotfiles'
        self.remote.mkdir()
        self.git(self.remote, 'init', '-b', 'main')
        self.script = self.remote / 'update.sh'
        shutil.copy2(ROOT / 'update.sh', self.script)
        setup = self.remote / 'setup.sh'
        setup.write_text('#!/bin/bash\nprintf "%s\\n" "$*" >> "$HOME/installed"\n')
        setup.chmod(0o755)
        self.git(self.remote, 'add', '.')
        self.git(self.remote, 'commit', '-m', 'Original installer')
        self.git(self.root, 'clone', self.remote, self.repo)
        self.result = self.user_home / 'installed'
        # Only the new update.sh knows about this component.
        self.script.write_text(self.script.read_text().replace('--only codex,', '--only extra,codex,'))
        self.git(self.remote, 'commit', '-am', 'Add another component')

    def git(self, cwd, *args):
        return subprocess.check_output(['git', '-c', 'user.name=Test', '-c',
                                        'user.email=test@example.invalid', *args],
                                       cwd=cwd, env=self.env, text=True).strip()

    def update(self, *args, success=True):
        result = subprocess.run([self.repo / 'update.sh', *args], cwd=self.root,
                                env=self.env, capture_output=True, text=True, timeout=15)
        self.assertEqual(result.returncode == 0, success, result.stdout + result.stderr)

    def test_plain_update_runs_new_steps_once_and_repeats_on_unchanged_main(self):
        self.update()
        self.assertEqual(self.git(self.repo, 'rev-parse', 'HEAD'),
                         self.git(self.remote, 'rev-parse', 'HEAD'))
        self.update()
        runs = self.result.read_text().splitlines()
        self.assertEqual(len(runs), 2)
        for run in runs:
            self.assertTrue({'extra', 'geogebra', 'music', 'rice'} <= set(run.split()[1].split(',')))

    def test_local_work_and_branches_are_not_replaced_or_installed(self):
        local = self.repo / 'setup.sh'
        local.write_text('# personal edit\n')
        self.update(success=False)
        self.assertEqual(local.read_text(), '# personal edit\n')
        self.git(self.repo, 'commit', '-am', 'My changes')
        commit = self.git(self.repo, 'rev-parse', 'HEAD')
        self.update(success=False)
        self.assertEqual(self.git(self.repo, 'rev-parse', 'HEAD'), commit)
        self.git(self.repo, 'switch', '-c', 'experiment', 'origin/main')
        self.update(success=False)
        self.assertEqual(self.git(self.repo, 'branch', '--show-current'), 'experiment')
        self.assertFalse(self.result.exists())

    def test_preview_and_selected_steps_stay_local_even_if_remote_is_offline(self):
        self.remote.rename(self.root / 'offline')
        self.update('--dry-run')
        self.update('--only', 'tmux')
        self.assertFalse((self.repo / '.git/FETCH_HEAD').exists())
        self.result.unlink()
        self.update(success=False)
        self.assertFalse(self.result.exists())
