"""The merge of cell models into one model.

The cell models are consistent with each other, so that an element of two models is
taken once. The definition of an element is compared, notes do not count, names and
annotations only for species. Differences are errors, but for what a merged model has
to resolve:

- the triggers of the necrosis of the models are combined with
  `1 - (1 - a) * (1 - b)`, the cell dies from any of them,
- the default of the point input `Vext` is the one of the first model,
- models with a settable `Vli` move onto `Vli_nofat` when one model calculates `Vli`,
- a compartment which a rule of one model calculates is taken from that model
  only if no initial assignment also defines it.
"""

from collections.abc import Sequence
from copy import deepcopy
from enum import Enum

from sbmlutils.factory import AssignmentRule, Model, Species, UnitDefinition

from voxstrata_models.common import cell, templates

# what does not define an element; the name and the annotations of a species say which
# substance it is and count
IGNORED = {
    "notes",
    "sboTerm",
    "metaId",
    "port",
    "keyValuePairs",
    "uncertainties",
    "replacedBy",
}
IGNORED_BUT_FOR_SPECIES = {"name", "annotations"}


def _normal(value: object, ignored: set[str]) -> object:
    """Get the value without object identities and what does not define an element."""
    if isinstance(value, UnitDefinition):
        return value.sid
    if isinstance(value, list | tuple):
        return [_normal(item, ignored) for item in value]
    if isinstance(value, dict):
        return {key: _normal(item, ignored) for key, item in value.items()}
    if isinstance(value, Enum) or not hasattr(value, "__dict__"):
        return value
    return {
        key: _normal(item, ignored)
        for key, item in vars(value).items()
        if key not in ignored
    }


def _definition(element: object) -> str:
    """Get what defines an element, of its type."""
    ignored = IGNORED
    if not isinstance(element, Species):
        ignored = IGNORED | IGNORED_BUT_FOR_SPECIES
    return f"{type(element).__name__}: {_normal(element, ignored)}"


def _take_once(parts: Sequence[Model], kinds: Sequence[tuple[str, str]]) -> None:
    """Keep the first of the equal elements of lists which share their ids, in place.

    Args:
        parts: the models.
        kinds: the attributes of the lists with the attribute of the id of an element.

    Raises:
        ValueError: if two elements of an id differ, but for the default of `Vext`.
    """
    seen: dict[str, str] = {}
    for model in parts:
        for attribute, key in kinds:
            unique = []
            for element in getattr(model, attribute):
                sid = getattr(element, key)
                definition = _definition(element)
                if sid not in seen:
                    seen[sid] = definition
                    unique.append(element)
                elif seen[sid] != definition and sid != "Vext":
                    raise ValueError(f"The element '{sid}' differs between the models.")
            setattr(model, attribute, unique)


def _check_units(parts: Sequence[Model]) -> None:
    """Check that a unit of an id has one definition in all models."""
    definitions: dict[str, object] = {}
    for model in parts:
        for unit in model.units:
            sid = str(unit.sid)
            if definitions.setdefault(sid, unit.definition) != unit.definition:
                raise ValueError(f"The unit '{unit.sid}' differs between the models.")


def _check_calculated(parts: Sequence[Model]) -> None:
    """Check that no model has a parameter which a rule of another model calculates."""
    calculated = {rule.variable for model in parts for rule in model.rules}
    for model in parts:
        own = {rule.variable for rule in model.rules}
        for parameter in model.parameters:
            if parameter.sid in calculated and parameter.sid not in own:
                raise ValueError(
                    f"The parameter '{parameter.sid}' is calculated in another model."
                )


def _combine_necrosis_triggers(parts: Sequence[Model]) -> None:
    """Replace the triggers of the necrosis by one rule, the first model holds it."""
    triggers: list[str] = []
    for model in parts:
        for rule in model.rules:
            if rule.variable == "necrosis_trigger" and rule.value not in triggers:
                triggers.append(str(rule.value))
        model.rules = [
            rule for rule in model.rules if rule.variable != "necrosis_trigger"
        ]
        # a declared parameter of the old rule, `create_sbml` declares it anew
        model.parameters = [
            parameter
            for parameter in model.parameters
            if parameter.sid != "necrosis_trigger"
        ]
    if not triggers:
        return
    trigger = triggers[0]
    if len(triggers) > 1:
        none = " * ".join(f"(1 dimensionless - ({t}))" for t in triggers)
        trigger = f"1 dimensionless - {none}"
    parts[0].rules.append(
        AssignmentRule(
            "necrosis_trigger",
            trigger,
            templates.U.dimensionless,
            name="trigger of the necrosis of the cell",
        )
    )


def _take_calculated_compartments(parts: Sequence[Model]) -> None:
    """Keep a compartment only in the models with its rule, if a rule calculates it."""
    calculated = {rule.variable for model in parts for rule in model.rules}
    for model in parts:
        own = {rule.variable for rule in model.rules}
        model.compartments = [
            compartment
            for compartment in model.compartments
            if compartment.sid not in calculated or compartment.sid in own
        ]


def merge_cell_models(models: Sequence[Model], sid: str) -> Model:
    """Merge cell models into one model.

    Args:
        models: the cell models, they are not changed.
        sid: the id of the merged model.

    Returns:
        The merged model.

    Raises:
        ValueError: if an element differs between the models, naming the element.
    """
    # SBML 20803 also applies across model boundaries. Check before moving
    # cytosol species, since a fixed tissue budget cannot be moved onto the
    # non-lipid volume of a growing cell without changing its meaning.
    calculated = {rule.variable: model.sid for model in models for rule in model.rules}
    for model in models:
        for assignment in model.assignments:
            target = assignment.symbol
            if target in calculated:
                raise ValueError(
                    f"Cannot merge '{target}': initial assignment in '{model.sid}' "
                    f"conflicts with assignment rule in '{calculated[target]}'."
                )

    parts = [deepcopy(model) for model in models]

    if any(rule.variable == "Vli" for model in parts for rule in model.rules):
        for model in parts:
            if not any(rule.variable == "Vli" for rule in model.rules):
                cell.on_cytosol(model)

    _take_calculated_compartments(parts)
    _check_calculated(parts)

    _combine_necrosis_triggers(parts)
    _check_units(parts)
    _take_once(
        parts,
        [
            ("compartments", "sid"),
            ("species", "sid"),
            ("parameters", "sid"),
            ("reactions", "sid"),
            ("functions", "sid"),
            ("events", "sid"),
        ],
    )
    _take_once(parts, [("rules", "variable"), ("rate_rules", "variable")])
    _take_once(parts, [("assignments", "symbol")])

    merged = Model.merge_models(parts)
    merged.sid = sid
    return merged
