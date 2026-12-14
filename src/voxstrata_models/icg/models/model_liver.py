"""ICG liver model."""

from sbmlutils.factory import (
    Compartment,
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    Species,
    create_model,
)
from sbmlutils.metadata import (
    BQB,
    SBO,
)

from voxstrata_models.common import cell
from voxstrata_models.common.templates import U, model_units
from voxstrata_models.icg.models import annotations, templates

_m = Model(
    "icg_liver",
    name="model for icg elimination by the liver",
    notes="""
    # Model for icg elimination by the liver

    ## Description
    Model for hepatic elimination of indocyanine green
    encoded in <a href="http://sbml.org">SBML</a> format.

    **Assumptions:**

    - icg is only metabolized in the liver

    """
    + templates.terms_of_use,
    creators=templates.creators,
    units=U,
    model_units=model_units,
    annotations=[
        # tissue
        (BQB.OCCURS_IN, "fma/FMA:7197"),  # liver
        (BQB.OCCURS_IN, "bto/BTO:0000759"),
        (BQB.OCCURS_IN, "ncit/C12392"),
        (BQB.HAS_PROPERTY, "ncit/C79371"),  # Pharmacokinetics: Metabolism
        (BQB.HAS_PROPERTY, "ncit/C79372"),  # Pharmacokinetics: Excretion
        *annotations.model,
    ],
)

_m.compartments = [
    cell.vext(U, 4),
    cell.vli(
        U,
        1.5,
        notes="""
        BW = 75 [kg]
        FVli = 0.0210 [l/kg]
        """,
    ),
    Compartment(
        "Vbi",
        1.5 * 0.00071 / 0.0210,
        name="bile",
        unit=U.liter,
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        annotations=annotations.compartments["bi"],
        port=True,
        notes="""
        BW = 75 [kg]
        FVbi = 0.00071 [l/kg]
        """,
    ),
    Compartment(
        "Vfeces",
        1.0,
        name="feces",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
        annotations=annotations.compartments["feces"],
        port=True,
    ),
    Compartment(
        "Vbil",
        1.0,
        name="bilirubin compartment",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        unit=U.liter,
    ),
]

_m.species = [
    Species(
        "icg_ext",
        initialConcentration=0.0,
        name="icg (plasma)",
        compartment="Vext",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["icg"],
        port=True,
    ),
    Species(
        "icg",
        initialConcentration=0.0,
        name="icg (liver)",
        compartment="Vli",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["icg"],
    ),
    Species(
        "icg_bi",
        initialConcentration=0.0,
        name="icg (bile)",
        compartment="Vbi",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["icg"],
    ),
    Species(
        "icg_feces",
        initialConcentration=0.0,
        name="icg (feces)",
        compartment="Vfeces",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=True,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=annotations.species["icg"],
        port=True,
    ),
    Species(
        sid="bil_ext",
        initialConcentration=0.01,
        name="bilirubin (extern)",
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        compartment="Vbil",
        annotations=annotations.species["bil"],
        boundaryCondition=True,
        notes="""
        Reference range: 0.01 [mmole/l] (~ 1 mg/dl)
        """,
    ),
]

