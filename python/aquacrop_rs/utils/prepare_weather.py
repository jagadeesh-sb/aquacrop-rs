def prepare_weather(weather_file_path):
    """Read an AquaCrop-OSPy weather file (Day Month Year MinTemp MaxTemp Precipitation
    ReferenceET) into a DataFrame, the same steps as AquaCrop-OSPy's prepare_weather,
    including raising ReferenceET below 0.1 to 0.1. Needs pandas."""
    try:
        import pandas as pd
    except ImportError as e:
        raise ImportError("prepare_weather needs pandas; pip install pandas") from e

    weather_df = pd.read_csv(weather_file_path, header=0, sep=r"\s+")
    assert len(weather_df.columns) == 7
    weather_df.columns = [
        "Day",
        "Month",
        "Year",
        "MinTemp",
        "MaxTemp",
        "Precipitation",
        "ReferenceET",
    ]
    weather_df["Date"] = pd.to_datetime(weather_df[["Year", "Month", "Day"]])
    weather_df = weather_df.drop(["Day", "Month", "Year"], axis=1)
    weather_df["ReferenceET"] = weather_df["ReferenceET"].clip(lower=0.1)
    return weather_df
