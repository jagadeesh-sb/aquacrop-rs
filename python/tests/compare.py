"""The comparisons the tests make. Each returns a list of problems, empty when they agree.

Against AquaCrop-OSPy the standard is the repository's own (tests/golden.rs,
docs/validation.md): a value passes when |a - b| <= 1e-9 + 1e-9 * |b|, NaN equals NaN.
One step stricter than tests/golden.rs: an infinity matches only the same infinity.
Against the Rust crate's own results the standard is bit for bit.
"""

import numpy as np
import pandas as pd

RTOL = 1e-9
ATOL = 1e-9


def close(a, b):
    a = np.asarray(a, dtype=np.float64)
    b = np.asarray(b, dtype=np.float64)
    both_nan = np.isnan(a) & np.isnan(b)
    # The tolerance only for finite pairs: with b infinite it is infinite too, and any a
    # would pass. An infinity has to be the same infinity (a == b).
    finite = np.isfinite(a) & np.isfinite(b)
    with np.errstate(invalid="ignore"):
        near = finite & (np.abs(a - b) <= ATOL + RTOL * np.abs(b))
    return (a == b) | both_nan | near


# Where the Rust crate's message is not AquaCrop-OSPy's: Rust prints the float 3390.0 as
# "3390". The message comes from src/init.rs, outside the Python package.
KNOWN_MESSAGES = {
    "preset_WheatLongGDD": (
        "not enough growing degree days in simulation (379.60999999999996) "
        "to reach maturity (3390)"
    ),
}


def error_problems(name, got, want):
    """The same exception type as AquaCrop-OSPy, and the same message unless it is listed
    in KNOWN_MESSAGES."""
    if got is None:
        return [f"{name}: runs, AquaCrop-OSPy raises {type(want).__name__}: {want}"]
    if type(got) is not type(want):
        return [f"{name}: raises {type(got).__name__}, AquaCrop-OSPy {type(want).__name__}"]
    expected = KNOWN_MESSAGES.get(name, str(want))
    if str(got) != expected:
        return [f"{name}: message {str(got)!r}, expected {expected!r}"]
    return []


def frame_problems(name, got, want):
    """Same columns, dtypes, index and row count; float values within the tolerance and
    every other value equal."""
    if not isinstance(got, pd.DataFrame):
        return [f"{name}: got {type(got).__name__}, expected DataFrame"]
    problems = []
    if list(got.columns) != list(want.columns):
        return [f"{name}: columns {list(got.columns)}, expected {list(want.columns)}"]
    if not got.index.equals(want.index) or type(got.index) is not type(want.index):
        problems.append(f"{name}: index {got.index!r}, expected {want.index!r}")
    for col in want.columns:
        g, w = got[col], want[col]
        if g.dtype != w.dtype:
            problems.append(f"{name}.{col}: dtype {g.dtype}, expected {w.dtype}")
            continue
        if len(g) != len(w):
            problems.append(f"{name}.{col}: {len(g)} rows, expected {len(w)}")
            continue
        # Season numbers, crop names, harvest dates and steps must be equal, as in the Rust
        # test; float columns (daily values, yields, irrigation) within the tolerance.
        if g.dtype.kind != "f":
            if not g.equals(w):
                problems.append(f"{name}.{col}: {g.tolist()} != {w.tolist()}")
            continue
        ok = close(g.to_numpy(), w.to_numpy())
        if not ok.all():
            day = int(np.argmax(~ok))
            problems.append(
                f"{name}.{col}: {int((~ok).sum())} values differ, first at row {day}: "
                f"{g.iloc[day]!r} != {w.iloc[day]!r}"
            )
    return problems


def bit_identical(got, want):
    """True when every value of every column has the same bits (NaN matches NaN)."""
    for col in want.columns:
        g, w = got[col].to_numpy(), want[col].to_numpy()
        if g.dtype.kind == "f":
            if not (np.isnan(g) == np.isnan(w)).all():
                return False
            keep = ~np.isnan(w)
            if not (g[keep].view(np.uint64) == w[keep].view(np.uint64)).all():
                return False
        elif not np.array_equal(g, w):
            return False
    return True


def bits_problems(name, values, reference):
    """``values`` (2-D, days by columns) against ``reference`` (one list per column of the
    64-bit patterns of the floats), bit for bit, NaN payloads included."""
    ref = np.array(reference, dtype=np.uint64).T
    got = np.ascontiguousarray(values, dtype=np.float64).view(np.uint64)
    if got.shape != ref.shape:
        return [f"{name}: shape {got.shape}, Rust {ref.shape}"]
    same = got == ref
    if same.all():
        return []
    r, c = np.argwhere(~same)[0]
    as_float = ref.view(np.float64)
    return [
        (
            f"{name}: {int((~same).sum())} values differ, first at day {r} column {c}: "
            f"{values[r, c]!r} != {as_float[r, c]!r}"
        )
    ]
