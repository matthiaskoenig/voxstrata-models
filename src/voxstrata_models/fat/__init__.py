"""Fat: models of fat accumulation in the liver.

The paths of the models and of the results of the simulations. The models are
created by `voxstrata_models.fat.models.factory` into `MODEL_BASE_PATH`.
"""

from pathlib import Path

BASE_PATH = Path(__file__).parent

RESULTS_PATH = BASE_PATH / "results"

MODEL_BASE_PATH = BASE_PATH / "models" / "output"
MODEL_PATH_FAT_LIVER = MODEL_BASE_PATH / "fat_liver.xml"
MODEL_PATH_FAT_LIVER_FIXED = MODEL_BASE_PATH / "fat_liver_fixed.xml"
MODEL_PATH_DROPLETS_LIVER = MODEL_BASE_PATH / "droplets_liver.xml"
MODEL_PATH_DROPLETS_LIVER_FIXED = MODEL_BASE_PATH / "droplets_liver_fixed.xml"
MODEL_PATH_DROPLETS_IRI_LIVER = MODEL_BASE_PATH / "droplets_iri_liver.xml"
MODEL_PATH_DROPLETS_SPT_LIVER = MODEL_BASE_PATH / "droplets_spt_liver.xml"
