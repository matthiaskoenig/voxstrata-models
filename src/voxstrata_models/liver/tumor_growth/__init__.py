"""Tumor growth: model of the growth of a tumor in the liver for porous media.

The paths of the model and of the results of the simulations. The tumor is
described by the concentration `cft` of the fluid volume, the primary variable
of the tissue model (TPM), which grows logistically.
"""

from pathlib import Path

BASE_PATH = Path(__file__).parent

MODEL_BASE_PATH = BASE_PATH / "models" / "output"
MODEL_PATH = MODEL_BASE_PATH / "tumor_growth_liver.xml"

RESULTS_PATH = BASE_PATH / "results"
