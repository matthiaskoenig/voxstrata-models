"""Assign voxel types to geometry labels independently of SBML compartment IDs."""

from collections.abc import Mapping
from enum import StrEnum
from pathlib import Path
from typing import Any

from voxstrata_models.compose.build import phases
from voxstrata_models.compose.format import DOMAIN_NAMES, Composition
from voxstrata_models.domain_library import CHANNEL, GEOMETRY_LABELS, RECTANGLE
from voxstrata_models.phases import PhaseKey


class VoxelType(StrEnum):
    """Material inventory and local processes permitted in a geometry domain."""

    TISSUE = "tissue"
    VASCULAR = "vascular"
    BILIARY = "biliary"


# Resolved lumina have their own storage, even if a tissue model has no blood
# cells or bile compartment. Never copy a fraction of tissue into a lumen.
LUMEN_PHASES = {
    VoxelType.VASCULAR: (PhaseKey.PLASMA, PhaseKey.ERYTHROCYTE),
    VoxelType.BILIARY: (PhaseKey.BILE,),
}


DOMAIN_TYPES = {
    "parenchyma": VoxelType.TISSUE,
    "tumor": VoxelType.TISSUE,
    "A": VoxelType.VASCULAR,
    "P": VoxelType.VASCULAR,
    "V": VoxelType.VASCULAR,
    "B": VoxelType.BILIARY,
}

# A local model can represent whole blood as one phase. The native vascular
# lumen still has separate plasma and erythrocyte storage.
DEFAULT_KEYS = {
    **LUMEN_PHASES,
    VoxelType.VASCULAR: (PhaseKey.BLOOD, *LUMEN_PHASES[VoxelType.VASCULAR]),
}


def domain_catalog() -> list[dict[str, Any]]:
    """Describe selectable geometry labels and their default phase filters."""
    return [
        {
            "id": tag,
            "name": DOMAIN_NAMES[tag],
            "type": kind,
            "phase_keys": list(DEFAULT_KEYS[kind]) if kind in DEFAULT_KEYS else None,
        }
        for tag, kind in DOMAIN_TYPES.items()
    ]


def _defaults(kind: VoxelType, known: dict[str, Any]) -> tuple[str, ...]:
    keys = DEFAULT_KEYS.get(kind)
    return tuple(sid for sid, key in known.items() if keys is None or key in keys)


def _library_reference(composition: Composition) -> dict[str, str]:
    return (
        {"domain_library": composition.domain_library}
        if composition.domain_library
        else {}
    )


def board_domains(composition: Composition, base: Path | None = None) -> dict[str, Any]:
    """Export per-label local phase links separately from shared voxel storage."""
    selected = composition.domains
    if selected is None:
        selected = dict.fromkeys(
            GEOMETRY_LABELS[composition.domain_library]
            if composition.domain_library
            else DOMAIN_TYPES
        )
    assignments = {tag: DOMAIN_TYPES[tag] for tag in selected}
    known = {sid: p["phase_key"] for sid, p in phases(composition, base).items()}
    mapping = {}
    for tag, ids in selected.items():
        if ids is None:
            ids = _defaults(assignments[tag], known)
        for sid in ids:
            if sid not in known:
                raise ValueError(f"Domain '{tag}' references unknown phase '{sid}'.")
        mapping[tag] = {sid: known[sid] for sid in ids}
    return {
        "schema": "voxstrata.domains/2",
        **_library_reference(composition),
        "assignments": assignments,
        "voxel_types": _voxel_types(composition, assignments, known),
        "phase_mapping": mapping,
    }


def check_native_domains(
    composition: Composition, assignments: Mapping[str, VoxelType]
) -> None:
    """Reject missing or customized links on the native fixture's fixed labels."""
    library = composition.domain_library
    required = RECTANGLE if "A" in assignments else CHANNEL
    if library and library != required:
        raise ValueError(
            f"{library} cannot run on this native geometry. Select {required}."
        )
    selected = composition.domains
    if selected is None:
        return
    known = {p.id: p.phase_key for p in composition.phases}
    for label, kind in assignments.items():
        tag = "parenchyma" if label == "tissue" else label
        if tag not in selected:
            raise ValueError(f"Native geometry requires {DOMAIN_NAMES[tag]} ({tag}).")
        ids = selected[tag]
        if ids is not None and set(ids) != set(_defaults(kind, known)):
            raise ValueError(
                f"Native geometry requires default phases for {DOMAIN_NAMES[tag]} ({tag})."
            )


def domain_map(
    composition: Composition,
    assignments: Mapping[str, VoxelType],
    base: Path | None = None,
) -> dict[str, Any]:
    """Resolve labels to one complete tissue model or a transport-only lumen.

    The keys of assignments are supplied by the geometry. Multiple labels may
    share the same type. Tissue stores the local IDs as well as the phase keys,
    so a phase called "blood" can still mean plasma in one model.
    """
    if not assignments or any(not tag.strip() for tag in assignments):
        raise ValueError("Each domain needs a geometry label.")
    known = {}
    if VoxelType.TISSUE in assignments.values():
        known = {sid: p["phase_key"] for sid, p in phases(composition, base).items()}
    return {
        "schema": "voxstrata.domains/1",
        **_library_reference(composition),
        "assignments": dict(assignments),
        "voxel_types": _voxel_types(composition, assignments, known),
    }


def _voxel_types(
    composition: Composition,
    assignments: Mapping[str, VoxelType],
    known: dict[str, Any],
) -> dict[str, Any]:
    types: dict[str, Any] = {}
    for kind in dict.fromkeys(assignments.values()):
        if kind == VoxelType.TISSUE:
            types[kind] = {
                "composition": composition.id,
                "phases": known,
            }
            states = {p.id: dict(p.states) for p in composition.phases if p.states}
            if states:
                types[kind]["states"] = states
        else:
            keys = LUMEN_PHASES[VoxelType(kind)]
            types[kind] = {"phases": {str(key): str(key) for key in keys}}
    return types
