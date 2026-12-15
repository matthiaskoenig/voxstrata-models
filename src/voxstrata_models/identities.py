"""Versioned physical composition and biological identity, separate from labels.

This contract describes existing whole-voxel SBML readouts. It does not allocate
new volume, infer connectivity or change an SBML equation.
"""

import json
import re
from collections.abc import Mapping, Set
from dataclasses import asdict, dataclass, field
from types import MappingProxyType
from typing import Any, Literal

import libsbml
import numpy as np
from numpy.typing import ArrayLike, NDArray

from voxstrata_models.phases import PHASES, PhaseDefinition, is_valid_phase_key

COMPOSITION_SCHEMA = "voxstrata.composition/1"
FloatArray = NDArray[np.float64]


def _key(value: str) -> None:
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[a-z][a-z0-9_]*(?:\.[a-z][a-z0-9_]*)*", value) is None
    ):
        raise ValueError(f"Invalid semantic identifier: {value!r}.")


def _symbol(value: str) -> None:
    if (
        not isinstance(value, str)
        or re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", value) is None
    ):
        raise ValueError(f"Invalid SBML identifier: {value!r}.")


def _object(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def _fields(
    value: object, required: Set[str], optional: Set[str] = frozenset()
) -> dict[str, Any]:
    value = _object(value)
    if required - value.keys() or value.keys() - required - optional:
        raise ValueError(
            f"Missing fields {sorted(required - value.keys())}; "
            f"unknown fields {sorted(value.keys() - required - optional)}."
        )
    return value


def _unique_pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON key: {key}.")
        result[key] = value
    return result


@dataclass(frozen=True)
class Identity:
    """Orthogonal biological descriptors of one cohort, without a volume."""

    description: str
    organ: str | None = None
    population: str | None = None
    lineage: str | None = None
    phenotype: tuple[str, ...] = ()
    viability: str | None = None
    responses: Mapping[str, str] = field(default_factory=dict)
    source_identity: str | None = None

    def __post_init__(self) -> None:
        """Validate descriptors and freeze nested collections."""
        if not isinstance(self.description, str) or not self.description.strip():
            raise ValueError("Identity description is required.")
        for value in (
            self.organ,
            self.population,
            self.lineage,
            self.viability,
            self.source_identity,
        ):
            if value is not None:
                _key(value)
        if not isinstance(self.phenotype, (list, tuple)):
            raise ValueError("Phenotypes must be distinct identifiers.")
        for value in self.phenotype:
            _key(value)
        if len(set(self.phenotype)) != len(self.phenotype):
            raise ValueError("Phenotypes must be distinct identifiers.")
        if not isinstance(self.responses, Mapping):
            raise ValueError("Responses must map a drug ID to a response class.")
        for drug, response in self.responses.items():
            _key(drug)
            _key(response)
        object.__setattr__(self, "phenotype", tuple(self.phenotype))
        object.__setattr__(self, "responses", MappingProxyType(dict(self.responses)))

    def to_dict(self) -> dict[str, Any]:
        """Return portable descriptors, preserving separate response axes."""
        result = {
            key: value
            for key, value in vars(self).items()
            if value is not None and key not in {"responses", "phenotype"}
        }
        result["phenotype"] = list(self.phenotype)
        result["responses"] = dict(self.responses)
        return result


@dataclass(frozen=True)
class VolumePool:
    """A disjoint volume-owning leaf or a group derived from its descendants.

    An unresolved aggregate is a physical leaf with unknown material breakdown.
    A group has no independent readout, phase or identity.
    """

    id: str
    kind: Literal["material", "aggregate", "group"]
    parent: str | None = None
    fraction_symbol: str | None = None
    phase_key: str | None = None
    identity: str | None = None

    def __post_init__(self) -> None:
        """Enforce volume ownership independently of a material label."""
        _key(self.id)
        for value in (self.parent, self.identity):
            if value is not None:
                _key(value)
        if self.kind not in {"material", "aggregate", "group"}:
            raise ValueError(f"Unknown pool kind: {self.kind}.")
        if self.kind == "group":
            if any(
                value is not None
                for value in (self.fraction_symbol, self.phase_key, self.identity)
            ):
                raise ValueError("Groups cannot own volume, phase or identity.")
        else:
            if self.fraction_symbol is None:
                raise ValueError("Volume-owning leaves require a fraction_symbol.")
            _symbol(self.fraction_symbol)
            if self.kind == "material" and (
                not isinstance(self.phase_key, str)
                or not is_valid_phase_key(self.phase_key)
            ):
                raise ValueError("Material leaves require a valid phase_key.")
            if self.kind == "aggregate" and self.phase_key is not None:
                raise ValueError("Unresolved aggregates cannot claim a material phase.")


@dataclass(frozen=True)
class CompositionDefinition:
    """Single-owner volume tree with whole-voxel fraction readout bindings."""

    id: str
    voxel_compartment: str
    identities: Mapping[str, Identity]
    pools: tuple[VolumePool, ...]
    phase_extensions: Mapping[str, PhaseDefinition] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Resolve references and reject ambiguous or cyclic ownership."""
        _key(self.id)
        _symbol(self.voxel_compartment)
        identities = dict(self.identities)
        extensions = dict(self.phase_extensions)
        pools = tuple(self.pools)
        for key, identity in identities.items():
            _key(key)
            if (
                identity.source_identity is not None
                and identity.source_identity not in identities
            ):
                raise ValueError(
                    f"Unknown source identity: {identity.source_identity}."
                )
            seen = {key}
            source = identity.source_identity
            while source is not None:
                if source in seen:
                    raise ValueError("Cyclic source identity provenance.")
                if source not in identities:
                    raise ValueError(f"Unknown source identity: {source}.")
                seen.add(source)
                source = identities[source].source_identity
        for key, definition in extensions.items():
            if key in PHASES or not is_valid_phase_key(key):
                raise ValueError(f"Invalid phase extension: {key}.")
            if (
                not isinstance(definition.description, str)
                or not definition.description.strip()
                or not isinstance(definition.accounting, str)
                or not definition.accounting.strip()
                or not isinstance(definition.color, str)
                or re.fullmatch(r"#[0-9a-fA-F]{6}", definition.color) is None
            ):
                raise ValueError(f"Incomplete phase extension: {key}.")
        by_id = {pool.id: pool for pool in pools}
        leaves = [pool for pool in pools if pool.kind != "group"]
        if not leaves or len(by_id) != len(pools):
            raise ValueError("Require volume-owning leaves with distinct pool IDs.")
        symbols = [pool.fraction_symbol for pool in leaves]
        if len(set(symbols)) != len(symbols):
            raise ValueError("A fraction readout can have only one volume owner.")
        for pool in pools:
            if pool.identity is not None and pool.identity not in identities:
                raise ValueError(f"Unknown identity: {pool.identity}.")
            if (
                pool.phase_key is not None
                and pool.phase_key not in PHASES
                and pool.phase_key not in extensions
            ):
                raise ValueError(f"Unregistered phase extension: {pool.phase_key}.")
            seen = {pool.id}
            parent = pool.parent
            while parent is not None:
                if parent not in by_id or by_id[parent].kind != "group":
                    raise ValueError(f"Unknown or volume-owning parent: {parent}.")
                if parent in seen:
                    raise ValueError("Cyclic volume hierarchy.")
                seen.add(parent)
                parent = by_id[parent].parent
            if pool.kind == "group" and not any(p.parent == pool.id for p in pools):
                raise ValueError(f"Empty group: {pool.id}.")
        object.__setattr__(self, "identities", MappingProxyType(identities))
        object.__setattr__(self, "pools", pools)
        object.__setattr__(self, "phase_extensions", MappingProxyType(extensions))

    @property
    def leaves(self) -> tuple[VolumePool, ...]:
        """The only entries contributing to the voxel budget."""
        return tuple(pool for pool in self.pools if pool.kind != "group")

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CompositionDefinition:
        """Parse the strict versioned contract, rejecting misspelled fields."""
        data = _fields(
            data,
            {"schema", "id", "basis", "voxel_compartment", "identities", "pools"},
            {"phase_extensions"},
        )
        if data["schema"] != COMPOSITION_SCHEMA or data["basis"] != "whole_voxel":
            raise ValueError("Require voxstrata.composition/1 with whole_voxel basis.")
        identities = _object(data["identities"])
        parsed_identities = {
            key: Identity(
                **_fields(
                    value,
                    {"description"},
                    {
                        "organ",
                        "population",
                        "lineage",
                        "phenotype",
                        "viability",
                        "responses",
                        "source_identity",
                    },
                )
            )
            for key, value in identities.items()
        }
        if not isinstance(data["pools"], list):
            raise ValueError("pools must be an array.")
        pools = tuple(
            VolumePool(
                **_fields(
                    value,
                    {"id", "kind"},
                    {"parent", "fraction_symbol", "phase_key", "identity"},
                )
            )
            for value in data["pools"]
        )
        extensions = _object(data.get("phase_extensions", {}))
        return cls(
            id=data["id"],
            voxel_compartment=data["voxel_compartment"],
            identities=parsed_identities,
            pools=pools,
            phase_extensions={
                key: PhaseDefinition(
                    **_fields(value, {"description", "color", "accounting"})
                )
                for key, value in extensions.items()
            },
        )

    @classmethod
    def from_json(cls, text: str) -> CompositionDefinition:
        """Load without silently discarding duplicate JSON fields."""
        return cls.from_dict(json.loads(text, object_pairs_hook=_unique_pairs))

    def to_dict(self) -> dict[str, Any]:
        """Return JSON-ready metadata independent of Python or SBML runtimes."""
        return {
            "schema": COMPOSITION_SCHEMA,
            "id": self.id,
            "basis": "whole_voxel",
            "voxel_compartment": self.voxel_compartment,
            "identities": {
                key: value.to_dict() for key, value in self.identities.items()
            },
            "pools": [
                {key: value for key, value in asdict(pool).items() if value is not None}
                for pool in self.pools
            ],
            "phase_extensions": {
                key: asdict(value) for key, value in self.phase_extensions.items()
            },
        }

    def evaluate(
        self, readouts: Mapping[str, ArrayLike], *, atol: float = 1e-9
    ) -> CompositionSnapshot:
        """Validate scalar or equally shaped grid/time arrays without renormalizing.

        Inputs are copied into one immutable float64 leaf buffer. Aggregate
        diagnostics are computed on demand to avoid persistent extra grid fields.
        ``atol`` permits solver roundoff, never clipping or redistributing material.
        """
        if not np.isfinite(atol) or not 0 <= atol < 1:
            raise ValueError("atol must be finite and in [0, 1).")
        values = []
        for leaf in self.leaves:
            assert leaf.fraction_symbol is not None
            if leaf.fraction_symbol not in readouts:
                raise ValueError(f"Missing fraction readout: {leaf.fraction_symbol}.")
            values.append(np.asarray(readouts[leaf.fraction_symbol], dtype=float))
        if any(value.shape != values[0].shape for value in values):
            raise ValueError("All fraction readouts must have the same shape.")
        fractions = np.stack(values)
        if (
            not np.isfinite(fractions).all()
            or np.any(fractions < -atol)
            or np.any(fractions > 1 + atol)
        ):
            raise ValueError("Physical fractions must be finite and in [0, 1].")
        if not np.allclose(fractions.sum(axis=0), 1, atol=atol, rtol=0):
            raise ValueError("Disjoint leaf fractions must sum to one per voxel.")
        fractions.flags.writeable = False
        return CompositionSnapshot(self, fractions)

    def validate_sbml(self, model: libsbml.Model) -> None:
        """Resolve bindings to a fixed 3D voxel and dimensionless SBML parameters.

        This structural check cannot prove the biological meaning of a formula;
        evaluate trajectories separately to verify the declared volume budget.
        """
        voxel = model.getCompartment(self.voxel_compartment)
        if (
            voxel is None
            or (voxel.isSetSpatialDimensions() and voxel.getSpatialDimensions() != 3)
            or not voxel.getConstant()
            or not np.isfinite(voxel.getSize())
            or voxel.getSize() <= 0
            or voxel.getDerivedUnitDefinition() is None
            or not voxel.getDerivedUnitDefinition().isVariantOfVolume()
        ):
            raise ValueError("Require a positive constant 3D voxel compartment.")
        for leaf in self.leaves:
            parameter = model.getParameter(leaf.fraction_symbol)
            if (
                parameter is None
                or parameter.getDerivedUnitDefinition() is None
                or not parameter.getDerivedUnitDefinition().isVariantOfDimensionless()
            ):
                raise ValueError(
                    f"Require dimensionless SBML readout: {leaf.fraction_symbol}."
                )


@dataclass(frozen=True)
class CompositionSnapshot:
    """Validated leaf buffer; sums do not create new volume-owning states."""

    definition: CompositionDefinition
    fractions: FloatArray

    def _sum(self, indices: list[int]) -> FloatArray:
        if len(indices) == 1:
            return self.fractions[indices[0]]
        result = np.zeros_like(self.fractions[0])
        for index in indices:
            np.add(result, self.fractions[index], out=result)
        return result

    def fraction(self, pool_id: str) -> FloatArray:
        """Return a leaf or recursively derived group's whole-voxel share."""
        by_id = {pool.id: pool for pool in self.definition.pools}
        if pool_id not in by_id:
            raise KeyError(pool_id)
        indices = []
        for index, leaf in enumerate(self.definition.leaves):
            current: str | None = leaf.id
            while current is not None:
                if current == pool_id:
                    indices.append(index)
                    break
                current = by_id[current].parent
        return self._sum(indices)

    def select(
        self,
        *,
        phase_key: str | None = None,
        identity: str | None = None,
        organ: str | None = None,
        population: str | None = None,
        lineage: str | None = None,
        phenotype: str | None = None,
        viability: str | None = None,
        response: tuple[str, str] | None = None,
    ) -> FloatArray:
        """Sum the intersection of material and biological filters.

        A response filter is ``(drug_id, response_class)``. Unresolved aggregates
        never match a material phase. Unknown attribute values match no leaves.
        """
        if (
            phase_key is not None
            and phase_key not in PHASES
            and phase_key not in self.definition.phase_extensions
        ):
            raise KeyError(phase_key)
        if identity is not None and identity not in self.definition.identities:
            raise KeyError(identity)
        attributes = {
            "organ": organ,
            "population": population,
            "lineage": lineage,
            "viability": viability,
        }

        def matches(leaf: VolumePool) -> bool:
            if (
                all(value is None for value in attributes.values())
                and phenotype is None
                and response is None
            ):
                return True
            descriptor = (
                self.definition.identities.get(leaf.identity)
                if leaf.identity is not None
                else None
            )
            return (
                descriptor is not None
                and all(
                    value is None or getattr(descriptor, key) == value
                    for key, value in attributes.items()
                )
                and (phenotype is None or phenotype in descriptor.phenotype)
                and (
                    response is None
                    or descriptor.responses.get(response[0]) == response[1]
                )
            )

        indices = [
            index
            for index, leaf in enumerate(self.definition.leaves)
            if (phase_key is None or leaf.phase_key == phase_key)
            and (identity is None or leaf.identity == identity)
            and matches(leaf)
        ]
        return self._sum(indices)

    def conditional(self, child: str, parent: str) -> FloatArray:
        """Child share of an ancestor group; NaN for an empty parent."""
        by_id = {pool.id: pool for pool in self.definition.pools}
        current = by_id[child].parent
        while current is not None and current != parent:
            current = by_id[current].parent
        if current is None:
            raise ValueError("The denominator must be an ancestor group.")
        numerator, denominator = self.fraction(child), self.fraction(parent)
        return np.divide(
            numerator,
            denominator,
            out=np.full_like(numerator, np.nan),
            where=denominator > 0,
        )


@dataclass(frozen=True)
class LabelPosterior:
    """Epistemic marginals for mutually exclusive labels, without physical volume.

    Spatial marginals alone do not define a coherent joint realization. A sampler
    must also specify spatial correlations; this class deliberately does not draw
    independent voxel labels.
    """

    probabilities: Mapping[str, ArrayLike]
    source: str

    def __post_init__(self) -> None:
        """Validate mutually exclusive marginals without changing their values."""
        if (
            not isinstance(self.source, str)
            or not self.source.strip()
            or not self.probabilities
        ):
            raise ValueError(
                "Label probabilities require labels and source provenance."
            )
        values = {}
        for label, probability in self.probabilities.items():
            _key(label)
            value = np.array(probability, dtype=float, copy=True)
            value.flags.writeable = False
            values[label] = value
        if any(
            value.shape != next(iter(values.values())).shape
            for value in values.values()
        ):
            raise ValueError("All label maps must have the same shape.")
        stacked = np.stack(list(values.values()))
        if (
            not np.isfinite(stacked).all()
            or np.any(stacked < 0)
            or np.any(stacked > 1)
            or not np.allclose(stacked.sum(axis=0), 1, atol=1e-9, rtol=0)
        ):
            raise ValueError("Mutually exclusive label probabilities must sum to one.")
        object.__setattr__(self, "probabilities", MappingProxyType(values))

    def mean_composition(
        self,
        definition: CompositionDefinition,
        templates: Mapping[str, Mapping[str, float]],
    ) -> CompositionSnapshot:
        """Explicit expected occupancy from label-conditioned physical templates.

        This is a deterministic mean-composition approximation, not an ensemble
        prediction. Template keys are leaf pool IDs, never SBML state IDs.
        """
        if set(templates) != set(self.probabilities):
            raise ValueError("Require exactly one composition template per label.")
        leaf_ids = {leaf.id for leaf in definition.leaves}
        output: dict[str, FloatArray] = {
            leaf.fraction_symbol: np.zeros_like(
                next(iter(self.probabilities.values())), dtype=float
            )
            for leaf in definition.leaves
            if leaf.fraction_symbol is not None
        }
        for label, template in templates.items():
            if set(template) != leaf_ids:
                raise ValueError(
                    "Each template must specify every physical leaf exactly once."
                )
            if any(np.ndim(value) != 0 for value in template.values()):
                raise ValueError("Composition templates require scalar fractions.")
            snapshot = definition.evaluate(
                {
                    leaf.fraction_symbol: template[leaf.id]
                    for leaf in definition.leaves
                    if leaf.fraction_symbol is not None
                }
            )
            for index, leaf in enumerate(definition.leaves):
                assert leaf.fraction_symbol is not None
                output[leaf.fraction_symbol] += (
                    self.probabilities[label] * snapshot.fractions[index]
                )
        return definition.evaluate(output)
