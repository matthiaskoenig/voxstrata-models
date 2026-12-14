"""Factory of the deprecated whole-body ICG model, not built by the tests."""

from pathlib import Path
from typing import Any

from pymetadata.omex import (
    EntryFormat,
    ManifestEntry,
    Omex,
)
from sbmlsim.licenses import License, write_license
from sbmlsim_core import OdeSystem
from sbmlutils.comp import flatten_sbml
from sbmlutils.factory import create_model

from voxstrata_models.deprecated.icg import MODEL_BASE_PATH
from voxstrata_models.deprecated.icg.model_body import model_body
from voxstrata_models.icg.models.model_liver import model_liver


def create_icg_body_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the liver model and the whole-body model.

    Args:
        model_output_dir: directory of the models, the COMBINE archive and the
            license texts.

    Returns:
        The files of the model with their entries in the COMBINE archive.
    """
    model_output_dir.mkdir(parents=True, exist_ok=True)
    results: dict[str, dict[str, Any]] = {
        "cc-by": {
            "path": write_license(model_output_dir, License.CC_BY_SA_4_0),
            "entry": ManifestEntry(
                location="./cc-by-sa-4.0.txt",
                format=EntryFormat.TXT,
                master=False,
            ),
        },
        "mit": {
            "path": write_license(
                model_output_dir,
                License.MIT,
                copyright="2021-2026 Matthias König",
            ),
            "entry": ManifestEntry(
                location="./mit.txt",
                format=EntryFormat.TXT,
                master=False,
            ),
        },
    }
    for model in [model_liver, model_body]:
        factory_results = create_model(
            model=model,
            filepath=model_output_dir / f"{model.sid}.xml",
            sbml_level=3,
            sbml_version=2,
        )
        sbml_path = factory_results.sbml_path
        results[model.sid] = {
            "path": sbml_path,
            "entry": ManifestEntry(
                location=f"./models/{sbml_path.name}",
                format=EntryFormat.SBML_L3V2,
                master=False,
            ),
        }

        # create differential equations
        md_path = model_output_dir / f"{model.sid}.md"
        ode_system = OdeSystem.from_sbml(sbml_path)
        ode_system.write(md_path)
        results[f"{model.sid}_md"] = {
            "path": md_path,
            "entry": ManifestEntry(
                location=f"./models/{md_path.name}",
                format=EntryFormat.MARKDOWN,
                master=False,
            ),
        }

    # create whole-body model
    sbml_path = results["icg_body"]["path"]
    sbml_path_flat = model_output_dir / f"{model_body.sid}_flat.xml"
    flatten_sbml(sbml_path, sbml_flat_path=sbml_path_flat)

    results["icg_body_flat"] = {
        "path": sbml_path_flat,
        "entry": ManifestEntry(
            location=f"./models/{sbml_path_flat.name}",
            format=EntryFormat.SBML_L3V2,
            master=True,
        ),
    }

    # create differential equations
    md_path = model_output_dir / f"{model_body.sid}_flat.md"
    ode_system = OdeSystem.from_sbml(sbml_path_flat)
    ode_system.write(md_path)
    results[f"{model_body.sid}_flat_md"] = {
        "path": md_path,
        "entry": ManifestEntry(
            location=f"./models/{md_path.name}",
            format=EntryFormat.MARKDOWN,
            master=False,
        ),
    }

    # create omex
    omex = Omex()
    for info in results.values():
        omex.add_entry(entry_path=info["path"], entry=info["entry"])
    omex.to_omex(omex_path=model_output_dir / "icg_model.omex")

    return results


if __name__ == "__main__":
    # create the models
    create_icg_body_models(MODEL_BASE_PATH)
