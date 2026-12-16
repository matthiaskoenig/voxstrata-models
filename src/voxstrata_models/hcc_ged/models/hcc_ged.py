"""Vessel-tree HCC under lenvatinib while gadoxetate images the same tissue.

The model merges the hepatic gadoxetate transport of
:mod:`voxstrata_models.gdeobdtpa` into the exclusive HCC patch of
:mod:`voxstrata_models.hcc_vascular`. One patch therefore carries both the
lenvatinib response that decides its identity and the OATP/MRP transport that
makes it visible in the hepatobiliary phase.

Transporter activity follows the patch identity. Only viable patches (healthy
liver, sensitive tumor, resistant tumor) transport; retained dead material and
cleared sites do not. Viable tumor scales its uptake by `ged_tumor_uptake` and
its biliary excretion by `ged_tumor_excretion`, so the same model produces a
tumor that is brighter than liver (`ged_tumor_uptake > 1`) or, as human HCC
usually is in the hepatobiliary phase, darker (`ged_tumor_uptake < 1`).
"""

from copy import deepcopy

from sbmlutils.factory import AssignmentRule, InitialAssignment, Parameter
from sbmlutils.metadata import SBO

from voxstrata_models.common.templates import U
from voxstrata_models.gdeobdtpa.models.model_liver import model_liver
from voxstrata_models.hcc_vascular.models.hcc_vascular import model_hcc_vascular

#: Default gadoxetate uptake of viable tumor relative to healthy liver.
#: Above one the lesion is bright in the hepatobiliary phase, below one dark.
GED_TUMOR_UPTAKE = 3.0
#: Default biliary excretion of viable tumor relative to healthy liver.
GED_TUMOR_EXCRETION = 1.0

#: Transporters whose activity switch the identity rules replace.
_UPTAKE = ("OATP1B1", "OATP1B3")
_EFFLUX = ("MRP3",)
_EXCRETION = ("MRP2",)

_SBO = SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER

_vascular_notes = model_hcc_vascular.notes
if _vascular_notes is None:
    raise ValueError("The vascular HCC model has no notes to carry over.")

_m = deepcopy(model_hcc_vascular)
_m.sid = "hcc_ged"
_m.name = "Exclusive HCC patch imaged with gadoxetate under vascular lenvatinib"
_m.notes = """
    The host supplies free lenvatinib and gadoxetate in porous blood (mM).
    Biliary gadoxetate collects in each voxel's own bile compartment, which
    stays closed unless the host drains it through a bile field; the exclusive
    coupling takes no bile field, so it does not. State codes 0 to 4 indicate
    liver, sensitive tumor, resistant tumor, retained debris and vacancy; only
    the first three transport gadoxetate. Viable tumor scales its sinusoidal
    uptake by ged_tumor_uptake and its canalicular excretion by
    ged_tumor_excretion, both relative to healthy liver. The transferred
    thyroid cancer fit TUMOR_20261212_054625__c7ce7 (run 0) remains
    illustrative for HCC, and the gadoxetate capacities are the adopted
    pkdb_models liver fit; neither is an HCC calibration.
    """ + _vascular_notes.split("The transferred", 1)[1].split("\n", 1)[1]

# Vext is the standalone liver model's plasma, which porous blood replaces below.
_ged_compartments = {c.sid for c in _m.compartments} | {"Vext"}
_m.compartments.extend(
    deepcopy(c) for c in model_liver.compartments if c.sid not in _ged_compartments
)

# The plasma of the standalone liver model is this model's porous blood.
for species in deepcopy(model_liver.species):
    if species.compartment == "Vext":
        species.compartment = "Vblood"
        species.name = "free Gd-EOB-DTPA in porous blood"
    _m.species.append(species)

_existing = {p.sid for p in _m.parameters}
_m.parameters.extend(
    deepcopy(p) for p in model_liver.parameters if p.sid not in _existing
)
_m.rules.extend(deepcopy(r) for r in model_liver.rules)
_m.reactions.extend(deepcopy(r) for r in model_liver.reactions)

_m.parameters.extend(
    [
        Parameter(
            "ged_tumor_uptake",
            GED_TUMOR_UPTAKE,
            U.dimensionless,
            name="gadoxetate uptake of viable tumor relative to liver",
            sboTerm=_SBO,
        ),
        Parameter(
            "ged_tumor_excretion",
            GED_TUMOR_EXCRETION,
            U.dimensionless,
            name="biliary gadoxetate excretion of viable tumor relative to liver",
            sboTerm=_SBO,
        ),
    ]
)


# The canaliculi are a share of the patch's own tissue, not a fixed volume: the host
# scales Vli with the voxel and has no bile field here to scale Vbi with, so an
# inherited whole-liver Vbi would leave the biliary concentration scaling with the
# voxel. The share is the whole-liver fit's own, Vbi over Vli. It is an initial
# assignment of the same shape as Vli's: the engine refuses a species in a compartment
# a rule changes, and refuses a start that reads another compartment's size.
def _liver_volume(sid: str) -> float:
    """Get the whole-liver fit's size of a compartment, in litres."""
    value = next(c.value for c in model_liver.compartments if c.sid == sid)
    if not isinstance(value, int | float):
        raise TypeError(f"The compartment {sid} has no numeric size.")
    return float(value)


_BILE_PER_TISSUE = _liver_volume("Vbi") / _liver_volume("Vli")
_m.assignments.append(
    InitialAssignment(
        "Vbi",
        "f_bile_tissue * (1 dimensionless - phi_ext) * tissue_fraction * Vvoxel",
        U.liter,
        name="canaliculi of the patch",
    )
)
_m.parameters.append(
    Parameter(
        "f_bile_tissue",
        _BILE_PER_TISSUE,
        U.dimensionless,
        constant=True,
        name="canalicular share of the patch's tissue",
        sboTerm=_SBO,
    )
)
_m.rules.append(
    AssignmentRule(
        "f_voxel_bile",
        "Vbi / Vvoxel",
        U.dimensionless,
        name="canalicular share of the voxel",
    )
)

# The transporter switches become identity rules, so drop their constants.
_switched = {f"f_{name}" for name in (*_UPTAKE, *_EFFLUX, *_EXCRETION)}
_m.parameters = [p for p in _m.parameters if p.sid not in _switched]
_m.rules.extend(
    [
        AssignmentRule(
            "f_viable",
            "is_liver + is_sensitive + is_resistant",
            U.dimensionless,
            name="transport-competent share of the patch identity",
        ),
        AssignmentRule(
            "f_tumor_identity",
            "is_sensitive + is_resistant",
            U.dimensionless,
            name="viable tumor share of the patch identity",
        ),
    ]
)
for _name, _factor in [
    *((name, "ged_tumor_uptake") for name in _UPTAKE),
    *((name, "1 dimensionless") for name in _EFFLUX),
    *((name, "ged_tumor_excretion") for name in _EXCRETION),
]:
    _m.rules.append(
        AssignmentRule(
            f"f_{_name}",
            f"f_viable * (1 dimensionless + ({_factor} - 1 dimensionless) "
            "* f_tumor_identity)",
            U.dimensionless,
            name=f"identity-dependent relative activity of {_name}",
        )
    )

model_hcc_ged = _m
