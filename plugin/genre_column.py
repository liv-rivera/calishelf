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


def genre_groups(all_tags):
    """Top-level tag groups that look like genres: any tag with subgroups ("Fiction" when
    "Fiction.Fantasy" exists). Returns {group: [every tag in that group]}, sorted."""
    tags = list(all_tags)
    roots = {t.split('.', 1)[0] for t in tags if '.' in t}
    groups = {}
    for t in tags:
        root = t.split('.', 1)[0]
        if root in roots:
            groups.setdefault(root, []).append(t)
    return {k: sorted(groups[k], key=str.lower) for k in sorted(groups, key=str.lower)}


def plan_genre_move(new_api, groups):
    """For each book holding tags in the chosen groups: {book_id: (new_tags, new_genres)}."""
    chosen = set(groups)
    plan = {}
    for book_id in new_api.all_book_ids():
        tags = list(new_api.field_for('tags', book_id) or ())
        moving = [t for t in tags if t.split('.', 1)[0] in chosen]
        if not moving:
            continue
        keep = [t for t in tags if t not in moving]
        genres = list(new_api.field_for(GENRE_FIELD, book_id) or ())
        have = {g.lower() for g in genres}
        genres += [t for t in moving if t.lower() not in have]
        plan[book_id] = (keep, genres)
    return plan


def apply_genre_move(new_api, plan):
    if not plan:
        return []
    new_api.set_field(GENRE_FIELD, {bid: tuple(g) for bid, (t, g) in plan.items()})
    new_api.set_field('tags', {bid: tuple(t) for bid, (t, g) in plan.items()})
    return list(plan)
