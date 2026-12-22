"""Build a composition: its comp document, its flat model and the phase mapping."""

import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from textwrap import dedent
from typing import Any

import libsbml
from pkpdsim.templates import terms_of_use
from sbmlutils.notes import Notes

from voxstrata_models.common.factory import write_document
from voxstrata_models.common.voxel import add_voxel_reference
from voxstrata_models.compose.comp import Plan, comp_document, flatten, plan
from voxstrata_models.compose.fields import check_fields
from voxstrata_models.compose.format import (
    Composition,
    CompositionError,
    Level,
    Message,
    error,
    warning,
)
from voxstrata_models.compose.library import LIBRARY, LibraryModel
from voxstrata_models.phases import is_valid_phase_key

#: the compartment of the whole voxel, which is no phase
VOXEL_COMPARTMENT = "Vvoxel"


@dataclass
class Built:
    """A built composition.

    Attributes:
        composition: the composition.
        plan: the resolved instances and joins.
        comp: the comp document.
        flat: the flat SBML document, scaled to the voxel.
        messages: the warnings and errors of the joins, the phase mapping and the
            fields.
    """

    composition: Composition
    plan: Plan
    comp: libsbml.SBMLDocument
    flat: libsbml.SBMLDocument
    messages: list[Message] = field(default_factory=list)

    @property
    def errors(self) -> list[Message]:
        """The errors among the messages."""
        return [m for m in self.messages if m.level == Level.ERROR]


def build(
    composition: Composition,
    base: Path | None = None,
    library: Mapping[str, LibraryModel] = LIBRARY,
) -> Built:
    """Build the comp document and the flat model of a composition and check its phases.

    The flat model takes the model history of the first instance and the notes of the
    composition with the terms of use of the package.

    Args:
        composition: the composition.
        base: the directory a `phase_source` is relative to.
        library: the models the instances name, the package library by default.

    Raises:
        CompositionError: for a composition which cannot be flattened.
    """
    resolved = plan(composition, library)
    comp = comp_document(resolved)
    flat = flatten(comp, list(resolved.submodels.values()))
    model = flat.getModel()
    first = next(iter(resolved.documents.values())).getModel()
    for described in (comp.getModel(), model):
        describe(described, composition, first)
    sized = size_phases(composition, model)
    add_voxel_reference(model)
    messages = [
        *resolved.messages,
        *sized,
        *check_phases(composition, model, base),
        *check_fields(composition, model),
    ]
    return Built(composition, resolved, comp, flat, messages)


def describe(
    model: libsbml.Model, composition: Composition, first: libsbml.Model
) -> None:
    """Give a model the notes of a composition, the terms of use and a model history.

    Args:
        model: the comp or the flat model, changed in place.
        composition: the composition.
        first: the model of the first instance, whose history the model takes.
    """
    model.setNotes(Notes(f"{composition.notes or ''}\n\n{dedent(terms_of_use)}").xml)
    if first.isSetModelHistory():
        model.setModelHistory(first.getModelHistory())


def phases(
    composition: Composition, base: Path | None = None
) -> dict[str, dict[str, Any]]:
    """Get the phases of a composition by their ids: its own or those of its source.

    A `voxstrata.composition/1` source gives its material and group pools.

    Raises:
        CompositionError: for a source which cannot be read.
    """
    result: dict[str, dict[str, Any]] = {
        p.id: {
            "id": p.id,
            "phase_key": p.phase_key,
            "fraction": p.fraction,
            "name": p.name,
            "value": p.value,
            "part_of": p.part_of,
        }
        for p in composition.phases
    }
    if composition.phase_source is None:
        return result
    path = (base or Path.cwd()) / composition.phase_source
    try:
        source = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        raise CompositionError(
            [error("phase-source", f"Cannot read the phase source '{path}': {err}")]
        ) from err
    for pool in source.get("pools", []):
        result.setdefault(
            pool["id"],
            {
                "id": pool["id"],
                "phase_key": pool.get("phase_key"),
                "fraction": pool.get("fraction_symbol"),
                "kind": pool.get("kind"),
                "parent": pool.get("parent"),
                "name": pool.get("identity"),
            },
        )
    return result


def phase_values(composition: Composition) -> dict[str, float]:
    """Get the voxel fractions of the phases with a value, without their parts.

    The value of a phase includes the phases which are a part of it: a part with
    a value takes its volume from the phase, e.g. the lipid from the hepatocytes.
    """
    own = {p.id: p.value for p in composition.phases if p.value is not None}
    for phase in composition.phases:
        if phase.value is not None and phase.part_of in own:
            own[phase.part_of] -= phase.value
    return own


