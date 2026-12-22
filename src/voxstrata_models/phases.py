"""Voxstrata phase and property vocabulary for model metadata."""

import json
import re
from dataclasses import dataclass
from enum import StrEnum, auto, unique
from importlib.resources import files
from types import MappingProxyType


@unique
class PhaseKey(StrEnum):
    """Built-in material identifiers, independent of local phase IDs."""

    BLOOD = auto()
    PLASMA = auto()
    ERYTHROCYTE = auto()
    INTERSTITIAL_FLUID = auto()
    BILE = auto()
    HEPATOCYTE = auto()
    LIPID = auto()
    NECROTIC_MATERIAL = auto()
    MATRIX = auto()


@dataclass(frozen=True)
class PhaseDefinition:
    """Meaning, suggested display color and volume accounting convention.

    The names and annotations are what a compartment of a model is matched by:
    the words of its name and its ontology terms (`match_phase_keys`). The related
    ones are broader, they match when nothing more specific does.
    """

    description: str
    color: str
    accounting: str
    names: tuple[str, ...] = ()
    annotations: tuple[str, ...] = ()
    related_names: tuple[str, ...] = ()
    related_annotations: tuple[str, ...] = ()


@dataclass(frozen=True)
class TemplatePhase:
    """A phase of a template: a local id, its key and its predefined voxel fraction."""

    id: str
    phase_key: str
    name: str
    value: float


@dataclass(frozen=True)
class PhaseTemplate:
    """The typical phases of a tissue with their predefined voxel fractions."""

    name: str
    description: str
    reference: str
    phases: tuple[TemplatePhase, ...]


@dataclass(frozen=True)
class StateDefinition:
    """A state of the cells of a phase other than healthy, with its display color.

    A phase states the symbol of a model which is the fraction of the phase in
    the state, in [0, 1]. What is in no state is healthy.
    """

    description: str
    color: str


@dataclass(frozen=True)
class PropertyDefinition:
    """Reference unit and applicability of a quantity without a default value."""

    unit: str
    scopes: tuple[str, ...]
    shape: str
    description: str


_catalog = json.loads(
    files("voxstrata_models").joinpath("data", "phase_catalog.json").read_text("utf-8")
)
CATALOG_VERSION: int = _catalog["catalog_version"]
PHASES = MappingProxyType(
    {
        PhaseKey(key): PhaseDefinition(
            description=entry["description"],
            color=entry["color"],
            accounting=entry["accounting"],
            names=tuple(entry["names"]),
            annotations=tuple(entry["annotations"]),
            related_names=tuple(entry["related_names"]),
            related_annotations=tuple(entry["related_annotations"]),
        )
        for key, entry in _catalog["phases"].items()
    }
)
TEMPLATES: MappingProxyType[str, PhaseTemplate] = MappingProxyType(
    {
        key: PhaseTemplate(
            name=entry["name"],
            description=entry["description"],
            reference=entry["reference"],
            phases=tuple(TemplatePhase(**phase) for phase in entry["phases"]),
        )
        for key, entry in _catalog["templates"].items()
    }
)
STATES: MappingProxyType[str, StateDefinition] = MappingProxyType(
    {
        key: StateDefinition(description=entry["description"], color=entry["color"])
        for key, entry in _catalog["states"].items()
    }
)
PROPERTIES: MappingProxyType[str, PropertyDefinition] = MappingProxyType(
    {
        key: PropertyDefinition(
            unit=entry["unit"],
            scopes=tuple(entry["scopes"]),
            shape=entry["shape"],
            description=entry["description"],
        )
        for key, entry in _catalog["properties"].items()
    }
)


def is_valid_phase_key(key: str) -> bool:
    """Accept built-ins or dotted lowercase extension names without registering them."""
    return (
        key in PhaseKey
        or re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)+", key) is not None
    )


#: the scores of a match: an ontology term, a word of the name, and the broader ones
_EXACT_ANNOTATION = 4
_NAME = 3
_RELATED = 1


def term(resource: str) -> str:
    """Get the term of an annotation resource, e.g. `uberon:0002107` of its URL."""
    return resource.rstrip("/").rsplit("/", 1)[-1].lower()


def match_phase_keys(
    name: str | None,
    annotations: tuple[str, ...] | list[str] = (),
    broader: bool = True,
) -> dict[PhaseKey, int]:
    """Score the phase keys a compartment matches by its name and its annotations.

    An ontology term of the key counts most, a word of the name next. The related
    terms and words are broader (the liver for the hepatocytes, the blood for the
    plasma) and count least, so that a specific match wins.

    Args:
        name: the name of the compartment.
        annotations: the resources of its annotations, URLs or terms.
        broader: whether the related terms and words count.

    Returns:
        The keys with a score above zero.
    """
    text = (name or "").lower()
    terms = {term(resource) for resource in annotations}
    scores: dict[PhaseKey, int] = {}
    for key, phase in PHASES.items():
        score = 0
        if terms & {a.lower() for a in phase.annotations}:
            score += _EXACT_ANNOTATION
        if any(word in text for word in phase.names):
            score += _NAME
        if broader and terms & {a.lower() for a in phase.related_annotations}:
            score += _RELATED
        if broader and any(word in text for word in phase.related_names):
            score += _RELATED
        if score:
            scores[key] = score
    return scores
