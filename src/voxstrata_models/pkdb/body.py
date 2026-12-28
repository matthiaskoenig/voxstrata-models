"""Take the liver of the PBPK library out of a body model of pkdb_models.

A PBPK model which is built with the PBPK library of pkpdsim has no liver model of
its own: its liver is a submodel of the body, in the flat model the elements with
the prefix `LI__` (`PREFIX`) and what they read from the body. `translate` makes the
flat body model the model of this liver, as a tissue: the liver without the body
around it.

- **Liver.** The reactions of the liver stay, with the species, compartments,
  parameters and rules they depend on, and lose the prefix.
- **Blood flow.** The reactions which carry a substance with the blood into and out
  of the liver (`FLOW`: inflow of the hepatic artery and the portal vein, outflow,
  shunt) are removed with the blood pools of the body: the perfusion is the task of
  the tissue.
- **Bile.** The bile `Vbile` is a compartment of the body which the liver secretes
  into. It stays with its species, and what drains it into the gut is removed: what
  the cell exports into the bile stays in it, and there is no enterohepatic
  circulation. No reaction of the liver may leave the liver another way.
- **Inputs.** A parameter the liver reads from the body (the hematocrit, a fraction
  unbound, the function of the liver) is a constant with the value it has in the
  body. A parameter of the body which changes in time stays with its rules if it
  follows the liver alone (the induction of an enzyme by a substance in the liver),
  else it is held at its value at the start and reported (`Liver.frozen`). A species
  which the body starts from its blood, in a steady state, starts with that value.
- **Volumes.** The volumes of the liver (`VOLUMES`) are constants with the sizes
  they have in the body, so that a phase of a voxel can size them. What the body
  calculates them from follows them instead, by an assignment rule: the liver
  volume `Vli` of the rates follows the cells (`ROOTS`), merged tissue keeps its
  PBPK sizing formula when the cells are present, and the capacity `Vplasma_<s>`
  of a substance with erythrocytes in equilibrium follows the plasma. A parameter
  or a compartment whose initial assignment reads a volume, directly or through
  these (`PS_vas = k_vas * Vli`), is an assignment rule as well: an initial
  assignment would keep the sizes of the start where a host sizes the volumes.

The values are those of the body at the start of a simulation (`values`), read by
the importer with the engine. The model is edited with the `CompDocument` of
sbmlsim-core.
"""

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Literal

from sbmlsim_core import sbml

from voxstrata_models.common.document import add_math, flag
from voxstrata_models.common.voxel import number
from voxstrata_models.pkdb.transport import localize

#: the prefix of the elements of the liver in a flat body model
PREFIX = "LI__"
#: the bile, a compartment of the body which is a phase of the liver
BILE = "Vbile"
#: the reactions of the blood flow through the liver, by their local id
FLOW = re.compile(r"J_(in|out|shunt)_")
#: the reactions of the distribution in the liver, which every organ of the library
#: has: a reaction with another id is a metabolism or a transport of the liver
DISTRIBUTION = "J_"
#: the inputs of the liver in the body: its volume, the vascular and the interstitial
#: fraction, the functional fraction and the hematocrit
LIVER, VASCULAR, INTERSTITIAL, FUNCTIONAL, HEMATOCRIT = (
    "Vli",
    "f_vas_li",
    "f_int_li",
    "f_functional",
    "HCT",
)
#: the plasma, which every liver has, and the capacity of a substance with
#: erythrocytes in equilibrium, `Vplasma_<s>`
PLASMA = "Vplasma"
CAPACITY = "Vplasma_"
#: the volumes of the liver which are constants: plasma, erythrocytes, interstitium,
#: cells, merged tissue (interstitium and cells) and flow limited organ
VOLUMES = (PLASMA, "Verythrocytes", "Vinterstitial", "Vcell", "Vtissue", "Vorgan")
#: the liver volume by the volume of the tissue it follows, the first a liver has:
#: the inverse of what the library calculates the volume from
ROOTS = {
    "Vcell": f"Vcell / ((1 dimensionless - {VASCULAR} - {INTERSTITIAL}) * {FUNCTIONAL})",
    "Vtissue": f"Vtissue / ((1 dimensionless - {VASCULAR}) * {FUNCTIONAL})",
    "Vorgan": "Vorgan",
}
#: how an element with a variable is addressed, by its kind
BY: dict[str, Literal["rule", "initial_assignment"]] = {
    "assignmentRule": "rule",
    "rateRule": "rule",
    "initialAssignment": "initial_assignment",
}


