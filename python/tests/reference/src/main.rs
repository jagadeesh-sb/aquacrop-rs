//! Runs one input through the Rust crate's own `aquacrop::run` and prints the results as
//! JSON, so the Python tests can check that aquacrop_rs returns the same bits. Every f64 is
//! written as its 64 bits (an unsigned integer): JSON has no infinity or NaN, and decimal
//! text would have to be trusted to round-trip.
//!
//!     aquacrop-rs-reference input.json > results.json
use aquacrop::output::Table;
use serde_json::{json, Value};
use std::process::ExitCode;

fn table(t: &Table) -> Value {
    let bits: Vec<Vec<u64>> = t
        .values
        .iter()
        .map(|c| c.iter().map(|v| v.to_bits()).collect())
        .collect();
    json!({ "columns": t.columns, "bits": bits })
}

fn results(r: &aquacrop::Results) -> Value {
    let seasons: Vec<Value> = r
        .final_stats
        .iter()
        .map(|s| {
            let values = [
                s.dry_yield,
                s.fresh_yield,
                s.yield_potential,
                s.seasonal_irrigation,
            ];
            json!({
                "season": s.season,
                "crop_type": s.crop_type,
                "harvest_date": s.harvest_date.to_string(),
                "harvest_step": s.harvest_step,
                "bits": values.map(f64::to_bits),
            })
        })
        .collect();
    json!({
        "water_flux": table(&r.water_flux),
        "water_storage": table(&r.water_storage),
        "crop_growth": table(&r.crop_growth),
        "final_stats": seasons,
    })
}

fn main() -> ExitCode {
    let Some(path) = std::env::args().nth(1) else {
        eprintln!("usage: aquacrop-rs-reference <input.json>");
        return ExitCode::from(2);
    };
    let input: aquacrop::ModelInput = match std::fs::read_to_string(&path)
        .map_err(|e| e.to_string())
        .and_then(|t| serde_json::from_str(&t).map_err(|e| e.to_string()))
    {
        Ok(i) => i,
        Err(e) => {
            eprintln!("{path}: {e}");
            return ExitCode::from(2);
        }
    };
    match aquacrop::run(&input) {
        Ok(r) => {
            println!("{}", results(&r));
            ExitCode::SUCCESS
        }
        Err(e) => {
            eprintln!("{e}");
            ExitCode::FAILURE
        }
    }
}
