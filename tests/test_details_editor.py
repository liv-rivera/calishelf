from types import SimpleNamespace

import pytest
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import QDialog, QMessageBox

from calibre_plugins.calishelf import genres as G
from calibre_plugins.calishelf.book_edits import changes, load_book, save_book
from calibre_plugins.calishelf.genre_column import create_genre_column, ensure_hierarchy, genre_column_state
from fakes import FakeLegacyDb, FakeNewApi, sample_books


# ---- genres ---------------------------------------------------------
@pytest.mark.parametrize('typed,stored', [
    ('Classics › Gothic', 'Classics.Gothic'), ('Horror > Folk horror ', 'Horror.Folk horror'),
    ('a/b/c', 'a.b.c'), ('  Mystery  ', 'Mystery'), (' › ', ''), ('', ''),
])
def test_parse_genre(typed, stored):
    assert G.parse_genre(typed) == stored


def test_tree_and_helpers():
    tree = G.build_tree(['Science fiction.Time travel', 'classics.Romance', 'Science fiction.Alien invasion', 'Mystery'])
    assert list(tree) == ['classics', 'Mystery', 'Science fiction']
    assert list(tree['Science fiction']) == ['Alien invasion', 'Time travel']
    assert G.shown('A.B') == 'A › B'
    assert G.parents('A.B.C') == ['A', 'A.B']
    assert G.toggle(['A'], 'B') == ['A', 'B'] and G.toggle(['A', 'B'], 'A') == ['B']
    assert G.merge(['Gothic'], ['gothic', 'Romance']) == ['Gothic', 'Romance']


# ---- loading and saving ---------------------------------------------
def test_load_change_save():
    db = FakeNewApi(sample_books())
    original = load_book(db, 1, '#genre')
    assert original['#genre'] == ['Classics.Gothic'] and original['authors'] == ['Mary Shelley']
    edited = dict(original, title='Frankenstein; or, The Modern Prometheus', tags=['re-read', 'book club'])
    diff = changes(original, edited)
    assert set(diff) == {'title', 'tags'}
    save_book(db, 1, diff)
    assert db.books[1]['tags'] == ('re-read', 'book club')
    assert not changes(original, dict(original))


def test_authors_saved_first():
    db = FakeNewApi(sample_books())
    save_book(db, 1, {'title': 'X', 'authors': ['A'], 'tags': ['t']})
    assert db.writes[0][0] == 'authors'


# ---- genre column ---------------------------------------------------
def test_genre_column_states_and_setup():
    api = FakeNewApi(sample_books())
    assert genre_column_state(FakeLegacyDb(api)) == 'ready'
    assert genre_column_state(FakeLegacyDb(api, multiple=False)) == 'unsuitable'
    legacy = FakeLegacyDb(api, has_genre=False)
    assert genre_column_state(legacy) == 'missing'
    create_genre_column(legacy)
    assert legacy.created[0]['label'] == 'genre' and legacy.created[0]['is_multiple']
    assert api.prefs['categories_using_hierarchy'] == ['#genre']
    assert ensure_hierarchy(api) is False


# ---- the editor window ----------------------------------------------
def tree_item(editor, *path):
    tree = editor.genres.tree
    items = [tree.topLevelItem(i) for i in range(tree.topLevelItemCount())]
    item = None
    for part in path:
        item = next(i for i in items if i.text(0) == part)
        items = [item.child(i) for i in range(item.childCount())]
    return item


@pytest.fixture
def editor(app):
    from calibre_plugins.calishelf.editor import DetailsEditor
    db = FakeNewApi(sample_books())
    e = DetailsEditor(None, db, [1, 2], '#genre')
    yield e
    e.saved_ids = []
    QDialog.reject(e)


def test_editor_shows_book(editor):
    assert editor.title.text() == 'Frankenstein'
    assert editor.authors.values() == ['Mary Shelley']
    assert editor.genres.values() == ['Classics.Gothic']
    assert tree_item(editor, 'Classics', 'Gothic').checkState(0) == Qt.CheckState.Checked
    assert editor.rating.value() == 8
    assert editor.position.text() == 'Book 1 of 2'
    assert editor.pubdate.date().year() == 1818
    assert editor.pending() == {}