class TranslationError(ValueError):
    """A liver model cannot be translated."""


class Excluded(Exception):
    """A model has no liver to import, which is no error: the reason is its message."""


@dataclass
class Liver:
    """What the translation of a body model took away from its liver.

    Attributes:
        flows: the reactions of the blood flow through the liver.
        drains: the reactions of the body which drain the bile.
        frozen: the parameters of the body which change in time and are held at
            their value at the start.
    """

    flows: list[str] = field(default_factory=list)
    drains: list[str] = field(default_factory=list)
    frozen: list[str] = field(default_factory=list)


class _Body:
    """The elements of a flat body model: their kinds, rules and dependencies."""

    def __init__(self, document: sbml.CompDocument) -> None:
        self.document = document
        self.kinds: dict[str, str] = {}
        self.rules: dict[str, list[str]] = {}
        for element in document.elements():
            if element.kind in BY:
                self.rules.setdefault(element.variable or "", []).append(element.kind)
            elif element.id is not None and element.kind != "unitDefinition":
                self.kinds[element.id] = element.kind
        self.compartment = {
            sid: document.attribute(sid, "compartment") or ""
            for sid, kind in self.kinds.items()
            if kind == "species"
        }

    def inside(self, sid: str) -> bool:
        """Whether a species or a compartment is one of the liver."""
        compartment = self.compartment.get(sid, sid)
        return compartment.startswith(PREFIX) or compartment == BILE

    def dependencies(self, sid: str) -> set[str]:
        """Get the elements an element names: in its definition and its rules."""
        document = self.document
        found: set[str] = set()
        kind = self.kinds[sid]
        if kind == "reaction":
            found |= {p.species for p in document.participants(sid)}
            found |= set(document.formula_ids(sid))
            found.add(document.attribute(sid, "compartment") or "")
        elif kind == "species":
            found.add(self.compartment[sid])
        for rule in self.rules.get(sid, []):
            found |= set(document.formula_ids(sid, by=BY[rule]))
        return {dependency for dependency in found if dependency in self.kinds}

    def reach(self, sid: str) -> set[str]:
        """Get every element an element depends on, through all rules."""
        seen: set[str] = set()
        stack = [sid]
        while stack:
            current = stack.pop()
            if current not in seen:
                seen.add(current)
                stack.extend(self.dependencies(current))
        return seen

    def starts_in_liver(self, sid: str) -> bool:
        """Whether the start of a species depends on nothing of the body but inputs."""
        return all(
            self.inside(dependency)
            for dependency in self.reach(sid)
            if self.kinds[dependency] in ("species", "compartment")
        )

    def follows_liver(self, sid: str) -> bool:
        """Whether a parameter which changes in time follows the liver alone.

        It depends on a species of the liver and on no species or compartment of the
        body.
        """
        states = [
            dependency
            for dependency in self.reach(sid)
            if self.kinds[dependency] in ("species", "compartment")
        ]
        return bool(states) and all(self.inside(state) for state in states)


def _unset(document: sbml.CompDocument, body: _Body, sid: str) -> None:
    """Remove the rules and the initial assignment of an element."""
    for rule in body.rules.pop(sid, []):
        document.remove_element(sid, by=BY[rule])


def _value(values: Mapping[str, float], sid: str, model_id: str) -> str:
    """Get the value of an element in the body as an attribute states it.

    Raises:
        TranslationError: for an element without a value.
    """
    value = values.get(sid, math.nan)
    if not math.isfinite(value):
        raise TranslationError(f"'{model_id}': '{sid}' has no value in the body.")
    return number(value)


