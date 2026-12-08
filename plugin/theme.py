"""Colors, palette and stylesheet for CaliShelf.

Everything visual lives here so the rest of the plugin only has to ask for
"light", "dark" or "system" and an accent name.
"""

from qt.core import QColor, QFont, QFontDatabase, QPalette, Qt, QTimer

LIGHT = {
    'bg': '#F7F6F3', 'surface': '#FFFFFF', 'sidebar': '#F0EEE9', 'field': '#FFFFFF',
    'border': '#E2DFD8', 'text': '#1C1B19', 'muted': '#5C5852', 'hover': '#EFEDE8',
    'on_accent': '#FFFFFF', 'link': '#2D3FB8', 'star': '#B7791F',
}
DARK = {
    'bg': '#131416', 'surface': '#1B1C20', 'sidebar': '#17181B', 'field': '#24262B',
    'border': '#2D2F35', 'text': '#ECEBE8', 'muted': '#A6A49F', 'hover': '#2A2C32',
    'on_accent': '#10132B', 'link': '#B4BDFF', 'star': '#F2B94B',
}
# name: (accent on light, accent on dark, soft fill on light, soft fill on dark)
ACCENTS = {
    'Indigo': ('#3B4FD8', '#8E9BFF', '#E7EAFC', '#272C4D'),
    'Teal': ('#1F7A70', '#5CC8B8', '#DDF1EE', '#1D3A37'),
    'Plum': ('#8A3F7A', '#E29AD3', '#F5E4F1', '#3D2438'),
    'Amber': ('#9A5B00', '#F2B94B', '#FBEBD0', '#3E2F14'),
}
MODES = ('system', 'light', 'dark')
DENSITIES = {'comfortable': (8, 12), 'compact': (4, 8)}  # (vertical, horizontal) padding
PREFERRED_FONTS = ('Inter', 'Segoe UI Variable', 'SF Pro Text', 'Cantarell')


def tokens(mode, accent='Indigo'):
    """Return the color tokens for a resolved mode ('light' or 'dark')."""
    dark = mode == 'dark'
    t = dict(DARK if dark else LIGHT)
    acc = ACCENTS.get(accent) or ACCENTS['Indigo']
    t['accent'] = acc[1] if dark else acc[0]
    t['accent_soft'] = acc[3] if dark else acc[2]
    t['dark'] = dark
    return t


def system_is_dark(app):
    hints = app.styleHints()
    scheme = getattr(hints, 'colorScheme', None)
    if scheme is not None:
        value = scheme()
        if value == Qt.ColorScheme.Dark:
            return True
        if value == Qt.ColorScheme.Light:
            return False
    return app.palette().color(QPalette.ColorRole.Window).lightness() < 128


def resolve_mode(pref, app):
    if pref in ('light', 'dark'):
        return pref
    return 'dark' if system_is_dark(app) else 'light'


def build_palette(t):
    p = QPalette()
    R = QPalette.ColorRole
    G = QPalette.ColorGroup
    roles = {
        R.Window: t['bg'], R.WindowText: t['text'], R.Base: t['field'],
        R.AlternateBase: t['sidebar'], R.ToolTipBase: t['surface'], R.ToolTipText: t['text'],
        R.PlaceholderText: t['muted'], R.Text: t['text'], R.Button: t['surface'],
        R.ButtonText: t['text'], R.BrightText: '#FFFFFF', R.Light: t['surface'],
        R.Midlight: t['hover'], R.Mid: t['border'], R.Dark: t['border'], R.Shadow: '#000000',
        R.Highlight: t['accent'], R.HighlightedText: t['on_accent'],
        R.Link: t['link'], R.LinkVisited: t['link'],
    }
    for group in (G.Active, G.Inactive):
        for role, color in roles.items():
            p.setColor(group, role, QColor(color))
    for role, color in roles.items():
        p.setColor(G.Disabled, role, QColor(color))
    for role in (R.WindowText, R.Text, R.ButtonText):
        p.setColor(G.Disabled, role, QColor(t['muted']))
    p.setColor(G.Inactive, R.Highlight, QColor(t['accent_soft']))
    p.setColor(G.Inactive, R.HighlightedText, QColor(t['text']))
    return p


