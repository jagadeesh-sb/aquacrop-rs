"""Shared fixtures: AquaCrop-OSPy 3.1.0's results for the reference scenarios, run once and
kept on disk, and the Rust reference runner.

AquaCrop-OSPy takes minutes for the 74 scenarios, so its results are pickled in
``python/.ospy-cache`` (or AQUACROP_RS_OSPY_CACHE), keyed by the scenario and the versions
of AquaCrop-OSPy, pandas, numpy and Python. Delete the folder to run them again.
"""

import hashlib
import json
import os
import pickle
import platform
import subprocess
import warnings
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

import aquacrop_rs

HERE = Path(__file__).resolve().parent
CACHE = Path(os.environ.get("AQUACROP_RS_OSPY_CACHE", HERE.parent / ".ospy-cache"))


@cache
def scenarios():
    """Name to scenario; needs AquaCrop-OSPy, whose weather files the scenarios read."""
    from scenarios import all_scenarios

    return dict(all_scenarios())


def _versions():
    try:
        ospy = version("aquacrop")
    except PackageNotFoundError:
        ospy = None
    return {
        "aquacrop": ospy,
        "pandas": pd.__version__,
        "numpy": np.__version__,
        "python": platform.python_version(),
        "system": platform.system(),
    }


def _key(name, s):
    text = json.dumps({"scenario": s, "versions": _versions()}, sort_keys=True)
    return f"{name}-{hashlib.sha256(text.encode()).hexdigest()[:16]}.pkl"


def run_ospy(name):
    """AquaCrop-OSPy's four outputs for one scenario, or the exception it raised."""
    import aquacrop
    from scenarios import build, outputs

    s = scenarios()[name]
    path = CACHE / _key(name, s)
    if path.exists():
        return pickle.loads(path.read_bytes())
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        try:
            m = build(aquacrop, s)
            m.run_model(till_termination=True)
            result = {"outputs": outputs(m)}
        except Exception as e:  # noqa: BLE001 (whatever AquaCrop-OSPy raises is recorded)
            result = {"error": e}
    CACHE.mkdir(parents=True, exist_ok=True)
    path.write_bytes(pickle.dumps(result))
    return result


@pytest.fixture(scope="session")
def ospy():
    pytest.importorskip("aquacrop", reason="the comparisons need AquaCrop-OSPy 3.1.0")
    return run_ospy


@pytest.fixture(scope="session")
def reference_runner():
    """The Rust crate's own ``aquacrop::run`` as a program: input JSON in, results JSON out."""
    manifest = HERE.parent / "Cargo.toml"
    cmd = ["cargo", "build", "--release", "--quiet", "-p", "aquacrop-rs-reference"]
    subprocess.run([*cmd, "--manifest-path", str(manifest)], check=True)
    exe = HERE.parent / "target" / "release" / "aquacrop-rs-reference"
    return exe.with_suffix(".exe") if os.name == "nt" else exe


@pytest.fixture
def tunis():
    """The quick start's weather (AquaCrop-OSPy's tunis_climate.txt)."""
    from aquacrop_rs.utils import get_filepath, prepare_weather

    return prepare_weather(get_filepath("tunis_climate.txt"))


def pytest_report_header(config):
    v = _versions()
    return f"aquacrop_rs {aquacrop_rs.__version__}; AquaCrop-OSPy {v['aquacrop']}, pandas {v['pandas']}, numpy {v['numpy']}"
