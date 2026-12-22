"""Tumor growth model factory."""

from pathlib import Path
from typing import Any

from voxstrata_models.common.factory import (
    add_odes,
    add_sbml,
    create_sbml,
    license_results,
    write_omex,
)
from voxstrata_models.liver.tumor_growth import MODEL_BASE_PATH
from voxstrata_models.liver.tumor_growth.models.tumor_growth_liver import (
    model_tumor_growth,
)


def create_tumor_growth_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the tumor growth model with its differential equations.

    The model and its differential equations are packed into a COMBINE archive.

    Args:
        model_output_dir: directory of the model, of the COMBINE archive and of
            the license texts.

    Returns:
        The files of the model with their entries in the COMBINE archive.
    """
    model_output_dir.mkdir(parents=True, exist_ok=True)
    results = license_results(model_output_dir, "2024-2026")

    model = model_tumor_growth
    sbml_path = create_sbml(model, model_output_dir)
    add_sbml(results, model.sid, sbml_path, master=True)
    add_odes(results, model.sid, sbml_path)

    write_omex(results, model_output_dir / "tumor_growth_model.omex")
    return results


if __name__ == "__main__":
    # create the models
    create_tumor_growth_models(MODEL_BASE_PATH)
