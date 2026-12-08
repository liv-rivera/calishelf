import os, sys, types, importlib.util
HERE = os.path.dirname(__file__)
ROOT = os.path.dirname(HERE)
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
sys.path.insert(0, os.path.join(HERE, 'stubs'))
# Make the plugin folder importable the way calibre does: calibre_plugins.calishelf
pkg = types.ModuleType('calibre_plugins'); pkg.__path__ = []
sys.modules['calibre_plugins'] = pkg
spec = importlib.util.spec_from_file_location(
    'calibre_plugins.calishelf', os.path.join(ROOT, 'plugin', '__init__.py'),
    submodule_search_locations=[os.path.join(ROOT, 'plugin')])
mod = importlib.util.module_from_spec(spec)
sys.modules['calibre_plugins.calishelf'] = mod
spec.loader.exec_module(mod)

import pytest
from PyQt6.QtWidgets import QApplication

@pytest.fixture(scope='session')
def app():
    return QApplication.instance() or QApplication([])
