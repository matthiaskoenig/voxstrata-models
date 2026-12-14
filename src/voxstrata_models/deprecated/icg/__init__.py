"""The whole-body model of indocyanine green for the coupling with a perfusion model.

The whole-body model with a liver submodel whose blood flow through the liver can be
switched off (`f_tpm`) and replaced by the fluxes of a spatial tissue and perfusion
model of the liver.
"""

from pathlib import Path

BASE_PATH = Path(__file__).parent

MODEL_BASE_PATH = BASE_PATH / "output"
MODEL_PATH = MODEL_BASE_PATH / "icg_body_flat.xml"

RESULTS_PATH = BASE_PATH / "results"
