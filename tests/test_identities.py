"""Physical ownership, identity and uncertainty contracts at the model boundary."""

import json
from dataclasses import replace

import libsbml
import numpy as np
import pytest
from numpy.typing import ArrayLike

from voxstrata_models.identities import (
    CompositionDefinition,
    Identity,
    LabelPosterior,
    VolumePool,
)
from voxstrata_models.phases import PhaseDefinition

COMPOSITION = CompositionDefinition(
    id="sample",
    voxel_compartment="Vvoxel",
    identities={
        "responsive": Identity(
            "Responsive cells",
            organ="liver",
            lineage="hepatic",
            phenotype=("active",),
            population="cells",
            viability="viable",
            responses={"stimulus": "sensitive"},
        ),
        "other": Identity("Other cells", population="cells", viability="viable"),
        "debris": Identity("Debris", source_identity="responsive"),
        "background": Identity("Background tissue"),
    },
    pools=(
        VolumePool(
            "extracellular_fluid",
            "material",
            fraction_symbol="f_voxel_ext",
            phase_key="plasma",
        ),
        VolumePool("tissue", "group"),
        VolumePool("viable_cells", "group", parent="tissue"),
        VolumePool(
            "sensitive",
            "material",
            parent="viable_cells",
            fraction_symbol="f_voxel_sensitive",
            phase_key="hepatocyte",
            identity="responsive",
        ),
        VolumePool(
            "resistant",
            "material",
            parent="viable_cells",
            fraction_symbol="f_voxel_resistant",
            phase_key="hepatocyte",
            identity="other",
        ),
        VolumePool(
            "dead",
            "aggregate",
            parent="tissue",
            fraction_symbol="f_voxel_dead",
            identity="debris",
        ),
        VolumePool(
            "background_liver",
            "aggregate",
            parent="tissue",
            fraction_symbol="f_voxel_liver",
            identity="background",
        ),
    ),
)


def test_ownership_and_timecourse() -> None:
    """Resolve a series of physical fractions into materials and biological cohorts."""
    definition = CompositionDefinition.from_json(json.dumps(COMPOSITION.to_dict()))
    assert definition == COMPOSITION
    snapshot = definition.evaluate(
        {
            "f_voxel_ext": [0.2, 0.2],
            "f_voxel_sensitive": [0.1, 0.04],
            "f_voxel_resistant": [0.06, 0.06],
            "f_voxel_dead": [0, 0.06],
            "f_voxel_liver": [0.64, 0.64],
        }
    )
    np.testing.assert_allclose(snapshot.fraction("tissue"), 0.8)
    np.testing.assert_allclose(snapshot.fraction("viable_cells"), [0.16, 0.1])
    np.testing.assert_allclose(snapshot.select(phase_key="hepatocyte"), [0.16, 0.1])
    np.testing.assert_allclose(
        snapshot.select(population="cells", viability="viable"), [0.16, 0.1]
    )
    np.testing.assert_allclose(
        snapshot.select(
            organ="liver",
            lineage="hepatic",
            phenotype="active",
            response=("stimulus", "sensitive"),
        ),
        [0.1, 0.04],
    )
    np.testing.assert_allclose(snapshot.select(response=("other", "sensitive")), 0)
    np.testing.assert_allclose(snapshot.select(identity="background"), 0.64)
    np.testing.assert_allclose(
        snapshot.conditional("sensitive", "viable_cells"), [0.625, 0.4]
    )
    assert definition.identities["debris"].source_identity == "responsive"


def test_immutable_grid_snapshot_and_empty_parent() -> None:
    readouts = {
        "f_voxel_ext": np.full((2, 3), 0.2),
        "f_voxel_sensitive": np.zeros((2, 3)),
        "f_voxel_resistant": np.zeros((2, 3)),
        "f_voxel_dead": np.zeros((2, 3)),
        "f_voxel_liver": np.full((2, 3), 0.8),
    }
    snapshot = COMPOSITION.evaluate(readouts)
    readouts["f_voxel_liver"][:] = 0
    np.testing.assert_allclose(snapshot.fraction("background_liver"), 0.8)
    assert np.isnan(snapshot.conditional("sensitive", "viable_cells")).all()
    with pytest.raises(ValueError, match="read-only"):
        snapshot.fractions[0, 0, 0] = 0
    with pytest.raises(TypeError):
        COMPOSITION.identities["new"] = Identity("New")  # ty: ignore[invalid-assignment]
    with pytest.raises(KeyError):
        snapshot.select(identity="unknown")
    with pytest.raises(ValueError, match="ancestor"):
        snapshot.conditional("sensitive", "extracellular_fluid")


