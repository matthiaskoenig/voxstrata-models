"""The whole-body and the zonated model of the SPT liver model.

The tissue models (liver, kidney, intestine) are coupled to a whole-body model and
to porous media simulations of the liver; the zonated model is a sinusoid of liver
cells.
"""

from pathlib import Path

BASE_PATH = Path(__file__).parent

MODEL_BASE_PATH = BASE_PATH / "output"
MODEL_SPT_PATH = MODEL_BASE_PATH / "spt_body_flat.xml"

RESULTS_PATH = BASE_PATH / "results"