def build_stylesheet(t, density='comfortable'):
    v, h = DENSITIES.get(density, DENSITIES['comfortable'])
    return f'''
QToolBar {{ background: {t['surface']}; border: none; border-bottom: 1px solid {t['border']}; padding: {v // 2}px {h}px; spacing: 4px; }}
QToolBar::separator {{ background: {t['border']}; width: 1px; margin: 8px 6px; }}
QToolBar QToolButton {{ background: transparent; color: {t['text']}; border: none; border-radius: 10px; padding: {v}px {h}px; }}
QToolBar QToolButton:hover {{ background: {t['hover']}; }}
QToolBar QToolButton:pressed, QToolBar QToolButton:checked {{ background: {t['accent_soft']}; }}
QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox, QDateTimeEdit, QTextEdit, QPlainTextEdit {{ background: {t['field']}; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 8px; padding: {max(v - 3, 2)}px {h - 4}px; selection-background-color: {t['accent']}; selection-color: {t['on_accent']}; }}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QDateTimeEdit:focus, QTextEdit:focus, QPlainTextEdit:focus {{ border: 1px solid {t['accent']}; }}
QComboBox::drop-down {{ border: none; width: 22px; }}
QAbstractItemView {{ border: none; gridline-color: {t['hover']}; selection-background-color: {t['accent_soft']}; selection-color: {t['text']}; outline: 0; }}
QPushButton {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 8px; padding: {max(v - 2, 3)}px {h + 2}px; }}
QPushButton:hover {{ background: {t['hover']}; }}
QPushButton:default {{ background: {t['accent']}; color: {t['on_accent']}; border-color: {t['accent']}; }}
QPushButton:disabled {{ color: {t['muted']}; }}
QMenu {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 10px; padding: 6px; }}
QMenu::item {{ padding: 7px 28px 7px 12px; border-radius: 6px; }}
QMenu::item:selected {{ background: {t['hover']}; }}
QMenu::separator {{ height: 1px; background: {t['border']}; margin: 4px 8px; }}
QToolTip {{ background: {t['surface']}; color: {t['text']}; border: 1px solid {t['border']}; border-radius: 6px; padding: 4px 8px; }}
QTabBar::tab {{ background: transparent; color: {t['muted']}; padding: {v}px {h + 4}px; border: none; border-bottom: 2px solid transparent; }}
QTabBar::tab:selected {{ color: {t['text']}; border-bottom: 2px solid {t['accent']}; }}
QSplitter::handle {{ background: {t['border']}; }}
QSplitter::handle:horizontal {{ width: 1px; }}
QSplitter::handle:vertical {{ height: 1px; }}
QScrollBar:vertical {{ background: transparent; width: 12px; margin: 0; }}
QScrollBar:horizontal {{ background: transparent; height: 12px; margin: 0; }}
QScrollBar::handle {{ background: {t['border']}; border-radius: 5px; min-height: 32px; min-width: 32px; margin: 2px; }}
QScrollBar::handle:hover {{ background: {t['muted']}; }}
QScrollBar::add-line, QScrollBar::sub-line, QScrollBar::add-page, QScrollBar::sub-page {{ background: none; border: none; width: 0; height: 0; }}
#calishelf_chips {{ background: {t['field']}; border: 1px solid {t['border']}; border-radius: 8px; padding: 3px; }}
#calishelf_chips QLineEdit {{ border: none; background: transparent; padding: 3px 4px; }}
#calishelf_chip {{ background: {t['hover']}; color: {t['text']}; border: none; border-radius: 12px; padding: 4px 10px; }}
#calishelf_chip:hover {{ background: {t['border']}; }}
#calishelf_genres {{ background: {t['surface']}; border: 1px solid {t['border']}; border-radius: 12px; padding: 8px; }}
#calishelf_genres #calishelf_chip {{ background: {t['accent_soft']}; }}
#calishelf_star {{ background: transparent; border: none; color: {t['star']}; font-size: 20px; padding: 0 1px; }}
#calishelf_cover {{ background: {t['hover']}; border-radius: 8px; color: {t['muted']}; }}
#calishelf_heading {{ font-size: 16px; }}
#calishelf_hint {{ color: {t['muted']}; }}
QHeaderView::section {{ background: {t['surface']}; color: {t['muted']}; border: none; border-bottom: 1px solid {t['border']}; padding: {v // 2 + 2}px {h - 4}px; }}
'''.strip()


def pick_font(base_font):
    families = set(QFontDatabase.families())
    for name in PREFERRED_FONTS:
        if name in families:
            f = QFont(base_font)
            f.setFamily(name)
            return f
    return None


class ThemeManager:
    """Applies the theme to the running application and can undo it."""

    def __init__(self, app, prefs):
        self.app = app
        self.prefs = prefs
        self.original = None
        self.applied_mode = None
        self._watching = False

    def _remember_original(self):
        if self.original is None:
            self.original = (QPalette(self.app.palette()), self.app.styleSheet(), QFont(self.app.font()))

    def current_mode(self):
        if self.applied_mode:
            return self.applied_mode
        return resolve_mode(self.prefs['mode'], self.app)

    def apply(self):
        if not self.prefs['enabled']:
            self.restore()
            return
        self._remember_original()
        mode = self._resolve(self.prefs['mode'])
        t = tokens(mode, self.prefs['accent'])
        self.app.setPalette(build_palette(t))
        self.app.setStyleSheet(build_stylesheet(t, self.prefs['density']) if self.prefs['modern_style'] else self.original[1])
        font = pick_font(self.original[2]) if self.prefs['modern_font'] else None
        self.app.setFont(font or self.original[2])
        self.applied_mode = mode
        self._watch_system()

    def _resolve(self, pref):
        if pref in ('light', 'dark'):
            return pref
        scheme = getattr(self.app.styleHints(), 'colorScheme', None)
        if scheme is not None and scheme() in (Qt.ColorScheme.Dark, Qt.ColorScheme.Light):
            return 'dark' if scheme() == Qt.ColorScheme.Dark else 'light'
        # Unknown system scheme: judge by the palette calibre had before we changed it.
        return 'dark' if self.original[0].color(QPalette.ColorRole.Window).lightness() < 128 else 'light'

    def _watch_system(self):
        if self._watching:
            return
        signal = getattr(self.app.styleHints(), 'colorSchemeChanged', None)
        if signal is not None:
            signal.connect(self._on_system_change)
            self._watching = True

    def _on_system_change(self, *args):
        if self.prefs['enabled'] and self.prefs['mode'] == 'system':
            # Let calibre finish its own palette update first, then re-apply ours.
            QTimer.singleShot(50, self.apply)

    def restore(self):
        if self.original is not None:
            palette, sheet, font = self.original
            self.app.setPalette(palette)
            self.app.setStyleSheet(sheet)
            self.app.setFont(font)
        self.applied_mode = None
