"""Settings for CaliShelf, stored in calibre's config folder."""

from qt.core import QCheckBox, QComboBox, QFormLayout, QLabel, QVBoxLayout, QWidget

from calibre.utils.config import JSONConfig

from calibre_plugins.calishelf.theme import ACCENTS, DENSITIES

prefs = JSONConfig('plugins/CaliShelf')
prefs.defaults['enabled'] = True
prefs.defaults['mode'] = 'system'
prefs.defaults['accent'] = 'Indigo'
prefs.defaults['density'] = 'comfortable'
prefs.defaults['modern_style'] = True
prefs.defaults['modern_font'] = True
prefs.defaults['genre_move_offered'] = False

MODE_LABELS = (('system', 'Match my computer'), ('light', 'Light'), ('dark', 'Dark'))


class ConfigWidget(QWidget):

    def __init__(self):
        super().__init__()
        outer = QVBoxLayout(self)
        self.enabled = QCheckBox('Use the CaliShelf look')
        self.enabled.setChecked(prefs['enabled'])
        outer.addWidget(self.enabled)

        form = QFormLayout()
        outer.addLayout(form)

        self.mode = QComboBox()
        for key, label in MODE_LABELS:
            self.mode.addItem(label, key)
        self.mode.setCurrentIndex(max(0, self.mode.findData(prefs['mode'])))
        form.addRow('Appearance:', self.mode)

        self.accent = QComboBox()
        for name in ACCENTS:
            self.accent.addItem(name, name)
        self.accent.setCurrentIndex(max(0, self.accent.findData(prefs['accent'])))
        form.addRow('Accent color:', self.accent)

        self.density = QComboBox()
        for name in DENSITIES:
            self.density.addItem(name.capitalize(), name)
        self.density.setCurrentIndex(max(0, self.density.findData(prefs['density'])))
        form.addRow('Spacing:', self.density)

        self.modern_style = QCheckBox('Rounded, modern toolbar, buttons and fields')
        self.modern_style.setChecked(prefs['modern_style'])
        form.addRow('', self.modern_style)

        self.modern_font = QCheckBox('Use a modern interface font when one is installed (Inter first)')
        self.modern_font.setChecked(prefs['modern_font'])
        form.addRow('', self.modern_font)

        note = QLabel('Tip: the Light/Dark button on the toolbar switches modes without opening this window.')
        note.setWordWrap(True)
        outer.addWidget(note)
        outer.addStretch(1)

    def save_settings(self):
        prefs['enabled'] = self.enabled.isChecked()
        prefs['mode'] = self.mode.currentData()
        prefs['accent'] = self.accent.currentData()
        prefs['density'] = self.density.currentData()
        prefs['modern_style'] = self.modern_style.isChecked()
        prefs['modern_font'] = self.modern_font.isChecked()
