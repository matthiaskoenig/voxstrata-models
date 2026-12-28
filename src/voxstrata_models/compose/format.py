"""The composition format `voxstrata.model-composition/1`.

A composition names the submodels (instances of library models), the joins of their
elements, the phases of the voxel, the mapping of the compartments of the flat
model onto the phases and the fields, the external values which set inputs of the
flat model. `docs/reference/model-composition.md` describes the format,
`data/model_composition.schema.json` is its JSON Schema.
"""

import json
import re
import sys
from collections.abc import Mapping
from dataclasses import asdict, dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import Any

from voxstrata_models.common.voxel import VOXEL, valid_volume
from voxstrata_models.compose.lobulus import Lobulus
from voxstrata_models.compose.sinusoid import Sinusoid
from voxstrata_models.domain_library import GEOMETRY_LABELS, SETS, canonical_library
from voxstrata_models.pkdb import bile

SCHEMA = "voxstrata.model-composition/1"
#: an id of an instance, a join or a phase: an SBML SId
ID_PATTERN = r"[A-Za-z_][A-Za-z0-9_]*"


def valid_factor(value: object) -> bool:
    """Only finite positive numeric scale factors can be used as divisors."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and 0 < value <= sys.float_info.max
    )


def pbpk_spec(value: object) -> dict[str, Any]:
    """Parse the portable system binding without requiring a source checkout."""
    if (
        not isinstance(value, dict)
        or not {"model", "liver", "kidney"} <= value.keys()
        or value.keys()
        - {"model", "liver", "kidney", "liver_tissue", "kidney_tissue", "bile"}
        or not all(isinstance(v, str) for k, v in value.items() if k != "bile")
    ):
        raise ValueError("PBPK needs a model ID and both organ geometries.")
    if not re.fullmatch(ID_PATTERN, value["model"]):
        raise ValueError("Invalid PBPK model ID.")
    value = {
        **value,
        **{organ: canonical_library(value[organ]) for organ in ("liver", "kidney")},
    }
    if value["liver"] not in {"lumped", "lobulus", "sinusoid", *SETS}:
        raise ValueError("Unknown liver geometry.")
    if value["kidney"] not in {
        "lumped",
        "capillary",
        *(k for k, (shape, _) in SETS.items() if shape != "liver"),
    }:
        raise ValueError("Unknown kidney geometry.")
    for organ in ("liver", "kidney"):
        key = f"{organ}_tissue"
        if key in value and (value[organ] not in SETS or not value[key]):
            raise ValueError(
                f"Select a vessel set and a tissue composition for {organ}."
            )
    if "bile" in value:
        bile.settings(value["bile"])
    return dict(value)


DOMAIN_NAMES = {
    "parenchyma": "Liver parenchyma",
    "tumor": "Tumor",
    "A": "Arterial tree",
    "P": "Portal tree",
    "V": "Venous tree",
    "B": "Biliary tree",
}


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
    prefix: str | None = None
    ports: dict[str, str] = field(default_factory=dict)
    deletions: tuple[str, ...] = ()

    def flat_id(self, sid: str) -> str:
        """Flat ID of a private symbol, before any explicit replacement."""
        return f"{self.prefix}__{sid}" if self.prefix else sid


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
    replacement: str = "auto"
    conversion_factors: dict[str, float] = field(default_factory=dict)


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
    #: Optional initial Vvoxel in litres, independent of the model's reference size.
    voxel_volume: float | None = None
    domain_library: str | None = None
    lobulus: Lobulus | None = None
    sinusoid: Sinusoid | None = None
    pbpk: dict[str, Any] | None = None
    #: None selects all domains. A null entry follows the domain's phase defaults.
    domains: dict[str, tuple[str, ...] | None] | None = None
    ports: dict[str, str] = field(default_factory=dict)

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
            "ports",
            "joins",
            "phases",
            "phase_source",
            "mapping",
            "domains",
            "domain_library",
            "lobulus",
            "sinusoid",
            "pbpk",
            "fields",
            "layout",
            VOXEL,
        }
        messages.extend(
            error("unknown-field", f"Unknown field '{key}' of the composition.")
            for key in sorted(set(data) - known)
        )
        if VOXEL in data and not valid_volume(data[VOXEL]):
            messages.append(error("volume", f"{VOXEL} must be finite and positive."))
        if not _sid(data.get("id")):
            messages.append(error("id", "The top model needs a valid SBML ID."))
        ports = _ports(data, messages, top=True)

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
            prefix = item.get("prefix")
            if not _sid(item["id"]) or ("prefix" in item and not _sid(prefix)):
                messages.append(
                    error(
                        "instance",
                        "Use a valid SBML ID for the instance and prefix.",
                        item["id"],
                    )
                )
                continue
            deletions = _list(item, "deletions", messages)
            if not all(
                isinstance(d, str)
                and re.fullmatch(rf"(?:(?:rule|initial|port):)?{ID_PATTERN}", d)
                for d in deletions
            ) or len(set(deletions)) != len(deletions):
                messages.append(
                    error(
                        "deletion",
                        "Use unique element, port, rule or initial assignment targets.",
                        item["id"],
                    )
                )
                continue
            instances.append(
                Instance(
                    item["id"],
                    item["model"],
                    dict(args),
                    prefix,
                    _ports(item, messages),
                    tuple(deletions),
                )
            )

        joins = []
        for k, item in enumerate(_list(data, "joins", messages)):
            if not isinstance(item, dict) or not isinstance(item.get("id"), str):
                messages.append(error("join", f"Join {k} needs an id."))
                continue
            members = item.get("members")
            if members is not None and (
                not isinstance(members, list)
                or not members
                or not all(isinstance(m, str) for m in members)
            ):
                messages.append(
                    error(
                        "join",
                        f"The members of join '{item['id']}' are a list of strings.",
                    )
                )
                members = None
            factors = item.get("conversion_factors", {})
            if not isinstance(factors, dict) or not all(
                _sid(k) and valid_factor(v) for k, v in factors.items()
            ):
                messages.append(
                    error(
                        "conversion-factor",
                        "Conversion factors must be positive finite numbers keyed by instance ID.",
                        item["id"],
                    )
                )
                continue
            replacement = item.get("replacement", "auto")
            if (
                not _sid(item["id"])
                or ("keep" in item and not _sid(item["keep"]))
                or replacement not in ("auto", "replacedElement", "replacedBy")
            ):
                messages.append(
                    error(
                        "join",
                        "Invalid join ID, definition or replacement mode.",
                        item["id"],
                    )
                )
                continue
            joins.append(
                Join(
                    item["id"],
                    tuple(members) if members is not None else None,
                    item.get("keep"),
                    replacement,
                    dict(factors),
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
        pbpk = None
        if "pbpk" in data:
            try:
                pbpk = pbpk_spec(data["pbpk"])
            except ValueError as err:
                messages.append(error("pbpk", str(err)))
        lobulus = None
        if "lobulus" in data:
            try:
                lobulus = Lobulus.from_json(data["lobulus"])
            except ValueError as err:
                messages.append(error("lobulus", str(err)))
        sinusoid = None
        if "sinusoid" in data:
            try:
                sinusoid = Sinusoid.from_json(data["sinusoid"])
            except ValueError as err:
                messages.append(error("sinusoid", str(err)))
        library = data.get("domain_library")
        if isinstance(library, str):
            library = canonical_library(library)
        if "domain_library" in data and (
            not isinstance(library, str) or library not in GEOMETRY_LABELS
        ):
            messages.append(error("domain_library", "Unknown domain library ID."))
        domains = None
        if "domains" in data:
            selected = data["domains"]
            if not isinstance(selected, dict):
                messages.append(error("domains", "Domains must map labels to phases."))
            else:
                domains = {}
                for tag, ids in selected.items():
                    if tag not in DOMAIN_NAMES:
                        messages.append(error("domains", f"Unknown domain '{tag}'."))
                    elif isinstance(library, str) and tag not in GEOMETRY_LABELS.get(
                        library, ()
                    ):
                        messages.append(
                            error(
                                "domains", f"Domain '{tag}' is absent from {library}."
                            )
                        )
                    elif ids is None:
                        domains[tag] = None
                    elif (
                        isinstance(ids, list)
                        and all(
                            isinstance(s, str) and re.fullmatch(ID_PATTERN, s)
                            for s in ids
                        )
                        and len(set(ids)) == len(ids)
                    ):
                        domains[tag] = tuple(ids)
                    else:
                        messages.append(
                            error(
                                "domains",
                                f"Domain '{tag}' needs distinct phase IDs or null.",
                            )
                        )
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
            ports=ports,
            name=data.get("name"),
            notes=data.get("notes"),
            auto_join=auto_join,
            joins=tuple(joins),
            phases=tuple(phases),
            phase_source=data.get("phase_source"),
            mapping=dict(mapping),
            fields=tuple(fields),
            layout=dict(data.get("layout") or {}),
            voxel_volume=data.get(VOXEL),
            domains=domains,
            domain_library=library,
            lobulus=lobulus,
            sinusoid=sinusoid,
            pbpk=pbpk,
        )

    def to_json(self) -> dict[str, Any]:
        """Get the JSON of the composition, which `from_json` reads back."""
        data: dict[str, Any] = {"schema": SCHEMA, "id": self.id}
        if self.voxel_volume is not None:
            data[VOXEL] = self.voxel_volume
        if self.name is not None:
            data["name"] = self.name
        if self.notes is not None:
            data["notes"] = self.notes
        data["instances"] = [
            {
                "id": i.id,
                "model": i.model,
                **({"args": i.args} if i.args else {}),
                **({"prefix": i.prefix} if i.prefix else {}),
                **({"ports": dict(i.ports)} if i.ports else {}),
                **({"deletions": list(i.deletions)} if i.deletions else {}),
            }
            for i in self.instances
        ]
        if self.ports:
            data["ports"] = dict(self.ports)
        data["auto_join"] = str(self.auto_join)
        data["joins"] = [
            {
                "id": j.id,
                **({"members": list(j.members)} if j.members is not None else {}),
                **({"keep": j.keep} if j.keep is not None else {}),
                **(
                    {"conversion_factors": dict(j.conversion_factors)}
                    if j.conversion_factors
                    else {}
                ),
                **({"replacement": j.replacement} if j.replacement != "auto" else {}),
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
        if self.pbpk is not None:
            data["pbpk"] = dict(self.pbpk)
        if self.lobulus is not None:
            data["lobulus"] = self.lobulus.to_json()
        if self.sinusoid is not None:
            data["sinusoid"] = asdict(self.sinusoid)
        if self.domain_library is not None:
            data["domain_library"] = self.domain_library
        if self.domains is not None:
            data["domains"] = {
                tag: list(ids) if ids is not None else None
                for tag, ids in self.domains.items()
            }
        if self.fields:
            data["fields"] = [_field_json(f) for f in self.fields]
        if self.layout:
            data["layout"] = self.layout
        return data

    def symbol(self, item: Instance, sid: str) -> str:
        """Resolve a local symbol through explicit replacements and its namespace."""
        member = f"{item.id}.{sid}"
        for join in self.joins:
            if (join.members is None and join.id == sid) or member in (
                join.members or ()
            ):
                return join.id
        return item.flat_id(sid)

    def instance(self, sid: str) -> Instance | None:
        """Get an instance by its id."""
        return next((i for i in self.instances if i.id == sid), None)


#: the optional number fields of a field
_FIELD_NUMBERS = ("default", "min", "max")
#: the optional text fields of a field
_FIELD_TEXTS = ("unit", "name", "description")


def _sid(value: object) -> bool:
    return isinstance(value, str) and re.fullmatch(ID_PATTERN, value) is not None


def _ports(
    data: dict[str, Any], messages: list[Message], *, top: bool = False
) -> dict[str, str]:
    """Declared ports map an SBML port ID to a local symbol or a submodel member."""
    ports = data.get("ports", {})
    if not isinstance(ports, dict) or not all(
        _sid(key)
        and isinstance(value, str)
        and len(value.split(".")) <= (2 if top else 1)
        and all(_sid(part) for part in value.split("."))
        for key, value in ports.items()
    ):
        messages.append(
            error("port", "Ports require valid SBML IDs and targets.", data.get("id"))
        )
        return {}
    return dict(ports)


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
