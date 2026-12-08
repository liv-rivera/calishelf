"""Load, compare and save one book's details. No Qt here, so it can be tested with a fake library."""

BASE_FIELDS = ('title', 'authors', 'series', 'series_index', 'pubdate', 'rating', 'tags', 'comments')
LIST_FIELDS = {'authors', 'tags'}


def fields_for(genre_field):
    fields = list(BASE_FIELDS)
    if genre_field and genre_field not in fields:
        fields.append(genre_field)
    return fields


def normalize(field, value, list_fields):
    if field in list_fields:
        return list(value or ())
    if value is None and field in ('title', 'series', 'comments'):
        return ''
    return value


def load_book(db, book_id, genre_field):
    list_fields = LIST_FIELDS | ({genre_field} if genre_field else set())
    return {f: normalize(f, db.field_for(f, book_id), list_fields) for f in fields_for(genre_field)}


def changes(original, current):
    """Fields whose value differs, with the new value."""
    return {k: v for k, v in current.items() if original.get(k) != v}


def save_book(db, book_id, changed):
    """Write changed fields. Authors go first so calibre can rename folders once."""
    order = sorted(changed, key=lambda f: (f != 'authors', f))
    for field in order:
        value = changed[field]
        if isinstance(value, list):
            value = tuple(value)
        db.set_field(field, {book_id: value})
    return bool(changed)

