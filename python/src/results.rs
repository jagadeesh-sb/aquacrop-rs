//! `aquacrop::Results` as Python objects: each daily table as its column names and a 2-D
//! float64 array laid out as AquaCrop-OSPy's own output arrays (days by columns).
use aquacrop::output::{Results, Table};
use numpy::ndarray::Array2;
use numpy::{IntoPyArray, PyArray2};
use pyo3::prelude::*;
use pyo3::types::{PyDict, PyList};

fn table<'py>(py: Python<'py>, t: &Table) -> (Vec<String>, Bound<'py, PyArray2<f64>>) {
    let rows = t.values.first().map_or(0, Vec::len);
    let a = Array2::from_shape_fn((rows, t.columns.len()), |(r, c)| t.values[c][r]);
    (t.columns.clone(), a.into_pyarray(py))
}

/// Season, crop, harvest date (YYYY-MM-DD), harvest step, dry yield, fresh yield, yield
/// potential and seasonal irrigation, in the order of AquaCrop-OSPy's final_stats columns.
type Season = (usize, String, String, usize, f64, f64, f64, f64);

pub fn results_dict<'py>(py: Python<'py>, r: &Results) -> PyResult<Bound<'py, PyDict>> {
    let d = PyDict::new(py);
    d.set_item("start", r.start.to_string())?;
    d.set_item("water_flux", table(py, &r.water_flux))?;
    d.set_item("water_storage", table(py, &r.water_storage))?;
    d.set_item("crop_growth", table(py, &r.crop_growth))?;
    let seasons: Vec<Season> = r
        .final_stats
        .iter()
        .map(|s| {
            let date = s.harvest_date.to_string();
            let (dry, fresh, pot, irr) = (
                s.dry_yield,
                s.fresh_yield,
                s.yield_potential,
                s.seasonal_irrigation,
            );
            (
                s.season,
                s.crop_type.clone(),
                date,
                s.harvest_step,
                dry,
                fresh,
                pot,
                irr,
            )
        })
        .collect();
    d.set_item("final_stats", PyList::new(py, seasons)?)?;
    d.set_item("compartments", r.compartments.clone())?;
    Ok(d)
}
