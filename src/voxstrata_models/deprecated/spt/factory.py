"""Factory of the deprecated whole-body and zonated SPT models, not built by the tests."""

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
from sbmlutils.factory import Model, create_model

from voxstrata_models.deprecated.spt import MODEL_BASE_PATH
from voxstrata_models.deprecated.spt.spt_body import model_body
from voxstrata_models.deprecated.spt.spt_intestine import model_intestine
from voxstrata_models.deprecated.spt.spt_kidney import model_kidney
from voxstrata_models.deprecated.spt.spt_liver_zonated import (
    ZonationSettings,
    create_zonated_model,
)
from voxstrata_models.spt.models.spt_liver import model_spt_liver


def create_spt_body_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the SPT models.

    The whole-body model and the zonated liver model are composed of the tissue
    models (comp) and are flattened, the flattened whole-body model is the master
    model of the COMBINE archive. The perfusion model is the liver model merged
    with the perfusion. The ODEs are written as markdown for every model but the
    composed ones (whose ODEs are those of their flattened model); the markdown
    lists the constructs the ODEs do not express, e.g. the distrib function
    `uniform` of the liver model.

    Args:
        model_output_dir: directory of the models, the COMBINE archive and the
            license texts.

    Returns:
        The files of the models with their entries in the COMBINE archive.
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

    # the composed models refer to the tissue models in the same directory
    model_zonated = create_zonated_model(
        ZonationSettings(n_cells=50, fenestraetion=False)
    )
    models: list[list[Model]] = [
        [model_kidney],
        [model_spt_liver],
        [model_intestine],
        [model_body],
        [model_zonated],
    ]
    sbml_paths: list[Path] = []
    for model_list in models:
        model_sid = model_list[-1].sid
        factory_results = create_model(
            model=model_list,
            filepath=model_output_dir / f"{model_sid}.xml",
            sbml_level=3,
            sbml_version=2,
        )
        sbml_paths.append(factory_results.sbml_path)

    # flattened composed models
    composed_models = [model_body, model_zonated]
    for model in composed_models:
        sbml_path_flat = model_output_dir / f"{model.sid}_flat.xml"
        flatten_sbml(
            model_output_dir / f"{model.sid}.xml", sbml_flat_path=sbml_path_flat
        )
        sbml_paths.append(sbml_path_flat)

    for sbml_path in sbml_paths:
        results[sbml_path.stem] = {
            "path": sbml_path,
            "entry": ManifestEntry(
                location=f"./models/{sbml_path.name}",
                format=EntryFormat.SBML_L3V2,
                master=(sbml_path.stem == f"{model_body.sid}_flat"),
            ),
        }

        # create differential equations; the ones of a composed model are the
        # ones of its flattened model
        if sbml_path.stem in {model.sid for model in composed_models}:
            continue
        md_path = model_output_dir / f"{sbml_path.stem}.md"
        OdeSystem.from_sbml(sbml_path).write(md_path)
        results[f"{sbml_path.stem}_md"] = {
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
    omex.to_omex(omex_path=model_output_dir / "spt_model.omex")

    return results


if __name__ == "__main__":
    # create the models
    create_spt_body_models(MODEL_BASE_PATH)
