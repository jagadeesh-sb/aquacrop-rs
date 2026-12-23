"""The Rust results as AquaCrop-OSPy's outputs: pandas DataFrames with its column names
and dtypes when pandas is installed, plain dicts of numpy arrays when it is not."""

try:
    import pandas as pd
except ImportError:  # pandas is optional; see the README
    pd = None

import numpy as np

FINAL_STATS_COLUMNS = [
    "Season",
    "crop Type",
    "Harvest Date (YYYY/MM/DD)",
    "Harvest Date (Step)",
    "Dry yield (tonne/ha)",
    "Fresh yield (tonne/ha)",
    "Yield potential (tonne/ha)",
    "Seasonal irrigation (mm)",
]


class Output:
    """``model._outputs``: water_flux, water_storage, crop_growth and final_stats."""

    def __init__(self, water_flux, water_storage, crop_growth, final_stats):
        self.water_flux = water_flux
        self.water_storage = water_storage
        self.crop_growth = crop_growth
        self.final_stats = final_stats


def daily_table(columns, values, as_frame):
    """One daily table. Before the outputs are processed AquaCrop-OSPy holds the bare
    float64 array, and so does this."""
    if not as_frame:
        return values
    if pd is None:
        return {c: values[:, i] for i, c in enumerate(columns)}
    return pd.DataFrame(values, columns=columns)


def _seasonal_irrigation(mm):
    # AquaCrop-OSPy starts each season's irrigation total at the integer 0 and adds an
    # irrigation only when it is positive (max(0, Irr) returns the integer 0 otherwise), so a
    # season without irrigation reports int 0 and the column is int64 when no season has any.
    return 0 if mm == 0 else mm


def final_stats(seasons, sim_start_time):
    """One row per harvested season, built row by row as AquaCrop-OSPy builds it
    (``final_stats.loc[season] = [...]``), so pandas gives the same dtypes."""
    if pd is None:
        out = {c: [] for c in FINAL_STATS_COLUMNS}
        for row in seasons:
            values = list(row)
            values[2] = np.datetime64(values[2])
            values[7] = _seasonal_irrigation(values[7])
            for c, v in zip(FINAL_STATS_COLUMNS, values):
                out[c].append(v)
        return out
    unit = pd.to_datetime(sim_start_time).unit
    df = pd.DataFrame(columns=FINAL_STATS_COLUMNS)
    for season, crop, harvest, step, dry, fresh, pot, irr in seasons:
        df.loc[season] = [
            season,
            crop,
            pd.Timestamp(harvest).as_unit(unit),
            step,
            np.float64(dry),
            np.float64(fresh),
            np.float64(pot),
            _seasonal_irrigation(irr),
        ]
    # The rows set the dtypes; the float columns are then written whole, because pandas 2
    # puts its own NaN in place of the crate's (the sign bit is lost) as rows are added.
    for i in range(4, 8):
        column = FINAL_STATS_COLUMNS[i]
        if len(df) and df[column].dtype == np.float64:
            values = [_seasonal_irrigation(r[i]) if i == 7 else r[i] for r in seasons]
            df[column] = np.array(values, dtype=np.float64)
    return df
