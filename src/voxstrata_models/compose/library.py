"""The library of composable models.

An entry is a factory model of the package before voxel scaling, the scaling is
applied to the flat model of a composition (`common.voxel`). The models are abstract
examples of four classes (`Kind`): metabolism, tissue, adaptor and block models. An
adaptor couples two specific models in a way a join cannot express, a block is a
generic model which a composition reuses (`compose.blocks`), e.g. the combination of
the necrosis causes of several models. The liver models imported from pkdb_models
(`voxstrata_models.pkdb`) are metabolism models `pkdb.<model>`, read from their SBML.
"""

import importlib
import json
from copy import deepcopy
from dataclasses import dataclass, field
from enum import StrEnum
from functools import cache
from pathlib import Path
from typing import Any

from sbmlsim_core import sbml
from sbmlutils.factory import Document, Model
from sbmlutils.io.sbml import write_sbml

from voxstrata_models.common.cell import declare_calculated_parameters
from voxstrata_models.pkdb import importer


class Kind(StrEnum):
    """The class of a library model."""

    METABOLISM = "metabolism"
    TISSUE = "tissue"
    ADAPTOR = "adaptor"
    BLOCK = "block"

    @property
    def description(self) -> str:
        """Get the description of the class, one line."""
        return KIND_DESCRIPTIONS[self]

    @property
    def couples(self) -> bool:
        """Whether a model of the class couples other models.

        The copies of elements of other models in a coupling model are placeholders:
        they never win an automatic join and are not compared for equality.
        """
        return self in (Kind.ADAPTOR, Kind.BLOCK)


#: the descriptions of the classes of the library models
KIND_DESCRIPTIONS: dict[Kind, str] = {
    Kind.METABOLISM: "Biochemistry and transport of substances in a cell.",
    Kind.TISSUE: "Populations, growth and volume fractions of the voxel.",
    Kind.ADAPTOR: "Coupling of two specific models which a join cannot express.",
    Kind.BLOCK: "A generic, reusable building block parametrized by the ids it joins.",
}


@dataclass(frozen=True)
class LibraryModel:
    """A composable model.

    Attributes:
        id: `<package>.<model>`.
        kind: the class of the model.
        name: a short title of the model.
        description: one line on what the model is.
        target: `module:attribute` of the factory model, or of a function which
            builds it from the arguments of an instance; or the model itself, for a
            model outside the package library; or the path of its SBML file.
        parameters: the arguments of a builder, with a description each.
    """

    id: str
    kind: Kind
    name: str
    description: str
    target: str | Model | Path
    parameters: dict[str, str] = field(default_factory=dict)

    @property
    def package(self) -> str:
        """The package of the model."""
        return self.id.split(".", 1)[0]

    def build(self, args: dict[str, Any] | None = None) -> Model:
        """Get a copy of the factory model, built with the arguments of an instance.

        Raises:
            TypeError: for arguments of a model which takes none, and for a model
                of an SBML file, which has no factory model.
        """
        if isinstance(self.target, Path):
            raise TypeError(f"The model '{self.id}' is an SBML file.")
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
            "name": self.name,
            "description": self.description,
            "parameters": self.parameters,
        }


