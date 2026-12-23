import json

from .. import _aquacrop_rs
from ._locked import Locked

# The keyword arguments AquaCrop-OSPy 3.1.0's Crop applies (entities/crop.py); it drops
# any other keyword without a word, and so does this class.
ALLOWED_KEYS = frozenset(
    {
        "fshape_b",
        "PctZmin",
        "fshape_ex",
        "ETadj",
        "ET0dorm",
        "Aer",
        "LagAer",
        "beta",
        "a_Tr",
        "GermThr",
        "CCmin",
        "MaxFlowPct",
        "HIini",
        "bsted",
        "bface",
        "Name",
        "CropType",
        "PlantMethod",
        "CalendarType",
        "SwitchGDD",
        "SwitchGDDType",
        "planting_date",
        "harvest_date",
        "Emergence",
        "MaxRooting",
        "Senescence",
        "Maturity",
        "HIstart",
        "Flowering",
        "YldForm",
        "YldWC",
        "GDDmethod",
        "Tbase",
        "Tupp",
        "PolHeatStress",
        "Tmax_up",
        "Tmax_lo",
        "PolColdStress",
        "Tmin_up",
        "Tmin_lo",
        "TrColdStress",
        "GDD_up",
        "GDD_lo",
        "Zmin",
        "Zmax",
        "fshape_r",
        "SxTopQ",
        "SxBotQ",
        "SeedSize",
        "PlantPop",
        "CCx",
        "CDC",
        "CGC",
        "Kcb",
        "fage",
        "WP",
        "WPy",
        "fsink",
        "HI0",
        "dHI_pre",
        "a_HI",
        "b_HI",
        "dHI0",
        "Determinant",
        "exc",
        "p_up1",
        "p_up2",
        "p_up3",
        "p_up4",
        "p_lo1",
        "p_lo2",
        "p_lo3",
        "p_lo4",
        "fshape_w1",
        "fshape_w2",
        "fshape_w3",
        "fshape_w4",
        "CGC_CD",
        "CDC_CD",
        "EmergenceCD",
        "MaxRootingCD",
        "SenescenceCD",
        "MaturityCD",
        "HIstartCD",
        "FloweringCD",
        "YldFormCD",
        "PlantTrigger",
        "PlantTempThr",
        "PlantTWindow",
        "PlantRainThr",
        "PlantRainWindow",
        "PlantSMThr",
        "PlantMaxDelay",
    }
)


def preset(name):
    """A built-in crop's parameters, or None for an unknown name."""
    text = _aquacrop_rs.crop_preset(name)
    return None if text is None else json.loads(text)


class Crop(Locked):
    """AquaCrop-OSPy's ``Crop``: a built-in crop (or ``"custom"``) with parameter overrides.

    The preset's parameters and the overrides can be read as attributes. The constant
    defaults AquaCrop-OSPy sets before the preset (``fshape_b``, ``PctZmin`` and the like)
    and the derived ``CC0``, ``SxTop``, ``SxBot``, ``p_up``, ``p_lo`` and ``fshape_w`` are
    computed on the Rust side and cannot be read here yet.
    """

    def __init__(self, c_name, planting_date, harvest_date=None, **kwargs):
        params = {} if c_name == "custom" else preset(c_name)
        if params is None:
            raise AssertionError(
                "Crop name not defined in crop_params dictionary, if defining a custom crop "
                "please use crop name 'custom'. Otherwise use one of the pre-defined crops: "
                f"{_aquacrop_rs.crop_names()}"
            )
        overrides = {k: v for k, v in kwargs.items() if k in ALLOWED_KEYS}
        self.__dict__.update(params)
        self.Name = c_name
        self.planting_date = planting_date
        self.harvest_date = harvest_date
        self.__dict__.update(overrides)
        self._c_name = c_name
        self._overrides = overrides
        self._lock()

    def _spec(self):
        return {
            "name": self._c_name,
            "planting_date": self.planting_date,
            "harvest_date": self.harvest_date,
            "params": dict(self._overrides),
        }
