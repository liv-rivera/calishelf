# CaliShelf

A calibre plugin that gives the desktop app a modern look, with light and dark modes. Work in progress.

## What works so far

- Light, dark, or "match my computer" appearance
- A **Light/Dark** toolbar button (click to switch, or use its menu)
- Four accent colors: Indigo, Teal, Plum, Amber
- Comfortable or compact spacing
- Rounded, modern toolbar, buttons, fields, menus, tabs and scrollbars
- Uses the Inter font when it is installed
- Turn it off any time in the settings to get calibre's normal look back

### Book details editor (0.2.0)

- **Edit book details…** in the Light/Dark button's menu, or press **Ctrl+Shift+E**
- One roomy window: title, authors, series, published date, star rating, genres, tags and description
- Genres live in their own **Genre** column, separate from tags. Tick them in a tree, or type a new one like `Horror › Folk horror`. The first time, CaliShelf offers to add the column and restarts calibre once
- Select several books to step through them with Previous and Next, and save them all at once
- Already keep genres as tags like `Fiction.Fantasy`? **Move genres out of tags…** (in the same menu, and offered the first time you open the editor) moves the groups you pick into the Genre column
- **Add these genres and tags to all** copies the current book's genres and tags onto every selected book

Coming next: the redesigned toolbar and library layout.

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
