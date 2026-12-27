"""Minimal liver model for the ischemia-reperfusion injury (IRI).

A single liver compartment with a simplified glycolysis, tricarboxylic acid
cycle and oxidative phosphorylation, the production and detoxification of
reactive oxygen species, the necrosis of the cells on the depletion of ATP and
the release of ALT and AST from necrotic cells. The rates depend on the
temperature via the Arrhenius equation.
"""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    Model,
    Parameter,
    Reaction,
    Species,
    UnitDefinition,
)
from sbmlutils.metadata import (
    SBO,
)

from voxstrata_models.common import annotations, cell
from voxstrata_models.common.templates import TemperatureU
from voxstrata_models.liver.iri.models import templates


class U(TemperatureU):
    """UnitDefinitions."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")


mid = "iri_liver"
version = 6

_m = Model(
    sid=f"{mid}",
    name="Model for hepatic ischemia reperfusion injury (IRI)",
    notes=f"""
    Phenomenological model for hepatic metabolism of relevant for IRI in
    <a href="http://sbml.org">SBML</a> format.

    The model consists of of a single liver compartment with simplified glycolysis and oxidative phosphorylation.

    **version:** {version}

    ## Changelog
    **version 6**

    - necrosis is smooth and irreversible: a state with a rate, the dead fraction of
      the cells in [0, 1], which a trigger on the ATP threshold drives (a transient
      trigger leaves a stable value between 0 and 1)
    - the activation of the glycolysis by falling ATP is bounded at ATP 0
    - the production of ROS has a continuous ramp at its oxygen threshold
    - the parameter of the simulation time and its rate rule are removed, the time
      of a simulation is `time`

    **version 5**

    - replaced switches and piecewise functions with hill type sigmoidal kinetics for
      improved numerical stability
    - ROS detoxification added

    **version 4**

    - fixed dimensions of membrane compartments
    - added a parameter of the simulation time for following models

    **version 3**

    - annotation of model
    - updated Ahrenius equation (~0.2 * rates at 4C° compared to 37°C)
    - scaling factor to speedup/slowdown rates
    - transport of ALT & AST via perfusion

    **version 2**

    - inhibition of LDH by NADH (negative feeback of energy status on the amount of pyruvate going to lactate.

    **version 1**

    - initial model
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=templates.model_units,
)


_m.compartments = [
    cell.vplasma(U, 0.1),
    cell.vcell(U, 1.5),
    cell.membrane(U, "basolateral"),
]

_m.species = [
    Species(
        "glc_ext",
        initialConcentration=5.0,
        compartment="Vplasma",
        substanceUnit=U.mmole,
        name="D-glucose (plasma)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["glc"],
        boundaryCondition=False,
        port=True,
    ),
    Species(
        "glc",
        initialConcentration=5.0,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="D-glucose (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["glc"],
    ),
    Species(
        "o2_ext",
        initialConcentration=1.2,
        compartment="Vplasma",
        substanceUnit=U.mmole,
        name="dioxygen (plasma)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["o2"],
        boundaryCondition=False,
        port=True,
    ),
    Species(
        "o2",
        initialConcentration=1.2,
        compartment="Vcell",
        substanceUnit=U.mmole,  # U.mumole,
        name="dioxygen (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["o2"],
    ),
    Species(
        "lac_ext",
        initialConcentration=1.0,
        compartment="Vplasma",
        substanceUnit=U.mmole,
        name="D-lactate (plasma)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["lac"],
        port=True,
    ),
    Species(
        "lac",
        initialConcentration=1.0,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="D-lactate (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["lac"],
    ),
    Species(
        "alt_ext",
        initialConcentration=0.0,
        compartment="Vplasma",
        substanceUnit=U.mmole,
        name="ALT",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["alt"],
    ),
    Species(
        "ast_ext",
        initialConcentration=0.0,
        compartment="Vplasma",
        substanceUnit=U.mmole,
        name="AST",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["ast"],
    ),
    Species(
        "pyr",
        initialConcentration=0.8,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="D-pyruvate (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["pyr"],
    ),
    Species(
        "atp",
        initialConcentration=3.0,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="ATP (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["atp"],
    ),
    Species(
        "adp",
        initialConcentration=1.0,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="ADP",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["adp"],
    ),
    Species(
        "nadh",
        initialConcentration=3.9,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="NADH",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["nadh"],
    ),
    Species(
        "nad",
        initialConcentration=0.1,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="NAD",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["nad"],
    ),
    Species(
        "ros",
        initialConcentration=0.0,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="reactive oxygen species (ROS)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["ros"],
    ),
    Species(
        "alt",
        initialConcentration=1.0,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="ALT (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["alt"],
    ),
    Species(
        "ast",
        initialConcentration=0.7,
        compartment="Vcell",
        substanceUnit=U.mmole,
        name="AST (liver)",
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["ast"],
    ),
]

