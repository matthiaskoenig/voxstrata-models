"""Intestine model of the SPT model: oral dosing and absorption of the substrate S."""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    FactoryResult,
    Model,
    NaN,
    Parameter,
    RateRule,
    Reaction,
    Species,
    UnitDefinition,
    create_model,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations

from voxstrata_models.spt.models import templates


class U(templates.U):
    """UnitDefinitions."""

    per_hr = UnitDefinition("per_hr", "1/hr")
    mg_per_min = UnitDefinition("mg_per_min", "mg/min")


_m = Model(
    "spt_intestine",
    name="Model for S absorption in the small intestine",
    notes="""
    # Model for S absorption

    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=templates.model_units,
)

_m.compartments = [
    Compartment(
        "Vext",
        1.0,
        name="plasma",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        port=True,
        annotations=annotations.compartments["plasma"],
    ),
    Compartment(
        "Vgu",
        1.2825,  # 0.0171 [l/kg] * 75 kg
        name="intestine",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        port=True,
        annotations=annotations.compartments["gu"],
    ),
    Compartment(
        "Vlumen",
        # 0.0171 [l/kg] * 75 kg * 0.9, FIXME: calculate from whole-body
        1.2825 * 0.9,
        name="intestinal lumen (inner part of intestine)",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        constant=False,
        port=True,
        annotations=annotations.compartments["gu_lumen"],
    ),
    Compartment(
        "Vfeces",
        metaId="meta_Vfeces",
        value=1,
        unit=U.liter,
        constant=True,
        name="feces",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        port=True,
        annotations=annotations.compartments["feces"],
    ),
    Compartment(
        "Ventero",
        1.0,  # FIXME: this volume must be correct
        name="intestinal lining (enterocytes)",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        constant=False,
    ),
    Compartment(
        "Vapical",
        NaN,
        name="apical membrane (intestinal membrane enterocytes)",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.m2,
        spatialDimensions=2,
        annotations=annotations.compartments["apical"],
    ),
    Compartment(
        "Vbaso",
        NaN,
        name="basolateral membrane (intestinal membrane enterocytes)",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.m2,
        spatialDimensions=2,
        annotations=annotations.compartments["basolateral"],
    ),
    Compartment(
        "Vstomach",
        metaId="meta_Vstomach",
        value=1,
        unit=U.liter,
        constant=True,
        name="stomach",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        port=True,
        annotations=annotations.compartments["stomach"],
    ),
]


_m.species = [
    Species(
        "S_stomach",
        metaId="meta_S_stomach",
        initialConcentration=0.0,
        compartment="Vstomach",
        substanceUnit=U.mmole,
        name="S (stomach)",
        hasOnlySubstanceUnits=True,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["S"],
        boundaryCondition=True,
    ),
    Species(
        "S_lumen",
        initialConcentration=0.0,
        name="S (intestinal volume)",
        compartment="Vlumen",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["S"],
        port=True,
    ),
    Species(
        "S_ext",
        initialConcentration=0.0,
        name="S (plasma)",
        compartment="Vext",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["S"],
        port=True,
    ),
    Species(
        "S_feces",
        initialConcentration=0.0,
        name="S (feces)",
        compartment="Vfeces",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=True,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["S"],
        port=True,
    ),
]

_m.parameters = [
    Parameter(
        "F_S_abs",
        1.0,
        U.dimensionless,
        constant=True,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        name="fraction absorbed S",
        notes="""
        Fraction absorbed, i.e., only a fraction in the intestinal lumen
        is absorbed. This parameter determines how much of is excreted.

        `F_S_abs` of dose is absorbed. `(1-F_S_abs)` is excreted in feces.
        """,
    ),
    Parameter(
        "SABS_k",
        1.0,
        unit=U.per_min,
        name="rate of S absorption",
        sboTerm=SBO.KINETIC_CONSTANT,
    ),
]

_m.rules.append(
    AssignmentRule(
        "absorption",
        value="SABS_k * Vgu * S_lumen",
        unit=U.mmole_per_min,
        name="absorption S",
    ),
)

_m.reactions = [
    Reaction(
        "SABS",
        name="absorption S",
        equation="S_lumen -> S_ext",
        sboTerm=SBO.TRANSPORT_REACTION,
        compartment="Vapical",
        formula=("F_S_abs * absorption", U.mmole_per_min),
    ),
    Reaction(
        sid="SEXC",
        name="excretion S (feces)",
        compartment="Vlumen",
        equation="S_lumen -> S_feces",
        sboTerm=SBO.TRANSPORT_REACTION,
        formula=(
            "(1 dimensionless - F_S_abs) * absorption",
            U.mmole_per_min,
        ),
    ),
]


_m.parameters.extend(
    [
        Parameter(
            "PODOSE_S",
            0,
            U.mg,
            constant=False,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="oral dose S [mg]",
            port=True,
        ),
        Parameter(
            "POSTOMACH_S",
            0,
            U.mg,
            constant=False,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="oral dose in stomach S [mg]",
        ),
        Parameter(
            "Ka_application_S",
            1000,
            U.per_hr,
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="Ka [1/hr] application S",
            notes="""Fast application to shift applied dose in the stomach.""",
        ),
        Parameter(
            "Ka_dis_S",
            2.0,
            U.per_hr,
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="Ka_dis [1/hr] dissolution S",
            port=True,
        ),
        Parameter(
            "Mr_S",
            100.0,
            U.g_per_mole,
            constant=True,
            name="Molecular weight S [g/mole]",
            sboTerm=SBO.MOLECULAR_MASS,
            port=True,
        ),
    ]
)

# -------------------------------------
# Dissolution of tablet/dose in stomach
# -------------------------------------
_m.reactions.extend(
    [
        # fraction dose available for absorption from stomach
        Reaction(
            sid="application_S",
            name="PO application S",
            formula=(
                "Ka_application_S/60 min_per_hr * PODOSE_S/Mr_S",
                U.mmole_per_min,
            ),
            equation=" -> S_stomach",
            compartment="Vgu",
        ),
        # fraction dose available for absorption from stomach
        Reaction(
            sid="dissolution_S",
            name="dissolution S",
            formula=(
                "Ka_dis_S/60 min_per_hr * POSTOMACH_S/Mr_S",
                U.mmole_per_min,
            ),
            equation="S_stomach -> S_lumen",
            compartment="Vgu",
        ),
    ]
)
_m.rate_rules.extend(
    [
        RateRule("PODOSE_S", "-application_S * Mr_S", U.mg_per_min),
        RateRule("POSTOMACH_S", "(application_S - dissolution_S) * Mr_S", U.mg_per_min),
    ]
)

model_intestine: Model = _m


if __name__ == "__main__":
    from voxstrata_models.deprecated.spt import MODEL_BASE_PATH

    results: FactoryResult = create_model(
        model=model_intestine,
        filepath=MODEL_BASE_PATH / f"{model_intestine.sid}.xml",
        sbml_level=3,
        sbml_version=2,
    )
