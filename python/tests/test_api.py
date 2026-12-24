"""AquaCrop-OSPy's names, defaults, errors and step-by-step running, checked against
AquaCrop-OSPy 3.1.0 itself where it is installed."""

import filecmp
import subprocess
import sys
import warnings

import numpy as np
import pandas as pd
import pytest
from compare import bit_identical, close, frame_problems

import aquacrop_rs
from aquacrop_rs.utils import get_filepath, list_data, prepare_weather

START, END = "1979/10/01", "1980/05/30"


def quick_start(mod, weather, end=END, **kw):
    return mod.AquaCropModel(
        START,
        end,
        weather,
        mod.Soil("SandyLoam"),
        mod.Crop("Wheat", planting_date="10/01"),
        mod.InitialWaterContent(value=["FC"]),
        **kw,
    )


@pytest.fixture(scope="module")
def ospy_mod():
    return pytest.importorskip("aquacrop")


def test_same_top_level_names(ospy_mod):
    import aquacrop.utils

    names = {"AquaCropModel", "Soil", "Crop", "InitialWaterContent", "IrrigationManagement"}
    names |= {"FieldMngt", "GroundWater", "CO2"}
    for n in names:
        assert hasattr(ospy_mod, n) and hasattr(aquacrop_rs, n), n
    for n in ("prepare_weather", "get_filepath"):
        assert hasattr(aquacrop.utils, n) and hasattr(aquacrop_rs.utils, n), n
    assert hasattr(ospy_mod, "utils") and hasattr(aquacrop_rs, "utils")


def test_prepare_weather_and_files_match(ospy_mod):
    from aquacrop.utils import get_filepath as ospy_path
    from aquacrop.utils import prepare_weather as ospy_prepare

    for f in list_data():
        assert filecmp.cmp(get_filepath(f), ospy_path(f), shallow=False), f
    for f in ("tunis_climate.txt", "hyderabad_climate.txt"):
        pd.testing.assert_frame_equal(prepare_weather(get_filepath(f)), ospy_prepare(ospy_path(f)))


def test_crop_params_match(ospy_mod):
    from aquacrop.entities.crops.crop_params import crop_params as want

    from aquacrop_rs.entities.crops.crop_params import crop_params as got

    assert sorted(got) == sorted(want)
    for crop, params in want.items():
        assert sorted(got[crop]) == sorted(params), crop
        for k, v in params.items():
            g = got[crop][k]
            assert type(g) is type(v) and g == v, (crop, k, g, v)


def public(obj):
    return {k: v for k, v in vars(obj).items() if not k.startswith("_")}


@pytest.mark.parametrize("method", range(6))
def test_irrigation_defaults_match(ospy_mod, method):
    got = public(aquacrop_rs.IrrigationManagement(method, MaxIrr=30, unknown=1))
    want = public(ospy_mod.IrrigationManagement(method, MaxIrr=30, unknown=1))
    assert sorted(got) == sorted(want)
    for k, v in want.items():
        if isinstance(v, pd.DataFrame):
            assert list(got[k].columns) == list(v.columns) and len(got[k]) == len(v)
        else:
            assert np.array_equal(got[k], v) and type(got[k]) is type(v), k


def test_other_entity_defaults_match(ospy_mod):
    pairs = [
        (aquacrop_rs.FieldMngt(z_bund=0.2), ospy_mod.FieldMngt(z_bund=0.2)),
        (aquacrop_rs.GroundWater(), ospy_mod.GroundWater()),
        (aquacrop_rs.InitialWaterContent(), ospy_mod.InitialWaterContent()),
    ]
    for got, want in pairs:
        assert public(got) == public(want)
    got, want = public(aquacrop_rs.CO2()), public(ospy_mod.CO2())
    for k in ("ref_concentration", "current_concentration", "constant_conc"):
        assert got[k] == want[k]


