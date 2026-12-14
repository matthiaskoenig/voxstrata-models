"""Minimal liver model for tumor growth.

The concentration `cft` of the tumor in the fluid volume grows logistically up
to its maximum `cft_max`.
"""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    Species,
    UnitDefinition,
    create_model,
)
from sbmlutils.metadata import (
    SBO,
)

from voxstrata_models.common import annotations, cell
from voxstrata_models.tumor_growth.models import templates


class U(templates.U):
    """UnitDefinitions."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")
    joule_per_mole_kelvin = UnitDefinition(
        "joule_per_mole_kelvin", "(kg*m^2/s^2)/mole/kelvin"
    )


mid = "tumor_growth_liver"
version = 1

_m = Model(
    sid=f"{mid}",
    name="Model for hepatic tumor growth.",
    notes=f"""
    Phenomenological model for TPM primary variable in
    <a href="http://sbml.org">SBML</a> format.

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
    cell.vext(
        U,
        0.1,
        name="fluid volume",
        annotations=annotations.compartments["fluid volume"],
        notes="fluid volume",
    ),
    cell.vli(U, 1.5),
    cell.vmem(U),
]

_m.species = [
    Species(
        sid="cft",
        name="concentration fluid tumor",
        initialConcentration=1e-8,  # [mmole/l] = 0.01 [nmole/l]
        substanceUnit=U.mmole,
        constant=False,
        boundaryCondition=False,
        compartment="Vext",
        annotations=annotations.species["cft"],
        sboTerm=SBO.MATERIAL_ENTITY,
        notes="""
        primary variable describing tumor
        0.0: no tumor
        """,
    )
]

_m.reactions = [
    Reaction(
        sid="CFT_PRODUCTION",
        name="CFT change (tumor growth)",
        equation="-> cft",
        compartment="Vext",
        pars=[
            Parameter(
                "cft_max",
                name="CFT maximum value",
                value=9.8e-7,  # [mmole/l] = 0.98 [nmole/l]
                unit=U.mM,
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
            Parameter(
                "cft_Vmax",
                name="growth rate of CFT",
                value=60.0,  # [1/min] = 1 [1/s]
                unit=U.per_min,
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
        ],
        formula=(
            "Vext * cft_Vmax * cft * (1 dimensionless - cft/cft_max)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
        notes="""Tumor growth equation.""",
    ),
]
model_tumor_growth = _m


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem

    from voxstrata_models.tumor_growth import MODEL_BASE_PATH

    # SBML model
    results: FactoryResult = create_model(
        filepath=MODEL_BASE_PATH / f"{model_tumor_growth.sid}.xml",
        model=model_tumor_growth,
        sbml_level=3,
        sbml_version=2,
    )
    # create ODEs
    ode_system = OdeSystem.from_sbml(results.sbml_path)
    ode_system.write(results.sbml_path.with_suffix(".md"))
