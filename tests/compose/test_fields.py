"""Fields of a composition: external values which set inputs of the flat model."""

from pathlib import Path
from typing import Any

import pytest
from libsbml import writeSBMLToString

from voxstrata_models.common import simulation
from voxstrata_models.compose import (
    Composition,
    CompositionError,
    Field,
    build,
    field_changes,
    load,
)
from voxstrata_models.compose.format import SCHEMA

TPM = Path(__file__).parents[2] / "src" / "voxstrata_models"
DROPLETS_SPT = TPM / "fat" / "models" / "droplets_spt_liver.composition.json"


def spt(*fields: Field) -> Composition:
    """Get the composition of SPT alone with fields."""
    return Composition(
        id="spt_alone",
        instances=Composition.from_json(_spt_json()).instances,
        mapping={"Vext": None, "Vli": None},
        fields=fields,
    )


def _spt_json() -> dict[str, Any]:
    """Get the JSON of the composition of SPT alone."""
    return {
        "schema": SCHEMA,
        "id": "spt_alone",
        "instances": [{"id": "spt", "model": "spt.spt_liver"}],
    }


def codes(composition: Composition) -> dict[str, str]:
    """Get the codes of the field messages by field id."""
    return {
        m.code: m.level
        for m in build(composition).messages
        if m.code.startswith(("field", "unknown-target", "bound", "duplicate-field"))
    }


def test_package_fields_are_valid() -> None:
    """The fields of the droplets with SPT set the position and the protein."""
    composition = load(DROPLETS_SPT)
    built = build(composition, DROPLETS_SPT.parent)
    assert built.messages == []
    assert {f.id: f.targets for f in composition.fields} == {
        "position": ("position",),
        "protein": ("protein_ext",),
    }


def test_field_round_trip() -> None:
    """A field reads and writes back to the same JSON."""
    data = {
        **_spt_json(),
        "fields": [
            {
                "id": "position",
                "name": "lobular position",
                "unit": "dimensionless",
                "default": 0.5,
                "min": 0.0,
                "max": 1.0,
                "targets": ["position"],
            }
        ],
    }
    assert Composition.from_json(data).to_json()["fields"] == data["fields"]


@pytest.mark.parametrize(
    "field",
    [
        {"name": "no id"},
        {"id": "f", "targets": "position"},
        {"id": "f", "default": "0.5"},
        {"id": "f", "min": True},
        {"id": "f", "unit": 1},
        {"id": "f", "values": [1, 2]},
    ],
)
def test_malformed_field(field: dict[str, Any]) -> None:
    """A malformed field is an error of the composition."""
    with pytest.raises(CompositionError) as err:
        Composition.from_json({**_spt_json(), "fields": [field]})
    assert {m.code for m in err.value.messages} == {"field"}


@pytest.mark.parametrize(
    ("field", "code"),
    [
        (Field("f", ("nothing",)), "unknown-target"),
        (Field("f", ("SIM_Vmax",)), "field-target"),
        (Field("f", ("protein",)), "field-target"),
        (Field("f", ("Vext",)), "field-target"),
        (Field("f", ("SIM",)), "field-target"),
        (Field("f", ("position",), min=1.0, max=0.0), "field-range"),
        (Field("f", ("position",), default=2.0, max=1.0), "field-range"),
        (Field("f", ("position",), default=float("nan")), "field-range"),
        (Field("1f", ("position",)), "field-id"),
    ],
)
def test_field_errors(field: Field, code: str) -> None:
    """A field sets constant parameters and species no rule sets, in its range."""
    assert codes(spt(field)) == {code: "error"}


def test_field_warnings() -> None:
    """A field in another unit than its target and a field without targets warn."""
    assert codes(spt(Field("f", ("position",), unit="mM"))) == {"field-unit": "warning"}
    assert codes(spt(Field("f"))) == {"field-unbound": "warning"}


def test_target_of_two_fields_and_two_fields_of_one_id() -> None:
    """An input is set by one field, and a field id is unique."""
    assert codes(spt(Field("a", ("position",)), Field("b", ("position",)))) == {
        "bound-twice": "error"
    }
    assert codes(spt(Field("a", ("position",)), Field("a", ("pattern",)))) == {
        "duplicate-field": "error"
    }


def test_field_changes() -> None:
    """The values of a voxel, or the defaults, set the targets of the fields."""
    composition = spt(
        Field("position", ("position",), default=0.5, min=0.0, max=1.0),
        Field("s", ("S_ext", "f_metabolism"), default=0.0),
    )
    model = build(composition).flat.getModel()
    assert field_changes(composition, model) == {
        "position": 0.5,
        "[S_ext]": 0.0,
        "f_metabolism": 0.0,
    }
    assert field_changes(composition, model, {"position": 0.9, "s": 2})[
        "position"
    ] == pytest.approx(0.9)
    with pytest.raises(ValueError, match="outside its range"):
        field_changes(composition, model, {"position": 1.5})
    with pytest.raises(ValueError, match="no fields"):
        field_changes(composition, model, {"other": 1.0})
    with pytest.raises(ValueError, match="no value and no default"):
        field_changes(spt(Field("p", ("position",))), model)


def test_field_values_set_the_cell_model() -> None:
    """The changes of a field set a point of the flat model."""
    composition = load(DROPLETS_SPT)
    built = build(composition, DROPLETS_SPT.parent)
    point = simulation.load_sbml(
        writeSBMLToString(built.flat), selections=["time", "position", "protein_ext"]
    )
    changes = field_changes(
        composition, built.flat.getModel(), {"position": 0.2, "protein": 0.7}
    )
    simulation.set_values(point, changes)
    assert point.value("position") == pytest.approx(0.2)
    assert point.value("protein_ext") == pytest.approx(0.7)
