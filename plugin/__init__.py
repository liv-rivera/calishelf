"""CaliShelf: a modern light and dark look for calibre's desktop app.

License: GPL v3 (calibre plugins run inside calibre, which is GPL v3).
"""

from calibre.customize import InterfaceActionBase


class CaliShelfPlugin(InterfaceActionBase):
    name = 'CaliShelf'
    description = 'A modern light and dark look for calibre, with a cleaner layout.'
    supported_platforms = ['windows', 'osx', 'linux']
    author = 'Liv Rivera'
    version = (0, 2, 0)
    minimum_calibre_version = (7, 0, 0)

    actual_plugin = 'calibre_plugins.calishelf.ui:CaliShelfAction'

    def is_customizable(self):
        return True

    def config_widget(self):
        from calibre_plugins.calishelf.config import ConfigWidget
        return ConfigWidget()

    def save_settings(self, config_widget):
        config_widget.save_settings()
        action = self.actual_plugin_
        if action is not None:
            action.apply_settings()
