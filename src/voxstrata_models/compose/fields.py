"""Fields: external numerical information which sets inputs of the flat model.

A field of a composition (`format.Field`) holds a value for every voxel, which a
study supplies, for example the position in the lobulus or the amount of a protein.
It sets its targets once, at the start of a simulation: constant parameters, or the
initial values of species. `check_fields` checks the fields against the flat model,
`field_changes` gets the changes of a model for the values of a voxel.
"""

import math
import re
from collections.abc import Mapping

from sbmlsim_core import sbml

from voxstrata_models.common.document import flag
from voxstrata_models.compose.format import (
    ID_PATTERN,
    Composition,
    Field,
    Message,
    error,
    warning,
)

_ID = re.compile(ID_PATTERN)


def _changed(model: sbml.CompDocument, sid: str) -> bool:
    """Whether a rule or an initial assignment changes an element."""
    return (
        model.element(sid, by="rule") is not None
        or model.element(sid, by="initial_assignment") is not None
    )


def target_problem(model: sbml.CompDocument, sid: str) -> tuple[str, str] | None:
    """Get the code and the text of what keeps a field from setting an element.

    Returns:
        None for a constant parameter or a species, which no rule and no initial
        assignment changes.
    """
    element = model.element(sid)
    if element is None:
        return "unknown-target", f"The flat model has no element '{sid}'."
    if element.kind == "parameter":
        if not flag(model, sid, "constant") or _changed(model, sid):
            return (
                "field-target",
                f"'{sid}' is calculated; a field sets a constant parameter.",
            )
        return None
    if element.kind == "species":
        if _changed(model, sid):
            return (
                "field-target",
                f"A rule or an initial assignment sets '{sid}'; a field sets the "
                "initial value of a species no rule sets.",
            )
        return None
    if element.kind == "compartment":
        return (
            "field-target",
            f"'{sid}' is a compartment, whose volume its phase sets.",
        )
    return (
        "field-target",
        f"'{sid}' is no parameter and no species.",
    )


def _range_problem(f: Field) -> str | None:
    """Get what is wrong with the range and the default of a field."""
    if f.min is not None and f.max is not None and f.min > f.max:
        return f"The min {f.min:g} of field '{f.id}' is above its max {f.max:g}."
    for key in ("default", "min", "max"):
        value = getattr(f, key)
        if value is not None and not math.isfinite(value):
            return f"The {key} of field '{f.id}' is not finite."
    if f.default is not None and not _in_range(f, f.default):
        return f"The default {f.default:g} of field '{f.id}' is outside its range."
    return None


def _in_range(f: Field, value: float) -> bool:
    """Whether a value is in the range of a field."""
    return (f.min is None or value >= f.min) and (f.max is None or value <= f.max)


def check_fields(composition: Composition, model: sbml.CompDocument) -> list[Message]:
    """Check the fields of a composition against its flat model."""
    messages: list[Message] = []
    seen: set[str] = set()
    bound: dict[str, str] = {}
    for f in composition.fields:
        if not _ID.fullmatch(f.id):
            messages.append(error("field-id", f"'{f.id}' is no SBML id.", f.id))
        if f.id in seen:
            messages.append(
                error("duplicate-field", f"Two fields have the id '{f.id}'.", f.id)
            )
        seen.add(f.id)
        if (problem := _range_problem(f)) is not None:
            messages.append(error("field-range", problem, f.id))
        if not f.targets:
            messages.append(
                warning("field-unbound", f"The field '{f.id}' sets no input.", f.id)
            )
        for sid in f.targets:
            if sid in bound:
                messages.append(
                    error(
                        "bound-twice",
                        f"'{sid}' is set by the fields '{bound[sid]}' and '{f.id}'.",
                        f.id,
                    )
                )
                continue
            bound[sid] = f.id
            if (problem := target_problem(model, sid)) is not None:
                messages.append(error(problem[0], problem[1], f.id))
                continue
            units = model.attribute(sid, "units")
            if f.unit is not None and units is not None and units != f.unit:
                messages.append(
                    warning(
                        "field-unit",
                        f"The field '{f.id}' is in '{f.unit}', its target '{sid}' "
                        f"in '{units}'.",
                        f.id,
                    )
                )
    return messages


def field_changes(
    composition: Composition,
    model: sbml.CompDocument,
    values: Mapping[str, float] | None = None,
) -> dict[str, float]:
    """Get the changes which the field values of a voxel make to its flat model.

    The changes name the selections of a `CellModel` (`common.simulation`): the id
    of a parameter or of a species in amounts, `[id]` for the initial concentration
    of a species.

    Args:
        composition: the composition.
        model: its flat model.
        values: the value of each field, the default of a field without one.

    Raises:
        ValueError: for a value of an unknown field, a value out of the range of its
            field, a field without a value and default, or a field which cannot set
            its targets.
    """
    values = dict(values or {})
    known = {f.id for f in composition.fields}
    if unknown := sorted(set(values) - known):
        raise ValueError(f"The composition has no fields {unknown}.")
    changes: dict[str, float] = {}
    for f in composition.fields:
        value = values.get(f.id, f.default)
        if value is None:
            raise ValueError(f"The field '{f.id}' has no value and no default.")
        value = float(value)
        if not math.isfinite(value) or not _in_range(f, value):
            raise ValueError(
                f"The value {value:g} of field '{f.id}' is outside its range."
            )
        for sid in f.targets:
            if (problem := target_problem(model, sid)) is not None:
                raise ValueError(problem[1])
            element = model.element(sid)
            concentration = (
                element is not None
                and element.kind == "species"
                and not flag(model, sid, "hasOnlySubstanceUnits")
            )
            changes[f"[{sid}]" if concentration else sid] = value
    return changes
