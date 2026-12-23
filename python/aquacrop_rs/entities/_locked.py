class Locked:
    """Refuses attribute changes once ``__init__`` has finished.

    AquaCrop-OSPy's Soil and Crop let a script change any attribute before the run, and
    the change takes effect. Here the Rust side rebuilds the soil and crop from the
    constructor arguments, so a later change would be ignored without a word; it is refused
    instead until passing such changes through is built.
    """

    _locked = False

    def _lock(self):
        object.__setattr__(self, "_locked", True)

    def __setattr__(self, name, value):
        if self._locked and not name.startswith("_"):
            kind = type(self).__name__
            raise NotImplementedError(
                f"setting {kind}.{name} after construction is not built yet in aquacrop_rs; "
                f"pass it to {kind}(...) instead"
            )
        object.__setattr__(self, name, value)