@pytest.mark.parametrize("value", [-0.1, 1.1, np.nan, np.inf])
def test_nonphysical_composition_is_rejected(value: float) -> None:
    readouts = {
        leaf.fraction_symbol: 0.0
        for leaf in COMPOSITION.leaves
        if leaf.fraction_symbol is not None
    }
    readouts["f_voxel_ext"] = value
    with pytest.raises(ValueError, match="Physical fractions"):
        COMPOSITION.evaluate(readouts)


def test_no_implicit_broadcasting_or_renormalization() -> None:
    values: dict[str, ArrayLike] = {
        leaf.fraction_symbol: 0.1
        for leaf in COMPOSITION.leaves
        if leaf.fraction_symbol is not None
    }
    with pytest.raises(ValueError, match="sum to one"):
        COMPOSITION.evaluate(values)
    values["f_voxel_ext"] = np.full(2, 0.1)
    with pytest.raises(ValueError, match="same shape"):
        COMPOSITION.evaluate(values)
    with pytest.raises(ValueError, match="Missing fraction"):
        COMPOSITION.evaluate({})


@pytest.mark.parametrize(
    "pools",
    [
        (VolumePool("a", "group", parent="b"), VolumePool("b", "group", parent="a")),
        (VolumePool("a", "group"),),
        (VolumePool("b", "aggregate", parent="absent", fraction_symbol="f_b"),),
        (
            VolumePool("a", "aggregate", fraction_symbol="f"),
            VolumePool("b", "aggregate", fraction_symbol="f"),
        ),
        (
            VolumePool("a", "aggregate", fraction_symbol="f"),
            VolumePool("a", "aggregate", fraction_symbol="g"),
        ),
        (
            VolumePool("a", "aggregate", fraction_symbol="f"),
            VolumePool("b", "aggregate", parent="a", fraction_symbol="g"),
        ),
        (
            VolumePool(
                "a", "material", phase_key="org.example.mucin", fraction_symbol="f"
            ),
        ),
        (
            VolumePool(
                "a",
                "material",
                phase_key="hepatocyte",
                identity="unknown",
                fraction_symbol="f",
            ),
        ),
    ],
)
def test_invalid_ownership(pools: tuple[VolumePool, ...]) -> None:
    with pytest.raises(ValueError):
        replace(COMPOSITION, pools=(*pools, COMPOSITION.leaves[0]))


@pytest.mark.parametrize("field", ["phase_key", "fraction_symbol", "identity"])
def test_groups_cannot_claim_ownership_even_with_empty_values(field: str) -> None:
    with pytest.raises(ValueError):
        VolumePool("group", "group", **{field: ""})


def test_extensions_require_documented_materials() -> None:
    pool = VolumePool(
        "mucin", "material", phase_key="org.example.mucin", fraction_symbol="f"
    )
    definition = replace(
        COMPOSITION,
        pools=(pool,),
        phase_extensions={
            "org.example.mucin": PhaseDefinition(
                "Resolved mucin", "#224466", "Exclude other leaf volumes."
            )
        },
    )
    np.testing.assert_equal(
        definition.evaluate({"f": 1}).select(phase_key=pool.phase_key), 1
    )
    with pytest.raises(ValueError):
        VolumePool(
            "background", "aggregate", phase_key="hepatocyte", fraction_symbol="f"
        )


@pytest.mark.parametrize(
    "override",
    [{"description": 42}, {"accounting": True}, {"description": " "}, {"color": True}],
)
def test_extension_fields_require_text(override: dict[str, object]) -> None:
    data = COMPOSITION.to_dict()
    data["phase_extensions"] = {
        "org.example.mucin": {
            "description": "Mucin",
            "accounting": "Exclusive",
            "color": "#224466",
            **override,
        }
    }
    with pytest.raises(ValueError, match="Incomplete phase extension"):
        CompositionDefinition.from_dict(data)


