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
from voxstrata_models.liver.hcc import (
    COMPOSITION,
    COMPOSITION_PATH,
    MODEL_PATH,
    run_timecourse,
)
from voxstrata_models.phases import PhaseDefinition


def test_shipped_hcc_ownership_and_timecourse() -> None:
    """Existing SBML trajectories resolve into materials and biological cohorts."""
    definition = CompositionDefinition.from_json(COMPOSITION_PATH.read_text())
    assert definition.to_dict() == COMPOSITION.to_dict()
    assert (
        CompositionDefinition.from_json(json.dumps(definition.to_dict())) == definition
    )
    document = libsbml.readSBMLFromFile(str(MODEL_PATH))
    definition.validate_sbml(document.getModel())
    frame = run_timecourse(4e-6, days=10, steps=10)
    snapshot = definition.evaluate(frame.to_dict("list"))
    np.testing.assert_allclose(snapshot.fraction("tissue"), 0.8)
    np.testing.assert_allclose(snapshot.fraction("viable_tumor"), 0.8 * frame.f_viable)
    np.testing.assert_allclose(
        snapshot.select(phase_key="hepatocyte"), 0.8 * frame.f_viable
    )
    np.testing.assert_allclose(
        snapshot.select(population="hcc", viability="viable"), 0.8 * frame.f_viable
    )
    np.testing.assert_allclose(
        snapshot.select(
            organ="liver",
            lineage="hepatocellular",
            phenotype="malignant",
            response=("lenvatinib", "sensitive"),
        ),
        0.8 * frame.f_sensitive,
    )
    np.testing.assert_allclose(snapshot.select(response=("sorafenib", "sensitive")), 0)
    np.testing.assert_allclose(
        snapshot.select(identity="liver_background"), 0.8 * frame.f_liver
    )
    np.testing.assert_allclose(
        snapshot.conditional("sensitive", "viable_tumor"),
        frame.f_sensitive / frame.f_viable,
    )
    # Background is an unresolved physical aggregate, not a pure hepatocyte phase.
    assert snapshot.select(phase_key="hepatocyte")[0] == pytest.approx(0.16)
    assert snapshot.fraction("background_liver")[0] == pytest.approx(0.64)
    assert definition.identities["hcc_sensitive"].responses == {
        "lenvatinib": "sensitive"
    }
    assert definition.identities["hcc_retained_dead"].source_identity == "hcc_sensitive"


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
    assert np.isnan(snapshot.conditional("sensitive", "viable_tumor")).all()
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
    document = libsbml.readSBMLFromFile(str(MODEL_PATH))
    model = document.getModel()
    model.getCompartment("Vvoxel").setConstant(False)
    with pytest.raises(ValueError, match="voxel compartment"):
        COMPOSITION.validate_sbml(model)
    model.getCompartment("Vvoxel").setConstant(True)
    model.getParameter("f_voxel_dead").setUnits("litre")
    with pytest.raises(ValueError, match="dimensionless"):
        COMPOSITION.validate_sbml(model)


def test_posterior_is_not_occupied_volume() -> None:
    posterior = LabelPosterior(
        {"hcc_region": [0.7, 0], "background": [0.3, 1]},
        source="Illustrative two-label image model",
    )
    tumor = {
        "extracellular_fluid": 0.2,
        "sensitive": 0.1,
        "resistant": 0.06,
        "dead": 0.0,
        "background_liver": 0.64,
    }
    healthy = {**tumor, "sensitive": 0.0, "resistant": 0.0, "background_liver": 0.8}
    snapshot = posterior.mean_composition(
        COMPOSITION, {"hcc_region": tumor, "background": healthy}
    )
    np.testing.assert_allclose(snapshot.fraction("viable_tumor"), [0.112, 0])
    np.testing.assert_allclose(snapshot.select(), 1)
    # For nonlinear growth E[f(1-f)] differs from E[f] * (1-E[f]).
    mean = float(snapshot.fraction("viable_tumor")[0])
    assert pytest.approx(mean * (1 - mean)) != 0.7 * 0.16 * 0.84
    with pytest.raises(ValueError, match="one composition template"):
        posterior.mean_composition(COMPOSITION, {"hcc_region": tumor})
    with pytest.raises(ValueError, match="every physical leaf"):
        posterior.mean_composition(
            COMPOSITION, {"hcc_region": {"sensitive": 1}, "background": healthy}
        )
    with pytest.raises(ValueError, match="sum to one"):
        posterior.mean_composition(
            COMPOSITION,
            {"hcc_region": {**tumor, "sensitive": 0.7}, "background": healthy},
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