def translate(document: sbml.CompDocument, values: Mapping[str, float]) -> Liver:
    """Translate a flat body model into the model of its liver, in place.

    Args:
        document: the flat body model, which becomes the liver.
        values: the values of the parameters and compartments and the
            concentrations of the species of the body at the start of a simulation,
            by their ids.

    Raises:
        Excluded: for a body without a liver of the library, or one whose liver
            has neither a metabolism nor a transport.
        TranslationError: for a liver which depends on the body in a way the
            translation does not resolve. The document is not to be used then.
    """
    model_id = document.model_attribute("id") or ""
    localize(document, prefix=PREFIX)
    body = _Body(document)
    kinds = body.kinds
    if kinds.get(PREFIX + PLASMA) != "compartment":
        raise Excluded("the body has no liver of the PBPK library")

    # the reactions of the liver: its own stay, the ones of the blood flow go
    liver = Liver()
    kept: list[str] = []
    for sid, kind in kinds.items():
        if kind != "reaction" or not sid.startswith(PREFIX):
            continue
        if all(body.inside(p.species) for p in document.participants(sid)):
            kept.append(sid)
        elif FLOW.match(sid.removeprefix(PREFIX)):
            liver.flows.append(sid)
        else:
            raise TranslationError(
                f"'{model_id}': the reaction '{sid}' leaves the liver without the "
                f"bile; its removal would take the elimination out of the cell. "
                f"Route it through the bile in pkdb_models."
            )
    if all(sid.removeprefix(PREFIX).startswith(DISTRIBUTION) for sid in kept):
        raise Excluded(
            "the liver has neither a metabolism nor a transport: its substances "
            "distribute into it and nothing more"
        )

    # what the liver depends on; a parameter of the body is an input, at which the
    # dependencies end, unless it changes in time and follows the liver alone
    keep: set[str] = set()
    inputs: list[str] = []
    stack = [*kept, PREFIX + PLASMA]
    while stack:
        sid = stack.pop()
        if sid in keep:
            continue
        keep.add(sid)
        kind = kinds[sid]
        if kind in ("species", "compartment") and not body.inside(sid):
            raise TranslationError(
                f"'{model_id}': the liver depends on '{sid}' of the body."
            )
        if kind == "parameter" and not sid.startswith(PREFIX):
            constant = flag(document, sid, "constant")
            if constant or not body.follows_liver(sid):
                inputs.append(sid)
                if not constant:
                    liver.frozen.append(sid)
                continue
        if (
            kind == "species"
            and body.rules.get(sid) == ["initialAssignment"]
            and not body.starts_in_liver(sid)
        ):
            # a start which the body sets, e.g. the steady state with its blood
            if flag(document, sid, "hasOnlySubstanceUnits"):
                raise TranslationError(
                    f"'{model_id}': the amount '{sid}' starts from the body."
                )
            inputs.append(sid)
            stack.append(body.compartment[sid])
            continue
        stack.extend(body.dependencies(sid))

    for sid in inputs:
        value = _value(values, sid, model_id)
        _unset(document, body, sid)
        if kinds[sid] == "species":
            document.set_attribute(sid, "initialConcentration", value)
        else:
            document.set_attribute(sid, "value", value)
            document.set_attribute(sid, "constant", "true")

    liver.drains = [
        sid
        for sid, kind in kinds.items()
        if kind == "reaction"
        and sid not in keep
        and sid not in liver.flows
        and any(p.species in keep for p in document.participants(sid))
    ]
    try:
        document.remove_with_dependents([sid for sid in kinds if sid not in keep])
        for element in document.elements():
            if (
                element.kind == "unitDefinition"
                and element.id is not None
                and not document.references(element.id, by="unit")
            ):
                document.remove_element(element.id, by="unit")
        document.remove_id_prefix([PREFIX])
    except ValueError as err:
        raise TranslationError(
            f"'{model_id}': the liver does not come out of the body: {err}"
        ) from err

    _set_volumes(document, values, model_id)
    _describe(document)
    liver.flows.sort()
    liver.drains.sort()
    liver.frozen.sort()
    return liver


