"""Check the model, tissue bindings and native study independently of a run."""

import json
from pathlib import Path
from typing import Any

from voxstrata_models.compose.build import Built
from voxstrata_models.compose.runner import Simulator
from voxstrata_models.compose.studies import Geometry, study_files
from voxstrata_models.domains import DOMAIN_NAMES, VoxelType, board_domains


def _tissue_problem(built: Built, base: Path) -> str | None:
    """Explain incomplete tissue mappings without invalidating the SBML."""
    if built.errors:
        return built.errors[0].message
    for message in built.messages:
        if message.code in {"phase-state", "phase-fraction", "field-unbound"}:
            return message.message
    c = built.composition
    mapped = {sid for sid in c.mapping.values() if isinstance(sid, str)}
    if not mapped:
        return "Map a model compartment to a voxel phase."
    # Without a preset or explicit labels, the native grid supplies its labels.
    if c.domains is None and not c.domain_library:
        return None
    domains = board_domains(c, base)
    links = domains["phase_mapping"]
    tissue = [
        tag for tag, kind in domains["assignments"].items() if kind == VoxelType.TISSUE
    ]
    if not tissue:
        return "Enable a tissue domain for the cell model."
    for tag, phases in links.items():
        if not phases:
            return f"Assign at least one phase to {DOMAIN_NAMES[tag]} or disable it."
    missing = mapped.difference(*(links[tag] for tag in tissue))
    if missing:
        return f"Connect phase '{min(missing)}' to a tissue domain."
    return None


def _transport(study: dict[str, Any]) -> list[dict[str, str]]:
    """Expose the actual native field bindings for the branch inspector."""
    species = {s["field"]: s["species"] for s in study["cells"]["species"]}
    return [
        {
            "id": f["id"],
            "phase": f.get("phase", "plasma"),
            **({"species": species[f["id"]]} if f["id"] in species else {}),
        }
        for f in study["fields"]
    ]


def readiness(
    built: Built, base: Path, simulator: Simulator | None, *, spatial: bool = True
) -> dict[str, Any]:
    """Return the first actionable blocker per stage. Never write files or run."""
    model = next(
        (
            message.message
            for message in built.errors
            if message.code in {"flat-sbml", "unit-mismatch", "conversion-factor"}
        ),
        None,
    )
    tissue = None if model else _tissue_problem(built, base)
    grids: dict[Geometry, str | None] = {}
    transport: dict[Geometry, list[dict[str, str]]] = {}
    if spatial and not model and not tissue:
        for geometry in Geometry:
            try:
                # The native cell model is deterministic. Compile the exact study
                # rather than inferring compatibility from a list of model names.
                files = study_files(geometry, built.composition)
            except ValueError as err:
                grids[geometry] = str(err)
            else:
                grids[geometry] = None
                transport[geometry] = _transport(json.loads(files["study.json"]))
    return {
        "sbml": model,
        "tissue": tissue,
        "grids": grids or None,
        "transport": transport,
        "available": [g for g in Geometry if simulator and simulator.available(g)],
    }
