#!/usr/bin/env python3
"""Merge VS Code settings, accepting JSONC and retaining unrelated values."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import stat
import tempfile


STRING = r'"(?:[^"\\]|\\.)*"'


def read_jsonc(text):
    # Match strings first so URLs, escaped quotes and comment-like strings survive.
    tokens = re.compile(STRING + r'|//[^\r\n]*|/\*[\s\S]*?\*/')
    text = tokens.sub(
        lambda match: match[0] if match[0].startswith('"') else re.sub(r'[^\r\n]', ' ', match[0]),
        text.lstrip('\ufeff'),
    )
    text = re.sub(STRING + r'|,\s*(?=[}\]])',
                  lambda match: match[0] if match[0].startswith('"') else '', text)
    value = json.loads(text) if text.strip() else {}
    if not isinstance(value, dict):
        raise ValueError('Innstillingsfilen må inneholde et JSON-objekt.')
    return value


def merge_settings(source, target, backup_dir, dry_run=False):
    target = target.expanduser().resolve()
    desired = read_jsonc(source.read_text(encoding='utf-8'))
    existing = read_jsonc(target.read_text(encoding='utf-8')) if target.exists() else {}
    merged = {**existing, **desired}
    if target.exists() and merged == existing:
        return False
    if dry_run:
        print(f'  Slå sammen {source} -> {target} (med sikkerhetskopi)')
        return True
    if target.exists():
        backup = backup_dir / str(target).lstrip('/')
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(target, backup)
        print(f'Sikkerhetskopi: {backup}')
    target.parent.mkdir(parents=True, exist_ok=True)
    mode = stat.S_IMODE(target.stat().st_mode) if target.exists() else 0o600
    descriptor, temporary = tempfile.mkstemp(prefix='.settings-', dir=target.parent)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(merged, stream, ensure_ascii=False, indent=4)
            stream.write('\n')
            os.fchmod(stream.fileno(), mode)
        os.replace(temporary, target)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)
    return True


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('target', type=Path)
    parser.add_argument('--backup-dir', type=Path, required=True)
    parser.add_argument('--dry-run', action='store_true')
    args = parser.parse_args()
    try:
        merge_settings(args.source, args.target, args.backup_dir, args.dry_run)
    except (OSError, ValueError) as error:
        parser.exit(1, f'Kan ikke oppdatere VS Code-innstillinger: {error}\n')
