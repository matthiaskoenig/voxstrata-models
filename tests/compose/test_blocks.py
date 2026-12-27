"""The building blocks: generic models which compose with the library models."""

from dataclasses import replace
from typing import Any

import libsbml
import pytest
from sbmlsim_core import sbml

from voxstrata_models.common.document import ids
from voxstrata_models.compose import LIBRARY, Composition, Kind, build
from voxstrata_models.compose.equations import equations
from voxstrata_models.compose.format import SCHEMA, Instance
from voxstrata_models.compose.library import instance_document
from voxstrata_models.liver.adaptation import voxel_composition

BLOCKS = sorted(k for k, e in LIBRARY.items() if e.kind == Kind.BLOCK)
#: the custom arguments of a block, which build it on other ids
CUSTOM: dict[str, dict[str, Any]] = {
    "blocks.tumor_state": {"initial": 0.4},
    "blocks.necrosis_combine": {"causes": ["a", "b", "c"]},
    "blocks.transport": {
        "outer": "P_ext",
        "inner": "P",
        "outer_compartment": "Vplasma",
        "inner_compartment": "Vcell",
        "reaction": "PTR",
    },
    "blocks.conversion": {
        "substrate": "P",
        "product": "T",
        "compartment": "Vcell",
        "reaction": "P2T",
    },
    "blocks.decay": {"species": "P", "compartment": "Vcell", "reaction": "PDEC"},
}


def test_blocks_are_listed() -> None:
    """The library has the blocks, each coupling the models it joins."""
    assert sorted(CUSTOM) == BLOCKS
    assert all(LIBRARY[b].kind.couples for b in BLOCKS)
    assert all(LIBRARY[b].parameters for b in BLOCKS)


@pytest.mark.parametrize("block", [b for b in BLOCKS if b != "blocks.necrosis_combine"])
def test_block_builds_with_defaults(block: str) -> None:
    """A block builds without arguments, its parameters prefixed by its reaction."""
    model = instance_document(LIBRARY[block])
    if block == "blocks.tumor_state":
        assert set(ids(model, "parameter")) == {
            "necrosis_trigger",
            "necrosis_k",
            "tumor",
        }
        return
    (reaction,) = ids(model, "reaction")
    assert all(p.startswith(f"{reaction}_") for p in ids(model, "parameter"))


@pytest.mark.parametrize("block", BLOCKS)
def test_block_builds_with_custom_args(block: str) -> None:
    """A block builds on the ids of its arguments."""
    args = CUSTOM[block]
    model = instance_document(LIBRARY[block], args)
    if block == "blocks.tumor_state":
        assert LIBRARY[block].build(args).parameters[-1].value == args["initial"]
        return
    found = {e.id for e in model.elements() if e.id}
    expected = (
        {f"necrosis_cause_{c}" for c in args["causes"]}
        if "causes" in args
        else set(args.values())
    )
    assert expected <= found


@pytest.mark.parametrize(
    "args",
    [
        {"species": "1T"},
        {"species": "Vcell"},
        {"reaction": "T"},
        {"rate": 1},
    ],
)
def test_block_rejects_bad_args(args: dict[str, Any]) -> None:
    """A block rejects an id which is no SBML id, a repeated id or an unknown arg."""
    with pytest.raises((TypeError, ValueError)):
        instance_document(LIBRARY["blocks.decay"], args)


def spt_with(*blocks: tuple[str, str, dict[str, Any]]) -> Composition:
    """Get a composition of `spt.spt_liver` with instances of blocks."""
    return Composition.from_json(
        {
            "schema": SCHEMA,
            "id": "spt_blocks",
            "instances": [
                {"id": "spt", "model": "spt.spt_liver"},
                *(
                    {"id": sid, "model": model, "args": args}
                    for sid, model, args in blocks
                ),
            ],
            "mapping": {"Vplasma": None, "Vcell": None},
        }
    )


def species_of(model: sbml.CompDocument, reaction: str) -> tuple[set[str], set[str]]:
    """Get the reactants and the products of a reaction."""
    participants = model.participants(reaction)
    return (
        {p.species for p in participants if p.role == "reactant"},
        {p.species for p in participants if p.role == "product"},
    )


def test_decay_composes_with_spt() -> None:
    """A decay of T joins the T of SPT: the ODE of T has the new reaction."""
    built = build(
        spt_with(("decay", "blocks.decay", {"species": "T", "compartment": "Vcell"}))
    )
    assert built.messages == []
    flat = built.flat
    assert len(ids(flat, "species")) == len(
        ids(instance_document(LIBRARY["spt.spt_liver"]), "species")
    )
    assert species_of(flat, "DECAY") == ({"T"}, set())
    assert species_of(flat, "S2PT")[1] >= {"T"}
    assert "DECAY_k" in ids(flat, "parameter")
    assert flat.attribute("T", "name") != "T, placeholder"
    ode = next(
        e for e in equations(built.flat)["sections"]["odes"] if e["variable"] == "T"
    )
    assert "pk=DECAY" in "".join(ode["lines"])
    assert "pk=S2PT" in "".join(ode["lines"])


def test_two_instances_of_a_block_do_not_collide() -> None:
    """Two decays with different reaction ids compose next to each other."""
    built = build(
        spt_with(
            ("decay_t", "blocks.decay", {"species": "T", "reaction": "DECAY_T"}),
            ("decay_p", "blocks.decay", {"species": "P", "reaction": "DECAY_P"}),
            ("transport", "blocks.transport", {}),
            ("conversion", "blocks.conversion", CUSTOM["blocks.conversion"]),
        )
    )
    assert built.messages == []
    flat = built.flat
    assert species_of(flat, "DECAY_T") == ({"T"}, set())
    assert species_of(flat, "DECAY_P") == ({"P"}, set())
    assert species_of(flat, "TRANSPORT") == ({"S_ext"}, {"S"})
    assert species_of(flat, "P2T") == ({"P"}, {"T"})
    assert {"DECAY_T_k", "DECAY_P_k", "TRANSPORT_k", "P2T_Vmax", "P2T_Km"} <= set(
        ids(flat, "parameter")
    )
    # libsbml reads the flat model as an independent check of its consistency
    read = libsbml.readSBMLFromString(flat.to_xml())
    read.setConsistencyChecks(libsbml.LIBSBML_CAT_MODELING_PRACTICE, False)
    read.checkConsistency()
    assert [
        read.getError(k).getMessage()
        for k in range(read.getNumErrors())
        if read.getError(k).getSeverity() >= libsbml.LIBSBML_SEV_ERROR
    ] == []


@pytest.mark.parametrize("initial", [-0.1, 1.01, "0.5", True])
def test_bad_tumor_fraction(initial: object) -> None:
    with pytest.raises(ValueError, match="fraction"):
        LIBRARY["blocks.tumor_state"].build({"initial": initial})


@pytest.mark.parametrize(
    "model", ["spt.spt_liver", "iri.iri_liver", "fat.fat_liver", "fat.droplets_liver"]
)
def test_shared_tumor_state(model: str) -> None:
    tissue = voxel_composition(model)
    assert tissue.instances[0].id == tissue.name
    cells = next(p for p in tissue.phases if p.phase_key == "hepatocyte")
    assert cells.states == {"necrotic": "necrosis"}
    instance = Instance("state", "blocks.tumor_state")
    built = build(replace(tissue, instances=(*tissue.instances, instance)))
    assert not built.messages
    for name in ("necrosis_trigger", "necrosis", "tumor"):
        assert built.flat.element(name, by="rule") is not None
