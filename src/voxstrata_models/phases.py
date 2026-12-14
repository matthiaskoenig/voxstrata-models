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
    INTERSTITIAL_FLUID = auto()
    LYMPH = auto()
    BILE = auto()
    CELL = auto()
    LIPID = auto()
    NECROTIC_MATERIAL = auto()
    EXTRACELLULAR_MATRIX = auto()
    SCAR_MATRIX = auto()
    TUBULAR_FLUID = auto()


@dataclass(frozen=True)
class PhaseDefinition:
    """Meaning, suggested display color and volume accounting convention."""

    description: str
    color: str
    accounting: str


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
        PhaseKey(key): PhaseDefinition(**entry)
        for key, entry in _catalog["phases"].items()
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
