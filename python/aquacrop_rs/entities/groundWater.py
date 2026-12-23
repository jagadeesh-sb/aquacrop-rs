from .._dates import iso_date


class GroundWater:
    """AquaCrop-OSPy's ``GroundWater``: ``water_table`` is "Y" or "N"."""

    def __init__(self, water_table="N", method="Constant", dates=[], values=[]):  # noqa: B006
        self.water_table = water_table
        self.method = method
        self.dates = dates
        self.values = values

    def _spec(self):
        # AquaCrop-OSPy sets nothing for any other value and fails later in the run.
        if self.water_table not in ("Y", "N"):
            raise ValueError(f'water_table must be "Y" or "N", got {self.water_table!r}')
        return {
            "water_table": self.water_table == "Y",
            "method": self.method,
            "dates": [iso_date(d) for d in self.dates],
            "values": [float(v) for v in self.values],
        }
