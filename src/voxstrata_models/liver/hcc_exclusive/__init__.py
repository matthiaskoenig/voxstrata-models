"""One categorical HCC patch per lattice site, with local SBML hazards."""

from pathlib import Path

MODEL_BASE_PATH = Path(__file__).parent / "models" / "output"
MODEL_PATH = MODEL_BASE_PATH / "hcc_exclusive.xml"
COMPOSITION_PATH = Path(__file__).with_name("composition.json")
STATES = ("liver", "sensitive", "resistant", "dead", "vacant")
VOXEL_PHASES = ("f_voxel_ext", *(f"f_voxel_{name}" for name in STATES))
HAZARDS = (
    "hazard_sensitive_divide",
    "hazard_sensitive_death",
    "hazard_sensitive_resistance",
    "hazard_resistant_divide",
    "hazard_resistant_death",
    "hazard_clear_dead",
)