_ENTRIES = [
    LibraryModel(
        "acetaminophen.apap_liver_minimal_11",
        Kind.METABOLISM,
        "Acetaminophen hepatocyte",
        "Acetaminophen metabolism in a hepatocyte.",
        "voxstrata_models.liver.acetaminophen.models.apap_liver_minimal:model_apap_liver_minimal",
    ),
    LibraryModel(
        "fat.fat_liver",
        Kind.METABOLISM,
        "Liver fat",
        "Triglyceride pool of the liver.",
        "voxstrata_models.liver.fat.models.model_fat:model_fat_liver",
    ),
    LibraryModel(
        "fat.droplets_liver",
        Kind.METABOLISM,
        "Lipid droplets of the liver",
        "Triglyceride pool of the liver with four classes of lipid droplets.",
        "voxstrata_models.liver.fat.models.model_fat:model_droplets_liver",
    ),
    LibraryModel(
        "gdeobdtpa.gdeobdtpa_liver",
        Kind.METABOLISM,
        "Gadoxetate liver",
        "Gadoxetate transport across plasma, hepatocytes and bile.",
        "voxstrata_models.liver.gdeobdtpa.models.model_liver:model_liver",
    ),
    LibraryModel(
        "icg.icg_liver",
        Kind.METABOLISM,
        "Indocyanine green liver",
        "Indocyanine green transport in the liver.",
        "voxstrata_models.liver.icg.models.model_liver:model_liver",
    ),
    LibraryModel(
        "iri.iri_liver",
        Kind.METABOLISM,
        "Ischemia-reperfusion hepatocyte",
        "Ischemia-reperfusion injury of the energy metabolism of a hepatocyte.",
        "voxstrata_models.liver.iri.models.iri_liver:model_iri_liver",
    ),
    LibraryModel(
        "spt.spt_liver",
        Kind.METABOLISM,
        "SPT hepatocyte",
        "Substrate, product and toxic byproduct in a hepatocyte.",
        "voxstrata_models.liver.spt.models.spt_liver:model_spt_liver",
    ),
    LibraryModel(
        "spt.spt_liver_tumor",
        Kind.METABOLISM,
        "SPT hepatocyte with tumor",
        "SPT hepatocyte with a tumor cell population.",
        "voxstrata_models.liver.spt.models.spt_liver_tumor:model_spt_liver_tumor",
    ),
    LibraryModel(
        "tumor_growth.tumor_growth_liver",
        Kind.TISSUE,
        "Tumor growth",
        "Logistic tumor growth in liver tissue.",
        "voxstrata_models.liver.tumor_growth.models.tumor_growth_liver:model_tumor_growth",
    ),
    LibraryModel(
        "hcc.hcc_lenvatinib",
        Kind.TISSUE,
        "HCC under lenvatinib",
        "Sensitive, resistant and dead tumor fractions of a voxel under lenvatinib.",
        "voxstrata_models.liver.hcc.models.hcc_lenvatinib:model_hcc_lenvatinib",
    ),
    LibraryModel(
        "hcc_exclusive.hcc_exclusive",
        Kind.TISSUE,
        "Exclusive HCC patch",
        "Exclusive HCC patch of a voxel with event hazards.",
        "voxstrata_models.liver.hcc_exclusive.models.hcc_exclusive:model_hcc_exclusive",
    ),
    LibraryModel(
        "hcc_vascular.hcc_vascular",
        Kind.TISSUE,
        "Vascular HCC patch",
        "Exclusive HCC patch with fixed vessel-tree perfusion.",
        "voxstrata_models.liver.hcc_vascular.models.hcc_vascular:model_hcc_vascular",
    ),
    LibraryModel(
        "fat.beta_oxidation_atp",
        Kind.ADAPTOR,
        "Beta-oxidation ATP",
        "Couples the beta-oxidation of the droplets to oxygen and ATP of IRI.",
        "voxstrata_models.liver.fat.models.adaptor_beta_oxidation:model_beta_oxidation_atp",
    ),
    LibraryModel(
        "hcc_ged.identity_transport",
        Kind.ADAPTOR,
        "Identity transport",
        "Gadoxetate transport which follows the identity of an HCC patch.",
        "voxstrata_models.liver.hcc_vascular.models.adaptor_identity_transport:model_identity_transport",
    ),
    LibraryModel(
        "blocks.necrosis_combine",
        Kind.BLOCK,
        "Necrosis of several causes",
        "The cell dies from any of the necrosis causes of the composed models.",
        "voxstrata_models.compose.blocks:necrosis_combine",
        {"causes": "the causes, `necrosis_cause_<cause>` of the composed models"},
    ),
    LibraryModel(
        "blocks.transport",
        Kind.BLOCK,
        "Passive transport",
        "Passive exchange of a substance between two compartments, "
        "`J = k * (outer - inner)`.",
        "voxstrata_models.compose.blocks:transport",
        {
            "outer": "the species of the outer compartment, `S_ext` by default",
            "inner": "the species of the inner compartment, `S` by default",
            "outer_compartment": "the compartment of the outer species, `Vext` by default",
            "inner_compartment": "the compartment of the inner species, `Vli` by default",
            "reaction": "the id of the reaction and the prefix of its volume flow "
            "`<reaction>_k`, `TRANSPORT` by default",
        },
    ),
    LibraryModel(
        "blocks.conversion",
        Kind.BLOCK,
        "Michaelis-Menten conversion",
        "Conversion of a substrate into a product, `v = Vmax * V * S / (Km + S)`.",
        "voxstrata_models.compose.blocks:conversion",
        {
            "substrate": "the species which is converted, `S` by default",
            "product": "the species which is formed, `P` by default",
            "compartment": "the compartment of the species and the reaction, `Vli` by "
            "default",
            "reaction": "the id of the reaction and the prefix of its parameters "
            "`<reaction>_Vmax` and `<reaction>_Km`, `CONVERSION` by default",
        },
    ),
    LibraryModel(
        "blocks.decay",
        Kind.BLOCK,
        "First-order decay",
        "First-order loss of a species in its compartment, `v = k * V * S`.",
        "voxstrata_models.compose.blocks:decay",
        {
            "species": "the species which decays, `T` by default",
            "compartment": "the compartment of the species and the reaction, `Vli` by "
            "default",
            "reaction": "the id of the reaction and the prefix of its rate constant "
            "`<reaction>_k`, `DECAY` by default",
        },
    ),
]


