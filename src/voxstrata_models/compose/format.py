"""The composition format `voxstrata.model-composition/1`.

A composition names the submodels (instances of library models), the joins of their
elements, the phases of the voxel, the mapping of the compartments of the flat
model onto the phases and the fields, the external values which set inputs of the
flat model. `docs/reference/model-composition.md` describes the format,
`data/model_composition.schema.json` is its JSON Schema.
"""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

SCHEMA = "voxstrata.model-composition/1"
#: an id of an instance, a join or a phase: an SBML SId
ID_PATTERN = r"[A-Za-z_][A-Za-z0-9_]*"


class Level(StrEnum):
    """The level of a message."""

    ERROR = "error"
    WARNING = "warning"


@dataclass(frozen=True)
class Message:
    """A finding about a composition, for the console and the editor.

    Attributes:
        level: error or warning.
        code: a stable code of the kind of finding, e.g. `unknown-model`.
        message: what is wrong, naming the elements.
        target: the instance, element (`instance.element`) or phase concerned.
    """

    level: Level
    code: str
    message: str
    target: str | None = None

    def to_json(self) -> dict[str, Any]:
        """Get the message as JSON."""
        data: dict[str, Any] = {
            "level": str(self.level),
            "code": self.code,
            "message": self.message,
        }
        if self.target is not None:
            data["target"] = self.target
        return data


class CompositionError(ValueError):
    """A composition which cannot be read or built, with its messages."""

    def __init__(self, messages: list[Message]) -> None:
        """Create the error of the messages, at least one."""
        self.messages = messages
        super().__init__("\n".join(m.message for m in messages))


def error(code: str, message: str, target: str | None = None) -> Message:
    """Get an error message."""
    return Message(Level.ERROR, code, message, target)


def warning(code: str, message: str, target: str | None = None) -> Message:
    """Get a warning message."""
    return Message(Level.WARNING, code, message, target)


class AutoJoin(StrEnum):
    """How ids which several instances share are joined without a join of their own.

    `equal` requires equal definitions, `first` keeps the definition of the first
    instance.
    """

    EQUAL = "equal"
    FIRST = "first"


@dataclass(frozen=True)
class Instance:
    """A submodel: a library model, with the arguments of its builder."""

    id: str
    model: str
    args: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Join:
    """An element of the flat model which replaces elements of submodels.

    Attributes:
        id: the id of the element in the flat model.
        members: the replaced elements as `instance.element`; every instance holding
            an element `id` if None.
        keep: the instance whose definition the element takes; the first member's if
            None.
    """

    id: str
    members: tuple[str, ...] | None = None
    keep: str | None = None


@dataclass(frozen=True)
class Phase:
    """A phase of the voxel: a material with a phase key and a voxel fraction.

    Attributes:
        id: the local id of the phase.
        phase_key: the kind of material, a key of the catalog.
        fraction: the symbol of the flat model which is the voxel fraction.
        name: a name.
        value: the predefined voxel fraction, which sizes the compartment mapped
            onto the phase. The value of a phase with parts includes its parts.
        part_of: the phase this one takes its volume from, e.g. the hepatocytes
            for their lipid.
        states: the states of the cells of the phase other than healthy, a state
            of the catalog onto the symbol of the flat model which is the
            fraction of the phase in the state, e.g. `necrotic` onto `necrosis`.
    """

    id: str
    phase_key: str
    fraction: str | None = None
    name: str | None = None
    value: float | None = None
    part_of: str | None = None
    states: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Field:
    """External numerical information of a voxel which sets inputs of the flat model.

    A study supplies the value of a field for every voxel, for example the position
    in the lobulus or the amount of a protein; the composition declares the field
    and the inputs it sets once, at the start of a simulation.

    Attributes:
        id: the id of the field.
        targets: the flat ids the field sets: constant parameters, or species whose
            initial concentration (amount, for a species in amounts) it sets.
        unit: the SBML unit id of the values.
        default: the value of a voxel without a value of its own.
        min: the smallest allowed value.
        max: the largest allowed value.
        name: a name.
        description: what the field is and where its values come from.
    """

    id: str
    targets: tuple[str, ...] = ()
    unit: str | None = None
    default: float | None = None
    min: float | None = None
    max: float | None = None
    name: str | None = None
    description: str | None = None


