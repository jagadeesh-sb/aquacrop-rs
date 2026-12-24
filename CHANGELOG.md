# Changelog

## 0.1.0 (25 December 2026)

First version.

- AquaCrop-OSPy 3.1.0 ported to Rust: initialisation, all daily processes,
  multi-season runs, off-season simulation, every irrigation method, water
  tables, bunds and mulches, tile drainage, CO2 series, custom and
  texture-based soils, adaptive planting and the 37 built-in crops.
- WebAssembly build with `run`, `crop_names`, `crop_preset`, `soil_types`
  and `version`.
- Reference test against AquaCrop-OSPy on 74 scenarios, and a WebAssembly
  check against the same scenarios.
- Documentation, benchmarks and comparison charts.
- The package is renamed `aquacrop-rs`, the name chosen for crates.io and
  for the Python package on PyPI (the name `aquacrop` on PyPI is
  AquaCrop-OSPy); the Rust library is still
  `aquacrop`, so `use aquacrop::...` and `aquacrop.wasm` are unchanged. A
  dependency line must now name the package:
  `aquacrop-rs = { git = "..." }`.
- The crate that `cargo package` builds holds the library, its data, the
  examples, the golden test, `scripts/golden.py` and the Markdown docs, but
  no benchmark records, figures or white paper.
- A Python package, `aquacrop-rs` on PyPI and imported as `aquacrop_rs`,
  with AquaCrop-OSPy 3.1.0's class and argument names and pandas results.
- Release workflow for crates.io and PyPI on a version tag
  ([release steps](docs/release.md)).
