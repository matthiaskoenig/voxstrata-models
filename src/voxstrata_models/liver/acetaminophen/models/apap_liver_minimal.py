"""Minimal liver model of paracetamol clearance.

A single hepatocyte with the import of paracetamol (APAP) from the plasma (fluid
phase), its conversion to NAPQI by CYP2E1 (whose relative amount `CYP2E1` encodes
the zonation) and the detoxification of NAPQI. The liver volume consists of the
solid phase `Vcell` and the fat phase `Vfat`; the hepatocyte becomes necrotic
when NAPQI exceeds a threshold.
"""

from pkpdsim.templates import terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    Model,
    Parameter,
    Reaction,
    Species,
    UnitDefinition,
)
from sbmlutils.metadata import (
    BQB,
    SBO,
)

from voxstrata_models.common import annotations, cell
from voxstrata_models.liver.acetaminophen.models import templates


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
    - the parameter of the simulation time and its rate rule are removed, the time
      of a simulation is `time`

    **version 10**

    - added fat and liver volume as `Vfat` and `Vcell` for easier mapping of
      the phases (fluid - Vext, solid - Vcell, fat - Vfat). Total liver volume
      is solid and fat phase of the live, i.e. Vcell + Vfat.
    - liver metabolites are located in the Vcell phase
    - fat fraction added `f_fat` as readout
    - a parameter of the simulation time with a rate rule added for time tracking
    """
    + terms_of_use,
    creators=templates.creators,
    units=U,
    model_units=templates.model_units,
)


_m.compartments = [
    cell.vext(U, 1.5),
    cell.vli(U, 1.5, constant=False),
    cell.vcell(U, 1.5),
    cell.vfat(U, 0.0),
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
        compartment="Vcell",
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
        compartment="Vcell",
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
        compartment="Vcell",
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
]
necrosis_parameters, necrosis_rules, necrosis_rate_rules = cell.necrosis_elements(
    U,
    cell.above("napqi", "necrosis_threshold"),
    name="condition for necrosis",
    cause="apap",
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
        "Vcell + Vfat",
        U.liter,
        name="liver volume based on liver and fat phase",
    ),
    AssignmentRule(
        "f_fat",
        "Vfat/(Vfat + Vcell)",
        U.dimensionless,
        name="fat fraction of volume",
    ),
]

_m.rate_rules = [*necrosis_rate_rules]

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
                "(1 dimensionless - necrosis) * APAPIM_Vmax/APAPIM_Km_apap * Vcell *"
                "(1 dimensionless + 2 dimensionless * apap/APAPIM_Km_apap)/"
                "power(1 dimensionless + apap_ext/APAPIM_Km_apap + apap/APAPIM_Km_apap, 2 dimensionless)",
                unit=U.l_per_min,
            )
        ],
        formula=(
            "(1 dimensionless - necrosis) * APAPIM_Vmax/APAPIM_Km_apap * Vcell * (apap_ext-apap)/"
            "(1 dimensionless + apap_ext/APAPIM_Km_apap + apap/APAPIM_Km_apap)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.TRANSPORT_REACTION,
    ),
    Reaction(
        sid="APAPD",
        name="Paracetamol clearance (APAPD)",
        equation="apap -> napqi [CYP2E1]",
        compartment="Vcell",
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
            "(1 dimensionless - necrosis) * CYP2E1 * APAPD_Vmax * Vcell * (apap/(apap + APAPD_Km_apap))",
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
            "(1 dimensionless - necrosis) * NAPQIDETOX_Vmax * Vcell * (napqi/(napqi + NAPQIDETOX_Km_napqi))",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
]


model_apap_liver_minimal = _m


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem

    from voxstrata_models.common.factory import create_sbml
    from voxstrata_models.liver.acetaminophen import MODEL_BASE_PATH

    sbml_path = create_sbml(model_apap_liver_minimal, MODEL_BASE_PATH)
    OdeSystem.from_sbml(sbml_path).write(sbml_path.with_suffix(".md"))
