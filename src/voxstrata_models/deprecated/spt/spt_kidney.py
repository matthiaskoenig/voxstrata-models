"""Kidney model of the SPT model: renal excretion of the product P."""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    Compartment,
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    Species,
    create_model,
)
from sbmlutils.metadata import BQB, SBO

from voxstrata_models.common import annotations

from voxstrata_models.spt.models import templates


class U(templates.U):
    """UnitDefinitions."""


mid = "spt_kidney"
version = 1

_m = Model(
    sid=f"{mid}",
    name="Model for hepatic S -> P + T metabolism in the liver",
    notes=f"""
    Model for renal metabolism of product (P)
    encoded in <a href="http://sbml.org">SBML</a> format.

    The model consists of of a single kidney compartment which can excrete the product P.

    **version:** {version}

    ## Changelog

    **version 1**

    - initial model version
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=templates.model_units,
)


_m.compartments = [
    Compartment(
        "Vext",
        4,
        name="plasma",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        port=True,
        annotations=annotations.compartments["plasma"],
    ),
    Compartment(
        "Vki",
        1.5,
        name="kidney",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        port=True,
        annotations=annotations.compartments["ki"],
    ),
    Compartment(
        "Vurine",
        1.0,
        name="urine",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        port=True,
        annotations=annotations.compartments["urine"],
    ),
]

_m.species = [
    Species(
        "P_ext",
        initialConcentration=0.0,
        name="product P (plasma)",
        compartment="Vext",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["P"],
        port=True,
    ),
    Species(
        "P_urine",
        initialConcentration=0.0,
        name="product P (urine)",
        compartment="Vurine",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=True,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["P"],
        port=True,
        notes="""
        Urinary species are in amounts.
        """,
    ),
]

_m.reactions = [
    Reaction(
        "PEX",
        name="excretion P",
        equation="P_ext -> P_urine",
        sboTerm=SBO.TRANSPORT_REACTION,
        compartment="Vki",
        pars=[
            Parameter(
                "PEX_k",
                1,
                unit=U.per_min,
                name="rate urinary excretion Pvastatin metabolites",
                sboTerm=SBO.KINETIC_CONSTANT,
            ),
        ],
        formula=("PEX_k * Vki * P_ext", U.mmole_per_min),
        annotations=[(BQB.IS, "ncit/C75913")],  # renal clearance
    ),
]

model_kidney: Model = _m


if __name__ == "__main__":
    from voxstrata_models.deprecated.spt import MODEL_BASE_PATH

    results: FactoryResult = create_model(
        model=model_kidney,
        filepath=MODEL_BASE_PATH / f"{model_kidney.sid}.xml",
        sbml_level=3,
        sbml_version=2,
    )
