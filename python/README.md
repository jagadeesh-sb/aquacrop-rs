# aquacrop-rs for Python

A Python package with AquaCrop-OSPy 3.1.0's names on top of aquacrop-rs, the Rust port of
the AquaCrop crop-water productivity model. `AquaCropModel`, `Soil`, `Crop`,
`InitialWaterContent`, `IrrigationManagement`, `FieldMngt`, `GroundWater`, `CO2`,
`prepare_weather` and `get_filepath` keep AquaCrop-OSPy's argument names and defaults, and
the results come back as pandas DataFrames with AquaCrop-OSPy's columns and dtypes, so an
AquaCrop-OSPy script runs after changing its import. "Not built yet" below lists what is
missing.

The PyPI name is `aquacrop-rs` and the import name is `aquacrop_rs`. (`aquacrop` on PyPI is
AquaCrop-OSPy itself.)

This is not an official implementation of FAO AquaCrop, and neither is AquaCrop-OSPy.

## Install

```bash
python -m pip install aquacrop-rs
```

Wheels are built for Linux x86_64, macOS (arm64 and x86_64) and Windows x64; elsewhere pip
builds from the source release, which needs Rust. The package declares Python 3.9 or newer;
the tests run on 3.12 only.

To build the wheel from the repository instead, you need Rust (1.85 or newer), Python with
pip and maturin:

```bash
cd python
python -m pip install maturin
python -m maturin build --release --out dist
python -m pip install aquacrop-rs --no-index --find-links dist
python -m pip install numpy pandas
```

CI (the `python` job in `.github/workflows/ci.yml`) builds a Linux wheel on CPython 3.12 and
runs the tests against it; the Windows x64 wheel was tested by hand on CPython 3.12. The
macOS wheels are built by the release workflow and only imported there.

numpy is required. pandas is optional: without it, pass the weather as a dict of numpy
arrays under the five column names (Date as datetime64). The daily tables then come back as
dicts of numpy arrays and `final_stats` as a dict of lists, and `prepare_weather` raises
ImportError.

## AquaCrop-OSPy and aquacrop_rs side by side

```python
# AquaCrop-OSPy                                   # aquacrop_rs
from aquacrop import (AquaCropModel, Crop,        from aquacrop_rs import (AquaCropModel, Crop,
    InitialWaterContent, Soil)                        InitialWaterContent, Soil)
from aquacrop.utils import (get_filepath,         from aquacrop_rs.utils import (get_filepath,
    prepare_weather)                                  prepare_weather)

weather = prepare_weather(                        weather = prepare_weather(
    get_filepath("tunis_climate.txt"))                get_filepath("tunis_climate.txt"))
model = AquaCropModel(                            model = AquaCropModel(
    sim_start_time="1979/10/01",                      sim_start_time="1979/10/01",
    sim_end_time="1985/05/30",                        sim_end_time="1985/05/30",
    weather_df=weather,                               weather_df=weather,
    soil=Soil("SandyLoam"),                           soil=Soil("SandyLoam"),
    crop=Crop("Wheat", planting_date="10/01"),        crop=Crop("Wheat", planting_date="10/01"),
    initial_water_content=InitialWaterContent(        initial_water_content=InitialWaterContent(
        value=["FC"]))                                    value=["FC"]))
model.run_model(till_termination=True)            model.run_model(till_termination=True)
stats = model.get_simulation_results()            stats = model.get_simulation_results()
```

The right-hand column is the left-hand column with the module name changed.
`import aquacrop_rs as aquacrop` also works for scripts that use `aquacrop.AquaCropModel`.

## What is built

- `AquaCropModel` with all twelve arguments of AquaCrop-OSPy 3.1.0 (dates as "YYYY/MM/DD",
  the weather DataFrame, the entity objects, `off_season`), and AquaCrop-OSPy's checks on
  the date format and the weather columns.
- `run_model(num_steps, till_termination, initialize_model, process_outputs)`, including
  step-by-step runs that continue with `initialize_model=False`.
- `get_simulation_results`, `get_water_flux`, `get_water_storage`, `get_crop_growth` and
  `get_additional_information`, and `model._outputs` with the same four tables. Before a
  run has finished the daily tables are float64 arrays and `get_simulation_results` returns
  False, as in AquaCrop-OSPy.
- `Soil(soil_type, ...)` with every keyword argument, `add_layer` and
  `add_layer_from_texture`.
- `Crop(c_name, planting_date, harvest_date, **kwargs)` with AquaCrop-OSPy's list of
  accepted keywords (others are dropped, as there). The preset's parameters and the
  overrides can be read as attributes.
