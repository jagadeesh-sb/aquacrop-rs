"""Time aquacrop_rs against AquaCrop-OSPy from Python, each in a fresh process: the import,
and one wheat season at Tunis (the AquaCrop-OSPy quick start, 1979/10/01 to 1980/05/30).
Writes results/python_times.json next to this file.

    python bench_import.py [--runs 10]

A quick check, not a benchmark: run it on a quiet machine for figures worth quoting.
"""

import argparse
import datetime
import json
import platform
import statistics
import subprocess
import sys
import time
from importlib.metadata import version
from pathlib import Path

OUT = Path(__file__).resolve().parent / "results" / "python_times.json"

IMPORT = "import time; t = time.perf_counter(); import {0}; print(time.perf_counter() - t)"
SEASON = """
import time, warnings
warnings.simplefilter("ignore")
from {0} import AquaCropModel, Crop, InitialWaterContent, Soil
from {0}.utils import get_filepath, prepare_weather
weather = prepare_weather(get_filepath("tunis_climate.txt"))
t = time.perf_counter()
model = AquaCropModel("1979/10/01", "1980/05/30", weather, Soil("SandyLoam"),
                      Crop("Wheat", planting_date="10/01"), InitialWaterContent(value=["FC"]))
model.run_model(till_termination=True)
model.get_simulation_results()
print(time.perf_counter() - t)
"""


def _python(code):
    """Seconds printed by ``code`` in a new interpreter, and that process's wall time."""
    t = time.perf_counter()
    res = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, check=True)
    return float(res.stdout.strip().splitlines()[-1]), time.perf_counter() - t


def _cpu_name():
    if sys.platform == "win32":
        import winreg

        key = r"HARDWARE\DESCRIPTION\System\CentralProcessor\0"
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, key) as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine()


def _summary(values):
    return {"median": statistics.median(values), "min": min(values), "max": max(values)}


def _measure(code, runs):
    inside, wall = zip(*(_python(code) for _ in range(runs)))
    return {"runs": runs, "inside_s": _summary(inside), "process_wall_s": _summary(wall)}


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--runs", type=int, default=10)
    args = ap.parse_args()
    out = {
        "date": datetime.datetime.now().astimezone().date().isoformat(),
        "note": "quick check on a shared machine, not a benchmark",
        "cpu": _cpu_name(),
        "platform": platform.platform(),
        "python": platform.python_version(),
        "versions": {m: version(m) for m in ("aquacrop-rs", "aquacrop", "numpy", "pandas")},
    }
    for module in ("aquacrop_rs", "aquacrop"):
        out[module] = {
            "import": _measure(IMPORT.format(module), args.runs),
            "one_season": _measure(SEASON.format(module), args.runs),
        }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
