//! The native part of the `aquacrop_rs` Python package. It only moves data between the
//! Rust model and Python; AquaCrop-OSPy's class names, argument handling and pandas
//! tables live in the pure-Python package around it (`aquacrop_rs/`).
mod results;
mod sim;

use aquacrop::crop::{crop_names as names, crop_preset as preset};
use aquacrop::soil::SOIL_TYPES;
use pyo3::prelude::*;

/// The built-in crop names, in AquaCrop-OSPy's order.
#[pyfunction]
fn crop_names() -> Vec<String> {
    names()
}

/// One built-in crop's parameters as a JSON object, or None for an unknown name. JSON keeps
/// the integer and float kinds of the values as AquaCrop-OSPy's table has them.
#[pyfunction]
fn crop_preset(name: &str) -> Option<String> {
    preset(name).map(|p| serde_json::Value::Object(p.clone()).to_string())
}

/// The soil types `Soil(...)` accepts.
#[pyfunction]
fn soil_types() -> Vec<&'static str> {
    SOIL_TYPES.to_vec()
}

#[pymodule]
fn _aquacrop_rs(m: &Bound<'_, PyModule>) -> PyResult<()> {
    m.add_class::<sim::Simulation>()?;
    m.add_function(wrap_pyfunction!(sim::input_json, m)?)?;
    m.add_function(wrap_pyfunction!(crop_names, m)?)?;
    m.add_function(wrap_pyfunction!(crop_preset, m)?)?;
    m.add_function(wrap_pyfunction!(soil_types, m)?)?;
    m.add("__version__", env!("CARGO_PKG_VERSION"))?;
    m.add("UPSTREAM_VERSION", aquacrop::UPSTREAM_VERSION)?;
    Ok(())
}
