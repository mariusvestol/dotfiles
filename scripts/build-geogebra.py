"""Rebuild the local Discovery Debian package from the fork's desktop changes."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import urllib.request


# This Git tag and the binary packages must refer to the same upstream release.
BASE = '5.0.641.0-2026Dec22'
BASE_COMMIT = '975a8f210f514f04ad06ed9717ff0783df26a144'
SHA256 = {
    'amd64': '017def418b8b43b41c329127a2edf6f78a18f04ce1b4847251adb04a9578fb86',
    'arm64': 'f8d153cbbabee3c17aabcddab8ae52ecb854554fdca7cd60cf5fb375cf5d01fa',
}
MV2 = '6d0a5b6a6b7564fdbcc7724f3fedad8bb4678269'


def current(revision, installed):
    if revision == MV2:
        return installed == f'installed {BASE}+mv2'
    return (installed.startswith(f'installed {BASE}+mv2.git') and
            installed.endswith('.' + revision[:12]))


def unpack(work, arch):
    url = (f'https://github.com/kovzol/geogebra/releases/download/v{BASE}/'
           f'geogebra-discovery-{BASE}-{arch}.deb')
    package = work / 'discovery-base.deb'
    with urllib.request.urlopen(url, timeout=60) as response, package.open('wb') as output:
        shutil.copyfileobj(response, output)
    with package.open('rb') as data:
        if hashlib.file_digest(data, 'sha256').hexdigest() != SHA256[arch]:
            sys.exit('GeoGebra: feil SHA-256 for grunnpakken.')
    root = work / 'geogebra-package'
    subprocess.run(['dpkg-deb', '-R', package, root], check=True)
    return root


def sources(repo, remote, revision):
    # Fetch trees first, then only the changed Java files, wrapper and icon.
    subprocess.run(['git', 'clone', '--no-checkout', '--filter=blob:none', '--depth=1',
                    '--single-branch', '--branch', 'master', remote, repo], check=True)
    git = ['git', '-C', repo]
    if subprocess.check_output([*git, 'rev-parse', 'HEAD'], text=True).strip() != revision:
        sys.exit('GeoGebra: master ble endret under nedlastingen. Kjør oppdateringen igjen.')
    subprocess.run([*git, 'fetch', '--no-tags', '--depth=1', 'origin', BASE_COMMIT], check=True)
    changes = subprocess.check_output([*git, 'diff', '--no-renames', '--name-status', '-z',
                                       BASE_COMMIT, 'HEAD', '--', '*/src/main/*'], text=True)
    fields = iter(changes.rstrip('\0').split('\0'))
    files = []
    for status, name in zip(fields, fields):
        if (status not in ('A', 'M') or not name.startswith('desktop/src/main/java/')
                or not name.endswith('.java')):
            sys.exit(f'GeoGebra: {name} krever en ny byggeoppskrift. Beholder installert pakke.')
        files.append(name)
    if not files:
        sys.exit('GeoGebra: ingen endret Java-kode i forken.')
    subprocess.run([*git, 'restore', '--source=HEAD', '--worktree', '--', *files,
                    'flatpak/gd-512.png', 'packaging/geogebra-discovery'], check=True)
    return [repo / name for name in files]


def build(work, remote, revision, arch):
    repo = work / 'geogebra-source'
    files = sources(repo, remote, revision)
    root = unpack(work, arch)
    app = root / 'opt/geogebra-discovery'
    jdk = Path(f'/usr/lib/jvm/java-21-openjdk-{arch}/bin')
    classes = work / 'geogebra-classes'
    subprocess.run([jdk / 'javac', '-proc:none', '-encoding', 'UTF-8', '--release', '8',
                    '-Xlint:-options', '-cp', app / 'lib/*', '-d', classes, *files], check=True)
    subprocess.run([jdk / 'jar', 'uf', app / 'lib/desktop.jar', '-C', classes, '.'], check=True)
    launcher = app / 'bin/geogebra-discovery'
    shutil.copyfile(repo / 'packaging/geogebra-discovery', launcher)
    launcher.chmod(0o755)
    binary = root / 'usr/bin/geogebra-discovery'
    binary.unlink()
    binary.symlink_to('../../opt/geogebra-discovery/bin/geogebra-discovery')
    shutil.copyfile(repo / 'flatpak/gd-512.png', root / 'usr/share/pixmaps/geogebra-discovery.png')
    desktop = root / 'usr/share/applications/geogebra-discovery.desktop'
    desktop.write_text(desktop.read_text().replace('Terminal=false',
                       'StartupWMClass=org-geogebra-desktop-GeoGebra3D\nTerminal=false'))
    version = BASE + '+mv2'
    if revision != MV2:
        stamp = subprocess.check_output(['git', '-C', repo, 'log', '-1', '--format=%ct'],
                                        text=True).strip()
        version += f'.git{stamp}.{revision[:12]}'
    control = root / 'DEBIAN/control'
    control.write_text(control.read_text().replace('Version: ' + BASE, 'Version: ' + version))
    subprocess.run(['dpkg-deb', '--build', '--root-owner-group', '-Zgzip', '-z1',
                    root, work / 'geogebra-discovery.deb'], check=True)


if __name__ == '__main__':
    if sys.argv[1] == '--current':
        sys.exit(0 if current(*sys.argv[2:]) else 1)
    build(Path(sys.argv[1]), *sys.argv[2:])