- `InitialWaterContent`, `IrrigationManagement` (all six methods, a schedule as a DataFrame
  of Date and Depth), `FieldMngt`, `GroundWater` and `CO2` (built-in SSP scenarios, a
  constant concentration or your own series), with AquaCrop-OSPy's defaults.
- `aquacrop_rs.utils.prepare_weather`, `get_filepath` and `list_data`, with AquaCrop-OSPy's
  twelve weather files (`tunis_climate.txt`, `hyderabad_climate.txt`, `champion_climate.txt`,
  `brussels_climate.txt` and eight more) bundled unchanged.
- `aquacrop_rs.entities.crops.crop_params.crop_params`, and the modules `aquacrop_rs.core`
  and `aquacrop_rs.entities.<module>` named as AquaCrop-OSPy names them.
- Errors as AquaCrop-OSPy raises them where its own checks stop a run: AssertionError for
  an unknown crop or soil and for "crop will take longer than 1 year to mature", ValueError
  for bad dates and weather that does not cover the period. Other input errors from the
  Rust side are ValueError.

## Not built yet

- Reading a `Soil`'s attributes other than `Name`: its constructor arguments (`soil.rew`,
  `soil.cn`, `soil.dz`, ...), `soil.profile`, `soil.zSoil`, `soil.nComp` and the soil
  properties a built-in soil type sets. On `Crop`, the constants AquaCrop-OSPy sets before
  the preset (`fshape_b`, `PctZmin`, `CCx` for `"custom"`, ...) and the derived `CC0`,
  `SxTop`, `SxBot`, `p_up`, `p_lo` and `fshape_w`.
- Changing a `Soil` or `Crop` attribute after construction. It raises NotImplementedError
  instead of being ignored; pass the value to the constructor. (The other entity objects
  are read when the model runs, so changing them before `run_model` works.)
- `Soil.calculate_soil_hydraulic_properties`, `fill_nan`, `add_capillary_rise_params` and
  `create_df`; `Crop.calculate_additional_params`.
- `CO2.co2_data` for the built-in series (it holds only a series you pass) and
  `co2_data_processed`.
- The model's internal state: `_clock_struct`, `_param_struct`, `_init_cond`, `_weather`.
- `aquacrop.utils.prepare_lars_weather`, `select_lars_wdf` and `get_data`, the LARS-WG
  `.dat` files, the `cmip6_woolpit` folder and the FAO comparison outputs in
  AquaCrop-OSPy's data folder.
- The modules under `aquacrop.solution`, `aquacrop.initialize`, `aquacrop.timestep` and the
  entity structures (`ClockStruct`, `ParamStruct`, `InitialCondition`, `Output`).
- Wheels for Linux and macOS, and for Python versions other than 3.12 (none built here).

## Where it differs from AquaCrop-OSPy

- The four weather columns are read by name. AquaCrop-OSPy reads them by position (the first
  four columns), so a weather table with its columns in another order gives different
  results there.
- The weather must hold exactly one row per day from the start to the end date. AquaCrop-OSPy
  reads the rows in order whatever their dates; here a gap or a repeated day raises
  ValueError. Missing values in the simulated period also raise ValueError.
- The input objects are not changed by a run. AquaCrop-OSPy turns
  `IrrigationManagement.Schedule` and `SMT` into numpy arrays while it initialises.
- A run can go on after `run_model(num_steps=..., process_outputs=True)`; AquaCrop-OSPy
  raises ValueError on the next day once its outputs are DataFrames.
- `GroundWater(water_table=...)` other than "Y" or "N" raises ValueError when the model runs.
- `Crop("Wheat", ..., Name="MyWheat")` runs and reports "MyWheat" as the crop type.
  AquaCrop-OSPy raises AssertionError ("Crop name not defined in crop_params dictionary")
  when it builds the fallow-period crop from `crop.Name`.
- One error message differs: "not enough growing degree days ... to reach maturity (3390)"
  where AquaCrop-OSPy prints "(3390.0)".
- The Rust port's own differences apply (see `docs/differences.md`), for example a soil too
  shallow for the roots, where AquaCrop-OSPy loops forever, is an error.

## Tests

`python -m pytest tests` (from `python/`) compares the package with AquaCrop-OSPy 3.1.0 and
with the Rust crate. See `docs/python.md` for what the tests do and what they found.

## Licence

Apache-2.0, as AquaCrop-OSPy. See NOTICE for what comes from AquaCrop-OSPy.
