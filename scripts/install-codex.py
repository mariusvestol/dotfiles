#!/usr/bin/env python3
"""Install the official standalone Codex CLI without changing npm or login data."""
import hashlib
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import tarfile
import tempfile
from urllib.request import Request, urlopen

RELEASE_API = 'https://api.github.com/repos/openai/codex/releases/latest'
RELEASE_PREFIX = 'https://github.com/openai/codex/releases/download/'


def fetch(url):
    return urlopen(Request(url, headers={'User-Agent': 'dotfiles-codex-installer'}), timeout=30)


def install(destination, machine=None):
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f'Refusing to replace an existing file: {destination}')
    architecture = {'x86_64': 'x86_64', 'aarch64': 'aarch64', 'arm64': 'aarch64'}.get(machine or platform.machine())
    if platform.system() != 'Linux' or not architecture:
        raise ValueError('The Codex installer supports Linux x86_64 and arm64.')
    binary_name = f'codex-{architecture}-unknown-linux-musl'
    with fetch(RELEASE_API) as response:
        release = json.load(response)
    asset = next((item for item in release['assets'] if item['name'] == binary_name + '.tar.gz'), None)
    if not asset or not asset['browser_download_url'].startswith(RELEASE_PREFIX):
        raise ValueError('The latest official Codex release has no matching Linux binary.')
    digest = asset.get('digest', '')
    if not re.fullmatch(r'sha256:[0-9a-f]{64}', digest):
        raise ValueError('The Codex release is missing its SHA-256 checksum.')
    with tempfile.TemporaryDirectory(prefix='dotfiles-codex-') as name:
        work = Path(name)
        archive = work / 'codex.tar.gz'
        checksum = hashlib.sha256()
        with fetch(asset['browser_download_url']) as response, archive.open('wb') as output:
            while block := response.read(1024 * 1024):
                output.write(block)
                checksum.update(block)
        if checksum.hexdigest() != digest.removeprefix('sha256:'):
            raise ValueError('The downloaded Codex archive failed its SHA-256 check.')
        candidate = work / 'codex'
        with tarfile.open(archive, 'r:gz') as bundle:
            member = next((item for item in bundle.getmembers()
                           if item.name in (binary_name, './' + binary_name) and item.isfile()), None)
            if member is None:
                raise ValueError('The Codex archive does not contain the expected executable.')
            with bundle.extractfile(member) as source, candidate.open('wb') as output:
                shutil.copyfileobj(source, output)
        candidate.chmod(0o755)
        version = subprocess.check_output([str(candidate), '--version'], text=True, timeout=20).strip()
        destination.parent.mkdir(parents=True, exist_ok=True)
        # Install on the target filesystem only after download and validation.
        descriptor, pending = tempfile.mkstemp(prefix='.codex-', dir=destination.parent)
        try:
            with os.fdopen(descriptor, 'wb') as output, candidate.open('rb') as source:
                shutil.copyfileobj(source, output)
                os.fchmod(output.fileno(), 0o755)
            os.replace(pending, destination)
        finally:
            if os.path.exists(pending):
                os.unlink(pending)
        print(f'Installed {version}: {destination}')


if __name__ == '__main__':
    install(Path.home() / '.local/bin/codex')