def _describe(document: sbml.CompDocument) -> None:
    """Keep of the annotation of the body what describes its liver as well.

    The history and the terms stay, but what the model is (`bqbiol:is`, the body)
    and the other XML, the panels of the application of the body.
    """
    annotation = document.annotation()
    if annotation is None:
        return
    annotation.pop("extra", None)
    annotation["cv_terms"] = [
        term for term in annotation["cv_terms"] if term["qualifier"] != "bqbiol:is"
    ]
    document.set_annotation(annotation)


def _set_volumes(
    document: sbml.CompDocument, values: Mapping[str, float], model_id: str
) -> None:
    """Make the volumes of a liver constants, and what they are calculated from follow.

    What follows a volume follows it by an assignment rule: the liver volume, the
    capacities, and every parameter and compartment whose initial assignment reads
    a volume, directly or through the ones which follow (`PS_vas = k_vas * Vli`).
    It then has the value of the volumes at every time and in every voxel, also
    where a host sizes the volumes after the start.

    Raises:
        TranslationError: for a liver without a volume of its tissue, or a capacity
            which is not `Vli * f_vas_li * BP_<s>`.
    """
    body = _Body(document)
    compartments = [sid for sid, kind in body.kinds.items() if kind == "compartment"]
    root = next((sid for sid in ROOTS if sid in compartments), None)
    if root is None:
        raise TranslationError(
            f"'{model_id}': the liver has no volume of its tissue ({', '.join(ROOTS)})."
        )
    follows: dict[str, str] = {}
    for sid in compartments:
        if sid.startswith(CAPACITY):
            # the blood of a substance as plasma: the plasma by `BP / (1 - HCT)`
            names = set(document.formula_ids(sid, by="initial_assignment"))
            ratio = names - {LIVER, VASCULAR}
            if not {LIVER, VASCULAR} <= names or len(ratio) != 1:
                raise TranslationError(
                    f"'{model_id}': the capacity '{sid}' is not "
                    f"'{LIVER} * {VASCULAR} * BP' of its substance."
                )
            _unset(document, body, sid)
            follows[sid] = (
                f"{PLASMA} * {ratio.pop()} / (1 dimensionless - {HEMATOCRIT})"
            )
        elif sid == "Vtissue" and {"Vinterstitial", "Vcell"} <= set(compartments):
            # Merged-tissue species require this compartment. It keeps its PBPK
            # sizing formula, until composition sizes the phases separately.
            continue
        elif sid == root or (sid in VOLUMES and sid != "Vorgan"):
            size = _value(values, PREFIX + sid, model_id)
            _unset(document, body, sid)
            document.set_attribute(sid, "size", size)
            document.set_attribute(sid, "constant", "true")
    if body.kinds.get(LIVER) == "parameter":
        _unset(document, body, LIVER)
        follows[LIVER] = ROOTS[root]
    for sid in follows:
        document.set_attribute(sid, "constant", "false")
    add_math(
        document,
        {sid: (_rule_name(document, sid), text) for sid, text in follows.items()},
        {},
    )
    _follow_volumes(document)


def _rule_name(document: sbml.CompDocument, sid: str) -> str:
    """Get the name of the assignment rule of an element: the name of the element."""
    return document.attribute(sid, "name") or sid


def _follow_volumes(document: sbml.CompDocument) -> None:
    """Make an assignment rule of every initial assignment which reads a volume.

    A parameter or a compartment which an initial assignment calculates from a
    compartment, directly or through other initial assignments and rules, would
    keep the value of the sizes at the start. The assignment rule with the same
    formula follows them. The start of a species is not changed.
    """
    body = _Body(document)
    for sid, rules in list(body.rules.items()):
        if rules != ["initialAssignment"]:
            continue
        if body.kinds.get(sid) not in ("parameter", "compartment"):
            continue
        if not any(
            body.kinds[dependency] == "compartment"
            for dependency in body.reach(sid) - {sid}
        ):
            continue
        formula = document.math(sid, by="initial_assignment")
        document.remove_element(sid, by="initial_assignment")
        document.set_attribute(sid, "constant", "false")
        # the rule is copied from a document of formulas, then takes the MathML
        # of the initial assignment as it is, with the units of its numbers
        add_math(document, {sid: (_rule_name(document, sid), sid)}, {})
        document.set_math(sid, formula, by="rule")
        body.rules[sid] = ["assignmentRule"]
