"""SPT model factory.

Creates the liver cell model, its cell variant without `comp` and `distrib`, the
liver perfusion model and the liver tumor model, their ODEs and the COMBINE archive.
"""

from pathlib import Path
from typing import Any

from pymetadata.omex import EntryFormat
from sbmlsim.licenses import License

from voxstrata_models.common.factory import (
    add_odes,
    add_sbml,
    create_sbml,
    file_result,
    license_results,
    write_omex,
)
from voxstrata_models.liver.spt import MODEL_BASE_PATH
from voxstrata_models.liver.spt.models.spt_liver import (
    model_spt_liver,
    model_spt_liver_cell,
)
from voxstrata_models.liver.spt.models.spt_liver_perfusion import model_spt_perfusion
from voxstrata_models.liver.spt.models.spt_liver_tumor import model_spt_liver_tumor


def create_spt_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the SPT models.

    The liver cell model is the master model of the COMBINE archive. The perfusion
    model is the liver model merged with the perfusion. The ODEs of every model are
    written as markdown; those of the models with the liver model list the random
    initial protein value (the distrib function `uniform`) as unsupported.

    Args:
        model_output_dir: directory of the models, the COMBINE archive and the
            license texts are written into its parent.

    Returns:
        The files of the models with their entries in the COMBINE archive.
    """
    model_output_dir.mkdir(parents=True, exist_ok=True)
    base_path = MODEL_BASE_PATH.parent
    results = license_results(
        model_output_dir.parent, "2021-2026", documentation=License.CC_BY_4_0
    )
    results["README"] = file_result(
        base_path / "README.md", "./README.md", EntryFormat.MARKDOWN
    )
    results["model_figure"] = file_result(
        base_path / "figures" / "spt_liver.png",
        "./figures/spt_liver.png",
        EntryFormat.PNG,
    )

    for models in [
        [model_spt_liver],
        [model_spt_liver, model_spt_perfusion],
        [model_spt_liver_cell],
        [model_spt_liver_tumor],
    ]:
        sid = models[-1].sid
        sbml_path = create_sbml(models, model_output_dir)
        add_sbml(results, sid, sbml_path, master=sid == model_spt_liver.sid)
        add_odes(results, sid, sbml_path)

    write_omex(results, model_output_dir.parent / "spt_model.omex")
    return results


if __name__ == "__main__":
    # create the models
    create_spt_models(MODEL_BASE_PATH)