def test_errors_match(ospy_mod, tunis):
    for mod in (aquacrop_rs, ospy_mod):
        with pytest.raises(ValueError, match="sim_start_time format"):
            quick_start(mod, tunis).sim_start_time = "1979-10-01"
        with pytest.raises(ValueError, match="Error in weather_df format"):
            quick_start(mod, tunis.drop(columns="Precipitation"))
        with pytest.raises(AssertionError):
            mod.Crop("NoSuchCrop", planting_date="10/01")
        with pytest.raises(AssertionError):
            mod.Soil("NoSuchSoil")
        with pytest.raises(ValueError, match="without running the model"):
            quick_start(mod, tunis).get_water_flux()
        with pytest.raises(ValueError, match="last date of climate data"):
            quick_start(mod, tunis.iloc[:100]).run_model(till_termination=True)
        with pytest.raises(ValueError, match="num_steps must be"):
            quick_start(mod, tunis).run_model(num_steps=0)


@pytest.mark.parametrize("flag", ["off_season=0", "off_season=None", "constant_conc=1"])
def test_flags_read_as_aquacrop_ospy_reads_them(ospy_mod, tunis, flag):
    # AquaCrop-OSPy tests `constant_conc is True` and `off_season is False`, so 1 is not
    # True there and 0 or None is not False. Two seasons, so that the off season counts.
    def kw(mod):
        if flag == "constant_conc=1":
            return {"co2_concentration": mod.CO2(constant_conc=1, current_concentration=600.0)}
        return {"off_season": 0 if flag == "off_season=0" else None}

    got, want = (
        quick_start(aquacrop_rs, tunis, end="1981/05/30", **kw(aquacrop_rs)),
        quick_start(ospy_mod, tunis, end="1981/05/30", **kw(ospy_mod)),
    )
    for m in (got, want):
        m.run_model(till_termination=True)
    for name in ("get_water_flux", "get_simulation_results"):
        assert not frame_problems(name, getattr(got, name)(), getattr(want, name)())


@pytest.mark.parametrize(
    "case", ["tile_drainage=1", "adj_rew=True", "mulch_pct=True", "MaxIrr=True"]
)
def test_int_and_bool_inputs_run_as_in_aquacrop_ospy(ospy_mod, tunis, case):
    # AquaCrop-OSPy takes 1 for a flag and True for a number; the crate's JSON input does not.
    def build(mod):
        soil, kw = {}, {}
        if case == "tile_drainage=1":
            soil = {"tile_drainage": 1, "drain_depth": 0.5}
        elif case == "adj_rew=True":
            soil = {"adj_rew": True}
        elif case == "mulch_pct=True":
            kw["field_management"] = mod.FieldMngt(mulches=True, mulch_pct=True)
        else:
            kw["irrigation_management"] = mod.IrrigationManagement(1, MaxIrr=True)
        return mod.AquaCropModel(
            START,
            END,
            tunis,
            mod.Soil("SandyLoam", **soil),
            mod.Crop("Wheat", planting_date="10/01"),
            mod.InitialWaterContent(value=["SAT"]),
            **kw,
        )

    got, want = build(aquacrop_rs), build(ospy_mod)
    for m in (got, want):
        m.run_model(till_termination=True)
    for name in ("get_water_flux", "get_simulation_results"):
        assert not frame_problems(name, getattr(got, name)(), getattr(want, name)())


def test_step_by_step_matches(ospy_mod, tunis):
    got, want = quick_start(aquacrop_rs, tunis), quick_start(ospy_mod, tunis)
    for m in (got, want):
        m.run_model(num_steps=40)
    g, w = got.get_water_flux(), want.get_water_flux()
    assert isinstance(g, np.ndarray) and isinstance(w, np.ndarray)
    assert g.shape == w.shape and g.dtype == w.dtype and close(g, w).all()
    assert got.get_simulation_results() is False and want.get_simulation_results() is False
    assert got.get_additional_information()["has_model_finished"] is False
    for m in (got, want):
        m.run_model(till_termination=True, initialize_model=False)
    assert got.get_additional_information()["has_model_finished"] is True
    for name in (
        "get_water_flux",
        "get_water_storage",
        "get_crop_growth",
        "get_simulation_results",
    ):
        assert not frame_problems(name, getattr(got, name)(), getattr(want, name)())


