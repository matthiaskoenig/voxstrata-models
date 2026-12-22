"""Suggest the mapping of the compartments of a flat model onto the phases.

A compartment is matched by its name and its annotations with the phase keys of
the catalog (`voxstrata_models.phases.match_phase_keys`). A compartment which a rule
calculates as the sum of other compartments is subdivided: it is mapped onto these
parts, which carry the phases, e.g. the liver `Vli` onto the hepatocytes without
lipid `Vcell` and their lipid `Vfat`.
"""

from collections.abc import Mapping
from typing import Any

import libsbml

from voxstrata_models.compose.build import volumes
from voxstrata_models.compose.format import Composition
from voxstrata_models.compose.inventory import annotations
from voxstrata_models.phases import match_phase_keys


def parts(model: libsbml.Model, sid: str) -> tuple[str, ...] | None:
    """Get the compartments a compartment is the sum of, by its assignment rule."""
    rule = model.getAssignmentRuleByVariable(sid)
    if rule is None or not rule.isSetMath():
        return None
    found: list[str] = []
    todo = [rule.getMath()]
    while todo:
        node = todo.pop()
        if node.getType() == libsbml.AST_PLUS:
            todo.extend(node.getChild(k) for k in range(node.getNumChildren()))
        elif node.isName() and model.getCompartment(node.getName()) is not None:
            found.append(node.getName())
        else:
            return None
    return tuple(sorted(found)) if len(found) > 1 else None


def suggest_mapping(
    composition: Composition,
    model: libsbml.Model,
    phases: Mapping[str, Mapping[str, Any]],
) -> dict[str, str | list[str]]:
    """Suggest a phase, or the parts, for the compartments which are not mapped yet.

    Args:
        composition: the composition, whose mapping is kept.
        model: the flat model.
        phases: the phases of the composition by their ids.

    Returns:
        The suggestions by compartment: a phase id or the list of the parts. A
        compartment which matches no phase, or two equally, has none.
    """
    by_key: dict[str, list[str]] = {}
    for phase in phases.values():
        if phase.get("phase_key"):
            by_key.setdefault(phase["phase_key"], []).append(phase["id"])
    suggestions: dict[str, str | list[str]] = {}
    for sid in volumes(model):
        if sid in composition.mapping:
            continue
        subdivided = parts(model, sid)
        if subdivided is not None:
            suggestions[sid] = list(subdivided)
            continue
        compartment = model.getCompartment(sid)
        # what the compartment is, not what it is a part of or located in
        terms = [
            a["resource"]
            for a in annotations(compartment)
            if a["qualifier"] in ("BQB_IS", "BQB_IS_VERSION_OF")
        ]
        scores = match_phase_keys(compartment.getName(), terms)
        specific = match_phase_keys(compartment.getName(), terms, broader=False)
        top = max(scores.values(), default=0)
        # The keys the composition has a single phase of are candidates. Without a
        # phase of the best key a broader one stands in (the plasma for the blood),
        # but no key which only shares a word: the lipid is not the hepatocytes.
        candidates = {
            by_key[key][0]: score
            for key, score in scores.items()
            if len(by_key.get(key, [])) == 1
            and (score == top or score > specific.get(key, 0))
        }
        best = max(candidates.values(), default=0)
        winners = [phase for phase, score in candidates.items() if score == best]
        if len(winners) == 1:
            suggestions[sid] = winners[0]
    return suggestions
