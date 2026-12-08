"""CaliShelf's book details editor: one roomy window instead of calibre's cramped dialog."""

import html
from datetime import datetime, timezone

from qt.core import (
    QCompleter, QDate, QDateEdit, QDialog, QDoubleSpinBox, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QLayout, QLineEdit, QMessageBox, QPixmap, QPoint, QPushButton, QRect,
    QScrollArea, QSize, QStringListModel, Qt, QTextEdit, QToolButton, QTreeWidget,
    QTreeWidgetItem, QVBoxLayout, QWidget, pyqtSignal,
)

from calibre_plugins.calishelf.book_edits import changes, load_book, save_book
from calibre_plugins.calishelf.genres import SEP, build_tree, merge, parents, parse_genre, shown, toggle

UNKNOWN_YEAR = 101  # calibre's "no date" sentinel year


class FlowLayout(QLayout):
    """Lays children out left to right and wraps, like words in a paragraph."""

    def __init__(self, parent=None, spacing=6):
        super().__init__(parent)
        self._items = []
        self._spacing = spacing
        self.setContentsMargins(0, 0, 0, 0)

    def addItem(self, item):
        self._items.append(item)

    def count(self):
        return len(self._items)

    def itemAt(self, i):
        return self._items[i] if 0 <= i < len(self._items) else None

    def takeAt(self, i):
        return self._items.pop(i) if 0 <= i < len(self._items) else None

    def expandingDirections(self):
        return Qt.Orientation(0)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self._arrange(QRect(0, 0, width, 0), move=False)

    def setGeometry(self, rect):
        super().setGeometry(rect)
        self._arrange(rect, move=True)

    def sizeHint(self):
        return self.minimumSize()

    def minimumSize(self):
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        return size

    def _arrange(self, rect, move):
        x, y, line = rect.x(), rect.y(), 0
        for item in self._items:
            hint = item.sizeHint()
            if x + hint.width() > rect.right() and line > 0:
                x, y, line = rect.x(), y + line + self._spacing, 0
            if move:
                item.setGeometry(QRect(QPoint(x, y), hint))
            x += hint.width() + self._spacing
            line = max(line, hint.height())
        return y + line - rect.y()


class ChipInput(QFrame):
    """A list of removable chips plus a box to add more, with suggestions."""

    changed = pyqtSignal()

    def __init__(self, placeholder, suggestions=(), parse=None, show=None, parent=None):
        super().__init__(parent)
        self.setObjectName('calishelf_chips')
        self.setFrameShape(QFrame.Shape.StyledPanel)
        self._values = []
        self._parse = parse or (lambda s: s.strip())
        self._show = show or (lambda s: s)
        self.flow = FlowLayout(self)
        self.edit = QLineEdit(self)
        self.edit.setPlaceholderText(placeholder)
        self.edit.setFrame(False)
        self.edit.setMinimumWidth(160)
        self.edit.returnPressed.connect(self._add_typed)
        self.completer = QCompleter(sorted(set(suggestions), key=str.lower), self)
        self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
        self.completer.activated.connect(lambda text: self._add(self._parse(text), clear=True))
        self.edit.setCompleter(self.completer)
        self.flow.addWidget(self.edit)

    def values(self):
        return list(self._values)

    def set_values(self, values):
        self._values = list(values)
        self._rebuild()

    def set_suggestions(self, suggestions):
        self.completer.setModel(QStringListModel(sorted(set(suggestions), key=str.lower), self.completer))

    def _add_typed(self):
        text = self.edit.text()
        for piece in text.split(',') if ',' in text else [text]:
            self._add(self._parse(piece))
        self.edit.clear()

    def _add(self, value, clear=False):
        if value and value.lower() not in {v.lower() for v in self._values}:
            self._values.append(value)
            self._rebuild()
            self.changed.emit()
        if clear:
            self.edit.clear()

    def remove(self, value):
        if value in self._values:
            self._values.remove(value)
            self._rebuild()
            self.changed.emit()

    def _rebuild(self):
        while self.flow.count() > 1:
            item = self.flow.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self.flow.takeAt(0)  # the line edit, re-added last
        for value in self._values:
            chip = QToolButton(self)
            chip.setObjectName('calishelf_chip')
            chip.setText(self._show(value) + '  ×')
            chip.setToolTip('Remove ' + self._show(value))
            chip.setAccessibleName('Remove ' + self._show(value))
            chip.clicked.connect(lambda checked=False, v=value: self.remove(v))
            self.flow.addWidget(chip)
        self.flow.addWidget(self.edit)
        self.updateGeometry()


