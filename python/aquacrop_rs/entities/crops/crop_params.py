"""``crop_params``: every built-in crop's parameters, by crop name, as in AquaCrop-OSPy."""

from ... import _aquacrop_rs
from ..crop import preset

crop_params = {name: preset(name) for name in _aquacrop_rs.crop_names()}
