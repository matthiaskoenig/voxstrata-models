"""Three-phase adaptation of pkdb_models' Gd-EOB-DTPA liver model."""

from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    Model,
    Parameter,
    Reaction,
    Species,
)
from sbmlutils.metadata import BQB, SBO

from voxstrata_models.common import annotations, cell
from voxstrata_models.common.templates import U, model_units
from voxstrata_models.liver.gdeobdtpa.models import kinetics, templates

model_liver = Model(
    sid="gdeobdtpa_liver",
    name="Hepatic transport of Gd-EOB-DTPA with a finite bile phase",
    notes="""
    # Gd-EOB-DTPA (gadoxetate) in a liver voxel

    Adapted from the pkdb_models Gd-EOB-DTPA liver model. OATP1B1 and
    OATP1B3 take up free gadoxetate from plasma. MRP3 returns it to plasma
    and MRP2 secretes it into bile. The four irreversible transports use
    the Michaelis constants of Nassif2012 and Jia2014. The chelate remains
    intact. The voxel retains biliary gadoxetate until the host transports
    it through a separate bile field. All phase volumes are host inputs.

    Capacities come from the adopted pkdb_models fit
    `PK_20261211_210247__82fd1` (revision `750fbe733f`). The factor
    `2.33 / (73 * 0.021 * 0.98)` converts each capacity per litre of
    reference liver to the standalone hepatocyte volume basis.
    """
    + templates.terms_of_use,
    creators=templates.creators,
    packages=[],
    units=U,
    model_units=model_units,
    annotations=[
        (BQB.OCCURS_IN, "fma/FMA:7197"),
        (BQB.OCCURS_IN, "bto/BTO:0000759"),
        (BQB.OCCURS_IN, "ncit/C12392"),
        (BQB.HAS_PROPERTY, "ncit/C79372"),
        (BQB.HAS_TAXON, "taxonomy/9606"),
        (BQB.HAS_TAXON, "snomedct/337915000"),
        (BQB.HAS_PROPERTY, "mamo/MAMO_0000046"),
        (BQB.HAS_PROPERTY, "ncit/C77548"),
        (BQB.HAS_PROPERTY, "ncit/C15299"),
        (BQB.HAS_PROPERTY, "ncit/C390"),
        (BQB.HAS_PROPERTY, "ncit/C62358"),
    ],
)

model_liver.compartments = [
    cell.vext(U, 1.5, port=False),
    cell.vli(U, 1.5, port=False),
    Compartment(
        "Vbi",
        1.5 * 0.00071 / 0.021,
        name="bile",
        unit=U.liter,
        constant=True,
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        annotations=annotations.compartments["bi"],
        notes="Reference volume shared with the ICG cell model.",
    ),
]

model_liver.species = [
    Species(
        sid,
        initialConcentration=0.0,
        name=f"Gd-EOB-DTPA ({phase})",
        compartment=volume,
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        sboTerm=SBO.SIMPLE_CHEMICAL,
        annotations=[
            (BQB.IS, "pubchem.compound/56841043"),
            (BQB.IS, "ncit/C77548"),
            (BQB.IS, "inchikey/PCZHWPSNPWAQNF-LMOVPXPDSA-K"),
        ],
    )
    for sid, phase, volume in [
        ("ged_ext", "plasma", "Vext"),
        ("ged", "hepatocyte", "Vli"),
        ("ged_bi", "bile", "Vbi"),
    ]
]

model_liver.parameters = [
    Parameter(
        sid,
        value,
        unit=U.dimensionless,
        name=name,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
    )
    for sid, value, name in [
        ("f_metabolism", 1.0, "relative hepatic transport activity"),
        ("fu_ged", 0.9, "fraction of plasma gadoxetate unbound (vanBeers2012)"),
        ("f_OATP1B3_OATP1B1", kinetics.OATP1B3_RATIO, "OATP1B3 to OATP1B1 Vmax ratio"),
    ]
]
model_liver.rules = [
    AssignmentRule(
        "GEDIM_OATP1B3_Vmax",
        "f_OATP1B3_OATP1B1 * GEDIM_OATP1B1_Vmax",
        U.mmole_per_min_l,
    )
]


# Keep the source reaction and capacity identifiers for parameter overrides.
for sid, transporter, uniprot, reactant, product, vmax_id, vmax, km in [
    (
        "GEDIM_OATP1B1",
        "OATP1B1",
        "Q9Y6L6",
        "ged_ext",
        "ged",
        "GEDIM_OATP1B1_Vmax",
        kinetics.OATP1B1_VMAX,
        1.17,
    ),
    (
        "GEDIM_OATP1B3",
        "OATP1B3",
        "Q9NPD5",
        "ged_ext",
        "ged",
        "GEDIM_OATP1B3_Vmax",
        None,
        0.532,
    ),
    (
        "GEDEX2PL",
        "MRP3",
        "O15438",
        "ged",
        "ged_ext",
        "GEDEX2PL_k",
        kinetics.MRP3_VMAX,
        1.8,
    ),
    ("GEDEX", "MRP2", "Q92887", "ged", "ged_bi", "GEDEX_k", kinetics.MRP2_VMAX, 1.0),
]:
    substrate = "(fu_ged * ged_ext)" if reactant == "ged_ext" else reactant
    model_liver.parameters.extend(
        [
            Parameter(
                f"f_{transporter}",
                1.0,
                unit=U.dimensionless,
                name=f"relative activity of {transporter}",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
            Parameter(
                vmax_id,
                vmax,
                constant=vmax is not None,
                unit=U.mmole_per_min_l,
                name=f"Vmax for gadoxetate transport via {transporter}",
                sboTerm=SBO.MAXIMAL_VELOCITY,
            ),
            Parameter(
                f"{sid}_Km_ged",
                km,
                unit=U.mM,
                name=f"Km for gadoxetate transport via {transporter}",
                sboTerm=SBO.MICHAELIS_CONSTANT,
            ),
        ]
    )
    model_liver.reactions.append(
        Reaction(
            sid,
            name=transporter,
            equation=f"{reactant} -> {product}",
            sboTerm=SBO.TRANSPORT_REACTION,
            annotations=[(BQB.IS, f"uniprot/{uniprot}")],
            formula=(
                f"f_metabolism * f_{transporter} * {vmax_id} * Vli * "
                f"{substrate} / ({substrate} + {sid}_Km_ged)",
                U.mmole_per_min,
            ),
        )
    )
