"""The repository's 74 reference scenarios (scripts/golden.py), built as AquaCrop-OSPy
objects from either module, so the same lines set up AquaCrop-OSPy and aquacrop_rs."""

import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "scripts"))
import golden

sys.path.pop(0)


def all_scenarios():
    """(name, scenario) for every reference scenario, as plain JSON values."""
    return [(name, json.loads(json.dumps(s))) for name, s in golden.scenarios()]


def weather_frame(d):
    return golden.py_weather(d)


def build(mod, s, weather=None):
    """An AquaCropModel of module ``mod`` (aquacrop or aquacrop_rs) for scenario ``s``,
    written the way an AquaCrop-OSPy script writes it."""
    soil_d = s["soil"]
    soil = mod.Soil(
        soil_d["soil_type"],
        **{k: v for k, v in soil_d.items() if k not in ("soil_type", "layers")},
    )
    for layer in soil_d.get("layers", []):
        pen = layer.get("penetrability", 100)
        if "sand" in layer:
            soil.add_layer_from_texture(
                layer["thickness"], layer["sand"], layer["clay"], layer["organic_matter"], pen
            )
        else:
            soil.add_layer(
                layer["thickness"],
                layer["th_wp"],
                layer["th_fc"],
                layer["th_s"],
                layer["ksat"],
                pen,
            )
    c = s["crop"]
    crop = mod.Crop(
        c["name"],
        planting_date=c["planting_date"],
        harvest_date=c.get("harvest_date"),
        **c.get("params", {}),
    )
    iwc = s.get("initial_water_content")
    iwc = mod.InitialWaterContent(**iwc) if iwc else mod.InitialWaterContent()
    irr = None
    if s.get("irrigation"):
        d = dict(s["irrigation"])
        method = d.pop("irrigation_method", 0)
        if "Schedule" in d:
            events = d.pop("Schedule")
            d["Schedule"] = pd.DataFrame(
                {
                    "Date": pd.to_datetime([e["date"] for e in events]),
                    "Depth": [e["depth"] for e in events],
                }
            )
        irr = mod.IrrigationManagement(irrigation_method=method, **d)
    field = mod.FieldMngt(**s["field_management"]) if s.get("field_management") else None
    fallow = (
        mod.FieldMngt(**s["fallow_field_management"]) if s.get("fallow_field_management") else None
    )
    gw = None
    if s.get("groundwater"):
        g = s["groundwater"]
        gw = mod.GroundWater(
            water_table="Y" if g.get("water_table") else "N",
            method=g.get("method", "Constant"),
            dates=[x.replace("-", "/") for x in g.get("dates", [])],
            values=g.get("values", []),
        )
    co2 = None
    if s.get("co2"):
        d = s["co2"]
        keys = ("ref_concentration", "current_concentration", "constant_conc", "scenario")
        kw = {k: v for k, v in d.items() if k in keys}
        if d.get("co2_data"):
            kw["co2_data"] = pd.DataFrame(d["co2_data"], columns=["year", "ppm"])
        co2 = mod.CO2(**kw)
    return mod.AquaCropModel(
        sim_start_time=s["sim_start"].replace("-", "/"),
        sim_end_time=s["sim_end"].replace("-", "/"),
        weather_df=weather_frame(s["weather"]) if weather is None else weather,
        soil=soil,
        crop=crop,
        initial_water_content=iwc,
        irrigation_management=irr,
        field_management=field,
        fallow_field_management=fallow,
        groundwater=gw,
        co2_concentration=co2,
        off_season=s.get("off_season", False),
    )


def outputs(model):
    """The four results of a finished run, by name."""
    return {
        "water_flux": model.get_water_flux(),
        "water_storage": model.get_water_storage(),
        "crop_growth": model.get_crop_growth(),
        "final_stats": model.get_simulation_results(),
    }
