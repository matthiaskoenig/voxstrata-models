"""SPT: substrate perfusion and transport model.

A substrate S is converted in the liver to a product P and a toxic byproduct T
(`S -> P + T`). The liver cell model is coupled to porous media simulations.

The paths of the models and of the results of the simulations.
"""

from pathlib import Path

BASE_PATH = Path(__file__).parent

MODEL_BASE_PATH = BASE_PATH / "models" / "output" / "models"

DATA_PATH = BASE_PATH / "data"

RESULTS_PATH = BASE_PATH / "results"