def test_process_outputs_matches(ospy_mod, tunis):
    got, want = quick_start(aquacrop_rs, tunis), quick_start(ospy_mod, tunis)
    for m in (got, want):
        m.run_model(num_steps=50, process_outputs=True)
    for name in ("get_water_flux", "get_water_storage", "get_crop_growth"):
        assert not frame_problems(name, getattr(got, name)(), getattr(want, name)())
    assert got.get_simulation_results() is False and want.get_simulation_results() is False
    # AquaCrop-OSPy cannot go on once its outputs are DataFrames; aquacrop_rs can.
    with pytest.raises(ValueError):
        want.run_model(num_steps=1, initialize_model=False)
    got.run_model(till_termination=True, initialize_model=False)
    assert got.get_additional_information()["has_model_finished"] is True


def test_stepped_run_equals_whole_run(tunis):
    whole = quick_start(aquacrop_rs, tunis)
    whole.run_model(till_termination=True)
    stepped = quick_start(aquacrop_rs, tunis)
    stepped.run_model(num_steps=1)
    while not stepped.get_additional_information()["has_model_finished"]:
        stepped.run_model(num_steps=37, initialize_model=False)
    for name in (
        "get_water_flux",
        "get_water_storage",
        "get_crop_growth",
        "get_simulation_results",
    ):
        pd.testing.assert_frame_equal(
            getattr(stepped, name)(), getattr(whole, name)(), check_exact=True
        )


def test_crop_and_soil_refuse_later_changes():
    crop = aquacrop_rs.Crop("Wheat", planting_date="10/01", CCx=0.9, NotAKey=1)
    assert crop.CCx == 0.9 and crop.WP == 15 and not hasattr(crop, "NotAKey")
    with pytest.raises(NotImplementedError, match="not built yet"):
        crop.CCx = 0.8
    soil = aquacrop_rs.Soil("SandyLoam")
    with pytest.raises(NotImplementedError, match="not built yet"):
        soil.cn = 50


# Runs in a new interpreter where `import pandas` fails, as on a machine without it.
NO_PANDAS = """
import sys
sys.modules["pandas"] = None
import numpy as np
import aquacrop_rs as a
w = dict(np.load(sys.argv[1]))
try:
    a.utils.prepare_weather(a.utils.get_filepath("tunis_climate.txt"))
    sys.exit("prepare_weather ran without pandas")
except ImportError:
    pass
m = a.AquaCropModel("1979/10/01", "1980/05/30", w, a.Soil("SandyLoam"),
                    a.Crop("Wheat", planting_date="10/01"), a.InitialWaterContent(value=["FC"]),
                    irrigation_management=a.IrrigationManagement(3))
m.run_model(till_termination=True)
fs = m.get_simulation_results()
fs["Harvest Date (YYYY/MM/DD)"] = [str(d) for d in fs["Harvest Date (YYYY/MM/DD)"]]
np.savez(sys.argv[2], **m.get_water_flux(), **fs)
"""


