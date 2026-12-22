"""Build the vascular HCC SBML, ODE markdown and COMBINE archive."""

from pathlib import Path

from voxstrata_models.common.factory import (
    Results,
    add_odes,
    add_sbml,
    create_sbml,
    license_results,
    write_omex,
)
from voxstrata_models.liver.hcc_vascular import MODEL_BASE_PATH
from voxstrata_models.liver.hcc_vascular.models.hcc_vascular import model_hcc_vascular


def create_vascular_models(model_output_dir: Path = MODEL_BASE_PATH) -> Results:
    """Write the vascular HCC model to the given directory."""
    model_output_dir.mkdir(parents=True, exist_ok=True)
    results = license_results(model_output_dir, "2026")
    path = create_sbml(model_hcc_vascular, model_output_dir)
    add_sbml(results, path.stem, path, master=True)
    add_odes(results, path.stem, path)
    write_omex(results, model_output_dir / "hcc_vascular.omex")
    return results


if __name__ == "__main__":
    create_vascular_models()
