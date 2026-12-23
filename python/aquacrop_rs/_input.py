"""AquaCrop-OSPy-style objects to the Rust crate's input: JSON for the settings, four
float64 arrays for the weather."""

import json

import numpy as np

from ._dates import sim_date

WEATHER_COLUMNS = ("MinTemp", "MaxTemp", "Precipitation", "ReferenceET")


def _json_default(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, np.generic):
        return o.item()
    raise TypeError(f"{type(o).__name__} is not a supported input value")


def config_json(model):
    """Everything but the weather, as the Rust crate's ModelInput JSON."""
    doc = {
        "sim_start": sim_date(model.sim_start_time).isoformat(),
        "sim_end": sim_date(model.sim_end_time).isoformat(),
        "soil": model.soil._spec(),
        "crop": model.crop._spec(),
        "initial_water_content": model.initial_water_content._spec(),
        "irrigation": model.irrigation_management._spec(),
        "field_management": model.field_management._spec(),
        "fallow_field_management": model.fallow_field_management._spec(),
        "groundwater": model.groundwater._spec(),
        "co2": model.co2_concentration._spec(),
        # AquaCrop-OSPy tests `sim_off_season is False`, so only False itself skips the
        # off season; 0 or None simulate it there, and so they do here.
        "off_season": model.off_season is not False,
    }
    return json.dumps(doc, default=_json_default)


def weather_arrays(weather_df, sim_start_time, sim_end_time):
    """The weather rows from the start to the end date (read_weather_inputs.py), as the
    first date and four contiguous float64 arrays, plus the row mask used."""
    start = np.datetime64(sim_date(sim_start_time), "D")
    end = np.datetime64(sim_date(sim_end_time), "D")
    dates = np.asarray(weather_df["Date"], dtype="datetime64[D]")
    if dates[0] > start:
        raise ValueError(
            "The first date of the climate data cannot be longer than the start date of the model."
        )
    if dates[-1] < end:
        raise ValueError("The model end date cannot be longer than the last date of climate data.")
    mask = (dates >= start) & (dates <= end)
    kept = dates[mask]
    days = int((end - start) / np.timedelta64(1, "D")) + 1
    # AquaCrop-OSPy reads the rows in order whatever their dates; the Rust side indexes the
    # weather by date, so a gap or a repeated day is refused rather than shifted.
    if len(kept) != days or kept[0] != start or np.any(np.diff(kept) != np.timedelta64(1, "D")):
        raise ValueError(
            "aquacrop_rs needs exactly one weather row per day from the start to the end date"
        )
    arrays = [
        np.ascontiguousarray(np.asarray(weather_df[c])[mask], dtype=np.float64)
        for c in WEATHER_COLUMNS
    ]
    return str(start), arrays, mask
