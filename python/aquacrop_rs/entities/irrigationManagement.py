import numpy as np

from .._dates import iso_date

ALLOWED_KEYS = frozenset(
    {
        "name",
        "WetSurf",
        "AppEff",
        "MaxIrr",
        "MaxIrrSeason",
        "SMT",
        "IrrInterval",
        "NetIrrSMT",
        "Schedule",
        "depth",
    }
)


class IrrigationManagement:
    """AquaCrop-OSPy's ``IrrigationManagement``.

    irrigation_method: 0 rainfed, 1 soil-moisture targets (SMT), 2 fixed interval
    (IrrInterval), 3 schedule (a DataFrame with Date and Depth), 4 net irrigation (NetIrrSMT),
    5 constant depth every day (depth). Defaults follow AquaCrop-OSPy 3.1.0, including the
    defaults that depend on the method.
    """

    def __init__(self, irrigation_method, **kwargs):
        self.irrigation_method = irrigation_method
        self.WetSurf = 100.0
        self.AppEff = 100.0
        self.MaxIrr = 25.0
        self.MaxIrrSeason = 10_000.0
        self.SMT = np.zeros(4)
        self.IrrInterval = 0
        self.Schedule = []
        self.NetIrrSMT = 80.0
        self.depth = 0.0
        if irrigation_method == 1:
            self.SMT = [100] * 4
        if irrigation_method == 2:
            self.IrrInterval = 3
        if irrigation_method == 3:
            self.Schedule = _empty_schedule()
        if irrigation_method == 4:
            self.NetIrrSMT = 80
        if irrigation_method == 5:
            self.depth = 0
        self.__dict__.update((k, v) for k, v in kwargs.items() if k in ALLOWED_KEYS)

    def _spec(self):
        events = []
        if self.irrigation_method == 3:
            s = self.Schedule
            events = [
                {"date": iso_date(d), "depth": float(x)} for d, x in zip(s["Date"], s["Depth"])
            ]
        return {
            "irrigation_method": int(self.irrigation_method),
            "WetSurf": float(self.WetSurf),
            "AppEff": float(self.AppEff),
            "MaxIrr": float(self.MaxIrr),
            "MaxIrrSeason": float(self.MaxIrrSeason),
            "SMT": [float(v) for v in self.SMT],
            "IrrInterval": float(self.IrrInterval),
            "NetIrrSMT": float(self.NetIrrSMT),
            "depth": float(self.depth),
            "Schedule": events,
        }


def _empty_schedule():
    try:
        import pandas as pd
    except ImportError:
        return {"Date": [], "Depth": []}
    return pd.DataFrame(columns=["Date", "Depth"])
