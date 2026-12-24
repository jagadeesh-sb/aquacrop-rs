from .. import _aquacrop_rs
from ._locked import Locked

NO_VALUE = -999

# Soil(...)'s keyword arguments and defaults, as in AquaCrop-OSPy 3.1.0 (entities/soil.py).
DEFAULTS = {
    "dz": [0.1] * 12,
    "adj_rew": 1,
    "rew": 9.0,
    "calc_cn": 0,
    "cn": 61.0,
    "z_res": NO_VALUE,
    "evap_z_surf": 0.04,
    "evap_z_min": 0.15,
    "evap_z_max": 0.30,
    "kex": 1.1,
    "f_evap": 4,
    "f_wrel_exp": 0.4,
    "fwcc": 50,
    "z_cn": 0.3,
    "z_germ": 0.3,
    "adj_cn": 1,
    "fshape_cr": 16,
    "z_top": 0.1,
    "tile_drainage": False,
    "drain_depth": None,
    "drain_target": None,
    "drain_coeff": 1.0,
}


class Soil(Locked):
    """AquaCrop-OSPy's ``Soil``: a built-in soil type or ``"custom"``, plus added layers.

    The profile is built on the Rust side when the model runs, from these arguments.
    Reading any attribute but ``Name`` (the arguments, ``soil.profile`` and the other
    derived attributes) is not built yet.
    """

    def __init__(
        self,
        soil_type,
        dz=DEFAULTS["dz"],
        adj_rew=1,
        rew=9.0,
        calc_cn=0,
        cn=61.0,
        z_res=NO_VALUE,
        evap_z_surf=0.04,
        evap_z_min=0.15,
        evap_z_max=0.30,
        kex=1.1,
        f_evap=4,
        f_wrel_exp=0.4,
        fwcc=50,
        z_cn=0.3,
        z_germ=0.3,
        adj_cn=1,
        fshape_cr=16,
        z_top=0.1,
        tile_drainage=False,
        drain_depth=None,
        drain_target=None,
        drain_coeff=1.0,
    ):
        args = dict(locals())
        if soil_type not in _aquacrop_rs.soil_types():
            print("wrong soil type")
            raise AssertionError(f"unknown soil type {soil_type!r}")
        self.Name = soil_type
        self._args = {k: args[k] for k in DEFAULTS}
        self._args["dz"] = list(dz)
        self._layers = []
        self._lock()

    def add_layer(self, thickness, thWP, thFC, thS, Ksat, penetrability):
        self._layers.append(
            {
                "thickness": thickness,
                "th_wp": thWP,
                "th_fc": thFC,
                "th_s": thS,
                "ksat": Ksat,
                "penetrability": penetrability,
            }
        )

    def add_layer_from_texture(self, thickness, Sand, Clay, OrgMat, penetrability):
        self._layers.append(
            {
                "thickness": thickness,
                "sand": Sand,
                "clay": Clay,
                "organic_matter": OrgMat,
                "penetrability": penetrability,
            }
        )

    def _spec(self):
        flags_and_lists = ("dz", "tile_drainage")
        args = {k: _number(v) for k, v in self._args.items() if k not in flags_and_lists}
        args["dz"] = [float(d) for d in self._args["dz"]]
        # AquaCrop-OSPy tests the flag by truth value, so 1 turns tile drainage on.
        args["tile_drainage"] = bool(self._args["tile_drainage"])
        layers = [{k: float(v) for k, v in layer.items()} for layer in self._layers]
        return {"soil_type": self.Name, **args, "layers": layers}


def _number(v):
    # The crate's input wants numbers where AquaCrop-OSPy also takes True or False (adj_rew
    # and the other 0/1 switches), which compare there as 1 and 0.
    return None if v is None else float(v)
