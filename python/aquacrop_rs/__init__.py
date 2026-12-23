"""AquaCrop-OSPy 3.1.0's Python names on top of aquacrop-rs, the Rust port of the model.

A script written for AquaCrop-OSPy runs after changing ``import aquacrop`` to
``import aquacrop_rs as aquacrop`` (and ``from aquacrop...`` to ``from aquacrop_rs...``),
for the classes and methods listed in this package's README.
"""

from . import _aquacrop_rs, utils
from .core import AquaCropModel
from .entities.co2 import CO2
from .entities.crop import Crop
from .entities.fieldManagement import FieldMngt
from .entities.groundWater import GroundWater
from .entities.inititalWaterContent import InitialWaterContent
from .entities.irrigationManagement import IrrigationManagement
from .entities.soil import Soil

__version__ = _aquacrop_rs.__version__
UPSTREAM_VERSION = _aquacrop_rs.UPSTREAM_VERSION

__all__ = [
    "CO2",
    "AquaCropModel",
    "Crop",
    "FieldMngt",
    "GroundWater",
    "InitialWaterContent",
    "IrrigationManagement",
    "Soil",
    "utils",
]
