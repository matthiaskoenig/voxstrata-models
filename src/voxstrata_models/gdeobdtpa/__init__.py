"""Gd-EOB-DTPA (gadoxetate) transport in a liver voxel."""

from pathlib import Path

GDEOBDTPA_PATH = Path(__file__).parent
MODEL_BASE_PATH = GDEOBDTPA_PATH / "models" / "output" / "models"
MODEL_PATH = MODEL_BASE_PATH / "gdeobdtpa_liver.xml"
