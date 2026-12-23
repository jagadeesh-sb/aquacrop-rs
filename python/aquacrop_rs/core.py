"""``AquaCropModel``: AquaCrop-OSPy 3.1.0's model class (core.py), run by the Rust port."""

import datetime
import time

from . import _aquacrop_rs
from ._input import config_json, weather_arrays
from ._output import Output, daily_table, final_stats
from .entities.co2 import CO2
from .entities.fieldManagement import FieldMngt
from .entities.groundWater import GroundWater
from .entities.irrigationManagement import IrrigationManagement

WEATHER_COLUMNS = ["Date", "MinTemp", "MaxTemp", "Precipitation", "ReferenceET"]
NOT_RUN = (
    "You cannot get results without running the model. Please execute the run_model() method."
)


def _sim_date_format_is_correct(date):
    try:
        datetime.datetime.strptime(date, "%Y/%m/%d")  # noqa: DTZ007 (a calendar date)
        return True
    except ValueError:
        return False


class AquaCropModel:
    """The AquaCrop model for one field, with AquaCrop-OSPy's arguments and methods.

    sim_start_time, sim_end_time: "YYYY/MM/DD". weather_df: a table with the columns Date,
    MinTemp, MaxTemp, Precipitation and ReferenceET (as ``prepare_weather`` makes). The rest
    are the entity objects of this package, with AquaCrop-OSPy's defaults when None.
    """

    def __init__(
        self,
        sim_start_time,
        sim_end_time,
        weather_df,
        soil,
        crop,
        initial_water_content,
        irrigation_management=None,
        field_management=None,
        fallow_field_management=None,
        groundwater=None,
        co2_concentration=None,
        off_season=False,
    ):
        self.sim_start_time = sim_start_time
        self.sim_end_time = sim_end_time
        self.weather_df = weather_df
        self.soil = soil
        self.crop = crop
        self.initial_water_content = initial_water_content
        self.co2_concentration = CO2() if co2_concentration is None else co2_concentration
        self.off_season = off_season
        if irrigation_management is None:
            irrigation_management = IrrigationManagement(irrigation_method=0)
        self.irrigation_management = irrigation_management
        self.field_management = FieldMngt() if field_management is None else field_management
        if fallow_field_management is None:
            fallow_field_management = FieldMngt()
        self.fallow_field_management = fallow_field_management
        self.groundwater = GroundWater() if groundwater is None else groundwater
        self._sim = None
        self._executed = False
        self._finished = False
        self._steps_are_finished = False
        self._execution_time = 0.0

    @property
    def sim_start_time(self):
        return self._sim_start_time

    @sim_start_time.setter
    def sim_start_time(self, value):
        if not _sim_date_format_is_correct(value):
            raise ValueError("sim_start_time format must be 'YYYY/MM/DD'")
        self._sim_start_time = value

    @property
    def sim_end_time(self):
        return self._sim_end_time

    @sim_end_time.setter
    def sim_end_time(self, value):
        if not _sim_date_format_is_correct(value):
            raise ValueError("sim_end_time format must be 'YYYY/MM/DD'")
        self._sim_end_time = value

    @property
    def weather_df(self):
        return self._weather_df

    @weather_df.setter
    def weather_df(self, value):
        if not all(column in value for column in WEATHER_COLUMNS):
            raise ValueError(
                "Error in weather_df format. Check if all the following columns exist "
                + "(Date MinTemp MaxTemp Precipitation ReferenceET)."
            )
        self._weather_df = value

    def _initialize(self):
        self._sim = None
        start, arrays, mask = weather_arrays(
            self.weather_df, self.sim_start_time, self.sim_end_time
        )
        self._native_input = (config_json(self), start, *arrays)
        self._sim = _aquacrop_rs.Simulation(*self._native_input)
        if hasattr(self.weather_df, "loc"):
            # As AquaCrop-OSPy does, keep only the simulated rows.
            self._weather_df = self.weather_df[mask]
        self._steps_are_finished = False
        self._finished = False

    def run_model(
        self,
        num_steps=1,
        till_termination=False,
        initialize_model=True,
        process_outputs=False,
    ):
        """Run to the end (till_termination) or for num_steps days; True when done.

        initialize_model=False continues the simulation already started. process_outputs
        turns the outputs into DataFrames after the last of the num_steps days.
        """
        if initialize_model:
            self._initialize()
        if self._sim is None:
            raise AttributeError(
                "the model has not been initialised; run it with initialize_model=True"
            )
        if till_termination:
            started = time.time()
            self._sim.run_to_end()
            self._execution_time = time.time() - started
            self._executed = self._finished = True
        else:
            if num_steps < 1:
                raise ValueError("num_steps must be equal to or greater than 1.")
            if process_outputs:
                self._steps_are_finished = True
            started = time.time()
            done = self._sim.step(num_steps)
            self._execution_time = time.time() - started
            self._executed = True
            self._finished = done
        self._collect()
        return True

    def _collect(self):
        r = self._sim.results()
        as_frame = self._finished or self._steps_are_finished
        self._outputs = Output(
            daily_table(*r["water_flux"], as_frame),
            daily_table(*r["water_storage"], as_frame),
            daily_table(*r["crop_growth"], as_frame),
            final_stats(r["final_stats"], self.sim_start_time),
        )
        self._compartments = r["compartments"]

    def _input_json(self):
        """The Rust crate's input for the last run, weather included, as JSON."""
        return _aquacrop_rs.input_json(*self._native_input)

    def get_simulation_results(self):
        """final_stats, one row per harvested season; False until the run has finished."""
        if not self._executed:
            raise ValueError(NOT_RUN)
        return self._outputs.final_stats if self._finished else False

    def get_water_storage(self):
        """Daily water content of each soil compartment (th1, th2, ...)."""
        if not self._executed:
            raise ValueError(NOT_RUN)
        return self._outputs.water_storage

    def get_water_flux(self):
        """Daily water balance."""
        if not self._executed:
            raise ValueError(NOT_RUN)
        return self._outputs.water_flux

    def get_crop_growth(self):
        """Daily crop growth."""
        if not self._executed:
            raise ValueError(NOT_RUN)
        return self._outputs.crop_growth

    def get_additional_information(self):
        """{"has_model_finished": bool, "execution_time": seconds of the last run_model}."""
        if not self._executed:
            raise ValueError(NOT_RUN)
        return {"has_model_finished": self._finished, "execution_time": self._execution_time}
