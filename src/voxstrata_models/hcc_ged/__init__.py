"""Exclusive HCC patches that also take up gadoxetate from vascular blood."""

from pathlib import Path

from voxstrata_models.hcc_exclusive import STATES

MODEL_BASE_PATH = Path(__file__).parent / "models" / "output"
MODEL_PATH = MODEL_BASE_PATH / "hcc_ged.xml"
COMPOSITION_PATH = Path(__file__).with_name("composition.json")
VOXEL_PHASES = (
    "f_voxel_blood",
    "f_voxel_lumen",
    *(f"f_voxel_{name}" for name in STATES),
)
