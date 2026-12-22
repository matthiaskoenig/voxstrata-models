"""Vessel-tree exposure of one exclusive HCC patch."""

from copy import deepcopy

from pkpdsim.templates import terms_of_use
from sbmlutils.factory import AssignmentRule, InitialAssignment, Parameter
from sbmlutils.metadata import SBO

from voxstrata_models.common.templates import U
from voxstrata_models.liver.hcc_exclusive.models.hcc_exclusive import (
    model_hcc_exclusive,
)

# Retain the identity indicators, pharmacodynamics and hazard integrals intact.
_m = deepcopy(model_hcc_exclusive)
_m.sid = "hcc_vascular"
_m.name = "Exclusive HCC patch under fixed vascular lenvatinib exposure"
_m.notes = (
    """
    The host supplies free drug in porous blood (mM) and selects competing
    events from the integrated hazards. State codes 0 to 4 indicate liver,
    sensitive tumor, resistant tumor, retained debris and vacancy.
    Clearance replaces debris with interstitial fluid. This fluid has no
    modeled transport or exchange. Porous blood and resolved vessel lumen
    remain fixed. The host sets compartment sizes from local geometry.
    The transferred thyroid cancer fit TUMOR_20261212_054625__c7ce7 (run 0)
    is illustrative for HCC.
    """
    + terms_of_use
)
for compartment in _m.compartments:
    if compartment.sid == "Vext":
        compartment.sid = "Vblood"
        compartment.name = "fixed porous blood volume"
for species in _m.species:
    if species.sid == "lvn_ext":
        species.compartment = "Vblood"
        species.name = "free lenvatinib in porous blood"
for parameter in _m.parameters:
    if parameter.sid == "phi_ext":
        parameter.name = "blood porosity outside resolved vessel lumen"
_m.parameters.append(
    Parameter(
        "tissue_fraction",
        1.0,
        U.dimensionless,
        name="initial fraction outside resolved vessel lumen",
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
    )
)
_m.assignments = [
    InitialAssignment(
        "Vli", "(1 dimensionless - phi_ext) * tissue_fraction * Vvoxel", U.liter
    ),
    InitialAssignment("Vblood", "phi_ext * tissue_fraction * Vvoxel", U.liter),
]
_m.rules = [
    r for r in _m.rules if r.variable not in {"f_voxel_ext", "phi_mobile", "Vfluid"}
]
_m.rules.extend(
    [
        AssignmentRule(
            "f_voxel_blood",
            "Vblood / Vvoxel",
            U.dimensionless,
            name="porous blood fraction",
        ),
        AssignmentRule(
            "f_voxel_lumen",
            "1 dimensionless - (Vblood + Vli) / Vvoxel",
            U.dimensionless,
            name="resolved vessel lumen fraction",
        ),
        AssignmentRule(
            "Vinterstitial",
            "Vli * is_vacant",
            U.liter,
            name="fluid volume replacing cleared debris",
        ),
    ]
)

model_hcc_vascular = _m
