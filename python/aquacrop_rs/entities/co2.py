SCENARIOS = ("ssp119", "ssp126", "ssp245", "ssp370", "ssp434", "ssp460", "ssp534os", "ssp585")


class CO2:
    """AquaCrop-OSPy's ``CO2``.

    ``co2_data`` holds only a series the caller passed (columns ``year`` and ``ppm``). The
    built-in series (Mauna Loa, or ``scenario``) are read on the Rust side, so here they are
    not loaded into ``co2_data``.
    """

    def __init__(
        self,
        ref_concentration=369.41,
        current_concentration=0.0,
        constant_conc=False,
        co2_data=None,
        scenario=None,
    ):
        self.ref_concentration = ref_concentration
        self.current_concentration = current_concentration
        self.constant_conc = constant_conc
        self.co2_data = co2_data
        self.scenario = None
        if co2_data is None and scenario is not None:
            key = scenario.lower().replace("-", "").replace("_", "").replace(".", "")
            if key not in SCENARIOS:
                raise ValueError(
                    f"Unknown CO2 scenario '{scenario}'. Options: {sorted(SCENARIOS)}"
                )
            self.scenario = key
        self.co2_data_processed = None

    def _spec(self):
        data = None
        if self.co2_data is not None:
            data = [
                [float(y), float(p)] for y, p in zip(self.co2_data["year"], self.co2_data["ppm"])
            ]
        return {
            "ref_concentration": float(self.ref_concentration),
            "current_concentration": float(self.current_concentration),
            # As AquaCrop-OSPy's `constant_conc is True`: 1 is not a constant concentration.
            "constant_conc": self.constant_conc is True,
            "scenario": self.scenario,
            "co2_data": data,
        }
