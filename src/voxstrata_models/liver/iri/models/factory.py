"""IRI model factory."""

from pathlib import Path
from typing import Any

from voxstrata_models.common.factory import (
    add_odes,
    add_sbml,
    create_sbml,
    license_results,
    write_omex,
)
from voxstrata_models.liver.iri import MODEL_BASE_PATH
from voxstrata_models.liver.iri.models.iri_liver import model_iri_liver
from voxstrata_models.liver.iri.models.iri_perfusion import model_iri_perfusion


def create_iri_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the liver model and the perfusion model.

    The perfusion model is the liver model merged with the perfusion, both are
    written with their differential equations and packed into a COMBINE archive.

    Args:
        model_output_dir: directory of the models, of the COMBINE archive and
            of the license texts.

    Returns:
        The files of the models with their entries in the COMBINE archive.
    """
    model_output_dir.mkdir(parents=True, exist_ok=True)
    results = license_results(model_output_dir, "2022-2026")

    for models in [
        [model_iri_liver],
        [model_iri_liver, model_iri_perfusion],
    ]:
        sid = models[-1].sid
        sbml_path = create_sbml(models, model_output_dir)
        add_sbml(results, sid, sbml_path, master=sid == model_iri_liver.sid)
        add_odes(results, sid, sbml_path)

    write_omex(results, model_output_dir / "iri_model.omex")
    return results


if __name__ == "__main__":
    # create the models
    create_iri_models(MODEL_BASE_PATH)