def size_phases(composition: Composition, model: libsbml.Model) -> list[Message]:
    """Size the compartments of a flat model by the values of their phases, in place.

    The compartment mapped onto a phase with a value takes the voxel fraction of the
    phase as its size, before the model is scaled to its voxel: the fractions of the
    typical tissue replace the sizes the submodels come with. A compartment a rule
    calculates keeps its rule.
    """
    messages: list[Message] = []
    values = phase_values(composition)
    mapped: dict[str, list[libsbml.Compartment]] = {}
    for sid, phase in composition.mapping.items():
        compartment = model.getCompartment(sid)
        if isinstance(phase, str) and compartment is not None:
            mapped.setdefault(phase, []).append(compartment)
    for phase, value in values.items():
        if value < 0:
            messages.append(
                error(
                    "phase-value",
                    f"The parts of the phase '{phase}' take more than its value.",
                    phase,
                )
            )
            continue
        compartments = [
            c
            for c in mapped.get(phase, [])
            if c.getConstant() and model.getInitialAssignment(c.getId()) is None
        ]
        if len(compartments) > 1:
            ids = ", ".join(c.getId() for c in compartments)
            messages.append(
                warning(
                    "phase-value",
                    f"The value of the phase '{phase}' sizes one compartment, "
                    f"but {ids} are mapped onto it: their sizes are kept.",
                    phase,
                )
            )
        elif compartments:
            compartments[0].setSize(value)
    sized = {p for p in values if mapped.get(p)}
    unsized = sorted(set(mapped) - sized)
    if sized and unsized:
        messages.append(
            warning(
                "phase-value",
                "The phases " + ", ".join(unsized) + " have no value: their "
                "compartments keep the sizes of the submodels, next to the "
                "predefined fractions of " + ", ".join(sorted(sized)) + ".",
            )
        )
    return messages


def volumes(model: libsbml.Model) -> list[str]:
    """Get the compartments of a flat model which hold a volume, but the voxel's."""
    return [
        c.getId()
        for c in model.getListOfCompartments()
        if c.getId() != VOXEL_COMPARTMENT
        and c.getUnits() == "litre"
        and (not c.isSetSpatialDimensions() or c.getSpatialDimensionsAsDouble() == 3)
    ]


def check_phases(
    composition: Composition, model: libsbml.Model, base: Path | None = None
) -> list[Message]:
    """Check the phases and the mapping of the compartments of a flat model."""
    messages: list[Message] = []
    known = phases(composition, base)
    for phase in known.values():
        key = phase.get("phase_key")
        if key is not None and not is_valid_phase_key(key):
            messages.append(
                error(
                    "phase-key",
                    f"The phase '{phase['id']}' has the unknown key '{key}'.",
                    phase["id"],
                )
            )
        fraction = phase.get("fraction")
        if fraction and model.getElementBySId(fraction) is None:
            messages.append(
                warning(
                    "phase-fraction",
                    f"The fraction '{fraction}' of the phase '{phase['id']}' is no element of the model.",
                    phase["id"],
                )
            )
    for compartment in volumes(model):
        if compartment not in composition.mapping:
            messages.append(
                error(
                    "unmapped",
                    f"The compartment '{compartment}' is mapped onto no phase; map it or "
                    "map it to null if it is no phase volume.",
                    compartment,
                )
            )
    for phase in known.values():
        parent = phase.get("part_of")
        if parent is not None and (parent not in known or parent == phase["id"]):
            messages.append(
                error(
                    "unknown-phase",
                    f"The phase '{phase['id']}' is a part of the unknown phase '{parent}'.",
                    phase["id"],
                )
            )
    for compartment, phase in composition.mapping.items():
        if model.getCompartment(compartment) is None:
            messages.append(
                error(
                    "unknown-compartment",
                    f"The mapping names the unknown compartment '{compartment}'.",
                    compartment,
                )
            )
        if isinstance(phase, tuple):
            # a compartment which is subdivided: its parts carry the phases
            messages.extend(
                error(
                    "unknown-part",
                    f"The part '{part}' of the compartment '{compartment}' is no "
                    "volume of the model.",
                    compartment,
                )
                for part in phase
                if part == compartment or part not in volumes(model)
            )
            continue
        if phase is not None and phase not in known:
            messages.append(
                error(
                    "unknown-phase",
                    f"The compartment '{compartment}' is mapped onto the unknown phase '{phase}'.",
                    compartment,
                )
            )
    return messages


def write(built: Built, output_dir: Path, comp: bool = False) -> Path:
    """Write the flat model `<id>.xml`, and with `comp` the comp document `<id>_comp.xml`.

    The composition is the source of the comp document, so the factories write the
    flat model only.

    Returns:
        The path of the flat model.

    Raises:
        CompositionError: for a composition with errors of its phase mapping.
    """
    if built.errors:
        raise CompositionError(built.errors)
    sid = built.composition.id
    flat = write_document(built.flat, output_dir / f"{sid}.xml")
    if comp:
        libsbml.writeSBMLToFile(built.comp, str(output_dir / f"{sid}_comp.xml"))
    return flat


def create_composition(path: Path, output_dir: Path) -> Path:
    """Build the composition of a file and write its flat model.

    Returns:
        The path of the flat model.

    Raises:
        CompositionError: for a composition which cannot be built or has errors.
    """
    from voxstrata_models.compose.format import load

    return write(build(load(path), Path(path).parent), output_dir)