class GenrePanel(QFrame):
    """Genres as chips, a box to type new ones, and a tick-box tree of every genre in the library."""

    changed = pyqtSignal()

    def __init__(self, all_genres, parent=None):
        super().__init__(parent)
        self.setObjectName('calishelf_genres')
        self._known = set(all_genres)
        self._syncing = False
        lay = QVBoxLayout(self)
        head = QHBoxLayout()
        title = QLabel('<b>Genres</b>')
        hint = QLabel('Tick genres below, or type a new one like “Horror › Folk horror”')
        hint.setObjectName('calishelf_hint')
        head.addWidget(title)
        head.addStretch(1)
        head.addWidget(hint)
        lay.addLayout(head)
        self.chips = ChipInput('Add a genre or subgenre…', [shown(g) for g in self._known], parse_genre, shown, self)
        self.chips.changed.connect(self._chips_changed)
        lay.addWidget(self.chips)
        self.tree = QTreeWidget(self)
        self.tree.setHeaderHidden(True)
        self.tree.setMinimumHeight(180)
        self.tree.itemChanged.connect(self._item_changed)
        lay.addWidget(self.tree)
        self._fill_tree()

    def values(self):
        return self.chips.values()

    def set_values(self, values):
        self._known.update(values)
        self.chips.set_values(values)
        self._fill_tree()

    def _fill_tree(self):
        self._syncing = True
        self.tree.clear()
        selected = set(self.chips.values())

        def add(parent, node, prefix):
            for name, children in node.items():
                full = prefix + SEP + name if prefix else name
                item = QTreeWidgetItem([name])
                item.setData(0, Qt.ItemDataRole.UserRole, full)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                item.setCheckState(0, Qt.CheckState.Checked if full in selected else Qt.CheckState.Unchecked)
                (parent.addChild(item) if parent is not None else self.tree.addTopLevelItem(item))
                add(item, children, full)
                if any(s == full or s.startswith(full + SEP) for s in selected):
                    item.setExpanded(True)

        add(None, build_tree(self._known), '')
        self._syncing = False

    def _item_changed(self, item, column):
        if self._syncing:
            return
        genre = item.data(0, Qt.ItemDataRole.UserRole)
        checked = item.checkState(0) == Qt.CheckState.Checked
        if checked != (genre in self.chips.values()):
            self.chips.set_values(toggle(self.chips.values(), genre))
            self.changed.emit()

    def _chips_changed(self):
        new = set(self.chips.values()) - self._known
        self._known.update(new)
        for g in new:
            self._known.update(parents(g))
        self._fill_tree()
        self.changed.emit()


class StarRating(QWidget):
    """Five clickable stars. calibre stores ratings 0-10, so one star = 2."""

    changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._stars = 0
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(0)
        self.buttons = []
        for i in range(1, 6):
            b = QToolButton(self)
            b.setObjectName('calishelf_star')
            b.setAccessibleName(f'{i} star' + ('s' if i > 1 else ''))
            b.clicked.connect(lambda checked=False, n=i: self.set_stars(0 if n == self._stars else n, emit=True))
            lay.addWidget(b)
            self.buttons.append(b)
        lay.addStretch(1)
        self._paint()

    def value(self):
        return self._stars * 2 if self._stars else None

    def set_value(self, rating):
        self.set_stars(round((rating or 0) / 2))

    def set_stars(self, n, emit=False):
        self._stars = n
        self._paint()
        if emit:
            self.changed.emit()

    def _paint(self):
        for i, b in enumerate(self.buttons, 1):
            b.setText('★' if i <= self._stars else '☆')
        self.setToolTip(f'{self._stars} of 5 stars (click the same star again to clear)')