_m.reactions = [
    Reaction(
        "ICGIM",
        name="ICG import",
        equation="icg_ext -> icg [bil_ext]",
        sboTerm=SBO.TRANSPORT_REACTION,
        compartment="Vli",
        pars=[
            Parameter(
                "ICGIM_Vmax",
                value=0.03695988403275034,
                unit=U.mmole_per_min_l,
                name="Vmax for icg import",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "ICGIM_Km",
                0.021659178617926003,
                unit=U.mM,
                name="Km icg of icg import",
                sboTerm=SBO.MICHAELIS_CONSTANT_FOR_SUBSTRATE,
            ),
            Parameter(
                "ICGIM_ki_bil",
                0.02,
                unit=U.mM,
                name="Ki bilirubin of icg import",
                sboTerm=SBO.INHIBITORY_CONSTANT,
                notes="""
                bilirubin reference range:
                ```
                ~ 0.1 - 5 [mg/dl]
                (10 [mg/l] /584.6623 [g/mole]) ~ 0.0171 mmole/l
                ```

                setting Ki in reference range
                """,
            ),
            Parameter(
                "f_oatp1b3",
                1,
                unit=U.dimensionless,
                name="scaling factor protein amount",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                notes="""
             Parameter for scaling transport protein amount.
             """,
            ),
        ],
        formula=(
            "f_oatp1b3 * ICGIM_Vmax * Vli * icg_ext/"
            "(ICGIM_Km * (1 dimensionless + bil_ext/ICGIM_ki_bil) + icg_ext)",
            U.mmole_per_min,
        ),
        annotations=[
            (BQB.IS, "uniprot/Q9NPD5"),
            (BQB.IS, "omit/0040643"),
            (BQB.IS_ENCODED_BY, "ncit/C106617"),
        ],
        notes="""
        Solute carrier organic anion transporter family member 1B3 (SLCO1B3).
        Often referred to as OATP1B3.
        Bilirubin effect was modeled as competitive inhibition.
        """,
    ),
    # Transport from liver into bile
    Reaction(
        "ICGLI2CA",
        name="ICG export (bile)",
        equation="icg -> icg_bi",
        sboTerm=SBO.TRANSPORT_REACTION,
        compartment="Vli",
        pars=[
            Parameter(
                "ICGLI2CA_Vmax",
                0.0009436727699758908,
                name="Vmax bile export icg",
                unit=U.mmole_per_min_l,
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                "ICGLI2CA_Km",
                0.01238865924362501,
                unit=U.mM,
                name="Km bile export icg",
                sboTerm=SBO.MICHAELIS_CONSTANT_FOR_SUBSTRATE,
            ),
        ],
        formula=("ICGLI2CA_Vmax * Vli * icg/(ICGLI2CA_Km + icg)", U.mmole_per_min),
        annotations=[(BQB.IS_VERSION_OF, "uniprot/P21439")],
        notes="""
        Phosphatidylcholine translocator ABCB4
        """,
    ),
    Reaction(
        "ICGLI2BI",
        name="ICG bile transport",
        equation="icg_bi -> icg_feces",
        sboTerm=SBO.TRANSPORT_REACTION,
        compartment="Vli",
        pars=[
            Parameter(
                "ICGLI2BI_Vmax",
                0.00011459660450792535,
                unit=U.per_min,
                sboTerm=SBO.MAXIMAL_VELOCITY,
                name="Vmax bile transport icg",
            ),
        ],
        formula=("ICGLI2BI_Vmax * Vli * icg_bi", U.mmole_per_min),
        notes="""
        As simplification transport directly into feces (no information on
        time course available). No transport proteins involved in the biliary
        secretion into the duodenum.
        """,
    ),
]

_m.parameters.append(
    Parameter(
        sid="f_tpm",
        value=0,
        unit=U.dimensionless,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        name="global flag for porous media modifications",
        port=True,
    )
)

for sid in ["icg"]:
    _m.reactions.extend(
        [
            Reaction(
                sid=f"BODY2LIVER_{sid}",
                name=f"BODY2LIVER_{sid}",
                equation=f" -> {sid}_ext",
                compartment="Vext",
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
                compartment="Vext",
                pars=[
                    Parameter(
                        f"LIVER2BODY_{sid}_flux",
                        0.0,
                        U.mmole_per_min,
                        name=f"LIVER2BODY_{sid}_flux",
                        sboTerm=SBO.MAXIMAL_VELOCITY,
                    ),
                ],
                formula=(
                    f"f_tpm * LIVER2BODY_{sid}_flux",
                    U.mmole_per_min,
                ),  # [l/min] * [mmole/l]
                sboTerm=SBO.BIOCHEMICAL_REACTION,
            ),
        ]
    )

    _m.parameters.append(
        Parameter(
            sid=f"LIVER2BILE_{sid}_flux",
            value=0,
            unit=U.mmole_per_min,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="value for out solute flux from pm simulation",
        )
    )

model_liver = _m


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem

    from voxstrata_models.icg import MODEL_BASE_PATH

    results: FactoryResult = create_model(
        model=model_liver,
        filepath=MODEL_BASE_PATH / f"{model_liver.sid}.xml",
        sbml_level=3,
        sbml_version=2,
    )

    # ODE equations
    ode_system = OdeSystem.from_sbml(results.sbml_path)
    ode_system.write(results.sbml_path.parent / f"{results.sbml_path.stem}.md")