def imported(manifest: Path = importer.MANIFEST) -> list[LibraryModel]:
    """Get the entries of the liver models imported from pkdb_models."""
    entries = []
    for entry in importer.manifest(manifest)["models"]:
        model_id = entry["id"]
        without = entry["removed"].get("reactions", [])
        note = (
            f" Without the excretion out of the bile ({', '.join(without)})."
            if without
            else ""
        )
        if entry["removed"].get("flows"):
            note += " Without the blood flow through the liver."
        if entry["frozen"]:
            note += (
                f" Constant, with the value at the start in the body: "
                f"{', '.join(entry['frozen'])}."
            )
        entries.append(
            LibraryModel(
                f"pkdb.{model_id}",
                Kind.METABOLISM,
                model_id.replace("_", " ").capitalize(),
                f"{entry['name'].rstrip('.')}, imported from pkdb_models.{note}",
                manifest.parent / f"{model_id}.xml",
            )
        )
    return entries


#: the library by the ids of its models
LIBRARY: dict[str, LibraryModel] = {
    entry.id: entry for entry in [*_ENTRIES, *imported()]
}


def instance_document(
    entry: LibraryModel, args: dict[str, Any] | None = None
) -> sbml.CompDocument:
    """Get the SBML document of a library model before voxel scaling, a fresh copy."""
    if LIBRARY.get(entry.id) is entry:
        return _document(entry.id, json.dumps(args or {}, sort_keys=True)).copy()
    return _create(entry, args or {})


def _create(entry: LibraryModel, args: dict[str, Any]) -> sbml.CompDocument:
    """Create the document of a model and its arguments.

    An imported model is read from its SBML as it is written. A factory model is
    created by sbmlutils, whose SBML is handed on as a `CompDocument`.
    """
    if isinstance(entry.target, Path):
        if args:
            raise TypeError(f"The model '{entry.id}' takes no arguments.")
        return sbml.CompDocument(entry.target.read_bytes())
    model = entry.build(args)
    declare_calculated_parameters(model)
    created = Document(model=model, sbml_level=3, sbml_version=2).create_sbml()
    return sbml.CompDocument(str(write_sbml(created)))


@cache
def _document(model_id: str, args: str) -> sbml.CompDocument:
    """Get the document of a library model and its arguments as JSON, cached."""
    return _create(LIBRARY[model_id], json.loads(args))
