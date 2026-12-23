//! One simulation, built from the Python side's input and stepped day by day.
use crate::results::results_dict;
use aquacrop::config::Weather;
use aquacrop::date::Date;
use aquacrop::{Error, Model, ModelInput};
use numpy::PyReadonlyArray1;
use pyo3::exceptions::{PyAssertionError, PyValueError};
use pyo3::prelude::*;
use pyo3::types::PyDict;

/// AquaCrop-OSPy stops on its own input checks with an AssertionError (for example "crop
/// will take longer than 1 year to mature"); the port reports those as `Error::Model`.
fn py_err(e: Error) -> PyErr {
    match e {
        Error::Model(m) => PyAssertionError::new_err(m),
        Error::Input(m) => PyValueError::new_err(m),
    }
}

/// `config` is a `ModelInput` as JSON without its `weather`; the weather comes as four
/// arrays (minimum and maximum temperature, precipitation, ET0) from `weather_start`, one
/// value per day. Arrays avoid printing and parsing every weather value as text.
fn model_input(
    config: &str,
    weather_start: &str,
    weather: [PyReadonlyArray1<f64>; 4],
) -> PyResult<ModelInput> {
    let mut doc: serde_json::Value = serde_json::from_str(config)
        .map_err(|e| PyValueError::new_err(format!("invalid input: {e}")))?;
    let start = Date::parse(weather_start).ok_or_else(|| {
        PyValueError::new_err(format!("invalid weather start date {weather_start:?}"))
    })?;
    let [min_temp, max_temp, precipitation, reference_et] = weather;
    let w = Weather {
        start,
        min_temp: min_temp.as_slice()?.to_vec(),
        max_temp: max_temp.as_slice()?.to_vec(),
        precipitation: precipitation.as_slice()?.to_vec(),
        reference_et: reference_et.as_slice()?.to_vec(),
        clip_et0: false,
    };
    // Parsed with an empty weather and filled after, so the values never pass through JSON.
    doc["weather"] = serde_json::to_value(Weather {
        min_temp: vec![],
        max_temp: vec![],
        precipitation: vec![],
        reference_et: vec![],
        ..w.clone()
    })
    .map_err(|e| PyValueError::new_err(e.to_string()))?;
    let mut input: ModelInput = serde_json::from_value(doc)
        .map_err(|e| PyValueError::new_err(format!("invalid input: {e}")))?;
    input.weather = w;
    Ok(input)
}

/// The complete input, weather included, as the Rust crate's JSON, without building the
/// model; the tests run this text through the crate's own `aquacrop::run`.
#[pyfunction]
pub fn input_json(
    config: &str,
    weather_start: &str,
    min_temp: PyReadonlyArray1<f64>,
    max_temp: PyReadonlyArray1<f64>,
    precipitation: PyReadonlyArray1<f64>,
    reference_et: PyReadonlyArray1<f64>,
) -> PyResult<String> {
    let input = model_input(
        config,
        weather_start,
        [min_temp, max_temp, precipitation, reference_et],
    )?;
    serde_json::to_string(&input).map_err(|e| PyValueError::new_err(e.to_string()))
}

#[pyclass(module = "aquacrop_rs._aquacrop_rs")]
pub struct Simulation {
    model: Model,
}

#[pymethods]
impl Simulation {
    #[new]
    fn new(
        config: &str,
        weather_start: &str,
        min_temp: PyReadonlyArray1<f64>,
        max_temp: PyReadonlyArray1<f64>,
        precipitation: PyReadonlyArray1<f64>,
        reference_et: PyReadonlyArray1<f64>,
    ) -> PyResult<Self> {
        let weather = [min_temp, max_temp, precipitation, reference_et];
        let input = model_input(config, weather_start, weather)?;
        let model = Model::new(&input).map_err(py_err)?;
        Ok(Simulation { model })
    }

    /// Simulate up to `n` days; True once the simulation has ended.
    fn step(&mut self, py: Python<'_>, n: usize) -> PyResult<bool> {
        let model = &mut self.model;
        py.detach(|| {
            for _ in 0..n {
                if model.is_finished() {
                    break;
                }
                model.step()?;
            }
            Ok(model.is_finished())
        })
        .map_err(py_err)
    }

    /// Simulate to the end of the period.
    fn run_to_end(&mut self, py: Python<'_>) -> PyResult<()> {
        let model = &mut self.model;
        py.detach(|| model.run_to_end()).map_err(py_err)
    }

    fn is_finished(&self) -> bool {
        self.model.is_finished()
    }

    /// The daily tables as 2-D float64 arrays (one row per day) and the season results,
    /// as they stand now; days not yet simulated are zero.
    fn results<'py>(&self, py: Python<'py>) -> PyResult<Bound<'py, PyDict>> {
        results_dict(py, &self.model.results())
    }
}