def test_editor_genre_tree_and_typing(editor):
    tree_item(editor, 'Science fiction', 'Time travel').setCheckState(0, Qt.CheckState.Checked)
    assert editor.genres.values() == ['Classics.Gothic', 'Science fiction.Time travel']
    editor.genres.chips.edit.setText('Horror › Folk horror')
    editor.genres.chips.edit.returnPressed.emit()
    assert 'Horror.Folk horror' in editor.genres.values()
    assert tree_item(editor, 'Horror', 'Folk horror').checkState(0) == Qt.CheckState.Checked
    editor.genres.chips.remove('Classics.Gothic')
    assert tree_item(editor, 'Classics', 'Gothic').checkState(0) == Qt.CheckState.Unchecked


def test_editor_edits_across_books_and_saves(editor):
    db = editor.db
    editor.title.setText('Frankenstein; or, The Modern Prometheus')
    editor.rating.buttons[4].click()
    editor.next_button.click()
    assert editor.title.text() == 'The Time Machine'
    assert editor.pubdate.text() == 'Unknown'
    editor.tags.edit.setText('book club, classics')
    editor.tags.edit.returnPressed.emit()
    editor.prev_button.click()
    assert editor.title.text().startswith('Frankenstein; or')
    saved = editor.save()
    assert sorted(saved) == [1, 2]
    assert db.books[1]['title'] == 'Frankenstein; or, The Modern Prometheus'
    assert db.books[1]['rating'] == 10
    assert db.books[2]['tags'] == ('book club', 'classics')
    assert db.books[2]['pubdate'].year == 101  # unknown date left alone
    assert {w[0] for w in db.writes} == {'title', 'rating', 'tags'}


def test_editor_apply_to_all(editor):
    editor.tags.edit.setText('book club')
    editor.tags.edit.returnPressed.emit()
    editor.apply_all.click()
    editor.save()
    assert editor.db.books[1]['tags'] == ('re-read', 'book club')
    # Everything shown on the current book is copied to the others, keeping what they had.
    assert editor.db.books[2]['tags'] == ('re-read', 'book club')
    assert editor.db.books[2]['#genre'] == ('Science fiction.Time travel', 'Classics.Gothic')


def test_editor_description_and_dates(editor):
    editor.comments.setPlainText('First paragraph.\n\nSecond <one>.')
    editor.comments.document().setModified(True)
    from PyQt6.QtCore import QDate
    editor.pubdate.setDate(QDate(1831, 10, 31))
    editor.save()
    b = editor.db.books[1]
    assert b['comments'] == '<p>First paragraph.</p><p>Second &lt;one&gt;.</p>'
    assert (b['pubdate'].year, b['pubdate'].month, b['pubdate'].day) == (1831, 10, 31)


def test_editor_untouched_saves_nothing(editor):
    editor.next_button.click()
    editor.prev_button.click()
    assert editor.save() == []
    assert editor.db.writes == []


def test_cancel_with_changes_asks(editor, monkeypatch):
    editor.title.setText('Changed')
    asked = []
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: asked.append(a) or QMessageBox.StandardButton.No)
    editor.reject()
    assert asked and editor.isVisible() is False and editor.result() == 0


# ---- the menu action ------------------------------------------------
from PyQt6.QtWidgets import QMainWindow


class FakeGui(QMainWindow):
    def __init__(self, legacy, ids):
        super().__init__()
        self.window = self
        self.current_db = legacy
        self.refreshed, self.recounted, self.restarted = [], [], []
        model = SimpleNamespace(refresh_ids=self.refreshed.extend)
        self.library_view = SimpleNamespace(get_selected_ids=lambda: ids, model=lambda: model)
        self.tags_view = SimpleNamespace(recount=lambda: self.recounted.append(True))

    def quit(self, restart=False):
        self.restarted.append(restart)


def make_action(gui):
    from calibre.customize import InterfaceActionBase
    from calibre_plugins.calishelf.ui import CaliShelfAction
    action = CaliShelfAction.__new__(CaliShelfAction)
    action.gui = gui
    action.interface_action_base_plugin = InterfaceActionBase()
    return action


def test_menu_creates_genre_column_then_restarts(app, monkeypatch):
    legacy = FakeLegacyDb(FakeNewApi(sample_books()), has_genre=False)
    gui = FakeGui(legacy, [1])
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: QMessageBox.StandardButton.Yes)
    make_action(gui).edit_details()
    assert legacy.created and gui.restarted == [True]


