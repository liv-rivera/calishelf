class JSONConfig(dict):
    """Minimal stand-in: a dict with defaults, like calibre's JSONConfig."""
    def __init__(self, name):
        super().__init__()
        self.name = name
        self.defaults = {}
    def __getitem__(self, key):
        return super().__getitem__(key) if key in self else self.defaults[key]
