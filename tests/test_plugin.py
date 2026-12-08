import pytest
from PyQt6.QtCore import QtMsgType, qInstallMessageHandler
from PyQt6.QtGui import QPalette
from PyQt6.QtWidgets import (QComboBox, QLineEdit, QMainWindow, QMenu, QPushButton, QTabBar,
                             QToolBar, QTreeView)

from calibre_plugins.calishelf import theme
from calibre_plugins.calishelf.config import ConfigWidget, prefs


def luminance(hex_color):
    def ch(c):
        c = c / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a, b):
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize('mode', ['light', 'dark'])
@pytest.mark.parametrize('accent', list(theme.ACCENTS))
def test_colors_are_readable(mode, accent):
    t = theme.tokens(mode, accent)
    for bg in ('bg', 'surface', 'field', 'sidebar', 'hover'):
        assert contrast(t['text'], t[bg]) >= 4.5, bg
        assert contrast(t['muted'], t[bg]) >= 4.5, ('muted on', bg)
    assert contrast(t['on_accent'], t['accent']) >= 4.5
    assert contrast(t['text'], t['accent_soft']) >= 4.5


@pytest.mark.parametrize('mode', ['light', 'dark'])
@pytest.mark.parametrize('density', list(theme.DENSITIES))
def test_stylesheet_parses_without_warnings(app, mode, density):
    warnings = []
    def handler(kind, ctx, msg):
        if 'stylesheet' in msg.lower() or 'style sheet' in msg.lower():
            warnings.append(msg)
    old = qInstallMessageHandler(handler)
    try:
        w = QMainWindow()
        tb = QToolBar(); tb.addAction('Add books'); w.addToolBar(tb)
        for cls in (QLineEdit, QComboBox, QPushButton, QTabBar, QTreeView, QMenu):
            cls(w)
        app.setStyleSheet(theme.build_stylesheet(theme.tokens(mode), density))
        w.show(); app.processEvents(); w.close()
    finally:
        app.setStyleSheet('')
        qInstallMessageHandler(old)
    assert not warnings


def test_apply_and_restore(app):
    prefs.clear()
    before = QPalette(app.palette()).color(QPalette.ColorRole.Window).name()
    tm = theme.ThemeManager(app, prefs)
    prefs['mode'] = 'dark'
    tm.apply()
    assert app.palette().color(QPalette.ColorRole.Window).name().upper() == theme.DARK['bg']
    assert 'QToolBar' in app.styleSheet()
    assert tm.current_mode() == 'dark'
    prefs['mode'] = 'light'
    tm.apply()
    assert app.palette().color(QPalette.ColorRole.Window).name().upper() == theme.LIGHT['bg']
    prefs['enabled'] = False
    tm.apply()
    assert app.palette().color(QPalette.ColorRole.Window).name() == before
    assert app.styleSheet() == ''
    prefs.clear()


def test_modern_style_off_keeps_stylesheet(app):
    prefs.clear()
    prefs['modern_style'] = False
    prefs['mode'] = 'dark'
    tm = theme.ThemeManager(app, prefs)
    tm.apply()
    assert app.styleSheet() == ''
    tm.restore(); prefs.clear()


def test_toolbar_button_toggles(app):
    from calibre_plugins.calishelf.ui import CaliShelfAction
    from calibre.customize import InterfaceActionBase
    prefs.clear()
    gui = QMainWindow()
    base = InterfaceActionBase()
    action = CaliShelfAction(gui, base)
    action.initialization_complete()
    start = action.theme.current_mode()
    action.qaction.trigger()
    assert action.theme.current_mode() != start
    assert prefs['mode'] == action.theme.current_mode()
    action.qaction.trigger()
    assert action.theme.current_mode() == start
    action.mode_actions['dark'].trigger()
    assert prefs['mode'] == 'dark' and action.mode_actions['dark'].isChecked()
    assert not action.mode_actions['light'].isChecked()
    action.show_configuration()
    assert base.configured
    action.theme.restore(); prefs.clear()


def test_settings_widget_saves(app):
    prefs.clear()
    w = ConfigWidget()
    w.mode.setCurrentIndex(w.mode.findData('dark'))
    w.accent.setCurrentIndex(w.accent.findData('Teal'))
    w.density.setCurrentIndex(w.density.findData('compact'))
    w.modern_font.setChecked(False)
    w.save_settings()
    assert (prefs['mode'], prefs['accent'], prefs['density'], prefs['modern_font']) == ('dark', 'Teal', 'compact', False)
    prefs.clear()
