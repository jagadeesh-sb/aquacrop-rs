import os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def list_data():
    """The bundled weather files (AquaCrop-OSPy 3.1.0's, unchanged)."""
    return sorted(f for f in os.listdir(DATA) if f.endswith(".txt"))


def get_filepath(filename):
    """The path of a bundled data file, such as "tunis_climate.txt"."""
    return os.path.join(DATA, filename)