_m.parameters.extend(
    [
        Parameter(
            sid="necrosis_atp_threshold",
            value=0.1,
            unit=U.mM,
            name="E50 ATP threshold for necrosis to occur [mM]",
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
    ]
)

necrosis_parameters, necrosis_rules, necrosis_rate_rules = cell.necrosis_elements(
    U,
    cell.below("atp", "necrosis_atp_threshold"),
    name="condition for necrosis depending on ATP",
    cause="iri",
)
_m.parameters.extend(necrosis_parameters)
_m.rules.extend(necrosis_rules)
_m.rate_rules = [*necrosis_rate_rules]

# -------------------------------
# temperature scaling (Ahrenius)
# -------------------------------
temperature_parameters, temperature_rules = cell.temperature_scaling(U)
_m.parameters.extend(temperature_parameters)
_m.rules.extend(temperature_rules)


# -------------------------------------------------------------------------------------
# Reactions
# -------------------------------------------------------------------------------------
_m.reactions = [
    Reaction(
        sid="GLCIM",
        name="glucose import (GLCIM)",
        equation="glc_ext <-> glc",
        compartment="Vbaso",
        pars=[
            Parameter(
                "GLCIM_Vmax",
                100,
                U.mmole_per_min_l,
                name="Vmax S import",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "GLCIM_Km_glc",
                0.1,
                U.mM,
                name="Km S import",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "GLCIM_Vmax/GLCIM_Km_glc * (glc_ext-glc)/(1 dimensionless + glc_ext/GLCIM_Km_glc + glc/GLCIM_Km_glc)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.TRANSPORT_REACTION,
    ),
    Reaction(
        sid="O2IM",
        name="oxygen import (O2IM)",
        equation="o2_ext <-> o2",
        compartment="Vbaso",
        pars=[
            Parameter(
                "O2IM_Vmax",
                100,
                U.mmole_per_min_l,
                name="Vmax O2 import",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "O2IM_Km_o2",
                0.1,
                U.mM,
                name="Km o2 import",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * O2IM_Vmax/O2IM_Km_o2 * "
            "(o2_ext-o2)/(1 dimensionless + o2_ext/O2IM_Km_o2 + o2/O2IM_Km_o2)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.TRANSPORT_REACTION,
    ),
    Reaction(
        sid="LACEX",
        name="lactate export (LACEX)",
        equation="lac <-> lac_ext",
        compartment="Vbaso",
        pars=[
            Parameter(
                "LACEX_Vmax",
                100,
                U.mmole_per_min_l,
                name="Vmax lactate export",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "LACEX_Km_lac",
                0.5,
                U.mM,
                name="Km lac import",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "LACEX_Vmax/LACEX_Km_lac * (lac-lac_ext)/(1 dimensionless + lac_ext/LACEX_Km_lac + lac/LACEX_Km_lac)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.TRANSPORT_REACTION,
    ),
    Reaction(
        sid="GLC2PYR",
        name="glycolysis",
        equation="glc + 2 adp -> pyr + 2 atp [atp]",
        compartment="Vcell",
        pars=[
            Parameter(
                "GLC2PYR_Vmax",
                0.2,
                U.mmole_per_min_l,
                name="Vmax glycolysis",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "GLC2PYR_Km_glc",
                0.5,
                U.mM,
                name="Km glc glycolysis",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "GLC2PYR_Km_adp",
                0.01,
                U.mM,
                name="Km adp glycolysis",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "GLC2PYR_Ki_atp",
                1.5,
                U.mM,
                name="Ki atp glycolysis",
                sboTerm=SBO.INHIBITORY_CONSTANT,
            ),
            Parameter(
                "GLC2PYR_n_atp",
                4.0,
                U.dimensionless,
                name="n atp glycolysis",
                sboTerm=SBO.HILL_CONSTANT,
            ),
            Parameter(
                "GLC2PYR_atp_min",
                0.1,
                U.mM,
                name="ATP of the bounded activation of the glycolysis",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                notes="""
                Bounds the activation of the glycolysis by falling ATP at ATP 0, where
                it would diverge; well above this concentration the activation does
                not depend on it. The value keeps the time course up to the necrosis
                (ATP threshold 0.1 mM) within 1e-3 and makes the integration through
                the necrosis robust at the default tolerances (0.05 mM fails at 2% and
                0.075 mM at 0.1% of a scan of duration of the ischemia and
                temperature).
                """,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell"
            "* power(GLC2PYR_Ki_atp, GLC2PYR_n_atp)"
            "/(power(atp, GLC2PYR_n_atp) + power(GLC2PYR_atp_min, GLC2PYR_n_atp))"
            "* GLC2PYR_Vmax * glc/(glc + GLC2PYR_Km_glc) * adp/(adp + GLC2PYR_Km_adp)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
        notes="""
        Activation of glycolysis due to falling ATP levels in the cell.
        This is highly nonlinear to compensate for the much larger ATP
        contribution of the oxidative phosphorylation.
        """,
    ),
    Reaction(
        sid="LDH",
        name="lactate dehydrogenase (LDH)",
        equation="pyr -> lac [nadh]",
        compartment="Vcell",
        pars=[
            Parameter(
                "LDH_Vmax",
                1,
                U.mmole_per_min_l,
                name="Vmax lactate dehydrogenase",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "LDH_Km_pyr",
                1.0,
                U.mM,
                name="Km pyr lactate dehydrogenase",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "LDH_Km_lac",
                1.0,
                U.mM,
                name="Km lac lactate dehydrogenase",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "LDH_Ka_nadh",
                0.1,
                U.mM,
                name="Ka nadh lactate dehydrogenase",
                sboTerm=SBO.ACTIVATION_CONSTANT,
            ),
            Parameter(
                "LDH_Keq",
                1.5,
                U.dimensionless,
                name="Keq lactate dehydrogenase",
                sboTerm=SBO.EQUILIBRIUM_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "LDH_Vmax/LDH_Km_pyr * (1 dimensionless + nadh/LDH_Ka_nadh) * (pyr - lac/LDH_Keq)/(1 dimensionless + pyr/LDH_Km_pyr + lac/LDH_Km_lac)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
    Reaction(
        sid="ATPU",
        name="ATP usage (ATPU)",
        equation="atp -> adp",
        compartment="Vcell",
        pars=[
            Parameter(
                "ATPU_Vmax",
                0.1,
                U.mmole_per_min_l,
                name="Vmax ATP usage",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "ATPU_Km_atp",
                0.01,
                U.mM,
                name="Km atp atp usage",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * Vcell * ATPU_Vmax * atp/(ATPU_Km_atp + atp)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
        notes="""
        All reactions beside ATPU are shut down via necrosis. ATPU has no factor
        (1 - necrosis) on purpose: this ensures that all ATP is converted to ADP, so
        that ATP drains to 0 after the necrosis.
        """,
    ),
    Reaction(
        sid="TCA",
        name="tca cycle (TCA)",
        equation="pyr + 6 nad -> 6 nadh",
        compartment="Vcell",
        pars=[
            Parameter(
                "TCA_Vmax",
                0.01,
                U.mmole_per_min_l,
                name="Vmax TCA cycle",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "TCA_Km_pyr",
                0.1,
                U.mM,
                name="Km pyr TCA cycle",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "TCA_Km_nad",
                0.01,
                U.mM,
                name="Km nad oxidative phosphorylation",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "TCA_Vmax * pyr/(pyr + TCA_Km_pyr) * nad/(nad + TCA_Km_nad)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
    Reaction(
        sid="OXPHOS",
        name="oxidative phosphorylation (OXPHOS)",
        equation="nadh + 0.5 o2 + 3 adp -> nad + 3 atp",
        compartment="Vcell",
        pars=[
            Parameter(
                "OXPHOS_Vmax",
                0.03,
                U.mmole_per_min_l,
                name="Vmax oxidative phosphorylation",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "OXPHOS_Km_nadh",
                0.05,
                U.mM,
                name="Km nadh oxidative phosphorylation",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "OXPHOS_Km_o2",
                0.05,
                U.mM,
                name="Km o2 oxidative phosphorylation",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
            Parameter(
                "OXPHOS_Km_adp",
                0.05,
                U.mM,
                name="Km adp oxidative phosphorylation",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "OXPHOS_Vmax *  nadh/(nadh + OXPHOS_Km_nadh) * o2/(o2 + OXPHOS_Km_o2) * adp/(adp + OXPHOS_Km_adp)",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
        notes="""
        Around 10 protons pumped for NADH. ~3 protons per pump in ATPsynthase.
        """,
    ),
    Reaction(
        sid="ROSP",
        name="reactive oxygen production (ROSP)",
        equation="-> ros [nadh, o2]",
        compartment="Vcell",
        pars=[
            Parameter(
                "ROSP_Vmax",
                0.005,
                U.mmole_per_min_l,
                name="Vmax factor oxidative phosphorylation",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                sid="ros_o2_threshold",
                value=0.1,
                unit=U.mM,
                name="O2 threshold for ROS production [mM]",
                notes="""
                At low oxygen concentrations ROS production can occur, because oxygen is missing as
                terminal electron acceptor in the electron transport chain.
                Under conditions of high electron load in electron transport chain (large amounts of NADH)
                and missing oxygen ROS can be created.
                """,
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
            Parameter(
                "ros_o2_w",
                0.001,
                U.dimensionless,
                name="relative width of the ramp of the O2 threshold for ROS",
                notes="""
                The ramp replaces the hard threshold of the ROS production, which CVODE
                could not integrate through. At its onset the ROS differs by at most
                0.1% of its peak from the hard threshold; only ROSD reads the ROS, so no
                other species changes.
                """,
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
        ],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "ROSP_Vmax * nadh/(nadh + OXPHOS_Km_nadh)"
            f"* {cell.below('o2', 'ros_o2_threshold', width='ros_o2_w')}",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
    Reaction(
        sid="ROSD",
        name="reactive oxygen detoxification (ROSD)",
        equation="ros ->",
        compartment="Vcell",
        pars=[],
        rules=[],
        formula=(
            "f_temperature * (1 dimensionless - necrosis) * Vcell * "
            "ROSP_Vmax * ros/ros_o2_threshold",
            U.mmole_per_min,
        ),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
    ),
]

_m.parameters.extend(
    [
        Parameter(
            "PROTEINR_k",
            0.2,
            U.per_min,
            name="Vmax protein release",
            sboTerm=SBO.MAXIMAL_VELOCITY,
        ),
    ]
)

_m.reactions.extend(
    [
        Reaction(
            sid="ALTR",
            name="ALT release (ALTR)",
            equation="alt -> alt_ext",
            compartment="Vbaso",
            rules=[],
            formula=(
                "f_temperature * necrosis * Vcell * PROTEINR_k * alt",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
        ),
        Reaction(
            sid="ASTR",
            name="AST release (ASTR)",
            equation="ast -> ast_ext",
            compartment="Vbaso",
            rules=[],
            formula=(
                "f_temperature * necrosis * Vcell * PROTEINR_k * ast",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
        ),
    ]
)

model_iri_liver = _m


if __name__ == "__main__":
    from voxstrata_models.common.factory import create_sbml
    from voxstrata_models.liver.iri import MODEL_BASE_PATH

    create_sbml(model_iri_liver, MODEL_BASE_PATH)
