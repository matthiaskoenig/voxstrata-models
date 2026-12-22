"""Conservative local tissue fractions with lenvatinib pharmacodynamics."""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    InitialAssignment,
    Model,
    Parameter,
    RateRule,
    Species,
)
from sbmlutils.metadata import BQB, SBO

from voxstrata_models.common import annotations, cell
from voxstrata_models.common.templates import U, model_units
from voxstrata_models.liver.hcc.parameters import DEFAULT_PARAMETERS as _p
from voxstrata_models.liver.hcc.parameters import (
    DEFAULT_VOXEL_LITERS,
    TISSUE_PHASES,
    TRANSFERS,
)

_m = Model(
    sid="hcc_lenvatinib",
    name="Illustrative HCC and liver tissue fractions under lenvatinib",
    notes="""
    The whole voxel volume Vvoxel is partitioned into extracellular fluid
    Vext and tissue Vli. Tissue fractions refer to Vli. Whole-voxel fractions
    include extracellular fluid and refer to Vvoxel. Transfer rates in
    litres per minute scale with Vli.
    Local competition for a fixed tissue volume. Free extracellular drug
    drives the response without local uptake or metabolism. The tumor
    kinetics use the lenvatinib differentiated thyroid cancer fit
    TUMOR_20261212_054625__c7ce7 (run 0), illustrative for HCC.
    Positive growth consumes background liver occupancy. Clearance and
    resistant regression restore background occupancy by volume balance.
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=model_units,
)
_m.compartments = [
    Compartment(
        "Vvoxel",
        DEFAULT_VOXEL_LITERS,
        U.liter,
        constant=True,
        name="whole liver voxel volume",
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        annotations=[(BQB.IS_PART_OF, "uberon/UBERON:0002107")],
    ),
    cell.vext(
        U,
        _p.phi_ext * DEFAULT_VOXEL_LITERS,
        name="extracellular fluid",
        annotations=annotations.compartments["fluid volume"],
        port=False,
    ),
    cell.vli(
        U,
        (1 - _p.phi_ext) * DEFAULT_VOXEL_LITERS,
        name="local tissue volume",
        port=False,
    ),
]
_m.species = [
    Species(
        "lvn_ext",
        name="free extracellular lenvatinib",
        initialConcentration=0.0,
        substanceUnit=U.mmole,
        compartment="Vext",
        constant=False,
        boundaryCondition=False,
        sboTerm=SBO.MATERIAL_ENTITY,
        annotations=[
            (BQB.IS, "pubchem.compound/9823820"),
            (BQB.IS, "CHEBI:85994"),
            (BQB.IS, "NCIT:C95124"),
            (BQB.IS, "inchikey/WOSKHXYHFSIKNG-UHFFFAOYSA-N"),
        ],
    ),
]
_sbo = SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER
_m.parameters = [
    Parameter(
        "phi_ext",
        _p.phi_ext,
        U.dimensionless,
        name="extracellular fluid share of voxel",
        sboTerm=_sbo,
    ),
    Parameter(
        "f_tumor_initial",
        _p.f_tumor_initial,
        U.dimensionless,
        name="initial tumor fraction of tissue",
        sboTerm=_sbo,
    ),
    Parameter(
        "f_res_tumor",
        _p.f_res_tumor,
        U.dimensionless,
        name="resistant fraction of initial tumor",
        sboTerm=_sbo,
    ),
    Parameter(
        "kg_tumor",
        _p.kg_tumor,
        U.per_min,
        name="tumor growth rate constant",
        sboTerm=_sbo,
    ),
    Parameter(
        "kd_tumor",
        _p.kd_tumor,
        U.per_min,
        name="maximum sensitive kill rate constant",
        sboTerm=_sbo,
    ),
    Parameter(
        "k_clear_tumor",
        _p.k_clear_tumor,
        U.per_min,
        name="dead tumor clearance rate constant",
        sboTerm=_sbo,
    ),
    Parameter(
        "Emax_growth_tumor",
        _p.Emax_growth_tumor,
        U.dimensionless,
        name="maximum inhibition of resistant growth",
        sboTerm=_sbo,
    ),
    Parameter(
        "IC50_lvn",
        _p.IC50_lvn,
        U.mM,
        name="free lenvatinib concentration at half inhibition",
        sboTerm=_sbo,
    ),
    Parameter(
        "f_sensitive",
        None,
        U.dimensionless,
        constant=False,
        name="sensitive tumor fraction",
        sboTerm=_sbo,
    ),
    Parameter(
        "f_resistant",
        None,
        U.dimensionless,
        constant=False,
        name="resistant tumor fraction",
        sboTerm=_sbo,
    ),
    Parameter(
        "f_dead",
        0.0,
        U.dimensionless,
        constant=False,
        name="dead tumor fraction",
        sboTerm=_sbo,
    ),
]
_m.assignments = [
    InitialAssignment("Vext", "phi_ext * Vvoxel", U.liter),
    InitialAssignment("Vli", "(1 dimensionless - phi_ext) * Vvoxel", U.liter),
    InitialAssignment(
        "f_sensitive", "f_tumor_initial * (1 dimensionless - f_res_tumor)"
    ),
    InitialAssignment("f_resistant", "f_tumor_initial * f_res_tumor"),
]
_m.rules = [
    AssignmentRule(
        "f_viable",
        "f_sensitive + f_resistant",
        U.dimensionless,
        name="viable tumor fraction",
    ),
    AssignmentRule(
        "f_tumor", "f_viable + f_dead", U.dimensionless, name="total tumor fraction"
    ),
    AssignmentRule(
        "f_liver",
        "1 dimensionless - f_tumor",
        U.dimensionless,
        name="background liver fraction",
    ),
    AssignmentRule(
        "I_lvn",
        "lvn_ext / (lvn_ext + IC50_lvn)",
        U.dimensionless,
        name="kinase inhibition",
    ),
    AssignmentRule(
        "net_resistant",
        "kg_tumor * (1 dimensionless - Emax_growth_tumor * I_lvn)",
        U.per_min,
        name="unrestricted resistant net growth rate constant",
    ),
    AssignmentRule(
        "growth_sensitive",
        "kg_tumor * f_sensitive * f_liver",
        U.per_min,
        name="sensitive tumor growth",
    ),
    # Only the positive part competes for space. The fit permits Emax > 1.
    AssignmentRule(
        "growth_resistant",
        "(abs(net_resistant) + net_resistant) * f_resistant * f_liver / 2 dimensionless",
        U.per_min,
        name="resistant tumor growth",
    ),
    AssignmentRule(
        "regression_resistant",
        "(abs(net_resistant) - net_resistant) * f_resistant / 2 dimensionless",
        U.per_min,
        name="resistant tumor regression",
    ),
    AssignmentRule(
        "kill_sensitive",
        "kd_tumor * I_lvn * f_sensitive",
        U.per_min,
        name="sensitive tumor death",
    ),
    AssignmentRule(
        "clear_dead", "k_clear_tumor * f_dead", U.per_min, name="dead tumor clearance"
    ),
]
_m.rules.append(
    AssignmentRule(
        "f_voxel_ext",
        "Vext / Vvoxel",
        U.dimensionless,
        name="extracellular fluid fraction of voxel",
    )
)
for phase in TISSUE_PHASES:
    _m.rules.extend(
        [
            AssignmentRule(
                f"V_{phase}", f"Vli * f_{phase}", U.liter, name=f"{phase} tissue volume"
            ),
            AssignmentRule(
                f"f_voxel_{phase}",
                f"V_{phase} / Vvoxel",
                U.dimensionless,
                name=f"{phase} tissue fraction of voxel",
            ),
        ]
    )
for transfer in TRANSFERS:
    _m.rules.append(
        AssignmentRule(
            f"J_{transfer}",
            f"Vli * {transfer}",
            U.l_per_min,
            name=f"volume transfer rate for {transfer.replace('_', ' ')}",
        )
    )
_m.rate_rules = [
    RateRule("f_sensitive", "growth_sensitive - kill_sensitive", U.per_min),
    RateRule("f_resistant", "growth_resistant - regression_resistant", U.per_min),
    RateRule("f_dead", "kill_sensitive - clear_dead", U.per_min),
]
model_hcc_lenvatinib = _m
