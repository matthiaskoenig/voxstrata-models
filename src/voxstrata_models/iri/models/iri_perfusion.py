"""Perfusion model for the ischemia-reperfusion injury (IRI).

The inflow and outflow of glucose, oxygen and lactate with the blood flow of
the liver. The model is merged with the liver model `iri_liver`, whose plasma
compartment `Vext` and liver volume `Vli` it uses.
"""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    FactoryResult,
    Model,
    create_model,
)

from voxstrata_models.common import perfusion
from voxstrata_models.iri.models import templates

U = templates.U

mid = "iri_perfusion"
version = 2

_m = Model(
    sid=f"{mid}",
    name="Model for hepatic ischemia reperfusion injury (IRI)",
    notes=f"""
    Phenomenological model for perfusion with hepatic metabolism of relevant for IRI in
    <a href="http://sbml.org">SBML</a> format.

    **version:** {version}

    ## Changelog
    **version 2**

    - removed ALT and AST from circulation

    **version 1**

    - initial model
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=templates.model_units,
)

_m.compartments = [perfusion.vinflow(U)]

_m.parameters.append(perfusion.perfusion_parameter(U))

_m.rules.append(perfusion.blood_flow_rule(U))

# substances which are transported with the perfusion; ALT and AST are not part of
# the circulation
perfusion.add_perfusion(
    _m,
    U,
    [
        perfusion.InflowSpecies("glc", "glucose", 5.0),
        perfusion.InflowSpecies("o2", "oxygen", 1.2),
        perfusion.InflowSpecies("lac", "lactate", 1.0),
    ],
)


model_iri_perfusion = _m


if __name__ == "__main__":
    from voxstrata_models.iri import MODEL_BASE_PATH
    from voxstrata_models.iri.models.iri_liver import model_iri_liver

    results: FactoryResult = create_model(
        filepath=MODEL_BASE_PATH / f"{model_iri_perfusion.sid}.xml",
        model=[
            model_iri_liver,
            model_iri_perfusion,
        ],
        sbml_level=3,
        sbml_version=2,
    )
