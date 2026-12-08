"""A tiny in-memory stand-in for calibre's library database."""
from datetime import datetime, timezone


class FakeFieldMetadata(dict):
    def custom_field_keys(self):
        return [k for k in self if k.startswith('#')]


class FakeNewApi:
    def __init__(self, books, prefs=None):
        self.books = books
        self.prefs = prefs if prefs is not None else {}
        self.writes = []

    def field_for(self, field, book_id):
        return self.books[book_id].get(field)

    def set_field(self, field, mapping):
        for book_id, value in mapping.items():
            self.writes.append((field, book_id, value))
            self.books[book_id][field] = value

    def all_field_names(self, field):
        out = set()
        for b in self.books.values():
            v = b.get(field)
            if isinstance(v, (list, tuple)):
                out.update(v)
            elif v:
                out.add(v)
        return frozenset(out)

    def cover(self, book_id, as_image=False):
        return None

    def pref(self, name, default=None):
        return self.prefs.get(name, default)

    def set_pref(self, name, value):
        self.prefs[name] = value


class FakeLegacyDb:
    def __init__(self, new_api, has_genre=True, multiple=True):
        self.new_api = new_api
        self.field_metadata = FakeFieldMetadata()
        if has_genre:
            self.field_metadata['#genre'] = {'datatype': 'text', 'is_multiple': {'ui_to_list': ','} if multiple else {}}
        self.created = []

    def create_custom_column(self, **kw):
        self.created.append(kw)


def sample_books():
    return {
        1: {'title': 'Frankenstein', 'authors': ('Mary Shelley',), 'series': None, 'series_index': 1.0,
            'pubdate': datetime(1818, 1, 1, 12, tzinfo=timezone.utc), 'rating': 8, 'tags': ('re-read',),
            'comments': '<p>A young scientist creates a living being.</p>', '#genre': ('Classics.Gothic',)},
        2: {'title': 'The Time Machine', 'authors': ('H. G. Wells',), 'series': None, 'series_index': 1.0,
            'pubdate': datetime(101, 1, 1, tzinfo=timezone.utc), 'rating': None, 'tags': (),
            'comments': None, '#genre': ('Science fiction.Time travel',)},
    }


def _all_book_ids(self):
    return frozenset(self.books)


FakeNewApi.all_book_ids = _all_book_ids
