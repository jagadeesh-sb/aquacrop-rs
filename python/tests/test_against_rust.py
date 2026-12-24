"""aquacrop_rs against the Rust crate's own ``aquacrop::run`` for the same input, bit for
bit: the Python layer must pass every value through unchanged."""

import json
import subprocess
import warnings

import numpy as np
import pytest

pytest.importorskip("aquacrop", reason="the scenarios read AquaCrop-OSPy's weather files")

from compare import bits_problems
from conftest import scenarios
from scenarios import build, outputs

import aquacrop_rs

TABLES = ("water_flux", "water_storage", "crop_growth")
RESULTS = {}


def rust_results(runner, input_json, tmp_path):
    path = tmp_path / "input.json"
    path.write_text(input_json, encoding="utf-8")
    res = subprocess.run([str(runner), str(path)], capture_output=True, text=True, check=False)
    if res.returncode != 0:
        return {"error": res.stderr.strip()}
    return json.loads(res.stdout)


def bits(x):
    """The 64 bits of a float, as the Rust runner writes them."""
    return int(np.float64(x).view(np.uint64))


def season_rows(fs):
    """aquacrop_rs's final_stats rows with each float as its bits."""
    return [
        (int(r[0]), str(r[1]), r[2].strftime("%Y-%m-%d"), int(r[3]), *(bits(x) for x in r[4:]))
        for r in fs.itertuples(index=False)
    ]


def rust_season_rows(final_stats):
    return [
        (s["season"], s["crop_type"], s["harvest_date"], s["harvest_step"], *s["bits"])
        for s in final_stats
    ]


def compare_with_rust(m, ref):
    got = outputs(m)
    problems = []
    for t in TABLES:
        problems += bits_problems(t, got[t].to_numpy(), ref[t]["bits"])
        if list(got[t].columns) != ref[t]["columns"]:
            problems.append(f"{t}: columns differ from the Rust crate's")
    rows, ref_rows = season_rows(got["final_stats"]), rust_season_rows(ref["final_stats"])
    if rows != ref_rows:
        problems.append(f"final_stats: {rows} != Rust {ref_rows}")
    return problems


@pytest.mark.parametrize("name", list(scenarios()))
def test_same_bits_as_rust_crate(name, reference_runner, tmp_path):
    m = build(aquacrop_rs, scenarios()[name])
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            m.run_model(till_termination=True)
    except (AssertionError, ValueError) as e:
        ref = rust_results(reference_runner, m._input_json(), tmp_path)
        assert "error" in ref, f"aquacrop_rs fails ({e}) but the Rust crate runs"
        assert ref["error"] == str(e)
        RESULTS[name] = "same error as the Rust crate"
        return
    ref = rust_results(reference_runner, m._input_json(), tmp_path)
    assert "error" not in ref, ref.get("error")
    problems = compare_with_rust(m, ref)
    assert not problems, "\n".join(problems)
    RESULTS[name] = "same bits as the Rust crate"


def test_summary(capsys):
    """Prints the count of each outcome once the scenario tests above have run."""
    if not RESULTS:
        pytest.skip("run together with the scenario tests")
    counts = {}
    for outcome in RESULTS.values():
        counts[outcome] = counts.get(outcome, 0) + 1
    with capsys.disabled():
        print(f"\n{len(RESULTS)} scenarios compared with the Rust crate:")
        for outcome, n in sorted(counts.items()):
            print(f"  {n:3d} {outcome}")
