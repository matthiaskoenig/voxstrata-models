"""Prepare a single native or imported liver model for a voxel."""

from dataclasses import replace

from voxstrata_models.common.document import ids
from voxstrata_models.common.voxel import UNIT_VOXEL
from voxstrata_models.compose.build import Built, build, phases
from voxstrata_models.compose.comp import composition_instance
from voxstrata_models.compose.format import (
    Composition,
    CompositionError,
    Instance,
    Phase,
    error,
)
from voxstrata_models.compose.library import LIBRARY, Kind
from voxstrata_models.compose.matching import default_mapping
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
    document = composition_instance(entry)
    compartments = set(ids(document, "compartment"))
    states = {"necrotic": "necrosis"} if document.element("necrosis", by="rule") else {}
    template = tuple(
        Phase(
            p.id,
            p.phase_key,
            name=p.name,
            value=p.value,
            states=states if p.phase_key == "hepatocyte" else {},
        )
        for p in TEMPLATES["liver"].phases
    )
    if "Vfat" in compartments:
        # The lipid pool grows from the stored triglycerides. Reserve no fixed
        # share of the hepatocyte volume for this rule-defined compartment.
        template += (Phase("lipid", "lipid", part_of="hepatocyte", value=0.0),)
    # Native model names double as instance IDs in the composition editor.
    instance_id = "cell" if entry.package == "pkdb" else entry.name
    draft = Composition(
        id=f"{model.split('.', 1)[1]}_voxel",
        name=entry.name,
        notes=entry.description,
        instances=(Instance(instance_id, model),),
        phases=template,
    )
    suggested = default_mapping(draft, document, phases(draft))
    mapping: dict[str, str | tuple[str, ...] | None] = {
        sid: tuple(value) if isinstance(value, list) else value
        for sid, value in suggested.items()
    }
    return replace(draft, mapping=mapping)


def build_voxel(model: str, *, volume: float = UNIT_VOXEL) -> Built:
    """Build a liver model at a positive voxel volume in litres.

    The composition builder normalizes volumes and extensive inputs to one
    litre first. Only the initialization input changes with physical size.

    Raises:
        CompositionError: if the volume, model or phase mapping is invalid.
    """
    built = build(replace(voxel_composition(model), voxel_volume=volume))
    if built.errors:
        raise CompositionError(built.errors)
    return built
