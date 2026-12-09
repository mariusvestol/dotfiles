#!/usr/bin/env python3
"""Resolve wallpaper URIs and desktop IDs for this user before dconf import."""

import argparse
import ast
import configparser
import os
from pathlib import Path


def prepare(source, destination, dock_only=False):
    data_home = Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local/share')))
    application_dirs = [data_home / 'applications'] + [
        Path(directory) / 'applications'
        for directory in os.environ.get('XDG_DATA_DIRS', '/usr/local/share:/usr/share').split(':')
        if directory
    ]
    application_dirs.append(Path('/var/lib/snapd/desktop/applications'))
    aliases = {
        'com.microsoft.VSCode.desktop': ['com.microsoft.VSCode.desktop', 'code.desktop', 'code_code.desktop'],
        'slack.desktop': ['slack.desktop', 'slack_slack.desktop'],
        'org.gnome.Music.Mod.desktop': ['org.gnome.Music.Mod.desktop', 'org.gnome.Music.desktop'],
    }
    for name in (['dock.dconf'] if dock_only else ['desktop.dconf', 'shell.dconf']):
        config = configparser.ConfigParser(interpolation=None)
        config.optionxform = str
        config.read(source / name, encoding='utf-8')
        for section in ['background', 'screensaver']:
            if not config.has_section(section):
                continue
            for key in ['picture-uri', 'picture-uri-dark']:
                if key not in config[section]:
                    continue
                relative = ast.literal_eval(config[section][key])
                # WhiteSur's upstream installer uses this fixed HOME-relative directory.
                wallpaper = Path.home() / '.local/share/backgrounds' / relative
                if wallpaper.is_file():
                    config[section][key] = repr(wallpaper.as_uri())
                else:
                    del config[section][key]
                    print(f'Bakgrunnsbildet mangler; beholder gjeldende {section}/{key}.')
        if config.has_option('/', 'favorite-apps'):
            favorites = []
            for app in ast.literal_eval(config['/']['favorite-apps']):
                for candidate in aliases.get(app, [app]):
                    if any((directory / candidate).is_file() for directory in application_dirs):
                        favorites.append(candidate)
                        break
            if favorites:
                config['/']['favorite-apps'] = repr(favorites)
            else:
                del config['/']['favorite-apps']
        with (destination / name).open('w', encoding='utf-8') as stream:
            config.write(stream, space_around_delimiters=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('destination', type=Path)
    parser.add_argument('--dock-only', action='store_true')
    args = parser.parse_args()
    prepare(args.source, args.destination, args.dock_only)
