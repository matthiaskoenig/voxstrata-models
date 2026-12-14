"""Acetaminophen: liver model of acetaminophen for the coupling with a tissue model.

A single hepatocyte model of acetaminophen (APAP) metabolism with zonation of CYP2E1,
which is simulated in every point of a spatial tissue and perfusion model of the
liver (fluid, solid and fat phase).

The paths of the model: the models created by the factory, the model which is
simulated and the results.
"""

from pathlib import Path

ACETAMINOPHEN_PATH = Path(__file__).parent

MODEL_BASE_PATH = ACETAMINOPHEN_PATH / "models" / "output"
MODEL_PATH = MODEL_BASE_PATH / "apap_liver_minimal_11.xml"

RESULTS_PATH = ACETAMINOPHEN_PATH / "results"
