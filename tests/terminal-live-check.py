"""Check actual open GNOME Terminal windows on an isolated Xvfb/D-Bus session.

Each terminal runs a small OSC colour probe. The same child PID must report
new colours after each system-mode switch; no shell or window is restarted.
"""
import ast
import configparser
import io
import json
import os
from pathlib import Path
import re
import select
import subprocess
import sys
import time
import tty


def probe(target):
    target.with_suffix('.started').write_text(str(os.getpid()))
    tty.setraw(sys.stdin.fileno())
    while not target.with_suffix('.stop').exists():
        os.write(sys.stdout.fileno(), b'\x1b]10;?\x07\x1b]11;?\x07')
        response = b''
        deadline = time.monotonic() + 1
        colors = {}
        while len(colors) < 2 and time.monotonic() < deadline:
            ready, _, _ = select.select([sys.stdin], [], [], 0.1)
            if ready:
                response += os.read(sys.stdin.fileno(), 4096)
                for key, red, green, blue in re.findall(
                        rb'\x1b\](10|11);rgba?:([0-9a-fA-F]+)/([0-9a-fA-F]+)/([0-9a-fA-F]+)', response):
                    colors[key.decode()] = [round(int(value, 16) * 255 / (16 ** len(value) - 1))
                                            for value in (red, green, blue)]
        if len(colors) == 2:
            pending = target.with_suffix('.pending')
            pending.write_text(json.dumps({'pid': os.getpid(), **colors}))
            pending.replace(target)
        else:
            target.with_suffix('.response').write_text(repr(response))
        time.sleep(0.1)


def wait_for(predicate, description):
    # Software rendering and D-Bus activation can be slow on a busy desktop.
    deadline = time.monotonic() + 30
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.1)
    details = {str(path.name): path.read_text() for pattern in ('*.started', '*.response', '*.error', '*.json')
               for path in Path.home().glob(pattern)}
    raise AssertionError(f'{description}: {details}')


def check_windows():
    from test_desktop_update import ROOT, profiles, theme

    def put(schema, key, value):
        encoded = str(value).lower() if isinstance(value, bool) else repr(value)
        subprocess.run(['gsettings', 'set', schema, key, encoded], check=True)

    def path(identifier):
        return f'/org/gnome/terminal/legacy/profiles:/:{identifier}/'

    config = configparser.ConfigParser(interpolation=None)
    config.read(ROOT / 'gnome/terminal.dconf')
    # Recreate the old installation before opening any terminals.
    for old, palette in [(theme.LIGHT_PROFILE, theme.LIGHT_PALETTE),
                         (theme.DARK_PROFILE, theme.DARK_PALETTE)]:
        config[f'profiles:/:{old}'] = dict(config[f'profiles:/:{palette}'])
        config.remove_section(f'profiles:/:{palette}')
    content = io.StringIO()
    config.write(content, space_around_delimiters=False)
    subprocess.run(['dconf', 'load', '/org/gnome/terminal/legacy/'],
                   input=content.getvalue(), text=True, check=True)
    personal = 'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee'
    put('org.gnome.Terminal.ProfilesList', 'list', [*theme.AUTO_PROFILES, personal])
    put('org.gnome.Terminal.ProfilesList', 'default', theme.LIGHT_PROFILE)
    put('org.gnome.desktop.interface', 'color-scheme', 'prefer-dark')
    put('org.gnome.Terminal.Legacy.Profile:' + path(personal), 'use-theme-colors', False)
    put('org.gnome.Terminal.Legacy.Profile:' + path(personal), 'background-color', 'rgb(9,10,11)')
    outputs = {identifier: Path.home() / f'{identifier}.json' for identifier in [*theme.AUTO_PROFILES, personal]}
    clients = []
    watcher = None
    try:
        for identifier, output in outputs.items():
            clients.append(subprocess.Popen([
                'gnome-terminal', '--window', f'--profile={identifier}', '--wait', '--',
                sys.executable, str(Path(__file__).resolve()), '--probe', str(output)]))
        wait_for(lambda: all(output.exists() for output in outputs.values()), 'Terminal probes did not start')
        before = {key: json.loads(output.read_text()) for key, output in outputs.items()}
        assert before[theme.LIGHT_PROFILE]['11'] == [253, 253, 253], before
        assert before[theme.DARK_PROFILE]['11'] == [0, 43, 54], before

        profiles.install(ROOT / 'gnome/terminal.dconf', Path.home() / 'backups')
        watcher = subprocess.Popen([sys.executable, str(ROOT / 'config/bin/desktop-theme-sync.py'), '--watch'])
        for mode, background in [('prefer-dark', [0, 43, 54]), ('default', [253, 253, 253]),
                                 ('prefer-dark', [0, 43, 54])]:
            put('org.gnome.desktop.interface', 'color-scheme', mode)
            foreground = [242, 153, 8] if mode == 'prefer-dark' else [241, 147, 23]
            def matches():
                if watcher.poll() is not None:
                    raise AssertionError('Theme watcher exited')
                return all(json.loads(outputs[key].read_text())['11'] == background and
                           json.loads(outputs[key].read_text())['10'] == foreground
                           for key in theme.AUTO_PROFILES)
            wait_for(matches, f'Open terminals did not follow {mode}')
            for identifier, output in outputs.items():
                actual = json.loads(output.read_text())
                assert actual['pid'] == before[identifier]['pid'], 'Terminal child was restarted'
            assert json.loads(outputs[personal].read_text()) == before[personal], 'Personal profile changed'
        assert ast.literal_eval(subprocess.check_output(
            ['gsettings', 'get', 'org.gnome.Terminal.ProfilesList', 'default'], text=True)) == theme.AUTO_PROFILE
        print('Open terminals followed dark/light/dark; all child PIDs and personal colours preserved.')
    finally:
        if watcher:
            watcher.terminate()
            watcher.wait(timeout=5)
        for output in outputs.values():
            output.with_suffix('.stop').touch()
        for client in clients:
            try:
                client.wait(timeout=5)
            except subprocess.TimeoutExpired:
                client.terminate()
                client.wait(timeout=5)


if __name__ == '__main__':
    if len(sys.argv) == 3 and sys.argv[1] == '--probe':
        target = Path(sys.argv[2])
        try:
            probe(target)
        except Exception:
            import traceback
            target.with_suffix('.error').write_text(traceback.format_exc())
            raise
    else:
        check_windows()
