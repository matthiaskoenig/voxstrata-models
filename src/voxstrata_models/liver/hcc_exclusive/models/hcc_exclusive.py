"""Local response of an HCC patch. The spatial engine applies discrete events."""

from copy import deepcopy

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    InitialAssignment,
    Model,
    Parameter,
    RateRule,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common.templates import U, model_units
from voxstrata_models.liver.hcc.models.hcc_lenvatinib import (
    model_hcc_lenvatinib as reference,
)
from voxstrata_models.liver.hcc_exclusive import HAZARDS, STATES

_m = Model(
    sid="hcc_exclusive",
    name="Exclusive HCC patch response to lenvatinib",
    notes="""
    Local rates for one tissue patch. The host sets state_code to 0 for
    liver, 1 for sensitive tumor, 2 for resistant tumor, 3 for retained dead
    material or 4 for a cleared site. It selects competing events from the
    applicable rates, scales division by accessible contacts and supplies
    the current free extracellular drug concentration in mM.
    Integrated hazards are dimensionless exposures for each potential
    transition. They do not change the patch identity by themselves.
    The transferred thyroid cancer fit TUMOR_20261212_054625__c7ce7 (run 0)
    is illustrative for HCC. Resistant regression now produces retained
    debris. Acquired resistance is disabled by default.
    """
    + terms_of_use,
    creators=creators,
    units=U,
    model_units=model_units,
)
# Share the response law, volume conventions and parameter annotations.
# The continuous reference's occupancy ODEs do not run in this variant.
_m.compartments = deepcopy(reference.compartments)
for c in _m.compartments:
    if c.sid == "Vext":
        c.name = "total mobile fluid volume updated by the spatial host"
    if c.sid == "Vli":
        c.name = "replaceable patch volume"
_m.species = deepcopy(reference.species)
_m.parameters = [
    deepcopy(p)
    for p in reference.parameters
    if p.sid
    in {
        "phi_ext",
        "kg_tumor",
        "kd_tumor",
        "k_clear_tumor",
        "Emax_growth_tumor",
        "IC50_lvn",
    }
]
_m.assignments = [
    InitialAssignment("Vli", "(1 dimensionless - phi_ext) * Vvoxel", U.liter),
    InitialAssignment("Vext", "phi_mobile * Vvoxel", U.liter),
]
_m.rules = [
    deepcopy(rule)
    for rule in reference.rules
    if rule.variable in {"I_lvn", "net_resistant"}
]
_sbo = SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER
_m.parameters.extend(
    [
        Parameter(
            "state_code",
            0.0,
            U.dimensionless,
            name="patch identity supplied by the host",
            sboTerm=_sbo,
        ),
        Parameter(
            "k_resistance_tumor",
            0.0,
            U.per_min,
            name="sensitive to resistant switch rate",
            sboTerm=_sbo,
        ),
    ]
)
_m.rules.append(
    AssignmentRule(
        "f_voxel_tissue",
        "Vli / Vvoxel",
        U.dimensionless,
        name="replaceable fraction of voxel",
    )
)
for code, state in enumerate(STATES):
    _m.rules.extend(
        [
            AssignmentRule(
                f"is_{state}",
                f"piecewise(1 dimensionless, state_code == {code} dimensionless, 0 dimensionless)",
                U.dimensionless,
                name=f"indicator for {state}",
            ),
            AssignmentRule(
                f"f_voxel_{state}",
                f"f_voxel_tissue * is_{state}",
                U.dimensionless,
                name=f"whole voxel fraction for {state}",
            ),
        ]
    )

_m.rules.extend(
    [
        AssignmentRule(
            "f_voxel_ext", "phi_ext", U.dimensionless, name="baseline mobile fraction"
        ),
        AssignmentRule(
            "phi_mobile",
            "f_voxel_ext + f_voxel_vacant",
            U.dimensionless,
            name="total mobile fluid fraction",
        ),
        AssignmentRule("Vfluid", "Vext", U.liter, name="total mobile fluid volume"),
    ]
)
_rates = {
    "hazard_sensitive_divide": "kg_tumor",
    "hazard_sensitive_death": "kd_tumor * I_lvn",
    "hazard_sensitive_resistance": "k_resistance_tumor",
    "hazard_resistant_divide": "(abs(net_resistant) + net_resistant) / 2 dimensionless",
    "hazard_resistant_death": "(abs(net_resistant) - net_resistant) / 2 dimensionless",
    "hazard_clear_dead": "k_clear_tumor",
}
_m.rate_rules = []
for hazard in HAZARDS:
    integral = f"integral_{hazard}"
    label = hazard.replace("_", " ")
    _m.rules.append(AssignmentRule(hazard, _rates[hazard], U.per_min, name=label))
    _m.parameters.append(
        Parameter(
            integral,
            0.0,
            U.dimensionless,
            constant=False,
            name=f"integrated {label}",
            sboTerm=_sbo,
        )
    )
    _m.rate_rules.append(RateRule(integral, hazard, U.per_min))

model_hcc_exclusive = _m
