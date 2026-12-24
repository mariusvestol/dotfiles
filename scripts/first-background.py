"""Select Kobberspor only when Rice installed its default wallpaper pair."""
import os
from pathlib import Path


def select_pair(folder, settings):
    keys = {"picture-uri": "light", "picture-uri-dark": "dark"}
    replacements = {}
    for key, mode in keys.items():
        default = folder / f"WhiteSur-nord-{mode}.png"
        wallpaper = folder / f"Kobberspor-ultrawide-{mode}.png"
        if not wallpaper.is_file() or settings.get_string(key) != default.as_uri():
            return
        replacements[key] = wallpaper.as_uri()
    settings.delay()
    for key, uri in replacements.items():
        settings.set_string(key, uri)
    settings.apply()


if __name__ == "__main__":
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share")
    folder = data / "backgrounds/whitesur-rice"
    if folder.is_dir():
        from gi.repository import Gio
        select_pair(folder, Gio.Settings.new("org.gnome.desktop.background"))
        Gio.Settings.sync()
