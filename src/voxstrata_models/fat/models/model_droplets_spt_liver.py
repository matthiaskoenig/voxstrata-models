"""Droplet model of the liver coupled with the SPT model.

The lipid droplet model of the liver (`model_droplets_liver`) and the SPT liver model
(`voxstrata_models.spt`) are merged into a single model. The droplets calculate `Vli`,
so the species of SPT move onto the volume of the cell `Vli_nofat`: the
concentrations of `S`, `P` and `T` do not depend on the liver fat. Elements which
both models define are taken once, the triggers of the necrosis (`T` above its
threshold, lipotoxicity) are combined, the cell dies from either. `f_metabolism` of
SPT and `f_temperature` stay separate factors.

The merged model has the terms of use of the fat models (CC BY-SA 4.0): the droplet
model is share-alike, so the combination is, which the terms of SPT (MIT, its
documentation CC BY 4.0) permit.
"""

from pkpdsim.templates import terms_of_use

from voxstrata_models.common.merge import merge_cell_models
from voxstrata_models.fat.models.model_fat import model_droplets_liver
from voxstrata_models.spt.models.spt_liver import build_model

model_droplets_spt_liver = merge_cell_models(
    [model_droplets_liver, build_model(terms=terms_of_use)], "droplets_spt_liver"
)


if __name__ == "__main__":
    from sbmlutils.factory import create_model

    from voxstrata_models.fat import MODEL_PATH_DROPLETS_SPT_LIVER

    create_model(
        model=model_droplets_spt_liver,
        filepath=MODEL_PATH_DROPLETS_SPT_LIVER,
        sbml_level=3,
        sbml_version=2,
    )
