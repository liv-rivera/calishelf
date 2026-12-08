class InterfaceActionBase:
    actual_plugin_ = None
    def do_user_config(self, parent=None):
        self.configured = True
