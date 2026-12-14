"""ICG: the liver cell model of indocyanine green (ICG).

The model of the uptake of ICG in the liver and its excretion into the bile.

The paths of the model: the models created by the factory, the model which is
simulated and the results.
"""

from pathlib import Path

ICG_PATH = Path(__file__).parent

MODEL_BASE_PATH = ICG_PATH / "models" / "output" / "models"
MODEL_PATH = MODEL_BASE_PATH / "icg_liver.xml"

RESULTS_PATH = ICG_PATH / "results"
