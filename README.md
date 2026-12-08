# CaliShelf

A calibre plugin that gives the desktop app a modern look, with light and dark modes. Work in progress.

## What works so far (0.1.0)

- Light, dark, or "match my computer" appearance
- A **Light/Dark** toolbar button (click to switch, or use its menu)
- Four accent colors: Indigo, Teal, Plum, Amber
- Comfortable or compact spacing
- Rounded, modern toolbar, buttons, fields, menus, tabs and scrollbars
- Uses the Inter font when it is installed
- Turn it off any time in the settings to get calibre's normal look back

Coming next: a redesigned toolbar and library layout, and a much easier book details editor with a genre and subgenre tree.

## Install

1. Download `calishelf-<version>.zip` (or build it with `python3 build.py`).
2. In calibre: **Preferences → Plugins → Load plugin from file**, pick the zip, and restart calibre.
3. If the Light/Dark button isn't on your toolbar, add it in **Preferences → Toolbars & menus**.

Requires calibre 7 or newer.

## Develop

```
python3 build.py                                   # build dist/calishelf-<version>.zip
calibre-customize -b plugin && calibre-debug -g    # install from source and run calibre with logs
pip install PyQt6 pytest && python3 -m pytest tests   # tests run without calibre
```

## License

GPL v3, like calibre.
