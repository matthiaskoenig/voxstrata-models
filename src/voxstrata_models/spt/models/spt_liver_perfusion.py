"""Perfusion model of the SPT liver model.

The perfusion model is merged with the liver model into the model
`spt_liver_perfusion`: a perfused liver with an inflow boundary condition.
"""

from pkpdsim.templates import creators
from sbmlutils.factory import (
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    create_model,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import perfusion
from voxstrata_models.spt.models import spt_liver
from voxstrata_models.spt.models.spt_liver import model_spt_liver
from voxstrata_models.spt.models.templates import terms_of_use

U = spt_liver.U

mid = "spt_liver_perfusion"
version = 1

_m = Model(
    sid=f"{mid}",
    name="Model for hepatic perfusion",
    notes=f"""
    Phenomenological model for perfusion with hepatic metabolism
    <a href="http://sbml.org">SBML</a> format.

    **version:** {version}

    ## Changelog

    **version 1**

    - initial model
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=model_spt_liver.model_units,
)


_m.compartments = [perfusion.vinflow(U)]

_m.parameters.append(perfusion.perfusion_parameter(U))

_m.rules.append(perfusion.blood_flow_rule(U))

# the inflow concentrations of the substances are 0 [mM]
perfusion.add_perfusion(
    _m,
    U,
    [
        perfusion.InflowSpecies("S", "substrate (S)", 0.0),
        perfusion.InflowSpecies("P", "product (P)", 0.0),
    ],
    inflow_label="plasma inflow",
)
_m.parameters.append(
    Parameter(
        sid="k_inflow_S",
        name="inflow S",
        value=0.0,
        unit=U.mmole_per_min,
        sboTerm=SBO.KINETIC_CONSTANT,
    )
)
_m.reactions.append(
    Reaction(
        sid="inflow_rate_S",
        name="inflow rate substrate (S)",
        formula=("k_inflow_S", U.mmole_per_min),
        equation=" -> S_inflow",
        sboTerm=SBO.TRANSPORT_REACTION,
    )
)

model_spt_perfusion: Model = _m


if __name__ == "__main__":
    from voxstrata_models.spt import MODEL_BASE_PATH

    results: FactoryResult = create_model(
        filepath=MODEL_BASE_PATH / f"{model_spt_perfusion.sid}.xml",
        model=[
            model_spt_liver,
            model_spt_perfusion,
        ],
        sbml_level=3,
        sbml_version=2,
    )
