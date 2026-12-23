# The Python package

`python/` holds a Python package, `aquacrop-rs` on PyPI (not published yet) and
`aquacrop_rs` when imported. It keeps AquaCrop-OSPy 3.1.0's class, method and argument
names, so an AquaCrop-OSPy script runs after changing its import. Under the names it calls
this crate through PyO3; the daily water balance and crop growth are this crate's code,
not a Python copy of it.

[../python/README.md](../python/README.md) has the install steps, a side-by-side example,
the list of what is built and what is not built yet, and the places where the package
differs from AquaCrop-OSPy. This page covers how it is put together and how it is checked.

## How it is put together

| Part | Where | What it does |
|---|---|---|
| Bindings crate | `python/Cargo.toml`, `python/src/` | A PyO3 extension module, `aquacrop_rs._aquacrop_rs`, with a `Simulation` class (new, step, run to the end, results) and the crop and soil tables. It is its own Cargo workspace and depends on this crate by path. |
| Python layer | `python/aquacrop_rs/` | AquaCrop-OSPy's classes. They hold the arguments, turn them into the crate's JSON input (`docs/inputs.md`) and turn the crate's results back into AquaCrop-OSPy's DataFrames. |
| Weather files | `python/aquacrop_rs/data/` | AquaCrop-OSPy 3.1.0's twelve weather files, unchanged, for `get_filepath`. |
| Reference runner | `python/tests/reference/` | A small program that runs an input through this crate's own `aquacrop::run` and prints every float as its 64 bits, for the tests. |

The weather goes to the crate as four float64 numpy arrays, not as JSON. The GIL is
released while the model runs.

## How it is checked

`python -m pytest python/tests` runs three kinds of test. The comparisons use the 74
scenarios that `scripts/golden.py` writes for the crate's own golden test, built the way an
AquaCrop-OSPy script builds them, once with `aquacrop` and once with `aquacrop_rs`.

1. **Against AquaCrop-OSPy 3.1.0** (`test_against_aquacrop.py`). Every column of the four
   result tables is compared, with the standard of `tests/golden.rs`: float columns within
   |a - b| <= 1e-9 + 1e-9 |b|, NaN only where AquaCrop-OSPy has NaN, an infinity only
   where it has the same infinity, other columns exactly equal, and the same column
   names, index and dtypes. (Five scenarios have an infinite FreshYield there.) Where AquaCrop-OSPy raises,
   `aquacrop_rs` must raise the same exception type with the same message, except for one
   message listed in `python/tests/compare.py` (below).
2. **Against this crate** (`test_against_rust.py`). The same input goes to the reference
   runner, and every value `aquacrop_rs` returns must have the same 64 bits as the crate's.
   This checks that the Python layer passes values through unchanged.
3. **The Python API** (`test_api.py`): names, defaults, errors, the bundled weather files
   (byte for byte against AquaCrop-OSPy's), `prepare_weather`, step-by-step runs, runs
   without pandas, and the input checks listed in the package README.

`test_planted_faults.py` shows that each comparison can fail: a value just outside the
tolerance, a changed dtype, column, index or row count, a season row off by one ulp, a NaN
in place of infinity, a finite value in place of infinity, a wrong exception type or message, and a real run with the wheat preset's CCx raised by one part in a
million, which no longer matches AquaCrop-OSPy.

AquaCrop-OSPy is slow, so its results are cached in `python/.ospy-cache/`, keyed by a hash
of the scenario and the installed versions. Deleting the folder makes the tests run it
again.

### Results

Run on 24 December 2026 on Windows 11 (Intel Core i7-13620H), Python 3.12.10, AquaCrop-OSPy
3.1.0, numpy 2.5.4, pandas 3.0.6. The comparison with AquaCrop-OSPy printed:

```
74 scenarios compared with AquaCrop-OSPy:
   55 bit-identical
    8 fails as AquaCrop-OSPy does
    1 runs; AquaCrop-OSPy fails with ValueError
   10 within 1e-9
```

- 55 scenarios give the same bits as AquaCrop-OSPy in every column.
- 10 differ in some float values, all within the tolerance above.
- 8 stop with the same exception type as AquaCrop-OSPy (all AssertionError). 7 have the
  same message. For `preset_WheatLongGDD` the message ends "to reach maturity (3390)"
  where AquaCrop-OSPy's ends "(3390.0)": the Rust crate prints the float without its ".0".
  That message is written in `src/init.rs` and `src/timestep.rs`, outside the package.
- 1, `preset_AlfalfaGDD`, runs in `aquacrop_rs`, while AquaCrop-OSPy 3.1.0 raises
  `ValueError: assignment destination is read-only` on this machine.

Against this crate, the test printed:

```
74 scenarios compared with the Rust crate:
   66 same bits as the Rust crate
    8 same error as the Rust crate
```

The whole suite, planted faults included, gave "194 passed", both with the development
install and with the built wheel installed in a fresh venv (run from the repository root, so
that the installed package is the one imported).

The same suite with pandas 2.3.3 (and the same other versions, AquaCrop-OSPy run afresh)
also gave "194 passed". There `preset_AlfalfaGDD` runs in AquaCrop-OSPy as well, and the
count is 56 bit-identical, 8 failing as AquaCrop-OSPy does and 10 within 1e-9.

The `python` job in `.github/workflows/ci.yml` runs the same tests on Linux. It has not run
yet, so there are no Linux results here.

## Speed

A quick check, not a benchmark: one shared laptop (Intel Core i7-13620H, Windows 11),
24 December 2026, the wheel built from this tree in a fresh venv with Python 3.12.10,
numpy 2.5.4 and pandas 3.0.6, five fresh processes for each figure. The season is
AquaCrop-OSPy's quick start: wheat at Tunis, 1979/10/01 to 1980/05/30.

```
python/.venv-wheel/Scripts/python.exe python/bench_import.py --runs 5
```

Median seconds, second run of the script:

| | aquacrop_rs | AquaCrop-OSPy 3.1.0 |
|---|---:|---:|
| `import` in a new process | 0.83 | 0.87 |
| One season, model built and run, results as DataFrames | 0.0077 | 0.41 |
| Whole process for one season (start, import, weather, run) | 0.97 | 1.44 |

Most of the import time of both is numpy and pandas: `python -X importtime -c "import
aquacrop_rs"` put pandas at about 0.7 s of 0.9 s. The first run of the script, straight
after the wheel was installed, gave a median import of 3.12 s for aquacrop_rs and a season
of 0.028 s; the second run is the one in the table. Figures worth quoting need a quiet
machine and more runs. `docs/performance.md` has the measured comparison of the Rust crate
itself.
