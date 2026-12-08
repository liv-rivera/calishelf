"""One-time move of genre tags (Fiction.Fantasy...) into the Genre column."""

from qt.core import QDialog, QDialogButtonBox, QLabel, QListWidget, QListWidgetItem, Qt, QVBoxLayout

from calibre_plugins.calishelf.genre_column import apply_genre_move, genre_groups, plan_genre_move


class GenreMoveDialog(QDialog):

    def __init__(self, new_api, parent=None):
        super().__init__(parent)
        self.api = new_api
        self.moved = []
        self.setWindowTitle('Move genres out of tags')
        self.resize(520, 460)
        self.groups = genre_groups(new_api.all_field_names('tags'))
        lay = QVBoxLayout(self)
        intro = QLabel(
            'These tag groups look like genres. Ticked groups move into the Genre column, with their '
            'subgenres, and are removed from tags. Your other tags stay where they are.')
        intro.setWordWrap(True)
        lay.addWidget(intro)
        self.list = QListWidget(self)
        for name, tags in self.groups.items():
            subs = len(tags) - (1 if name in tags else 0)
            item = QListWidgetItem(f'{name}  ({subs} subgenre{"s" if subs != 1 else ""})')
            item.setData(Qt.ItemDataRole.UserRole, name)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Checked)
            self.list.addItem(item)
        self.list.itemChanged.connect(self.update_summary)
        lay.addWidget(self.list, 1)
        self.summary = QLabel()
        self.summary.setObjectName('calishelf_hint')
        lay.addWidget(self.summary)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Cancel)
        self.move_button = self.buttons.addButton('Move genres', QDialogButtonBox.ButtonRole.AcceptRole)
        self.move_button.setDefault(True)
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        lay.addWidget(self.buttons)
        self.update_summary()

    def chosen(self):
        out = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                out.append(item.data(Qt.ItemDataRole.UserRole))
        return out

    def update_summary(self, *args):
        self.plan = plan_genre_move(self.api, self.chosen())
        n = len(self.plan)
        self.summary.setText(f'{n} book{"s" if n != 1 else ""} will change.' if n else 'Nothing to move.')
        self.move_button.setEnabled(bool(n))

    def accept(self):
        self.moved = apply_genre_move(self.api, self.plan)
        super().accept()
