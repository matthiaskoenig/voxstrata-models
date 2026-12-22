"""Prepare a single native or imported liver model for a voxel."""

from dataclasses import replace
from math import isfinite

from voxstrata_models.common.document import ids
from voxstrata_models.common.voxel import VOXEL, number
from voxstrata_models.compose.build import UNIT_VOXEL, Built, build, phases
from voxstrata_models.compose.format import (
    Composition,
    CompositionError,
    Instance,
    Phase,
    error,
)
from voxstrata_models.compose.library import LIBRARY, Kind, instance_document
from voxstrata_models.compose.matching import suggest_mapping
from voxstrata_models.phases import TEMPLATES


def voxel_composition(model: str) -> Composition:
    """Map one library model to the liver template before scaling.

    Returns:
        An editable composition using the same phase rules as the editor.

    Raises:
        CompositionError: if the ID does not name a standalone metabolism model.
    """
    entry = LIBRARY.get(model)
    if entry is None or entry.kind != Kind.METABOLISM:
        raise CompositionError(
            [error("model", f"Expected a liver metabolism model, got '{model}'.")]
        )
    document = instance_document(entry)
    compartments = set(ids(document, "compartment"))
    template = tuple(
        Phase(p.id, p.phase_key, name=p.name, value=p.value)
        for p in TEMPLATES["liver"].phases
    )
    if "Vfat" in compartments:
        # The lipid pool grows from the stored triglycerides. Reserve no fixed
        # share of the hepatocyte volume for this rule-defined compartment.
        template += (Phase("lipid", "lipid", part_of="hepatocyte", value=0.0),)
    draft = Composition(
        id=f"{model.split('.', 1)[1]}_voxel",
        name=entry.name,
        notes=entry.description,
        instances=(Instance("cell", model),),
        phases=template,
    )
    suggested = suggest_mapping(draft, document, phases(draft))
    mapping: dict[str, str | tuple[str, ...] | None] = {
        sid: tuple(value) if isinstance(value, list) else value
        for sid, value in suggested.items()
    }
    # The glucose model calculates both volumes from Vli. They occupy
    # hepatocyte space already included in the phase budget.
    if model == "pkdb.glucose_liver":
        mapping.update(Vcyto="hepatocyte", Vmito="hepatocyte")
    if model == "pkdb.limax_liver":
        # The bicarbonate reservoir is outside the physical voxel.
        mapping["Vbic"] = None
    return replace(draft, mapping=mapping)


def build_voxel(model: str, *, volume: float = UNIT_VOXEL) -> Built:
    """Build a liver model at a positive voxel volume in litres.

    The composition builder normalizes volumes and extensive inputs to one
    litre first. Only the initialization input changes with physical size.

    Raises:
        CompositionError: if the volume, model or phase mapping is invalid.
    """
    if not isfinite(volume) or volume <= 0:
        raise CompositionError(
            [error("volume", "Voxel volume must be finite and positive.")]
        )
    built = build(voxel_composition(model))
    if built.errors:
        raise CompositionError(built.errors)
    built.flat.set_attribute(VOXEL, "size", number(volume))
    return built
