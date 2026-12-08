from PyQt6.QtGui import QAction

class InterfaceAction:
    def __init__(self, gui, base_plugin):
        self.gui = gui
        self.interface_action_base_plugin = base_plugin
        self.qaction = QAction(self.action_spec[0], gui)
        self.genesis()
    def create_menu_action(self, menu, unique_name, text, icon=None, shortcut=None,
                           description=None, triggered=None, shortcut_name=None, persist_shortcut=False):
        ac = menu.addAction(text)
        if triggered is not None:
            ac.triggered.connect(triggered)
        return ac