@pytest.mark.parametrize(
    "identities",
    [
        {"a": Identity("A", source_identity="missing")},
        {"a": Identity("A", source_identity="a")},
        {
            "a": Identity("A", source_identity="b"),
            "b": Identity("B", source_identity="a"),
        },
    ],
)
def test_identity_provenance_must_resolve_without_cycles(
    identities: dict[str, Identity],
) -> None:
    with pytest.raises(ValueError):
        replace(COMPOSITION, identities=identities)


@pytest.mark.parametrize(
    "override",
    [
        {"schema": "voxstrata.composition/2"},
        {"basis": "tissue"},
        {"probabilities": {}},
        {"identities": []},
        {"pools": {}},
        {"phase_extensions": []},
        {"identities": {"a": {"description": "A", "phenotype": "healthy"}}},
        {"identities": {"a": {"description": "A", "probability": 0.7}}},
        {"identities": {"a": {"description": "A", "responses": ["sensitive"]}}},
    ],
)
def test_strict_portable_contract(override: dict[str, object]) -> None:
    with pytest.raises(ValueError):
        CompositionDefinition.from_dict({**COMPOSITION.to_dict(), **override})
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        CompositionDefinition.from_json('{"schema": "a", "schema": "b"}')


def test_sbml_binding_validation() -> None:
    document = libsbml.SBMLDocument(3, 2)
    model = document.createModel()
    voxel = model.createCompartment()
    voxel.setId("Vvoxel")
    voxel.setSize(1)
    voxel.setUnits("litre")
    voxel.setConstant(True)
    for leaf in COMPOSITION.leaves:
        parameter = model.createParameter()
        parameter.setId(leaf.fraction_symbol)
        parameter.setUnits("dimensionless")
    # Keep the libSBML derived unit cache separate from the mutations below.
    COMPOSITION.validate_sbml(model.clone())
    model.getCompartment("Vvoxel").setConstant(False)
    with pytest.raises(ValueError, match="voxel compartment"):
        COMPOSITION.validate_sbml(model)
    model.getCompartment("Vvoxel").setConstant(True)
    model.getParameter("f_voxel_dead").setUnits("litre")
    with pytest.raises(ValueError, match="dimensionless"):
        COMPOSITION.validate_sbml(model)


def test_posterior_is_not_occupied_volume() -> None:
    posterior = LabelPosterior(
        {"region": [0.7, 0], "background": [0.3, 1]},
        source="Illustrative two-label image model",
    )
    sample = {
        "extracellular_fluid": 0.2,
        "sensitive": 0.1,
        "resistant": 0.06,
        "dead": 0.0,
        "background_liver": 0.64,
    }
    background = {**sample, "sensitive": 0.0, "resistant": 0.0, "background_liver": 0.8}
    snapshot = posterior.mean_composition(
        COMPOSITION, {"region": sample, "background": background}
    )
    np.testing.assert_allclose(snapshot.fraction("viable_cells"), [0.112, 0])
    np.testing.assert_allclose(snapshot.select(), 1)
    # For nonlinear growth E[f(1-f)] differs from E[f] * (1-E[f]).
    mean = float(snapshot.fraction("viable_cells")[0])
    assert pytest.approx(mean * (1 - mean)) != 0.7 * 0.16 * 0.84
    with pytest.raises(ValueError, match="one composition template"):
        posterior.mean_composition(COMPOSITION, {"region": sample})
    with pytest.raises(ValueError, match="every physical leaf"):
        posterior.mean_composition(
            COMPOSITION, {"region": {"sensitive": 1}, "background": background}
        )
    with pytest.raises(ValueError, match="sum to one"):
        posterior.mean_composition(
            COMPOSITION,
            {"region": {**sample, "sensitive": 0.7}, "background": background},
        )


@pytest.mark.parametrize(
    "probabilities",
    [
        {},
        {"a": 0.7},
        {"a": -0.1, "b": 1.1},
        {"a": np.nan, "b": 1},
        {"a": [0.5], "b": [[0.5]]},
    ],
)
def test_invalid_label_marginals(probabilities: dict[str, ArrayLike]) -> None:
    with pytest.raises(ValueError):
        LabelPosterior(probabilities, source="example")