@dataclass(frozen=True)
class Composition:
    """A composition of library models, see the module."""

    id: str
    instances: tuple[Instance, ...]
    name: str | None = None
    notes: str | None = None
    auto_join: AutoJoin = AutoJoin.EQUAL
    joins: tuple[Join, ...] = ()
    phases: tuple[Phase, ...] = ()
    phase_source: str | None = None
    mapping: dict[str, str | tuple[str, ...] | None] = field(default_factory=dict)
    fields: tuple[Field, ...] = ()
    layout: dict[str, Any] = field(default_factory=dict)

    @staticmethod
    def from_json(data: object) -> Composition:
        """Read a composition from its JSON.

        Raises:
            CompositionError: naming every field which is missing or malformed.
        """
        messages: list[Message] = []
        if not isinstance(data, dict):
            raise CompositionError(
                [error("not-an-object", "A composition is a JSON object.")]
            )
        if data.get("schema") != SCHEMA:
            messages.append(
                error(
                    "schema",
                    f"Require the schema '{SCHEMA}', not '{data.get('schema')}'.",
                )
            )
        known = {
            "schema",
            "id",
            "name",
            "notes",
            "instances",
            "auto_join",
            "joins",
            "phases",
            "phase_source",
            "mapping",
            "fields",
            "layout",
        }
        messages.extend(
            error("unknown-field", f"Unknown field '{key}' of the composition.")
            for key in sorted(set(data) - known)
        )
        if not isinstance(data.get("id"), str) or not data["id"]:
            messages.append(error("id", "The composition needs an id."))

        instances = []
        for k, item in enumerate(_list(data, "instances", messages)):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                messages.append(error("instance", f"Instance {k} needs an id."))
                continue
            if not isinstance(item.get("model"), str):
                messages.append(
                    error(
                        "instance",
                        f"Instance '{item['id']}' needs a model.",
                        item["id"],
                    )
                )
                continue
            args = item.get("args", {})
            if not isinstance(args, dict):
                messages.append(
                    error(
                        "instance",
                        f"The args of '{item['id']}' are an object.",
                        item["id"],
                    )
                )
                args = {}
            instances.append(Instance(item["id"], item["model"], dict(args)))

        joins = []
        for k, item in enumerate(_list(data, "joins", messages)):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                messages.append(error("join", f"Join {k} needs an id."))
                continue
            members = item.get("members")
            if members is not None and (
                not isinstance(members, list)
                or not all(isinstance(m, str) for m in members)
            ):
                messages.append(
                    error(
                        "join",
                        f"The members of join '{item['id']}' are a list of strings.",
                    )
                )
                members = None
            joins.append(
                Join(
                    item["id"],
                    tuple(members) if members is not None else None,
                    item.get("keep"),
                )
            )

        phases = []
        for k, item in enumerate(_list(data, "phases", messages)):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                messages.append(error("phase", f"Phase {k} needs an id."))
                continue
            if not isinstance(item.get("phase_key"), str):
                messages.append(
                    error(
                        "phase", f"Phase '{item['id']}' needs a phase key.", item["id"]
                    )
                )
                continue
            value = item.get("value")
            if value is not None and (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value <= 1
            ):
                messages.append(
                    error(
                        "phase",
                        f"The value of phase '{item['id']}' is a fraction of the "
                        "voxel between 0 and 1.",
                        item["id"],
                    )
                )
                continue
            states = item.get("states", {})
            if not isinstance(states, dict) or not all(
                isinstance(symbol, str) for symbol in states.values()
            ):
                messages.append(
                    error(
                        "phase",
                        f"The states of phase '{item['id']}' are states onto "
                        "symbols of the model.",
                        item["id"],
                    )
                )
                continue
            phases.append(
                Phase(
                    item["id"],
                    item["phase_key"],
                    item.get("fraction"),
                    item.get("name"),
                    None if value is None else float(value),
                    item.get("part_of"),
                    dict(states),
                )
            )

        mapping = data.get("mapping", {})
        if not isinstance(mapping, dict) or not all(
            v is None
            or isinstance(v, str)
            or (
                isinstance(v, list)
                and len(v) > 0
                and all(isinstance(p, str) for p in v)
            )
            for v in mapping.values()
        ):
            messages.append(
                error(
                    "mapping",
                    "The mapping maps compartment ids to a phase id, to the list of "
                    "the compartments which are their parts, or to null.",
                )
            )
            mapping = {}
        mapping = {
            k: tuple(v) if isinstance(v, list) else v for k, v in mapping.items()
        }
        fields = [
            parsed
            for k, item in enumerate(_list(data, "fields", messages))
            if (parsed := _field(k, item, messages)) is not None
        ]
        try:
            auto_join = AutoJoin(data.get("auto_join", AutoJoin.EQUAL))
        except ValueError:
            messages.append(
                error(
                    "auto_join",
                    f"auto_join is 'equal' or 'first', not '{data['auto_join']}'.",
                )
            )
            auto_join = AutoJoin.EQUAL
        if messages:
            raise CompositionError(messages)
        return Composition(
            id=data["id"],
            instances=tuple(instances),
            name=data.get("name"),
            notes=data.get("notes"),
            auto_join=auto_join,
            joins=tuple(joins),
            phases=tuple(phases),
            phase_source=data.get("phase_source"),
            mapping=dict(mapping),
            fields=tuple(fields),
            layout=dict(data.get("layout") or {}),
        )

    def to_json(self) -> dict[str, Any]:
        """Get the JSON of the composition, which `from_json` reads back."""
        data: dict[str, Any] = {"schema": SCHEMA, "id": self.id}
        if self.name is not None:
            data["name"] = self.name
        if self.notes is not None:
            data["notes"] = self.notes
        data["instances"] = [
            {"id": i.id, "model": i.model, **({"args": i.args} if i.args else {})}
            for i in self.instances
        ]
        data["auto_join"] = str(self.auto_join)
        data["joins"] = [
            {
                "id": j.id,
                **({"members": list(j.members)} if j.members is not None else {}),
                **({"keep": j.keep} if j.keep is not None else {}),
            }
            for j in self.joins
        ]
        data["phases"] = [
            {
                "id": p.id,
                "phase_key": p.phase_key,
                **({"fraction": p.fraction} if p.fraction is not None else {}),
                **({"name": p.name} if p.name is not None else {}),
                **({"value": p.value} if p.value is not None else {}),
                **({"part_of": p.part_of} if p.part_of is not None else {}),
                **({"states": dict(p.states)} if p.states else {}),
            }
            for p in self.phases
        ]
        if self.phase_source is not None:
            data["phase_source"] = self.phase_source
        data["mapping"] = {
            k: list(v) if isinstance(v, tuple) else v for k, v in self.mapping.items()
        }
        if self.fields:
            data["fields"] = [_field_json(f) for f in self.fields]
        if self.layout:
            data["layout"] = self.layout
        return data

    def instance(self, sid: str) -> Instance | None:
        """Get an instance by its id."""
        return next((i for i in self.instances if i.id == sid), None)


