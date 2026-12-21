"""Fat model factory."""

from copy import deepcopy
from pathlib import Path
from typing import Any

from sbmlutils.factory import Model

from voxstrata_models.common.factory import (
    add_odes,
    add_sbml,
    create_sbml,
    license_results,
    write_omex,
)
from voxstrata_models.compose import create_composition
from voxstrata_models.fat import MODEL_BASE_PATH
from voxstrata_models.fat.models.model_fat import model_droplets_liver, model_fat_liver

#: the compositions of the droplet model with other cell models
COMPOSITIONS = {
    key: Path(__file__).parent / f"{key}.composition.json"
    for key in ("droplets_iri_liver", "droplets_spt_liver")
}


def _with_fixed_plasma(model: Model) -> Model:
    """Get a copy of the model with constant plasma FFA and insulin.

    FFA and insulin in plasma are boundary species, so that a scan over their
    concentrations is not changed by the uptake and clearance in the liver.

    Args:
        model: the fat or droplet model.

    Returns:
        The copy of the model.
    """
    fixed = deepcopy(model)
    fixed.sid = f"{model.sid}_fixed"
    for species in fixed.species:
        if species.sid in {"ffa_ext", "ins_ext"}:
            species.boundaryCondition = True
    return fixed


def create_fat_models(model_output_dir: Path) -> dict[str, dict[str, Any]]:
    """Create the fat and droplet models.

    The models are

    - `fat_liver`: the TG pool of the liver,
    - `fat_liver_fixed`: `fat_liver` with constant plasma FFA and insulin,
    - `droplets_liver`: the TG pool of the liver with four classes of lipid
      droplets,
    - `droplets_liver_fixed`: `droplets_liver` with constant plasma FFA and
      insulin,
    - `droplets_iri_liver`: `droplets_liver` composed with the
      ischemia-reperfusion model of `voxstrata_models.iri`,
    - `droplets_spt_liver`: `droplets_liver` composed with the SPT model of
      `voxstrata_models.spt` on the volume of the cell.

    The compositions (`*.composition.json`) are written as their flat models. The
    models and their differential equations
    are packed into a COMBINE archive.

    Args:
        model_output_dir: directory of the models, of the COMBINE archive and of
            the license texts.

    Returns:
        The files of the models with their entries in the COMBINE archive.
    """
    model_output_dir.mkdir(parents=True, exist_ok=True)
    results = license_results(model_output_dir, "2024-2026")

    models: dict[str, Model] = {
        "fat_liver": model_fat_liver,
        "fat_liver_fixed": _with_fixed_plasma(model_fat_liver),
        "droplets_liver": model_droplets_liver,
        "droplets_liver_fixed": _with_fixed_plasma(model_droplets_liver),
    }
    for key, model in models.items():
        sbml_path = create_sbml(model, model_output_dir)
        add_sbml(results, key, sbml_path, master=key == "droplets_liver")
        # ODEs of the models (the fixed models only differ in the plasma species)
        if not key.endswith("_fixed"):
            add_odes(results, key, sbml_path)
    for key, path in COMPOSITIONS.items():
        sbml_path = create_composition(path, model_output_dir)
        add_sbml(results, key, sbml_path)
        add_odes(results, key, sbml_path)

    write_omex(results, model_output_dir / "fat_model.omex")
    return results


if __name__ == "__main__":
    # create the models
    create_fat_models(MODEL_BASE_PATH)
