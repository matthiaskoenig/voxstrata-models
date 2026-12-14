"""Simple tumor growth model.

Tumor cells secrete a tumor growth factor (TFG), which turns healthy cells into
tumor cells above a threshold; sorafenib inhibits the secretion.
"""

from pkpdsim.templates import creators
from sbmlutils.factory import (
    AssignmentRule,
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    Species,
    UnitDefinition,
    create_model,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations, cell
from voxstrata_models.spt.models import templates
from voxstrata_models.spt.models.templates import terms_of_use


class U(templates.U):
    """UnitDefinitions."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")


mid = "spt_liver_tumor"
version = "0.6.0"

_m = Model(
    sid=f"{mid}",
    name="Simple tumor growth model",
    notes=f"""
    Model for simple tumor growth.

    **version:** {version}

    **version 0.1**

    - initial model version
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=templates.model_units,
)

_m.compartments = [
    cell.vext(U, 1.5),
    cell.vli(U, 1.5),
]

_m.species = [
    Species(
        "sor_ext",
        annotations=annotations.species["sor"],
        initialConcentration=0,
        compartment="Vext",
        substanceUnit=U.mmole,
        name="sorafenib (plasma)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        port=True,
        notes="""
        Sorafenib (tumor medication) transported via diffusion and advection.
        """,
    ),
    Species(
        "tfg_ext",
        initialConcentration=0,
        compartment="Vext",
        substanceUnit=U.mmole,
        name="tumor factor growth (plasma)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["P"],
        port=True,
        notes="""
        Tumor growth factor transported locally via diffusion (no advection).
        """,
    ),
]

_m.parameters = [
    Parameter(
        sid="tumor_init",
        name="initial tumor state",
        value=0.0,
        unit=U.dimensionless,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        constant=True,
        notes="""flag to change initial tumor state. 0: healthy; 1: tumor.
        This is a given pattern which is set from the outside.
        """,
    ),
    Parameter(
        sid="tumor",
        name="tumor state",
        value=0.0,
        unit=U.dimensionless,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        constant=False,
        notes="""flag to change tumor state. 0: healthy; 1: tumor""",
    ),
    Parameter(
        sid="tumor_threshold",
        value=0.5,
        unit=U.mM,
        name="TFG threshold for tumor [mM]",
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
    ),
    cell.tsim_parameter(U),
]

_m.rules = [
    AssignmentRule(
        "tumor",
        "piecewise(1 dimensionless, tumor_init > 0.5, 1 dimensionless, tfg_ext > tumor_threshold, 0 dimensionless)",
        U.dimensionless,
        name="condition for tumor",
    ),
]

_m.rate_rules = [cell.tsim_rate_rule(U)]

# -------------------------------------------------------------------------------------
# Reactions
# -------------------------------------------------------------------------------------
_m.reactions = [
    Reaction(
        sid="TFGSEC",
        name="TFG secretion",
        equation="-> tfg_ext [sor_ext]",
        compartment="Vli",
        pars=[
            Parameter(
                sid="Ki_sor",
                value=1e-3,
                unit=U.mM,
                name="sorafenib inhibition of tumor growth [mM]",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
            Parameter(
                "TFGSEC_k",
                1.0,
                U.mmole_per_min_l,
                name="rate for TFG secretion",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                constant=True,
            ),
        ],
        rules=[],
        formula=(
            "piecewise(TFGSEC_k * Vli / (1 dimensionless + sor_ext/Ki_sor), tumor > 0.5 dimensionless, 0 mmole_per_min)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.TRANSPORT_REACTION,
        notes="""Tumor cells secrete cytokines (signal molecules) which can result in tumor growth.
        Healthy hepatocytes do not secrete anything.
        - secretion is proportional to volume.
        """,
    ),
]


model_spt_liver_tumor: Model = _m


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem

    from voxstrata_models.spt import MODEL_BASE_PATH

    results: FactoryResult = create_model(
        model=model_spt_liver_tumor,
        filepath=MODEL_BASE_PATH / f"{model_spt_liver_tumor.sid}.xml",
        sbml_level=3,
        sbml_version=2,
    )
    # create odes
    ode_system = OdeSystem.from_sbml(results.sbml_path)
    ode_system.write(MODEL_BASE_PATH / f"{model_spt_liver_tumor.sid}.md")
