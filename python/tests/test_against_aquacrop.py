"""Every reference scenario run in AquaCrop-OSPy 3.1.0 and in aquacrop_rs from the same
script lines, and every output column compared (the standard in compare.py)."""

import warnings

import pytest

pytest.importorskip("aquacrop", reason="the comparisons need AquaCrop-OSPy 3.1.0")

from compare import bit_identical, error_problems, frame_problems
from conftest import scenarios
from scenarios import build, outputs

import aquacrop_rs

NAMES = list(scenarios())
RESULTS = {}


def run_rs(name):
    m = build(aquacrop_rs, scenarios()[name])
    m.run_model(till_termination=True)
    return outputs(m)


@pytest.mark.parametrize("name", NAMES)
def test_scenario_matches_aquacrop_ospy(name, ospy):
    want = ospy(name)
    if "error" in want:
        err = want["error"]
        if isinstance(err, AssertionError):
            # AquaCrop-OSPy's own input checks: aquacrop_rs must refuse the input too.
            got = None
            try:
                run_rs(name)
            except (AssertionError, ValueError) as e:
                got = e
            problems = error_problems(name, got, err)
            assert not problems, problems[0]
            RESULTS[name] = "fails as AquaCrop-OSPy does"
        else:
            # Not a model check (preset_AlfalfaGDD: pandas 3 makes an array read-only);
            # the Rust test lets the port run, and so does this one.
            run_rs(name)
            RESULTS[name] = f"runs; AquaCrop-OSPy fails with {type(err).__name__}"
        return
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        got = run_rs(name)
    problems = []
    for key, frame in want["outputs"].items():
        problems += frame_problems(key, got[key], frame)
    assert not problems, "\n".join(problems[:20])
    same = all(bit_identical(got[k], f) for k, f in want["outputs"].items())
    RESULTS[name] = "bit-identical" if same else "within 1e-9"


def test_summary(capsys):
    """Prints the count of each outcome once the scenarios above have run."""
    if not RESULTS:
        pytest.skip("run together with the scenario tests")
    counts = {}
    for outcome in RESULTS.values():
        counts[outcome] = counts.get(outcome, 0) + 1
    with capsys.disabled():
        print(f"\n{len(RESULTS)} scenarios compared with AquaCrop-OSPy:")
        for outcome, n in sorted(counts.items()):
            print(f"  {n:3d} {outcome}")
