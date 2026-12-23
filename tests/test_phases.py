"""Check the portable vocabulary and its Python representation."""

import json
import re
from dataclasses import asdict
from importlib.resources import files

import pytest

from voxstrata_models.phases import (
    CATALOG_VERSION,
    PHASES,
    PROPERTIES,
    STATES,
    PhaseKey,
    is_valid_phase_key,
    match_phase_keys,
)


def _unique_object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    """Catch duplicate JSON keys before a decoder can silently discard one."""
    result = dict(pairs)
    assert len(result) == len(pairs)
    return result


def test_necrosis_is_a_cell_state() -> None:
    """Injury changes the cell state without allocating a separate volume."""
    assert "necrotic" in STATES
    assert not is_valid_phase_key("necrotic_material")
    assert not match_phase_keys("necrosis", ["GO:0070265"])


def test_catalog_round_trip() -> None:
    """Every packaged definition is available without losing fields or adding values."""
    catalog = json.loads(
        files("voxstrata_models").joinpath("data", "phase_catalog.json").read_bytes(),
        object_pairs_hook=_unique_object,
    )
    assert CATALOG_VERSION == catalog["catalog_version"] == 3
    assert set(PhaseKey) == set(PHASES) == set(catalog["phases"])
    phases = {key: asdict(phase) for key, phase in PHASES.items()}
    assert json.loads(json.dumps(phases)) == catalog["phases"]
    properties = {key: asdict(prop) for key, prop in PROPERTIES.items()}
    assert json.loads(json.dumps(properties)) == catalog["properties"]
    for phase in PHASES.values():
        assert phase.description and phase.accounting
        assert re.fullmatch("#[0-9A-Fa-f]{6}", phase.color)
    for prop in catalog["properties"].values():
        assert "value" not in prop and "default" not in prop
        assert prop["unit"] and prop["description"] and prop["scopes"]


@pytest.mark.parametrize("key", ["blood", PhaseKey.HEPATOCYTE, "org.example.mucin"])
def test_valid_phase_keys(key: str) -> None:
    """Model extensions do not need to be registered as built-ins."""
    assert is_valid_phase_key(key)
    assert (key in PHASES) == ("." not in key)


@pytest.mark.parametrize(
    "key", ["", "Blood", "cell", "org..mucin", "a.b-", ".a", "org."]
)
def test_invalid_phase_keys(key: str) -> None:
    """Reserve bare names and reject malformed namespaces."""
    assert not is_valid_phase_key(key)


def test_transport_distinctions() -> None:
    """Units alone cannot distinguish network flow, water and solute transport."""
    assert PROPERTIES["intrinsic_permeability"].unit == "m^2"
    assert PROPERTIES["hydraulic_mobility"].unit == "m^2/(Pa*s)"
    assert PROPERTIES["interface_hydraulic_permeability"].unit == "m/(Pa*s)"
    for key, scope in (
        ("hydraulic_conductivity", "network"),
        ("osmotic_water_permeability", "interface"),
        ("solute_permeability", "interface_species"),
    ):
        assert PROPERTIES[key].unit == "m/s"
        assert PROPERTIES[key].scopes == (scope,)
