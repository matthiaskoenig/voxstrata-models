"""Adaptor of the vascular HCC patch and the gadoxetate transport: identity transport.

Transporter activity follows the patch identity. Only viable patches (healthy
liver, sensitive tumor, resistant tumor) transport gadoxetate; retained dead
material and cleared sites do not. Viable tumor scales its sinusoidal uptake
(OATP1B1, OATP1B3) by `ged_tumor_uptake` and its canalicular excretion (MRP2) by
`ged_tumor_excretion`, both relative to healthy liver.

The canaliculi are a share of the patch's own tissue, not a fixed volume: the host
scales Vli with the voxel and has no bile field here to scale Vbi with, so an
inherited whole-liver Vbi would leave the biliary concentration scaling with the
voxel. The share is the whole-liver fit's own, Vbi over Vli. It is an initial
assignment of the same shape as Vli's: the engine refuses a species in a compartment
a rule changes, and refuses a start that reads another compartment's size.

The other compartments and parameters are placeholders, which the composition
`hcc_ged` joins with the elements of the patch and the transport models.
"""

from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    InitialAssignment,
    Model,
    Parameter,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common.templates import U, model_units
from voxstrata_models.liver.gdeobdtpa.models.model_liver import model_liver

#: Default gadoxetate uptake of viable tumor relative to healthy liver.
#: Above one the lesion is bright in the hepatobiliary phase, below one dark.
GED_TUMOR_UPTAKE = 3.0
#: Default biliary excretion of viable tumor relative to healthy liver.
GED_TUMOR_EXCRETION = 1.0

#: Transporters whose activity switch the identity rules replace.
UPTAKE = ("OATP1B1", "OATP1B3")
EFFLUX = ("MRP3",)
EXCRETION = ("MRP2",)

_SBO = SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER
_PLACEHOLDER = "placeholder, joined with the element of the composed models"


def _liver_volume(sid: str) -> float:
    """Get the whole-liver fit's size of a compartment, in litres."""
    value = next(c.value for c in model_liver.compartments if c.sid == sid)
    if not isinstance(value, int | float):
        raise TypeError(f"The compartment {sid} has no numeric size.")
    return float(value)


_bile = next(c for c in model_liver.compartments if c.sid == "Vbi")

model_identity_transport = Model(
    sid="identity_transport",
    name="Gadoxetate transport which follows the identity of an HCC patch",
    units=U,
    model_units=model_units,
)
model_identity_transport.compartments = [
    Compartment("Vvoxel", 1.0, U.liter, name=_PLACEHOLDER),
    Compartment(
        "Vbi",
        _bile.value,
        U.liter,
        name=_bile.name,
        sboTerm=_bile.sboTerm,
        annotations=_bile.annotations,
    ),
]
model_identity_transport.parameters = [
    *(
        Parameter(sid, 0.0, U.dimensionless, constant=False, name=_PLACEHOLDER)
        for sid in ("is_liver", "is_sensitive", "is_resistant")
    ),
    *(
        Parameter(sid, 0.0, U.dimensionless, name=_PLACEHOLDER)
        for sid in ("phi_ext", "tissue_fraction")
    ),
    *(
        Parameter(
            f"f_{name}",
            None,
            U.dimensionless,
            constant=False,
            name=f"identity-dependent relative activity of {name}",
            sboTerm=_SBO,
        )
        for name in (*UPTAKE, *EFFLUX, *EXCRETION)
    ),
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
    Parameter(
        "f_bile_tissue",
        _liver_volume("Vbi") / _liver_volume("Vli"),
        U.dimensionless,
        constant=True,
        name="canalicular share of the patch's tissue",
        sboTerm=_SBO,
    ),
]
model_identity_transport.assignments = [
    InitialAssignment(
        "Vbi",
        "f_bile_tissue * (1 dimensionless - phi_ext) * tissue_fraction * Vvoxel",
        U.liter,
        name="canaliculi of the patch",
    )
]
model_identity_transport.rules = [
    AssignmentRule(
        "f_voxel_bile",
        "Vbi / Vvoxel",
        U.dimensionless,
        name="canalicular share of the voxel",
    ),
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
    *(
        AssignmentRule(
            f"f_{name}",
            f"f_viable * (1 dimensionless + ({factor} - 1 dimensionless) "
            "* f_tumor_identity)",
            U.dimensionless,
            name=f"identity-dependent relative activity of {name}",
        )
        for name, factor in [
            *((name, "ged_tumor_uptake") for name in UPTAKE),
            *((name, "1 dimensionless") for name in EFFLUX),
            *((name, "ged_tumor_excretion") for name in EXCRETION),
        ]
    ),
]