#: the optional number fields of a field
_FIELD_NUMBERS = ("default", "min", "max")
#: the optional text fields of a field
_FIELD_TEXTS = ("unit", "name", "description")


def _field(k: int, item: object, messages: list[Message]) -> Field | None:
    """Read a field, None after an error."""
    if not isinstance(item, dict) or not isinstance(item.get("id"), str):
        messages.append(error("field", f"Field {k} needs an id."))
        return None
    sid = item["id"]
    unknown = sorted(set(item) - {"id", "targets", *_FIELD_NUMBERS, *_FIELD_TEXTS})
    if unknown:
        messages.append(
            error("field", f"The field '{sid}' has unknown keys {unknown}.", sid)
        )
        return None
    targets = item.get("targets", [])
    if not isinstance(targets, list) or not all(isinstance(t, str) for t in targets):
        messages.append(
            error("field", f"The targets of field '{sid}' are a list of ids.", sid)
        )
        return None
    numbers: dict[str, float | None] = {}
    for key in _FIELD_NUMBERS:
        value = item.get(key)
        if value is not None and (
            isinstance(value, bool) or not isinstance(value, int | float)
        ):
            messages.append(
                error("field", f"The {key} of field '{sid}' is a number.", sid)
            )
            return None
        numbers[key] = None if value is None else float(value)
    texts: dict[str, str | None] = {}
    for key in _FIELD_TEXTS:
        value = item.get(key)
        if value is not None and not isinstance(value, str):
            messages.append(
                error("field", f"The {key} of field '{sid}' is a string.", sid)
            )
            return None
        texts[key] = value
    return Field(
        sid,
        tuple(targets),
        unit=texts["unit"],
        default=numbers["default"],
        min=numbers["min"],
        max=numbers["max"],
        name=texts["name"],
        description=texts["description"],
    )


def _field_json(f: Field) -> dict[str, Any]:
    """Get the JSON of a field."""
    data: dict[str, Any] = {"id": f.id}
    for key in ("name", "description", "unit", *_FIELD_NUMBERS):
        value = getattr(f, key)
        if value is not None:
            data[key] = value
    data["targets"] = list(f.targets)
    return data


def _list(data: dict[str, Any], key: str, messages: list[Message]) -> list[Any]:
    """Get a list field, an empty list if it is missing."""
    value = data.get(key, [])
    if not isinstance(value, list):
        messages.append(error(key, f"'{key}' is a list."))
        return []
    return value


def load(path: Path) -> Composition:
    """Read a composition from a JSON file.

    Raises:
        CompositionError: for a file which is no composition.
    """
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as err:
        raise CompositionError([error("json", f"'{path}' is no JSON: {err}")]) from err
    return Composition.from_json(data)


def save(composition: Composition, path: Path) -> None:
    """Write a composition as JSON, two spaces indented, with a final newline."""
    Path(path).write_text(
        json.dumps(composition.to_json(), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
