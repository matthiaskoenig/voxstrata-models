"""Express the legacy liver models at a specified reference voxel volume."""

from collections.abc import Sequence

from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    InitialAssignment,
    Model,
    Parameter,
)
from sbmlutils.metadata import BQB, SBO

from voxstrata_models.common.templates import U


def add_voxel_reference(parts: Sequence[Model]) -> None:
    """Scale a composed model once, after choosing its compartment definitions.

    Voxel size is an initialization input. Existing volume and rate IDs remain
    absolute quantities that the host can override after initialization.
    Growing lipid is added to the reference geometry, without renormalizing it.
    """
    volumes = {c.sid: c for part in parts for c in part.compartments}
    if "Vvoxel" in volumes:
        return

    # Count the cell once. Fat models calculate Vli from the cytosol and
    # growing lipid, whereas APAP has a separately specified lipid volume.
    leaves = ["Vext", "Vli_nofat" if "Vli_nofat" in volumes else "Vli"]
    if "Vli_fat" in volumes and volumes["Vli_fat"].constant:
        leaves.append("Vli_fat")
    if "Vbi" in volumes:
        leaves.append("Vbi")
    reference = 0.0
    for sid in leaves:
        value = volumes[sid].value
        if value is None:
            raise ValueError(f"Missing reference volume for {sid}")
        reference += float(value)
    parts[0].compartments.append(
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
    )
    for sid, label in (("Vext", "ext"), ("Vli", "tissue"), ("Vbi", "bile")):
        if sid in volumes:
            parts[0].rules.append(
                AssignmentRule(
                    f"f_voxel_{label}",
                    f"{sid} / Vvoxel",
                    U.dimensionless,
                    name=f"{sid} relative to reference voxel volume",
                )
            )

    scale = f"(Vvoxel / ({reference} litre))"
    for volume in volumes.values():
        # Includes auxiliary reservoirs but excludes membrane area and
        # compartments such as Vli_fat whose assignment rules already scale.
        if volume.constant and getattr(volume.unit, "sid", volume.unit) == U.liter.sid:
            parts[0].assignments.append(
                InitialAssignment(
                    volume.sid, f"{volume.value} litre * {scale}", U.liter
                )
            )

    for part in parts:
        inputs = list(part.parameters)
        for reaction in part.reactions:
            inputs.extend(reaction.pars or [])
        for rate in inputs:
            if not rate.constant or getattr(rate.unit, "sid", rate.unit) not in (
                U.mmole_per_min.sid,
                U.l_per_min.sid,
            ):
                continue
            reference_id = f"{rate.sid}_ref"
            part.parameters.append(
                Parameter(
                    reference_id,
                    rate.value,
                    rate.unit,
                    name=f"{rate.name} at reference voxel size",
                    sboTerm=rate.sboTerm,
                )
            )
            part.assignments.append(
                InitialAssignment(rate.sid, f"{reference_id} * {scale}", rate.unit)
            )
