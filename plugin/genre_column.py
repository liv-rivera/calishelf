"""Sets up the library's Genre column: a multi-value text column shown as a tree."""

GENRE_FIELD = '#genre'
GENRE_LABEL = 'genre'
GENRE_NAME = 'Genre'
HIERARCHY_PREF = 'categories_using_hierarchy'


def genre_column_state(db):
    """'ready', 'missing', or 'unsuitable' (a #genre column exists but holds one value per book)."""
    fm = db.field_metadata
    if GENRE_FIELD not in fm.custom_field_keys():
        return 'missing'
    meta = fm[GENRE_FIELD]
    if meta.get('datatype') != 'text' or not meta.get('is_multiple'):
        return 'unsuitable'
    return 'ready'


def ensure_hierarchy(new_api):
    """Ask calibre to show Classics.Gothic as Classics › Gothic in the sidebar. Returns True if changed."""
    current = list(new_api.pref(HIERARCHY_PREF, []) or [])
    if GENRE_FIELD in current:
        return False
    new_api.set_pref(HIERARCHY_PREF, current + [GENRE_FIELD])
    return True


def create_genre_column(legacy_db):
    """Create the column. calibre only shows it after a restart."""
    legacy_db.create_custom_column(
        label=GENRE_LABEL, name=GENRE_NAME, datatype='text', is_multiple=True,
        display={'is_names': False, 'description': 'Genres and subgenres, managed by CaliShelf'})
    ensure_hierarchy(legacy_db.new_api)
