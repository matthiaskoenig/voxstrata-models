"""ICG model factory."""

from pathlib import Path
from typing import Any

from pymetadata.omex import EntryFormat

from voxstrata_models.common.factory import (
    add_odes,
    add_sbml,
    create_sbml,
    file_result,
    license_results,
    write_omex,
)
from voxstrata_models.liver.icg import MODEL_BASE_PATH
from voxstrata_models.liver.icg.models.model_liver import model_liver


def create_icg_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the liver model.

    Args:
        model_output_dir: directory of the models, the COMBINE archive and the
            license texts are written into its parent.

    Returns:
        The files of the model with their entries in the COMBINE archive.
    """
    model_output_dir.mkdir(parents=True, exist_ok=True)
    base_path = MODEL_BASE_PATH.parent
    results = license_results(model_output_dir.parent, "2021-2026")
    results["README"] = file_result(
        base_path / "README.md", "./README.md", EntryFormat.MARKDOWN
    )
    results["model_figure"] = file_result(
        base_path / "figures" / "icg_model.png",
        "./figures/icg_model.png",
        EntryFormat.PNG,
    )

    sbml_path = create_sbml(model_liver, model_output_dir)
    add_sbml(results, model_liver.sid, sbml_path, master=True)
    add_odes(results, model_liver.sid, sbml_path)

    write_omex(results, model_output_dir.parent / "icg_model.omex")
    return results


if __name__ == "__main__":
    # create the models
    create_icg_models(MODEL_BASE_PATH)
