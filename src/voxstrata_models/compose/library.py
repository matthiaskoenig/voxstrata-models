"""The library of composable models.

An entry is a factory model of the package before voxel scaling, the scaling is
applied to the flat model of a composition (`common.voxel`). The models are abstract
examples of cell, tissue and glue models; a glue model holds what a join cannot
express, e.g. the combination of the necrosis causes of several models.
"""

import importlib
import json
from copy import deepcopy
from dataclasses import dataclass, field
from enum import StrEnum
from functools import cache
from typing import Any

import libsbml
from sbmlutils.factory import Document, Model

from voxstrata_models.common.cell import declare_calculated_parameters


class Kind(StrEnum):
    """The kind of a library model."""

    CELL = "cell"
    TISSUE = "tissue"
    GLUE = "glue"


@dataclass(frozen=True)
class LibraryModel:
    """A composable model.

    Attributes:
        id: `<package>.<model>`.
        kind: cell, tissue or glue.
        description: one line on what the model is.
        target: `module:attribute` of the factory model, or of a function which
            builds it from the arguments of an instance; or the model itself, for a
            model outside the package library.
        parameters: the arguments of a builder, with a description each.
    """

    id: str
    kind: Kind
    description: str
    target: str | Model
    parameters: dict[str, str] = field(default_factory=dict)

    @property
    def package(self) -> str:
        """The package of the model."""
        return self.id.split(".", 1)[0]

    def build(self, args: dict[str, Any] | None = None) -> Model:
        """Get a copy of the factory model, built with the arguments of an instance.

        Raises:
            TypeError: for arguments of a model which takes none.
        """
        if isinstance(self.target, Model):
            value: object = self.target
        else:
            module, attribute = self.target.split(":")
            value = getattr(importlib.import_module(module), attribute)
        if callable(value) and not isinstance(value, Model):
            return value(**(args or {}))
        if args:
            raise TypeError(f"The model '{self.id}' takes no arguments.")
        return deepcopy(value)

    def to_json(self) -> dict[str, Any]:
        """Get the entry as JSON."""
        return {
            "id": self.id,
            "package": self.package,
            "kind": str(self.kind),
            "description": self.description,
            "parameters": self.parameters,
        }


_ENTRIES = [
    LibraryModel(
        "acetaminophen.apap_liver_minimal_11",
        Kind.CELL,
        "Acetaminophen metabolism in a hepatocyte.",
        "voxstrata_models.acetaminophen.models.apap_liver_minimal:model_apap_liver_minimal",
    ),
    LibraryModel(
        "fat.fat_liver",
        Kind.CELL,
        "Triglyceride pool of the liver.",
        "voxstrata_models.fat.models.model_fat:model_fat_liver",
    ),
    LibraryModel(
        "fat.droplets_liver",
        Kind.CELL,
        "Triglyceride pool of the liver with four classes of lipid droplets.",
        "voxstrata_models.fat.models.model_fat:model_droplets_liver",
    ),
    LibraryModel(
        "gdeobdtpa.gdeobdtpa_liver",
        Kind.CELL,
        "Gadoxetate transport across plasma, hepatocytes and bile.",
        "voxstrata_models.gdeobdtpa.models.model_liver:model_liver",
    ),
    LibraryModel(
        "icg.icg_liver",
        Kind.CELL,
        "Indocyanine green transport in the liver.",
        "voxstrata_models.icg.models.model_liver:model_liver",
    ),
    LibraryModel(
        "iri.iri_liver",
        Kind.CELL,
        "Ischemia-reperfusion injury of the energy metabolism of a hepatocyte.",
        "voxstrata_models.iri.models.iri_liver:model_iri_liver",
    ),
    LibraryModel(
        "spt.spt_liver",
        Kind.CELL,
        "Substrate, product and toxic byproduct in a hepatocyte.",
        "voxstrata_models.spt.models.spt_liver:model_spt_liver",
    ),
    LibraryModel(
        "spt.spt_liver_tumor",
        Kind.CELL,
        "SPT hepatocyte with a tumor cell population.",
        "voxstrata_models.spt.models.spt_liver_tumor:model_spt_liver_tumor",
    ),
    LibraryModel(
        "tumor_growth.tumor_growth_liver",
        Kind.CELL,
        "Logistic tumor growth in liver tissue.",
        "voxstrata_models.tumor_growth.models.tumor_growth_liver:model_tumor_growth",
    ),
    LibraryModel(
        "hcc.hcc_lenvatinib",
        Kind.TISSUE,
        "Sensitive, resistant and dead tumor fractions of a voxel under lenvatinib.",
        "voxstrata_models.hcc.models.hcc_lenvatinib:model_hcc_lenvatinib",
    ),
    LibraryModel(
        "hcc_exclusive.hcc_exclusive",
        Kind.TISSUE,
        "Exclusive HCC patch of a voxel with event hazards.",
        "voxstrata_models.hcc_exclusive.models.hcc_exclusive:model_hcc_exclusive",
    ),
    LibraryModel(
        "hcc_vascular.hcc_vascular",
        Kind.TISSUE,
        "Exclusive HCC patch with fixed vessel-tree perfusion.",
        "voxstrata_models.hcc_vascular.models.hcc_vascular:model_hcc_vascular",
    ),
    LibraryModel(
        "compose.necrosis_combine",
        Kind.GLUE,
        "The cell dies from any of the necrosis causes of the composed models.",
        "voxstrata_models.compose.glue:necrosis_combine",
        {"causes": "the causes, `necrosis_cause_<cause>` of the composed models"},
    ),
    LibraryModel(
        "fat.beta_oxidation_atp",
        Kind.GLUE,
        "Couples the beta-oxidation of the droplets to oxygen and ATP of IRI.",
        "voxstrata_models.fat.models.glue_beta_oxidation:model_beta_oxidation_atp",
    ),
    LibraryModel(
        "hcc_ged.identity_transport",
        Kind.GLUE,
        "Gadoxetate transport which follows the identity of an HCC patch.",
        "voxstrata_models.hcc_ged.models.glue_identity_transport:model_identity_transport",
    ),
]

#: the library by the ids of its models
LIBRARY: dict[str, LibraryModel] = {entry.id: entry for entry in _ENTRIES}


def instance_document(
    entry: LibraryModel, args: dict[str, Any] | None = None
) -> libsbml.SBMLDocument:
    """Get the SBML document of a library model before voxel scaling, a fresh copy."""
    if LIBRARY.get(entry.id) is entry:
        return _document(entry.id, json.dumps(args or {}, sort_keys=True)).clone()
    return _create(entry, args or {})


def _create(entry: LibraryModel, args: dict[str, Any]) -> libsbml.SBMLDocument:
    """Create the document of a model and its arguments."""
    model = entry.build(args)
    declare_calculated_parameters(model)
    return Document(model=model, sbml_level=3, sbml_version=2).create_sbml()


@cache
def _document(model_id: str, args: str) -> libsbml.SBMLDocument:
    """Get the document of a library model and its arguments as JSON, cached."""
    return _create(LIBRARY[model_id], json.loads(args))
