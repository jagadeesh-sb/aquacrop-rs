"""Planted faults: each comparison the other test files make is shown to fail on a fault
it must catch, and to pass where the stated tolerance allows."""

import numpy as np
import pandas as pd
import pytest
from compare import bit_identical, bits_problems, close, error_problems, frame_problems
from test_against_rust import compare_with_rust


def flux():
    v = np.linspace(0.5, 9.5, 30).reshape(10, 3)
    v[:, 0] = np.arange(10)
    return pd.DataFrame(v, columns=["time_step_counter", "Wr", "z_gw"])


SEASON_COLUMNS = [
    "Season",
    "crop Type",
    "Harvest Date (YYYY/MM/DD)",
    "Harvest Date (Step)",
    "Dry yield (tonne/ha)",
    "Seasonal irrigation (mm)",
]


def seasons(irr=0):
    """Built row by row, as AquaCrop-OSPy builds final_stats."""
    df = pd.DataFrame(columns=SEASON_COLUMNS)
    df.loc[0] = [0, "Wheat", pd.Timestamp("1980-05-31"), 243, np.float64(8.5), irr]
    return df


def test_tolerance_is_the_repositorys():
    b = np.array([1.0, 1000.0, 0.0])
    inside = b + (1e-9 + 1e-9 * np.abs(b)) * 0.99
    outside = b + (1e-9 + 1e-9 * np.abs(b)) * 1.01
    assert close(inside, b).all()
    assert not close(outside, b).any()
    assert close(np.array([np.nan]), np.array([np.nan])).all()
    assert not close(np.array([np.nan]), np.array([0.0])).any()
    # AquaCrop-OSPy's FreshYield is infinite in five scenarios: |a - inf| <= inf must not
    # let a finite value, or the other infinity, through.
    inf = np.array([np.inf, -np.inf])
    assert close(inf, inf).all()
    assert not close(np.array([1e300, np.inf, 0.0]), np.array([np.inf, -np.inf, -np.inf])).any()


@pytest.mark.parametrize(
    "fault",
    ["value", "nan", "finite for infinity", "dtype", "column", "row", "index"],
)
def test_frame_comparison_catches(fault):
    want = flux()
    want.iloc[5, 2] = np.inf
    got = want.copy()
    if fault == "finite for infinity":
        got.iloc[5, 2] = 1e300
    elif fault == "value":
        got.iloc[4, 1] *= 1 + 3e-9
    elif fault == "nan":
        got.iloc[2, 2] = np.nan
    elif fault == "dtype":
        got["time_step_counter"] = got["time_step_counter"].astype(np.int64)
    elif fault == "column":
        got = got.rename(columns={"z_gw": "zgw"})
    elif fault == "row":
        got = got.iloc[:-1]
    elif fault == "index":
        got.index = got.index + 1
    assert frame_problems("water_flux", got, want)
    assert not frame_problems("water_flux", want.copy(), want)


@pytest.mark.parametrize("fault", ["irrigation dtype", "harvest date", "crop", "yield"])
def test_season_comparison_catches(fault):
    want = seasons()
    got = seasons(irr=0.0) if fault == "irrigation dtype" else seasons()
    if fault == "harvest date":
        got.iloc[0, 2] = pd.Timestamp("1980-06-01")
    elif fault == "crop":
        got.iloc[0, 1] = "Maize"
    elif fault == "yield":
        got.iloc[0, 4] = 8.5 * (1 + 1e-8)
    assert frame_problems("final_stats", got, want)
    assert not frame_problems("final_stats", seasons(), want)


def test_bit_checks_catch_one_ulp():
    want = flux()
    got = want.copy()
    got.iloc[3, 1] = np.nextafter(got.iloc[3, 1], np.inf)
    assert not bit_identical(got, want) and bit_identical(want.copy(), want)
    assert not frame_problems("water_flux", got, want)
    ref = [want[c].to_numpy().view(np.uint64).tolist() for c in want.columns]
    assert bits_problems("water_flux", got.to_numpy(), ref)
    assert not bits_problems("water_flux", want.to_numpy(), ref)
    ref[2][0] = int(np.float64(np.nan).view(np.uint64))
    assert bits_problems("water_flux", want.to_numpy(), ref)
    inf = want.copy()
    inf.iloc[0, 2] = np.inf
    nan_ref = [inf[c].to_numpy().view(np.uint64).tolist() for c in inf.columns]
    nan_ref[2][0] = int(np.float64(np.nan).view(np.uint64))
    assert bits_problems("water_flux", inf.to_numpy(), nan_ref)


class Model:
    def __init__(self, fs):
        self.fs = fs

    def get_water_flux(self):
        return flux()

    get_water_storage = get_crop_growth = get_water_flux

    def get_simulation_results(self):
        return self.fs


def test_rust_comparison_catches_a_season():
    f = flux()
    table = {
        "columns": list(f.columns),
        "bits": [f[c].to_numpy().view(np.uint64).tolist() for c in f.columns],
    }
    season = {
        "season": 0,
        "crop_type": "Wheat",
        "harvest_date": "1980-05-31",
        "harvest_step": 243,
        "bits": [int(np.float64(x).view(np.uint64)) for x in (8.5, np.inf, 9.5, 0.0)],
    }
    ref = {t: table for t in ("water_flux", "water_storage", "crop_growth")}
    fs = pd.DataFrame(
        [[0, "Wheat", pd.Timestamp("1980-05-31"), 243, 8.5, np.inf, 9.5, 0]],
        columns=["Season", "crop Type", "Harvest", "Step", "Dry", "Fresh", "Pot", "Irr"],
    )
    assert not compare_with_rust(Model(fs), {**ref, "final_stats": [season]})
    late = {**season, "harvest_date": "1980-06-01"}
    assert compare_with_rust(Model(fs), {**ref, "final_stats": [late]})
    renamed = {**table, "columns": ["time_step_counter", "Wr", "zgw"]}
    assert compare_with_rust(Model(fs), {**ref, "crop_growth": renamed, "final_stats": [season]})
    nan = int(np.float64(np.nan).view(np.uint64))
    for k, v in ((0, np.nextafter(8.5, 9)), (1, None)):
        b = list(season["bits"])
        b[k] = nan if v is None else int(np.float64(v).view(np.uint64))
        assert compare_with_rust(Model(fs), {**ref, "final_stats": [{**season, "bits": b}]})


def test_error_comparison_catches_faults():
    want = AssertionError("crop will take longer than 1 year to mature")
    assert not error_problems("x", AssertionError(str(want)), want)
    assert error_problems("x", None, want)
    assert error_problems("x", ValueError(str(want)), want)
    assert error_problems("x", AssertionError("crop will take longer than 2 years"), want)
    long = AssertionError("not enough growing degree days in simulation (1.5) to reach maturity")
    assert error_problems("preset_WheatLongGDD", AssertionError(str(long)), long)


def test_model_fault_is_caught(ospy):
    """A real run with one crop parameter moved slightly no longer matches AquaCrop-OSPy."""
    from conftest import scenarios
    from scenarios import build, outputs

    import aquacrop_rs
    from aquacrop_rs.entities.crop import preset

    s = scenarios()["tunis_wheat"]
    ccx = preset("Wheat")["CCx"] * (1 + 1e-6)
    s = {**s, "crop": {**s["crop"], "params": {"CCx": ccx}}}
    m = build(aquacrop_rs, s)
    m.run_model(till_termination=True)
    got, want = outputs(m), ospy("tunis_wheat")["outputs"]
    assert any(frame_problems(k, got[k], want[k]) for k in want)
