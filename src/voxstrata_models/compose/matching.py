"""Suggest the mapping of the compartments of a flat model onto the phases.

A compartment is matched by its name and its annotations with the phase keys of
the catalog (`voxstrata_models.phases.match_phase_keys`). A compartment which a rule
calculates as the sum of other compartments is subdivided: it is mapped onto these
parts, which carry the phases, e.g. the liver `Vli` onto the hepatocytes without
lipid `Vcell` and their lipid `Vfat`.
"""

import re
from collections.abc import Mapping
from typing import Any

from sbmlsim_core import sbml

from voxstrata_models.compose.build import volumes
from voxstrata_models.compose.format import ID_PATTERN, Composition
from voxstrata_models.compose.inventory import annotations
from voxstrata_models.phases import match_phase_keys, term

_ID = re.compile(ID_PATTERN)


def parts(model: sbml.CompDocument, sid: str) -> tuple[str, ...] | None:
    """Get the compartments a compartment is the sum of, by its assignment rule.

    The rule is the sum `Vcell + Vfat` of compartments: every term of its formula is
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


def _identities(model: sbml.CompDocument, sid: str) -> list[str]:
    """Only fall back to a parent for a known tissue or intracellular space."""
    terms = annotations(model, sid)
    identities = [
        a["resource"]
        for a in terms
        if a["qualifier"] in ("BQB_IS", "BQB_IS_VERSION_OF")
    ]
    keys = {term(uri) for uri in identities}
    parents = {term(a["resource"]) for a in terms if a["qualifier"] == "BQB_IS_PART_OF"}
    if "uberon:0000479" in keys and "uberon:0002107" in parents:
        identities.append("UBERON:0002107")
    # the cytosol and the mitochondria of the hepatocytes, or of the liver: its
    # metabolism is the one of its hepatocytes
    if keys & {"go:0005829", "go:0005739"} and parents & {
        "cl:0000182",
        "uberon:0002107",
    }:
        identities.append("CL:0000182")
    return identities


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
        terms = _identities(model, sid)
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