def test_menu_opens_editor_and_refreshes(app, monkeypatch):
    from calibre_plugins.calishelf import editor as editor_mod
    legacy = FakeLegacyDb(FakeNewApi(sample_books()))
    gui = FakeGui(legacy, [1, 2])

    def fake_exec(self):
        self.title.setText('New title')
        self.accept()
        return QDialog.DialogCode.Accepted
    monkeypatch.setattr(editor_mod.DetailsEditor, 'exec', fake_exec)
    monkeypatch.setattr(editor_mod.DetailsEditor, '__init__', _init_without_parent(editor_mod.DetailsEditor.__init__))
    make_action(gui).edit_details()
    assert gui.refreshed == [1] and gui.recounted
    assert legacy.new_api.books[1]['title'] == 'New title'
    assert legacy.new_api.prefs['categories_using_hierarchy'] == ['#genre']


def _init_without_parent(real_init):
    # The fake gui isn't a QWidget, so parent the dialog to nothing in tests.
    def init(self, gui, db, ids, field, parent=None):
        real_init(self, gui, db, ids, field, parent=gui.window)
    return init


# ---- moving genres out of tags --------------------------------------
def liv_like_books():
    return {
        1: {'tags': ('Fiction', 'Fiction.Literary and Contemporary', 'book club'), '#genre': ()},
        2: {'tags': ('Nonfiction.Education.Mathematics', 're-read'), '#genre': ('Nonfiction',)},
        3: {'tags': ('to-read',), '#genre': ()},
    }


def test_genre_groups_and_move():
    from calibre_plugins.calishelf.genre_column import apply_genre_move, genre_groups, plan_genre_move
    api = FakeNewApi(liv_like_books())
    groups = genre_groups(api.all_field_names('tags'))
    assert list(groups) == ['Fiction', 'Nonfiction']
    assert groups['Fiction'] == ['Fiction', 'Fiction.Literary and Contemporary']
    plan = plan_genre_move(api, ['Fiction'])
    assert list(plan) == [1]
    plan = plan_genre_move(api, list(groups))
    assert sorted(apply_genre_move(api, plan)) == [1, 2]
    assert api.books[1]['tags'] == ('book club',)
    assert api.books[1]['#genre'] == ('Fiction', 'Fiction.Literary and Contemporary')
    assert api.books[2]['#genre'] == ('Nonfiction', 'Nonfiction.Education.Mathematics')
    assert api.books[3]['tags'] == ('to-read',)


def test_move_dialog(app):
    from calibre_plugins.calishelf.move_dialog import GenreMoveDialog
    api = FakeNewApi(liv_like_books())
    d = GenreMoveDialog(api)
    assert d.list.count() == 2 and d.summary.text() == '2 books will change.'
    d.list.item(1).setCheckState(Qt.CheckState.Unchecked)
    assert d.summary.text() == '1 book will change.'
    d.accept()
    assert d.moved == [1] and api.books[2]['tags'][0] == 'Nonfiction.Education.Mathematics'


def test_editor_offers_move_once(app, monkeypatch):
    from calibre_plugins.calishelf import editor as editor_mod
    from calibre_plugins.calishelf.config import prefs
    from calibre_plugins.calishelf.move_dialog import GenreMoveDialog
    prefs.clear()
    books = sample_books()
    books[1]['tags'] = ('Fiction.Gothic',)
    legacy = FakeLegacyDb(FakeNewApi(books))
    gui = FakeGui(legacy, [1])
    asked = []
    monkeypatch.setattr(QMessageBox, 'question', lambda *a, **k: asked.append(a[1]) or QMessageBox.StandardButton.Yes)
    monkeypatch.setattr(GenreMoveDialog, 'exec', lambda self: (self.accept(), QDialog.DialogCode.Accepted)[1])
    monkeypatch.setattr(editor_mod.DetailsEditor, 'exec', lambda self: QDialog.DialogCode.Rejected)
    monkeypatch.setattr(editor_mod.DetailsEditor, '__init__', _init_without_parent(editor_mod.DetailsEditor.__init__))
    action = make_action(gui)
    action.edit_details()
    assert asked == ['Move your genres?']
    assert legacy.new_api.books[1]['tags'] == () and 'Fiction.Gothic' in legacy.new_api.books[1]['#genre']
    action.edit_details()
    assert asked == ['Move your genres?']
    prefs.clear()
