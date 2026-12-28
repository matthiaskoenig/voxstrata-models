"""Portable spatial bindings for an existing model composition."""

from copy import deepcopy
from typing import Any

from voxstrata_models.common.voxel import VOXEL
from voxstrata_models.compose.format import Composition, CompositionError, error

BINDINGS_SCHEMA = "voxstrata.spatial-bindings/1"
_SPATIAL = ("domain_library", "domains", "lobulus", "sinusoid", VOXEL, "fields")
_NODES = ("geometry", "domains")


def split_composition(model: Composition) -> tuple[Composition, dict[str, Any]]:
    """Keep the ODEs, PBPK, phases and model positions in a normal composition.

    The absolute grid volume, field targets, domain choices and spatial node
    positions travel together. Missing, null and empty domain selections differ.
    """
    data = deepcopy(model.to_json())
    bindings: dict[str, Any] = {"schema": BINDINGS_SCHEMA}
    for key in _SPATIAL:
        if key in data:
            bindings[key] = data.pop(key)
    layout = data.get("layout", {})
    if "fields" in layout:
        bindings["field_positions"] = layout.pop("fields")
    if layout.get("view") == "fields":
        bindings["view"] = layout.pop("view")
    wiring = layout.get("wiring")
    if isinstance(wiring, dict):
        positions = {key: wiring.pop(key) for key in _NODES if key in wiring}
        if positions:
            bindings["positions"] = positions
            if not wiring:
                del layout["wiring"]
    return Composition.from_json(data), bindings


def apply_bindings(model: Composition, bindings: object) -> Composition:
    """Replace all spatial choices without letting a binding rewrite the model."""
    if not isinstance(bindings, dict) or bindings.get("schema") != BINDINGS_SCHEMA:
        raise CompositionError([error("schema", f"Require '{BINDINGS_SCHEMA}'.")])
    extra = bindings.keys() - {
        *_SPATIAL,
        "schema",
        "positions",
        "field_positions",
        "view",
    }
    if extra:
        raise CompositionError(
            [error("bindings", f"Unknown binding keys: {sorted(extra)}.")]
        )
    positions = bindings.get("positions", {})
    if (
        not isinstance(positions, dict)
        or positions.keys() - set(_NODES)
        or not isinstance(bindings.get("field_positions", {}), dict)
        or bindings.get("view", "fields") != "fields"
    ):
        raise CompositionError([error("bindings", "Invalid spatial layout.")])
    tissue, _ = split_composition(model)
    data = tissue.to_json()
    data.update({key: deepcopy(bindings[key]) for key in _SPATIAL if key in bindings})
    layout = data.setdefault("layout", {})
    if positions:
        layout.setdefault("wiring", {}).update(deepcopy(positions))
    if "field_positions" in bindings:
        layout["fields"] = deepcopy(bindings["field_positions"])
    if "view" in bindings:
        layout["view"] = bindings["view"]
    return Composition.from_json(data)
