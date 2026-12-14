"""Minimal liver model of paracetamol clearance.

A single hepatocyte with the import of paracetamol (APAP) from the plasma (fluid
phase), its conversion to NAPQI by CYP2E1 (whose relative amount `CYP2E1` encodes
the zonation) and the detoxification of NAPQI. The liver volume consists of the
solid phase `Vli_nofat` and the fat phase `Vli_fat`; the hepatocyte becomes necrotic
when NAPQI exceeds a threshold.
"""

from pkpdsim.templates import terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    Species,
    UnitDefinition,
    create_model,
)
from sbmlutils.metadata import (
    BQB,
    SBO,
)

from voxstrata_models.acetaminophen.models import templates
from voxstrata_models.common import annotations, cell


class U(templates.U):
    """Units of the liver model."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")


mid = "apap_liver_minimal"
version = 11

_m = Model(
    sid=f"{mid}_{version}",
    name="Model for minimal hepatic APAP metabolism in the liver",
    notes="""
    Minimal model for hepatic metabolism of paracetamol elimination
    encoded in <a href="http://sbml.org">SBML</a> format.

    The model consists of of a single liver compartment with single clearance
    reaction. Above a threshold of NAPQI a smooth and irreversible necrosis stops the
    rates of the cell.

    ## Changelog
    **version 11**

    - renaming model
    - necrosis is smooth and irreversible, the dead fraction of the cells in [0, 1]

    **version 10**

    - added fat and liver volume as `Vli_fat` and `Vli_no_fat` for easier mapping of
      the phases (fluid - Vext, solid - Vli_nofat, fat - Vli_fat). Total liver volume
      is solid and fat phase of the live, i.e. Vli_nofat + Vli_fat.
    - liver metabolites are located in the Vli_nofat phase
    - fat fraction added `f_fat` as readout
    - tsim rate rule for time tracking added
    """
    + terms_of_use,
    creators=templates.creators,
    units=U,
    model_units=templates.model_units,
)


_m.compartments = [
    cell.vext(U, 1.5),
    cell.vli(U, 1.5, constant=False),
    Compartment(
        "Vli_nofat",
        value=1.5,
        unit=U.liter,  # U.ml,
        name="liver volume no fat",
        constant=True,
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        annotations=annotations.compartments["li"],
        port=True,
    ),
    Compartment(
        "Vli_fat",
        value=0.0,
        unit=U.liter,  # U.ml,
        name="liver fat volume",
        constant=True,
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        annotations=annotations.compartments["li"],
        port=True,
    ),
    cell.vmem(U),
]

_m.species = [
    Species(
        "apap_ext",
        initialConcentration=0,
        compartment="Vext",
        substanceUnit=U.mmole,  # U.mumole,
        name="paracetamol (plasma)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["apap"],
        port=True,
    ),
    Species(
        "apap",
        initialConcentration=0,
        compartment="Vli_nofat",
        substanceUnit=U.mmole,  # U.mumole,
        name="paracetamol",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["apap"],
        port=True,
    ),
    Species(
        "napqi",
        initialConcentration=0,
        compartment="Vli_nofat",
        substanceUnit=U.mmole,  # U.mumole,
        name="NAPQI",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["napqi"],
        port=True,
    ),
    Species(
        sid="CYP2E1",
        name="Relative Cytochrome P450 2E1 (zonation)",
        compartment="Vli_nofat",
        initialAmount=1.0,
        substanceUnit=U.dimensionless,
        sboTerm=SBO.MACROMOLECULE,
        hasOnlySubstanceUnits=True,
        annotations=[
            (BQB.IS, "uniprot/Q05421"),  # mouse
            (BQB.IS_VERSION_OF, "uniprot/P05182"),  # rat
            (BQB.IS_VERSION_OF, "uniprot/P05181"),  # human
        ],
    ),
]

_m.parameters = [
    Parameter(
        sid="necrosis_threshold",
        value=1.0,
        unit=U.mM,
        name="NAPQI threshold for necrosis to occur [mM]",
        constant=True,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
    ),
    cell.tsim_parameter(U),
]
necrosis_parameters, necrosis_rules, necrosis_rate_rules = cell.necrosis_elements(
    U, cell.above("napqi", "necrosis_threshold"), name="condition for necrosis"
)
_m.parameters.extend(necrosis_parameters)

_m.parameters.append(
    Parameter(
        "d_vapap_ext__d_apap_ext",
        value=None,
        unit=U.l_per_min,
        constant=False,
        name="derivative of the apap import by apap_ext",
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
    )
)

_m.rules = [
    *necrosis_rules,
    AssignmentRule(
        "Vli",
        "Vli_nofat + Vli_fat",
        U.liter,
        name="liver volume based on liver and fat phase",
    ),
    AssignmentRule(
        "f_fat",
        "Vli_fat/(Vli_fat + Vli_nofat)",
        U.dimensionless,
        name="fat fraction of volume",
    ),
]

_m.rate_rules = [cell.tsim_rate_rule(U), *necrosis_rate_rules]

molecular_weights = {
    "apap": 151.16,  # [g/mole] C8H9NO2 (CHEBI:46195)
    "napqi": 149.15,  # [g/mole] C8H7NO2 (CHEBI:29132)
    # 'apap_glu': 327.29,  # [g/mole] C14H17NO8 (CHEBI:32636)
    # 'apap_sul': 231.23,  # [g/mole] C8H9NO5S (CHEBI:32635)
    # 'apap_cys': 270.31,  # [g/mole] C11H14N2O4S (CHEBI:133066)
    # 'nac': 163.20,       # [g/mole] C5H9NO3S (CHEBI:28939)
}

for sid, value in molecular_weights.items():
    _m.parameters.append(
        Parameter(
            f"Mr_{sid}",
            value,
            unit=U.g_per_mole,
            constant=True,
            name=f"molecular weight {sid} [g/mole]",
            sboTerm=SBO.MOLECULAR_MASS,
        ),
    )

# -------------------------------------------------------------------------------------
# Reactions
# -------------------------------------------------------------------------------------
_m.reactions = [
    Reaction(
        sid="APAPIM",
        name="Paracetamol import (APAPIM)",
        equation="apap_ext <-> apap",
        compartment="Vmem",
        pars=[
            Parameter(
                "APAPIM_Vmax",
                1.0,
                U.mmole_per_min_l,
                name="Vmax apap import",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "APAPIM_Km_apap",
                0.5,
                U.mM,
                name="Km apap import",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[
            # manual calculate the derivatives! keep in sync
            AssignmentRule(
                "d_vapap_ext__d_apap_ext",
                "(1 dimensionless - necrosis) * APAPIM_Vmax/APAPIM_Km_apap * Vli_nofat *"
                "(1 dimensionless + 2 dimensionless * apap/APAPIM_Km_apap)/"
                "power(1 dimensionless + apap_ext/APAPIM_Km_apap + apap/APAPIM_Km_apap, 2 dimensionless)",
                unit=U.l_per_min,
            )
        ],
        formula=(
            "(1 dimensionless - necrosis) * APAPIM_Vmax/APAPIM_Km_apap * Vli_nofat * (apap_ext-apap)/"
            "(1 dimensionless + apap_ext/APAPIM_Km_apap + apap/APAPIM_Km_apap)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.TRANSPORT_REACTION,
    ),
    Reaction(
        sid="APAPD",
        name="Paracetamol clearance (APAPD)",
        equation="apap -> napqi [CYP2E1]",
        compartment="Vli_nofat",
        pars=[
            Parameter(
                "APAPD_Vmax",
                0.05,
                U.mmole_per_min_l,
                name="Vmax apap clearance",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "APAPD_Km_apap",
                0.5,
                U.mM,
                name="Km apap clearance",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "(1 dimensionless - necrosis) * CYP2E1 * APAPD_Vmax * Vli_nofat * (apap/(apap + APAPD_Km_apap))",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
    Reaction(
        sid="NAPQIDETOX",
        name="NAPQI detoxification (NAPQIDETOX)",
        equation="napqi -> ",
        compartment="Vli",
        pars=[
            Parameter(
                "NAPQIDETOX_Vmax",
                0.005,
                U.mmole_per_min_l,
                name="Vmax napqi detoxification",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "NAPQIDETOX_Km_napqi",
                0.5,
                U.mM,
                name="Km napqi detoxification",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "(1 dimensionless - necrosis) * NAPQIDETOX_Vmax * Vli_nofat * (napqi/(napqi + NAPQIDETOX_Km_napqi))",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
]


model_apap_liver_minimal = _m


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem

    from voxstrata_models.acetaminophen import MODEL_BASE_PATH

    results: FactoryResult = create_model(
        model=model_apap_liver_minimal,
        filepath=MODEL_BASE_PATH / f"{model_apap_liver_minimal.sid}.xml",
        sbml_level=3,
        sbml_version=2,
    )

    # ODE equations
    ode_system = OdeSystem.from_sbml(results.sbml_path)
    ode_system.write(results.sbml_path.parent / f"{results.sbml_path.stem}.md")