def test_without_pandas(tunis, tmp_path):
    weather, out = tmp_path / "weather.npz", tmp_path / "out.npz"
    np.savez(weather, **{c: tunis[c].to_numpy() for c in tunis.columns})
    run = subprocess.run(
        [sys.executable, "-c", NO_PANDAS, str(weather), str(out)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert run.returncode == 0, run.stderr
    got = dict(np.load(out))
    want = quick_start(
        aquacrop_rs, tunis, irrigation_management=aquacrop_rs.IrrigationManagement(3)
    )
    want.run_model(till_termination=True)
    flux = want.get_water_flux()
    assert bit_identical(pd.DataFrame({c: got[c] for c in flux.columns}), flux)
    fs = want.get_simulation_results()
    fs = fs.assign(**{"Harvest Date (YYYY/MM/DD)": fs.iloc[:, 2].dt.strftime("%Y-%m-%d")})
    assert bit_identical(pd.DataFrame({c: got[c] for c in fs.columns}), fs)


def test_season_values_keep_their_bits():
    # The crate's Cassava FreshYield is a NaN with the sign bit set. From the second row on,
    # pandas 2.3.3's row by row assignment wrote the plain NaN in its place.
    from aquacrop_rs._output import final_stats

    neg_nan = np.array([0xFFF8000000000000], dtype=np.uint64).view(np.float64)[0]
    row = ("Cassava", "1982-04-26", 114, 0.5, neg_nan, -0.0, 7.0)
    fs = final_stats([(0, *row), (1, *row)], START)
    columns = ["Dry yield (tonne/ha)", "Fresh yield (tonne/ha)", "Yield potential (tonne/ha)"]
    bits = [fs[c].to_numpy().view(np.uint64).tolist() for c in columns]
    assert bits == [[int(np.float64(v).view(np.uint64))] * 2 for v in (0.5, neg_nan, -0.0)]
    assert fs["Seasonal irrigation (mm)"].tolist() == [7.0, 7.0]


def test_weather_as_a_dict_of_arrays(tunis):
    want = quick_start(aquacrop_rs, tunis)
    want.run_model(till_termination=True)
    arrays = {c: tunis[c].to_numpy() for c in tunis.columns}
    got = quick_start(aquacrop_rs, arrays)
    got.run_model(till_termination=True)
    assert not frame_problems("crop_growth", got.get_crop_growth(), want.get_crop_growth())


def test_weather_and_water_table_refused(tunis):
    day = tunis.index[tunis["Date"] == pd.Timestamp("1979-10-15")][0]
    with pytest.raises(ValueError, match="one weather row per day"):
        quick_start(aquacrop_rs, tunis.drop(index=day)).run_model(till_termination=True)
    missing = tunis.copy()
    missing.loc[day, "MaxTemp"] = np.nan
    with pytest.raises(ValueError, match="missing"):
        quick_start(aquacrop_rs, missing).run_model(till_termination=True)
    # Outside the simulated period a missing value is never read, as in AquaCrop-OSPy.
    missing.loc[day, "MaxTemp"] = 20.0
    missing.loc[0, "MaxTemp"] = np.nan
    quick_start(aquacrop_rs, missing).run_model(till_termination=True)
    wt = aquacrop_rs.GroundWater(water_table="yes", dates=["1979/10/01"], values=[2.0])
    with pytest.raises(ValueError, match='"Y" or "N"'):
        quick_start(aquacrop_rs, tunis, groundwater=wt).run_model(till_termination=True)


def test_inputs_are_not_changed_by_a_run(tunis):
    schedule = pd.DataFrame({"Date": pd.to_datetime(["1979-11-15"]), "Depth": [25.0]})
    irr = aquacrop_rs.IrrigationManagement(3, Schedule=schedule)
    m = quick_start(aquacrop_rs, tunis, irrigation_management=irr)
    m.run_model(till_termination=True)
    assert irr.Schedule is schedule and isinstance(irr.SMT, np.ndarray)
    assert m.get_simulation_results()["Seasonal irrigation (mm)"].iloc[0] == 25.0
    m.run_model(till_termination=True)
    assert m.get_simulation_results()["Seasonal irrigation (mm)"].iloc[0] == 25.0


def test_execution_time_is_reported(tunis):
    m = quick_start(aquacrop_rs, tunis)
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        m.run_model(till_termination=True)
    info = m.get_additional_information()
    assert info["has_model_finished"] is True and info["execution_time"] >= 0
