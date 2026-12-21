"""Express the liver models at a specified reference voxel volume.

The reference is applied once to a written model, after its compartment definitions
are chosen: to the SBML of a single model, of merged models and of the flat model
of a composition (`voxstrata_models.compose`) alike.
"""

import libsbml
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    InitialAssignment,
    Parameter,
)
from sbmlutils.metadata import BQB, SBO

from voxstrata_models.common.templates import U

#: the units of the extensive rates which scale with the voxel
EXTENSIVE_RATE_UNITS = frozenset({U.mmole_per_min.sid, U.l_per_min.sid})


def _volume(model: libsbml.Model, sid: str) -> float:
    """Get the size of a compartment, which must be set."""
    compartment = model.getCompartment(sid)
    if not compartment.isSetSize():
        raise ValueError(f"Missing reference volume for {sid}")
    return compartment.getSize()


def add_voxel_reference(model: libsbml.Model) -> None:
    """Scale a model to the reference voxel volume `Vvoxel`, in place.

    Voxel size is an initialization input. Existing volume and rate ids remain
    absolute quantities that the host can override after initialization. Growing
    lipid is added to the reference geometry, without renormalizing it. A model which
    has `Vvoxel` already defines its own voxel and is not changed.

    Args:
        model: the SBML model, changed in place.

    Raises:
        ValueError: if a leaf volume of the reference has no size, or the model has
            no leaf volume.
    """
    if model.getCompartment("Vvoxel") is not None:
        return
    volumes = {c.getId(): c for c in model.getListOfCompartments()}

    # Count the cell once. Fat models calculate Vli from the cytosol and
    # growing lipid, whereas APAP has a separately specified lipid volume.
    leaves = ["Vext", "Vli_nofat" if "Vli_nofat" in volumes else "Vli"]
    if "Vli_fat" in volumes and volumes["Vli_fat"].getConstant():
        leaves.append("Vli_fat")
    if "Vbi" in volumes:
        leaves.append("Vbi")
    # a model without a plasma or a cell volume has the reference of what it has
    leaves = [sid for sid in leaves if sid in volumes]
    if not leaves:
        raise ValueError("No volume of the voxel reference: Vext, Vli or Vli_nofat.")
    reference = sum(_volume(model, sid) for sid in leaves)
    scale = f"(Vvoxel / ({reference} litre))"

    elements: list[Compartment | Parameter | AssignmentRule | InitialAssignment] = [
        Compartment(
            "Vvoxel",
            reference,
            U.liter,
            constant=True,
            name="reference liver voxel volume",
            sboTerm=SBO.PHYSICAL_COMPARTMENT,
            annotations=[(BQB.IS_PART_OF, "uberon/UBERON:0002107")],
            notes="""Reference plasma, cell and optional bile volume. Growing lipid
            adds volume beyond this reference. Inflow and collection compartments
            scale with the model but do not contribute to the tissue budget.""",
        )
    ]
    for sid, label in (("Vext", "ext"), ("Vli", "tissue"), ("Vbi", "bile")):
        if sid in volumes:
            name = f"{sid} relative to reference voxel volume"
            elements.append(
                Parameter(
                    f"f_voxel_{label}",
                    value=None,
                    unit=U.dimensionless,
                    constant=False,
                    name=name,
                    sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                )
            )
            elements.append(
                AssignmentRule(
                    f"f_voxel_{label}", f"{sid} / Vvoxel", U.dimensionless, name=name
                )
            )

    # Includes auxiliary reservoirs but excludes membrane area and compartments
    # such as Vli_fat whose assignment rules already scale.
    elements.extend(
        InitialAssignment(
            volume.getId(), f"{volume.getSize()} litre * {scale}", U.liter
        )
        for volume in volumes.values()
        if volume.getConstant() and volume.getUnits() == U.liter.sid
    )

    for rate in list(model.getListOfParameters()):
        if not rate.getConstant() or rate.getUnits() not in EXTENSIVE_RATE_UNITS:
            continue
        reference_id = f"{rate.getId()}_ref"
        unit = getattr(U, rate.getUnits())
        elements.append(
            Parameter(
                reference_id,
                rate.getValue(),
                unit,
                name=f"{rate.getName() or None} at reference voxel size",
                sboTerm=rate.getSBOTermID() or None,
            )
        )
        elements.append(
            InitialAssignment(rate.getId(), f"{reference_id} * {scale}", unit)
        )

    for element in elements:
        element.create_sbml(model)
