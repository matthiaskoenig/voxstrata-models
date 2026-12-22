"""Illustrative HCC tissue fractions under extracellular lenvatinib."""

from pathlib import Path

from voxstrata_models.liver.hcc.identity import COMPOSITION, COMPOSITION_PATH
from voxstrata_models.liver.hcc.parameters import HCCParameters
from voxstrata_models.liver.hcc.simulation import run_timecourse

__all__ = [
    "BASE_PATH",
    "COMPOSITION",
    "COMPOSITION_PATH",
    "MODEL_BASE_PATH",
    "MODEL_PATH",
    "RESULTS_PATH",
    "HCCParameters",
    "run_timecourse",
]
BASE_PATH = Path(__file__).parent
MODEL_BASE_PATH = BASE_PATH / "models" / "output"
MODEL_PATH = MODEL_BASE_PATH / "hcc_lenvatinib.xml"
RESULTS_PATH = BASE_PATH / "results"
