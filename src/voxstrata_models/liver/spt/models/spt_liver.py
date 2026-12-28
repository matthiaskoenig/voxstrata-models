"""Minimal liver model of the conversion S -> P + T.

The liver model is the cell model of the porous media simulations and the liver
submodel of the whole-body model.
"""

from pkpdsim.templates import creators
from sbmlutils.factory import (
    AssignmentRule,
    InitialAssignment,
    Model,
    NaN,
    Package,
    Parameter,
    Reaction,
    Species,
    UnitDefinition,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations, cell
from voxstrata_models.liver.spt.models import templates, zonation
from voxstrata_models.liver.spt.models.templates import terms_of_use


class U(templates.U):
    """UnitDefinitions."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")


mid = "spt_liver"
version = "0.10.1"


def build_model(cell_variant: bool = False, terms: str = terms_of_use) -> Model:
    """Build the liver cell model.

    Args:
        cell_variant: build the variant for the simulators which support no `comp` and no `distrib`
            package (`spt_liver_cell`): no ports, the constant `protein_random` and no initial
            assignment. The elements are those of the liver model otherwise.
        terms: the terms of use of the notes, those of the SPT models (MIT, CC BY 4.0) by
            default; a model which merges the liver into a model of other terms passes those.

    Returns:
        The liver model or its cell variant.
    """
    _m = Model(
        sid=f"{mid}_cell" if cell_variant else mid,
        name="Model for hepatic S -> P + T metabolism in the liver",
        notes=f"""
    Model for hepatic metabolism of substrate (S) to product (P) and toxic byproduct (T)
    encoded in <a href="http://sbml.org">SBML</a> format.

    The model consists of of a single liver compartment with single metabolic conversion
    reaction which converts the substrate S to the product P and a toxic byproduct T `S -> P + T`.
    The product P can be exported from the liver with the toxic side product T being confined to
    the liver.

    If the hepatic concentration of the toxic substance T reaches a critical threshold necrosis is
    initiated. The necrosis is smooth and irreversible and stops the rates of the cell.

    **version:** {version}

    ## Changelog
    **version 0.10.1**

    - the models are licensed under MIT and their documentation under CC BY 4.0
      (before CC BY-SA 4.0)
    - the parameter of the simulation time and its rate rule are removed, the time
      of a simulation is `time`

    **version 0.10.0**

    - pattern 7 is the protein set from outside, `protein = protein_ext`, so that
      a simulator can feed in the protein per cell (e.g. the CYP2E1 amount measured
      on a slide)
    - the cell variant `spt_liver_cell` has the elements of the liver model
      without the `comp` and `distrib` packages: no ports, and the constant
      `protein_random` = 0.5 instead of the random initial assignment

    **version 0.9.0**

    - pattern 6 is the measured CYP2E1 zonation profile of the mouse liver, the
      mean profile of three control mice, and no longer the piecewise linear
      interpolation of twelve digitized bins. How the pattern was formed:
        - measured: the brown of the CYP2E1 immunostaining of three whole
          sections, read every 1.8 µm against the clear glass and set against its
          500 µm surroundings (palest tenth 0, darkest tenth 1); the lobules are
          the watershed of the blurred brown (604 lobules), the position is
          `p = dp/(dp + dc)` of Albadry et al. 2024 with the distances to the
          nearest portal and central point; one curve per mouse from 0 at its
          portal end to 1 at its top, the three averaged
          (`data/mouse_cyp2e1_profile.csv`, the forty positions of the pattern
          scan)
        - fitted: the Hill rise of pattern 2 minus its periportal value, so the
          protein is 0 at the periportal pole, with the measured `K` = 0.5847 and
          `n` = 1.954 (half of the rise at `position` 0.55, pattern 2 is almost a
          step at 0.75); the fitted equation is off the measured mean by 0.013
          (root mean square) and at most 0.024 on the 0 to 1 scale of the
          measurement, 0.015 and 0.029 as the pattern is normalized
        - normalized: the profile is divided by its perivenous value
          `1/(1 + K^n)` = 0.7405, so that the pattern runs from 0 at the
          periportal to 1 at the perivenous pole, as the other patterns of a
          profile do

    **version 0.8.0**

    - the zonation patterns are normalized to a maximum of 1 instead of the protein
      content of the lobulus geometry: the random pattern draws in [0, 1], the
      linear and sharp patterns are unscaled, the CYP2E1 pattern is divided by the
      largest of its medians, the constant pattern is 0.5

    **version 0.7.0**

    - experimental CYP2E1 zonation pattern of the mouse liver (pattern 6)
    - the scaling factors of the patterns are computed on the geometry of the
      lobulus, the factors of the patterns 1-4 change by 1.1% to 4.5%

    **version 0.6.0**

    - inflows and outflows for model coupling added
    - necrosis is smooth and irreversible, the dead fraction of the cells in [0, 1]

    **version 0.5.4**

    - typo fix: `TDETOX_Km_napqi` -> `TDETOX_Km_T`

    **version 0.5.3**

    - fixed switching thresholds for C++ export
    - additional annotations and documentation
    - removed source reactions

    **version 0.5**

    - updated gamma thresholds

    **version 0.1**

    - initial model version based on minimal apap model
    """
        + terms,
        creators=creators,
        units=U,
        model_units=templates.model_units,
        packages=[] if cell_variant else [Package.DISTRIB_V1],
    )

    _m.compartments = [
        cell.vplasma(U, 1.5, port=not cell_variant),
        cell.vcell(U, 1.5, port=not cell_variant),
        cell.membrane(U, "basolateral"),
    ]

    _m.species = [
        Species(
            "S_ext",
            initialConcentration=0,
            compartment="Vplasma",
            substanceUnit=U.mmole,
            name="substrate S (plasma)",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["S"],
            port=not cell_variant,
            notes="""
        Molecular entity which serves as input for an enzymatic reaction that generates a product.
        """,
        ),
        Species(
            "P_ext",
            initialConcentration=0,
            compartment="Vplasma",
            substanceUnit=U.mmole,
            name="product P (plasma)",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["P"],
            port=not cell_variant,
            notes="""
        Product which is generated by an enzymatic reaction.
        """,
        ),
        Species(
            "S",
            initialConcentration=0,
            compartment="Vcell",
            substanceUnit=U.mmole,
            name="substrate S",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["S"],
        ),
        Species(
            "P",
            initialConcentration=0,
            compartment="Vcell",
            substanceUnit=U.mmole,
            name="product P",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["P"],
        ),
        Species(
            "T",
            initialConcentration=0,
            compartment="Vcell",
            substanceUnit=U.mmole,
            name="toxic product T",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["T"],
        ),
        Species(
            sid="protein",
            name="protein (enzyme)",
            compartment="Vcell",
            initialConcentration=1.0,
            substanceUnit=U.dimensionless,
            sboTerm=SBO.MACROMOLECULE,
            conversionFactor="cf_protein",
            hasOnlySubstanceUnits=True,
            annotations=annotations.species["protein"],
            notes="""
        Enzyme that catalyzes the reactions of S -> P + T (e.g. cytochrome P450).
        """,
        ),
    ]

    _m.parameters = [
        Parameter(
            sid="f_metabolism",
            value=1.0,
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="flag to change rate of metabolism",
            port=not cell_variant,
        ),
        Parameter(
            sid="position",
            value=0.5,
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="position within the lobulus in [0, 1] (pp, pv)",
            port=not cell_variant,
            notes="""
        position:
            0: periportal
            1: perivenous/pericentral
        """,
        ),
        Parameter(
            sid="pattern",
            value=0,
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="flag for zonation pattern",
            port=not cell_variant,
            notes=f"""
        pattern:{zonation.protein_notes()}""",
        ),
        Parameter(
            sid="protein_random",
            value=0.5,
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name=(
                "constant random value of the cell variant"
                if cell_variant
                else "random value set via initial assignment"
            ),
        ),
        Parameter(
            sid="protein_ext",
            value=0.5,
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="protein set from outside, in [0, 1]",
            notes="""
        Protein of the pattern 7, set from outside, e.g. the CYP2E1 amount
        measured on a slide per cell.
        """,
        ),
        Parameter(
            sid="cf_protein",
            value=1.0,
            unit=U.per_mmole,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="conversion factor for dimensionless species",
        ),
        Parameter(
            sid="T_threshold",
            value=5.0,
            unit=U.mM,
            name="T threshold for necrosis [mM]",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
    ]
    necrosis_parameters, necrosis_rules, necrosis_rate_rules = cell.necrosis_elements(
        U, cell.above("T", "T_threshold"), name="condition for necrosis", cause="spt"
    )
    _m.parameters.extend(necrosis_parameters)
    # the cell variant has no distrib package, `protein_random` stays the constant 0.5
    _m.assignments = (
        []
        if cell_variant
        else [
            # libsbml cannot derive the units of a distrib function in SBML L3V2, the units
            # of `uniform(...)` alone are reported as undeclared (99505); the factor
            # declares them, the value is the same
            InitialAssignment(
                "protein_random",
                "uniform(0 dimensionless, 1 dimensionless) * 1 dimensionless",
                name="random initial protein value",
            ),
        ]
    )

    _m.rules = [
        *necrosis_rules,
        # piecewise(x1, y1, [x2, y2,] [...] [z]): if (y1), x1; otherwise, if (y2), x2,
        # etc.; otherwise, z.
        AssignmentRule(
            "protein",
            zonation.protein_infix(),
            U.dimensionless,
            name="protein depending on position",
            notes="""
        The protein of every pattern lies in [0, 1]: the random pattern draws in
        [0, 1], the patterns of a profile are normalized to a maximum of 1, the
        constant pattern is 0.5. The patterns and their profiles are in
        `src/voxstrata_models/liver/spt/models/zonation.py`.

        The patterns 1 to 4 are generic profiles, pattern 6 is the measured
        CYP2E1 profile of the mouse liver
        (`src/voxstrata_models/liver/spt/data/mouse_cyp2e1_profile.csv`, see the changelog
        of the model and `src/voxstrata_models/liver/spt/data/README.md`).
        """,
        ),
    ]

    _m.rate_rules = [*necrosis_rate_rules]

    # -------------------------------------------------------------------------------------
    # Reactions
    # -------------------------------------------------------------------------------------
    _m.reactions = [
        Reaction(
            sid="SIM",
            name="substrate import (SIM)",
            equation="S_ext <-> S",
            compartment="Vbaso",
            pars=[
                Parameter(
                    "SIM_Vmax",
                    NaN,
                    U.mmole_per_min_l,
                    name="Vmax for S import",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    constant=False,
                ),
                Parameter(
                    "SIM_Km_S",
                    0.5,
                    U.mM,
                    name="Km for S import",
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                ),
            ],
            rules=[
                AssignmentRule(
                    "SIM_Vmax", "S2PT_Vmax * 100 dimensionless", unit=U.mmole_per_min_l
                )
            ],
            formula=(
                "f_metabolism * (1 dimensionless - necrosis) * Vcell * SIM_Vmax/SIM_Km_S  * (S_ext-S)/"
                "(1 dimensionless + S_ext/SIM_Km_S + S/SIM_Km_S)",
                U.mmole_per_min,
            ),
            sboTerm=SBO.TRANSPORT_REACTION,
        ),
        Reaction(
            sid="PEX",
            name="product export (PEX)",
            equation="P <-> P_ext",
            compartment="Vbaso",
            pars=[
                Parameter(
                    "PEX_Vmax",
                    NaN,
                    U.mmole_per_min_l,
                    name="Vmax for P export",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    constant=False,
                ),
                Parameter(
                    "PEX_Km_P",
                    0.5,
                    U.mM,
                    name="Km for P export",
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                ),
            ],
            rules=[
                AssignmentRule(
                    "PEX_Vmax", "S2PT_Vmax * 100 dimensionless", unit=U.mmole_per_min_l
                )
            ],
            formula=(
                "f_metabolism * (1 dimensionless - necrosis) * Vcell * PEX_Vmax/PEX_Km_P * (P-P_ext)/"
                "(1 dimensionless + P_ext/PEX_Km_P + P/PEX_Km_P)",
                U.mmole_per_min,
            ),
            sboTerm=SBO.TRANSPORT_REACTION,
        ),
        Reaction(
            sid="S2PT",
            name="substrate to product conversion (S2PT)",
            equation="S -> P + T [protein]",
            compartment="Vcell",
            pars=[
                Parameter(
                    "S2PT_Vmax",
                    0.05,
                    U.mmole_per_min_l,
                    name="Vmax for S to P + T conversion",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                ),
                Parameter(
                    "S2PT_Km_S",
                    0.5,
                    U.mM,
                    name="Km for S to P + T conversion",
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                ),
            ],
            rules=[],
            formula=(
                "f_metabolism * (1 dimensionless - necrosis) * Vcell * protein * S2PT_Vmax * (S/(S + S2PT_Km_S))",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
        ),
        Reaction(
            sid="TDETOX",
            name="detoxification T (TDETOX)",
            equation="T -> ",
            compartment="Vcell",
            pars=[
                Parameter(
                    "TDETOX_Vmax",
                    0.005,
                    U.mmole_per_min_l,
                    name="Vmax for T detoxification",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                ),
                Parameter(
                    "TDETOX_Km_T",
                    0.5,
                    U.mM,
                    name="Km for T detoxification",
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                ),
            ],
            rules=[],
            formula=(
                "f_metabolism * (1 dimensionless - necrosis) * Vcell * TDETOX_Vmax * (T/(T + TDETOX_Km_T))",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
        ),
    ]

    # extensions for manual coupling
    _m.parameters.extend(
        [
            Parameter(
                sid="f_tpm",
                value=0,
                unit=U.dimensionless,
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                name="global flag for porous media modifications",
                port=not cell_variant,
            )
        ]
    )

    for sid in ["S", "P"]:
        _m.reactions.extend(
            [
                Reaction(
                    sid=f"BODY2LIVER_{sid}",
                    name=f"BODY2LIVER_{sid}",
                    equation=f" -> {sid}_ext",
                    compartment="Vplasma",
                    pars=[
                        Parameter(
                            f"BODY2LIVER_{sid}_flux",
                            0.0,
                            U.mmole_per_min,
                            name=f"BODY2LIVER_{sid}_flux",
                            sboTerm=SBO.MAXIMAL_VELOCITY,
                        ),
                    ],
                    formula=(f"f_tpm * BODY2LIVER_{sid}_flux", U.mmole_per_min),
                    sboTerm=SBO.BIOCHEMICAL_REACTION,
                ),
                Reaction(
                    sid=f"LIVER2BODY_{sid}",
                    name=f"LIVER2BODY_{sid}",
                    equation=f"{sid}_ext -> ",
                    compartment="Vplasma",
                    pars=[
                        Parameter(
                            f"LIVER2BODY_{sid}_flux",
                            0.0,
                            U.mmole_per_min,
                            name=f"LIVER2BODY_{sid}_flux",
                            sboTerm=SBO.MAXIMAL_VELOCITY,
                        ),
                    ],
                    # [l/min] * [mmole/l]
                    formula=(f"f_tpm * LIVER2BODY_{sid}_flux", U.mmole_per_min),
                    sboTerm=SBO.BIOCHEMICAL_REACTION,
                ),
            ]
        )

    return _m


model_spt_liver: Model = build_model()
model_spt_liver_cell: Model = build_model(cell_variant=True)


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem

    from voxstrata_models.common.factory import create_sbml
    from voxstrata_models.liver.spt import MODEL_BASE_PATH

    sbml_path = create_sbml(model_spt_liver, MODEL_BASE_PATH)
    OdeSystem.from_sbml(sbml_path).write(sbml_path.with_suffix(".md"))
