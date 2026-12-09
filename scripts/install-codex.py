#!/usr/bin/env python3
"""Install/repair the complete official Codex package, preserving npm and login data."""
import fcntl
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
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
    return urlopen(Request(url, headers={'User-Agent': 'dotfiles-codex-installer'}), timeout=60)


def binary_version(binary):
    # Even validation must not create files in the user's real Codex home.
    with tempfile.TemporaryDirectory(prefix='dotfiles-codex-check-') as name:
        value = subprocess.check_output([str(binary), '--version'], text=True, timeout=20,
                                        env={**os.environ, 'CODEX_HOME': name}, stderr=subprocess.PIPE).strip()
    if not re.fullmatch(r'codex-cli [0-9]+\.[0-9]+\.[0-9]+(?:[-+][\w.-]+)?', value):
        raise ValueError(f'Refusing to replace an unrecognized Codex command: {binary}')
    return value.removeprefix('codex-cli ')


def validate_package(root, target, version=None):
    metadata = json.loads((root / 'codex-package.json').read_text())
    if (metadata.get('layoutVersion') != 1 or metadata.get('target') != target
            or metadata.get('variant') != 'codex' or metadata.get('entrypoint') != 'bin/codex'
            or metadata.get('resourcesDir') != 'codex-resources' or metadata.get('pathDir') != 'codex-path'):
        raise ValueError('The Codex package has an unsupported layout or architecture.')
    required = ['bin/codex', 'bin/codex-code-mode-host', 'codex-path/rg', 'codex-resources/bwrap']
    if 'execServer' in metadata:
        if metadata['execServer'] != 'bin/codex-exec-server':
            raise ValueError('The Codex package has an unsupported executor path.')
        required.append(metadata['execServer'])
    for relative in required:
        path = root / relative
        if not path.is_file() or not os.access(path, os.X_OK):
            raise ValueError(f'The Codex package is incomplete: {relative}')
    actual = binary_version(root / 'bin/codex')
    if actual != metadata.get('version') or (version is not None and actual != version):
        raise ValueError('The Codex package version does not match the release.')
    return actual


def extract_package(archive, destination):
    # Keep every resource, but never extract links, devices or paths outside staging.
    with tarfile.open(archive, 'r:gz') as bundle:
        for member in bundle:
            relative = PurePosixPath(member.name)
            if relative.is_absolute() or '..' in relative.parts or not (member.isdir() or member.isfile()):
                raise ValueError(f'Unsafe path in Codex package: {member.name}')
            target = destination / relative
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with bundle.extractfile(member) as source, target.open('xb') as output:
                    shutil.copyfileobj(source, output)
                target.chmod(0o755 if member.mode & 0o111 else 0o644)


def install(destination, machine=None):
    architecture = {'x86_64': 'x86_64', 'aarch64': 'aarch64', 'arm64': 'aarch64'}.get(machine or platform.machine())
    if platform.system() != 'Linux' or not architecture:
        raise ValueError('The Codex installer supports Linux x86_64 and arm64.')
    target = f'{architecture}-unknown-linux-musl'
    package_home = Path(os.environ.get('XDG_DATA_HOME', Path.home() / '.local/share')) / 'dotfiles/codex'
    if destination.is_symlink() and not destination.resolve().is_relative_to(package_home.resolve()):
        print(f'Keeping existing externally managed Codex: {destination}')
        return
    package_home.mkdir(parents=True, exist_ok=True)
    # Serialize repairs, including replacement of the old standalone executable.
    with (package_home / 'install.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        install_locked(destination, package_home, target)


def install_locked(destination, package_home, target):
    def identity():
        if not (destination.exists() or destination.is_symlink()):
            return None
        info = destination.lstat()
        return info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns

    original = identity()
    if destination.is_symlink():
        if not destination.resolve().is_relative_to(package_home.resolve()):
            raise ValueError('The Codex destination changed; retry the update.')
        try:
            version = validate_package(destination.resolve().parent.parent, target)
        except (OSError, ValueError, subprocess.SubprocessError):
            print('Repairing incomplete dotfiles Codex package.')
        else:
            print(f'Complete Codex {version} already installed: {destination}')
            return
    elif original is not None:
        if not destination.is_file():
            raise ValueError(f'Refusing to replace a non-file: {destination}')
        binary_version(destination)  # Only migrate the old Codex executable.
        print('Replacing legacy Codex executable with the complete package.')
    asset_name = f'codex-package-{target}.tar.gz'
    with fetch(RELEASE_API) as response:
        release = json.load(response)
    version = release['tag_name'].removeprefix('rust-v')
    if not re.fullmatch(r'[0-9]+\.[0-9]+\.[0-9]+', version):
        raise ValueError('Expected a stable Codex release version.')
    asset = next((item for item in release['assets'] if item['name'] == asset_name), None)
    if not asset or not asset['browser_download_url'].startswith(RELEASE_PREFIX):
        raise ValueError('The latest official Codex release has no matching complete Linux package.')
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
        # Stage on the package filesystem. The active command stays intact on failure.
        candidate = Path(tempfile.mkdtemp(prefix='.staging-', dir=package_home))
        pending = None
        try:
            extract_package(archive, candidate)
            validate_package(candidate, target, version)
            if identity() != original:
                raise ValueError('The Codex destination changed; retry the update.')
            if original is not None:
                backups = Path(os.environ.get('XDG_STATE_HOME', Path.home() / '.local/state')) / 'dotfiles/backups'
                backups.mkdir(parents=True, exist_ok=True)
                backup = Path(tempfile.mkdtemp(prefix='codex-', dir=backups)) / 'codex'
                shutil.copy2(destination, backup, follow_symlinks=False)
                print(f'Codex backup: {backup}')
            installed = candidate.with_name(f'{version}-{target}-{candidate.name.removeprefix(".staging-")}')
            candidate.rename(installed)
            destination.parent.mkdir(parents=True, exist_ok=True)
            descriptor, name = tempfile.mkstemp(prefix='.codex-', dir=destination.parent)
            os.close(descriptor)
            pending = Path(name)
            pending.unlink()
            pending.symlink_to(installed / 'bin/codex')
            os.replace(pending, destination)
        finally:
            if candidate.exists():
                shutil.rmtree(candidate)
            if pending is not None and pending.is_symlink():
                pending.unlink()
        print(f'Installed complete Codex {version}: {destination}')


if __name__ == '__main__':
    install(Path.home() / '.local/bin/codex')
