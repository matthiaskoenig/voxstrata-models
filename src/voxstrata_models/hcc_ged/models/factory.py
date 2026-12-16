"""Build the gadoxetate-imaged HCC SBML, ODE markdown and COMBINE archive."""

from pathlib import Path

from voxstrata_models.common.factory import (
    Results,
    add_odes,
    add_sbml,
    create_sbml,
    license_results,
    write_omex,
)
from voxstrata_models.hcc_ged import MODEL_BASE_PATH
from voxstrata_models.hcc_ged.models.hcc_ged import model_hcc_ged


def create_hcc_ged_models(model_output_dir: Path = MODEL_BASE_PATH) -> Results:
    """Write the combined HCC and gadoxetate model to the given directory."""
    model_output_dir.mkdir(parents=True, exist_ok=True)
    results = license_results(model_output_dir, "2026")
    path = create_sbml(model_hcc_ged, model_output_dir)
    add_sbml(results, path.stem, path, master=True)
    add_odes(results, path.stem, path)
    write_omex(results, model_output_dir / "hcc_ged.omex")
    return results


if __name__ == "__main__":
    create_hcc_ged_models()