class DetailsEditor(QDialog):
    """Edit one or several books. Changes are kept per book until Save."""

    def __init__(self, gui, db, book_ids, genre_field, parent=None):
        super().__init__(parent or gui)
        self.gui, self.db, self.book_ids = gui, db, list(book_ids)
        self.genre_field = genre_field
        self.index = 0
        self.original = {}
        self.edited = {}
        self.setWindowTitle('Edit book details')
        self.resize(1100, 820)
        self._build()
        self._show_book(0)

    # ---- layout -------------------------------------------------------
    def _build(self):
        outer = QVBoxLayout(self)
        top = QHBoxLayout()
        self.heading = QLabel()
        self.heading.setObjectName('calishelf_heading')
        self.position = QLabel()
        self.prev_button = QPushButton('‹ Previous')
        self.next_button = QPushButton('Next ›')
        self.prev_button.clicked.connect(lambda: self._go(-1))
        self.next_button.clicked.connect(lambda: self._go(1))
        top.addWidget(self.heading, 1)
        top.addWidget(self.position)
        top.addWidget(self.prev_button)
        top.addWidget(self.next_button)
        outer.addLayout(top)

        body = QHBoxLayout()
        outer.addLayout(body, 1)
        side = QVBoxLayout()
        self.cover = QLabel()
        self.cover.setFixedSize(200, 300)
        self.cover.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.cover.setObjectName('calishelf_cover')
        side.addWidget(self.cover)
        side.addStretch(1)
        body.addLayout(side)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        form_host = QWidget()
        scroll.setWidget(form_host)
        body.addWidget(scroll, 1)
        form = QVBoxLayout(form_host)

        grid = QGridLayout()
        grid.setHorizontalSpacing(16)
        self.title = QLineEdit()
        self.authors = ChipInput('Add author…', self._all('authors'))
        self.series = QLineEdit()
        self.series.setPlaceholderText('Not part of a series')
        self.series.setCompleter(self._completer(self._all('series')))
        self.series_index = QDoubleSpinBox()
        self.series_index.setRange(0, 99999)
        self.series_index.setDecimals(1)
        self.pubdate = QDateEdit()
        self.pubdate.setDisplayFormat('yyyy-MM-dd')
        self.pubdate.setCalendarPopup(True)
        self.pubdate.setMinimumDate(QDate(UNKNOWN_YEAR, 1, 1))
        self.pubdate.setSpecialValueText('Unknown')
        self.rating = StarRating()

        def labelled(text, widget):
            box = QVBoxLayout()
            lbl = QLabel(text)
            lbl.setBuddy(widget)
            box.addWidget(lbl)
            box.addWidget(widget)
            box.addStretch(1)
            return box

        grid.addLayout(labelled('&Title', self.title), 0, 0)
        grid.addLayout(labelled('&Authors', self.authors), 0, 1)
        series_row = QHBoxLayout()
        series_row.addWidget(self.series, 3)
        series_row.addWidget(self.series_index, 1)
        sbox = QVBoxLayout()
        slabel = QLabel('&Series and number')
        slabel.setBuddy(self.series)
        sbox.addWidget(slabel)
        sbox.addLayout(series_row)
        grid.addLayout(sbox, 1, 0)
        small = QHBoxLayout()
        small.addLayout(labelled('&Published', self.pubdate))
        small.addLayout(labelled('Rating', self.rating))
        grid.addLayout(small, 1, 1)
        form.addLayout(grid)

        self.genres = GenrePanel(self._all(self.genre_field) if self.genre_field else ())
        self.genres.setVisible(bool(self.genre_field))
        form.addWidget(self.genres)

        self.tags = ChipInput('Add tag…', self._all('tags'))
        self.tags_label = QLabel('Ta&gs')
        self.tags_label.setBuddy(self.tags.edit)
        separate_tags = self.genre_field != 'tags'
        self.tags.setVisible(separate_tags)
        self.tags_label.setVisible(separate_tags)
        form.addWidget(self.tags_label)
        form.addWidget(self.tags)

        dlabel = QLabel('&Description')
        self.comments = QTextEdit()
        self.comments.setMinimumHeight(140)
        self.comments.setAcceptRichText(True)
        dlabel.setBuddy(self.comments)
        form.addWidget(dlabel)
        form.addWidget(self.comments)
        form.addStretch(1)

        bottom = QHBoxLayout()
        self.status = QLabel()
        self.status.setObjectName('calishelf_hint')
        self.apply_all = QPushButton()
        self.apply_all.clicked.connect(self._apply_all)
        cancel = QPushButton('Cancel')
        cancel.clicked.connect(self.reject)
        self.save_button = QPushButton('Save')
        self.save_button.setDefault(True)
        self.save_button.clicked.connect(self.accept)
        bottom.addWidget(self.status, 1)
        bottom.addWidget(self.apply_all)
        bottom.addWidget(cancel)
        bottom.addWidget(self.save_button)
        outer.addLayout(bottom)

    def _all(self, field):
        try:
            return list(self.db.all_field_names(field))
        except Exception:
            return []

    def _completer(self, words):
        c = QCompleter(sorted(set(words), key=str.lower), self)
        c.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
        c.setFilterMode(Qt.MatchFlag.MatchContains)
        return c

    # ---- moving between books -----------------------------------------
    def _book_id(self):
        return self.book_ids[self.index]

    def _show_book(self, index):
        self.index = index
        book_id = self._book_id()
        if book_id not in self.original:
            self.original[book_id] = load_book(self.db, book_id, self.genre_field)
        data = self.edited.get(book_id) or self.original[book_id]
        self._fill(data)
        n = len(self.book_ids)
        self.heading.setText('<b>Edit details · {}</b>'.format(html.escape(data['title'] or 'Untitled')))
        self.position.setText(f'Book {index + 1} of {n}' if n > 1 else '')
        self.prev_button.setVisible(n > 1)
        self.next_button.setVisible(n > 1)
        self.prev_button.setEnabled(index > 0)
        self.next_button.setEnabled(index < n - 1)
        self.apply_all.setVisible(n > 1)
        self.apply_all.setText(f'Add these genres and tags to all {n}')
        self.status.setText('Changes are kept as you move between books, and saved together.' if n > 1 else '')
        self._load_cover(book_id)

    def _fill(self, d):
        self.title.setText(d['title'])
        self.authors.set_values(d['authors'])
        self.series.setText(d['series'])
        self.series_index.setValue(float(d['series_index'] or 1))
        pd = d['pubdate']
        if pd is None or pd.year <= UNKNOWN_YEAR:
            self.pubdate.setDate(self.pubdate.minimumDate())
        else:
            self.pubdate.setDate(QDate(pd.year, pd.month, pd.day))
        self.rating.set_value(d['rating'])
        if self.genre_field:
            self.genres.set_values(d[self.genre_field])
        self.tags.set_values(d['tags'])
        text = d['comments'] or ''
        if '<' in text:
            self.comments.setHtml(text)
        else:
            self.comments.setPlainText(text)
        self.comments.document().setModified(False)
        self._shown_comments = d['comments']

    def _collect(self):
        book_id = self._book_id()
        base = self.edited.get(book_id) or self.original[book_id]
        d = dict(base)
        d['title'] = self.title.text().strip() or base['title']
        d['authors'] = self.authors.values() or base['authors']
        d['series'] = self.series.text().strip()
        d['series_index'] = self.series_index.value()
        if base['series_index'] is not None and abs(float(base['series_index']) - d['series_index']) < 0.05:
            d['series_index'] = base['series_index']
        qd = self.pubdate.date()
        if qd == self.pubdate.minimumDate():
            d['pubdate'] = base['pubdate']
        else:
            old = base['pubdate']
            if old is None or (old.year, old.month, old.day) != (qd.year(), qd.month(), qd.day()):
                d['pubdate'] = datetime(qd.year(), qd.month(), qd.day(), 12, tzinfo=timezone.utc)
        d['rating'] = self.rating.value()
        if (base['rating'] or None) == d['rating']:
            d['rating'] = base['rating']
        if self.genre_field:
            d[self.genre_field] = self.genres.values()
        if self.genre_field != 'tags':
            d['tags'] = self.tags.values()
        if self.comments.document().isModified():
            paras = [p.strip() for p in self.comments.toPlainText().split('\n\n') if p.strip()]
            d['comments'] = ''.join('<p>{}</p>'.format(html.escape(p).replace('\n', '<br>')) for p in paras)
        return d

    def _remember(self):
        book_id = self._book_id()
        d = self._collect()
        if changes(self.original[book_id], d):
            self.edited[book_id] = d
        else:
            self.edited.pop(book_id, None)

    def _go(self, step):
        self._remember()
        self._show_book(max(0, min(len(self.book_ids) - 1, self.index + step)))

    def _load_cover(self, book_id):
        img = None
        try:
            img = self.db.cover(book_id, as_image=True)
        except Exception:
            pass
        if img is None or img.isNull():
            self.cover.setPixmap(QPixmap())
            self.cover.setText('No cover')
            return
        pm = QPixmap.fromImage(img).scaled(self.cover.size(), Qt.AspectRatioMode.KeepAspectRatio,
                                           Qt.TransformationMode.SmoothTransformation)
        self.cover.setPixmap(pm)

    # ---- saving -------------------------------------------------------
    def pending(self):
        self._remember()
        return {bid: changes(self.original[bid], d) for bid, d in self.edited.items()}

    def _apply_all(self):
        genres = self.genres.values() if self.genre_field else []
        tags = self.tags.values() if self.genre_field != 'tags' else []
        self._remember()
        # Fold the additions into every book's pending edits so Save writes them once.
        for bid in self.book_ids:
            if bid not in self.original:
                self.original[bid] = load_book(self.db, bid, self.genre_field)
            d = dict(self.edited.get(bid) or self.original[bid])
            if self.genre_field:
                d[self.genre_field] = merge(d[self.genre_field], genres)
            if self.genre_field != 'tags':
                d['tags'] = merge(d['tags'], tags)
            if changes(self.original[bid], d):
                self.edited[bid] = d
        self.status.setText(f'Added to all {len(self.book_ids)} books. Click Save to keep it.')

    def save(self):
        saved = []
        for bid, changed in self.pending().items():
            if changed and save_book(self.db, bid, changed):
                saved.append(bid)
        return saved

    def accept(self):
        self.saved_ids = self.save()
        super().accept()

    def reject(self):
        if any(self.pending().values()):
            answer = QMessageBox.question(self, 'Discard changes?', 'You have unsaved changes. Close without saving?')
            if answer != QMessageBox.StandardButton.Yes:
                return
        self.saved_ids = []
        super().reject()

