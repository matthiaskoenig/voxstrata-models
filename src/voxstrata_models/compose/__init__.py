"""Compose library models through SBML comp and map their compartments onto phases.

A composition (`voxstrata.model-composition/1`, `format`) names instances of library
models (`library`), joins of their elements and the mapping of the compartments of
the flat model onto the phases of a voxel, and its fields, external values which set
inputs of the flat model (`fields`). `comp` assembles the comp document and
flattens it with the `CompDocument` of sbmlsim-core, `build` applies the voxel reference and checks the phase
mapping. `python -m voxstrata_models.compose` builds compositions and serves the
editor (`server`). See `docs/reference/model-composition.md`.
"""

from voxstrata_models.compose.bindings import (
    BINDINGS_SCHEMA,
    apply_bindings,
    split_composition,
)
from voxstrata_models.compose.build import Built, build, create_composition, write
from voxstrata_models.compose.fields import field_changes
from voxstrata_models.compose.format import (
    Composition,
    CompositionError,
    Field,
    Message,
    load,
    save,
)
from voxstrata_models.compose.library import LIBRARY, Kind, LibraryModel

__all__ = [
    "BINDINGS_SCHEMA",
    "LIBRARY",
    "Built",
    "Composition",
    "CompositionError",
    "Field",
    "Kind",
    "LibraryModel",
    "Message",
    "apply_bindings",
    "build",
    "create_composition",
    "field_changes",
    "load",
    "save",
    "split_composition",
    "write",
]
