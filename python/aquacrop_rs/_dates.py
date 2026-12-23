import datetime


def iso_date(d):
    """YYYY-MM-DD from a date, datetime, pandas or numpy timestamp, or YYYY/MM/DD text."""
    if isinstance(d, str):
        return d.strip().replace("/", "-")
    if hasattr(d, "strftime"):
        return d.strftime("%Y-%m-%d")
    return str(d.astype("datetime64[D]"))


def sim_date(text):
    """A simulation date checked as AquaCrop-OSPy checks it: "%Y/%m/%d"."""
    # A calendar date, as in AquaCrop-OSPy: no time zone belongs to it.
    return datetime.datetime.strptime(text, "%Y/%m/%d").date()  # noqa: DTZ007
