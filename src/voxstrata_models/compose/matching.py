"""Suggest the mapping of the compartments of a flat model onto the phases.

A compartment is matched by its name and its annotations with the phase keys of
the catalog (`voxstrata_models.phases.match_phase_keys`). A compartment which a rule
calculates as the sum of other compartments is subdivided: it is mapped onto these
parts, which carry the phases, e.g. merged tissue `Vtissue` onto hepatocytes
`Vcell` and interstitial fluid `Vinterstitial`.
"""

import re
from collections.abc import Mapping
from typing import Any

from sbmlsim_core import sbml

from voxstrata_models.compose.build import volumes
from voxstrata_models.compose.format import ID_PATTERN, Composition
from voxstrata_models.compose.inventory import annotations, identities
from voxstrata_models.phases import match_phase_keys

_ID = re.compile(ID_PATTERN)


def parts(model: sbml.CompDocument, sid: str) -> tuple[str, ...] | None:
    """Get the compartments a compartment is the sum of, by its assignment rule.

    The rule is the sum `Vinterstitial + Vcell` of compartments: every term of its formula is
    the id of a compartment.
    """
    rule = model.element(sid, by="rule")
    math = model.math(sid, by="rule") if rule is not None else None
    if rule is None or rule.kind != "assignmentRule" or math is None:
        return None
    found = sbml.mathml_formula(math).split(" + ")
    for component in found:
        element = model.element(component) if _ID.fullmatch(component) else None
        if element is None or element.kind != "compartment":
            return None
    return tuple(sorted(found)) if len(found) > 1 else None


def suggest_mapping(
    composition: Composition,
    model: sbml.CompDocument,
    phases: Mapping[str, Mapping[str, Any]],
    *,
    annotations_only: bool = False,
) -> dict[str, str | list[str]]:
    """Suggest a phase, or the parts, for the compartments which are not mapped yet.

    Args:
        composition: the composition, whose mapping is kept.
        model: the flat model.
        phases: the phases of the composition by their ids.
        annotations_only: use structural and ontology evidence without name guesses.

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
        name = None if annotations_only else model.attribute(sid, "name")
        terms = identities(annotations(model, sid))
        if len(match_phase_keys(None, terms, broader=False)) > 1:
            continue  # Conflicting identities need an explicit decision.
        scores = match_phase_keys(name, terms)
        specific = match_phase_keys(name, terms, broader=False)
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


def default_mapping(
    composition: Composition,
    model: sbml.CompDocument,
    phases: Mapping[str, Mapping[str, Any]],
) -> dict[str, str | list[str] | None]:
    """Get annotation and structure defaults shared by voxel export and editor."""
    return dict(suggest_mapping(composition, model, phases, annotations_only=True))
