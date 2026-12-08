"""The toolbar button and menu that drive CaliShelf."""

from functools import partial

from qt.core import QApplication, QColor, QDialog, QIcon, QMenu, QMessageBox, QPainter, QPixmap, QPointF, Qt, QToolButton

from calibre.gui2.actions import InterfaceAction

from calibre_plugins.calishelf.config import MODE_LABELS, prefs
from calibre_plugins.calishelf.genre_column import (
    GENRE_FIELD, create_genre_column, ensure_hierarchy, genre_column_state, genre_groups)
from calibre_plugins.calishelf.theme import ThemeManager


def mode_icon(dark, color):
    """Draw a sun (for dark mode, to switch to light) or a moon, so no image files are needed."""
    pm = QPixmap(64, 64)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QColor(color))
    if dark:
        p.drawEllipse(QPointF(32, 32), 12, 12)
        for i in range(8):
            p.save()
            p.translate(32, 32)
            p.rotate(i * 45)
            p.drawRoundedRect(-3, -28, 6, 9, 3, 3)
            p.restore()
    else:
        p.drawEllipse(QPointF(30, 34), 22, 22)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        p.drawEllipse(QPointF(44, 22), 18, 18)
    p.end()
    return QIcon(pm)


class CaliShelfAction(InterfaceAction):

    name = 'CaliShelf'
    action_spec = ('Light/Dark', None, 'Switch between light and dark mode', None)
    action_type = 'current'
    popup_type = QToolButton.ToolButtonPopupMode.MenuButtonPopup
    action_add_menu = True
    dont_add_to = frozenset(['context-menu', 'context-menu-device', 'context-menu-cover-browser'])

    def genesis(self):
        self.theme = ThemeManager(QApplication.instance(), prefs)
        self.menu = QMenu(self.gui)
        self.mode_actions = {}
        for key, label in MODE_LABELS:
            ac = self.create_menu_action(
                self.menu, 'calishelf-mode-' + key, label, triggered=partial(self.set_mode, key))
            ac.setCheckable(True)
            self.mode_actions[key] = ac
        self.menu.addSeparator()
        self.create_menu_action(
            self.menu, 'calishelf-edit-details', 'Edit book details…', shortcut='Ctrl+Shift+E',
            description='Edit the selected books in the CaliShelf editor', triggered=self.edit_details)
        self.create_menu_action(
            self.menu, 'calishelf-move-genres', 'Move genres out of tags…', triggered=self.move_genres)
        self.menu.addSeparator()
        self.create_menu_action(
            self.menu, 'calishelf-settings', 'CaliShelf settings…', triggered=self.show_configuration)
        self.qaction.setMenu(self.menu)
        self.qaction.triggered.connect(self.toggle)
        self.refresh_ui()

    def initialization_complete(self):
        self.apply_settings()

    def apply_settings(self):
        self.theme.apply()
        self.refresh_ui()

    def refresh_ui(self):
        for key, ac in self.mode_actions.items():
            ac.setChecked(prefs['mode'] == key)
        dark = self.theme.current_mode() == 'dark'
        color = '#ECEBE8' if dark else '#1C1B19'
        self.qaction.setIcon(mode_icon(dark, color))
        self.qaction.setToolTip('Switch to light mode' if dark else 'Switch to dark mode')

    def toggle(self, *args):
        self.set_mode('light' if self.theme.current_mode() == 'dark' else 'dark')

    def set_mode(self, mode, *args):
        prefs['mode'] = mode
        if not prefs['enabled']:
            prefs['enabled'] = True
        self.apply_settings()

    def show_configuration(self, *args):
        self.interface_action_base_plugin.do_user_config(self.gui)

    def edit_details(self, *args):
        ids = list(self.gui.library_view.get_selected_ids())
        if not ids:
            QMessageBox.information(self.gui, 'No books selected', 'Select one or more books to edit first.')
            return
        db = self.gui.current_db
        genre_field = GENRE_FIELD
        state = genre_column_state(db)
        if state == 'missing':
            answer = QMessageBox.question(
                self.gui, 'Add a Genre column?',
                'CaliShelf keeps genres and subgenres in their own Genre column, separate from tags. '
                'Add it to this library now? calibre needs to restart once to show it.')
            if answer != QMessageBox.StandardButton.Yes:
                return
            create_genre_column(db)
            self.gui.quit(restart=True)
            return
        if state == 'unsuitable':
            QMessageBox.warning(
                self.gui, 'Genre column can\'t hold several genres',
                'This library already has a Genre column that holds one value per book, so CaliShelf '
                'will leave genres out of the editor for now.')
            genre_field = None
        else:
            ensure_hierarchy(db.new_api)
            if not prefs['genre_move_offered'] and genre_groups(db.new_api.all_field_names('tags')):
                prefs['genre_move_offered'] = True
                answer = QMessageBox.question(
                    self.gui, 'Move your genres?',
                    'Some of your tags look like genres (for example Fiction › Fantasy). Move them into '
                    'the Genre column now? You can choose which groups to move.')
                if answer == QMessageBox.StandardButton.Yes:
                    self.move_genres()
        from calibre_plugins.calishelf.editor import DetailsEditor
        dialog = DetailsEditor(self.gui, db.new_api, ids, genre_field)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.saved_ids:
            self.gui.library_view.model().refresh_ids(dialog.saved_ids)
            self.gui.tags_view.recount()

    def move_genres(self, *args):
        db = self.gui.current_db
        if genre_column_state(db) != 'ready':
            QMessageBox.information(
                self.gui, 'No Genre column yet',
                'Open Edit book details (Ctrl+Shift+E) first, and CaliShelf will add the Genre column.')
            return
        from calibre_plugins.calishelf.move_dialog import GenreMoveDialog
        dialog = GenreMoveDialog(db.new_api, self.gui)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.moved:
            self.gui.library_view.model().refresh_ids(dialog.moved)
            self.gui.tags_view.recount()
