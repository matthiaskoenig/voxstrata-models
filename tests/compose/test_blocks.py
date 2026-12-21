"""The building blocks: generic models which compose with the library models."""

from typing import Any

import libsbml
import pytest

from voxstrata_models.compose import LIBRARY, Composition, Kind, build
from voxstrata_models.compose.equations import equations
from voxstrata_models.compose.format import SCHEMA
from voxstrata_models.compose.library import instance_document

BLOCKS = sorted(k for k, e in LIBRARY.items() if e.kind == Kind.BLOCK)
#: the custom arguments of a block, which build it on other ids
CUSTOM: dict[str, dict[str, Any]] = {
    "blocks.necrosis_combine": {"causes": ["a", "b", "c"]},
    "blocks.transport": {
        "outer": "P_ext",
        "inner": "P",
        "outer_compartment": "Vext",
        "inner_compartment": "Vli",
        "reaction": "PTR",
    },
    "blocks.conversion": {
        "substrate": "P",
        "product": "T",
        "compartment": "Vli",
        "reaction": "P2T",
    },
    "blocks.decay": {"species": "P", "compartment": "Vli", "reaction": "PDEC"},
}


def test_blocks_are_listed() -> None:
    """The library has the blocks, each coupling the models it joins."""
    assert sorted(CUSTOM) == BLOCKS
    assert all(LIBRARY[b].kind.couples for b in BLOCKS)
    assert all(LIBRARY[b].parameters for b in BLOCKS)


@pytest.mark.parametrize("block", [b for b in BLOCKS if b != "blocks.necrosis_combine"])
def test_block_builds_with_defaults(block: str) -> None:
    """A block builds without arguments, its parameters prefixed by its reaction."""
    model = instance_document(LIBRARY[block]).getModel()
    reaction = model.getReaction(0)
    assert model.getNumReactions() == 1
    assert all(
        p.getId().startswith(f"{reaction.getId()}_")
        for p in model.getListOfParameters()
    )


@pytest.mark.parametrize("block", BLOCKS)
def test_block_builds_with_custom_args(block: str) -> None:
    """A block builds on the ids of its arguments."""
    args = CUSTOM[block]
    model = instance_document(LIBRARY[block], args).getModel()
    ids = {e.getId() for e in model.getListOfAllElements() if e.isSetId()}
    expected = (
        {f"necrosis_cause_{c}" for c in args["causes"]}
        if "causes" in args
        else set(args.values())
    )
    assert expected <= ids


@pytest.mark.parametrize(
    "args",
    [
        {"species": "1T"},
        {"species": "Vli"},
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
            "mapping": {"Vext": None, "Vli": None},
        }
    )


def species_of(reaction: libsbml.Reaction) -> tuple[set[str], set[str]]:
    """Get the reactants and the products of a reaction."""
    return (
        {r.getSpecies() for r in reaction.getListOfReactants()},
        {r.getSpecies() for r in reaction.getListOfProducts()},
    )


def test_decay_composes_with_spt() -> None:
    """A decay of T joins the T of SPT: the ODE of T has the new reaction."""
    built = build(
        spt_with(("decay", "blocks.decay", {"species": "T", "compartment": "Vli"}))
    )
    assert built.messages == []
    flat = built.flat.getModel()
    assert (
        flat.getNumSpecies()
        == instance_document(LIBRARY["spt.spt_liver"]).getModel().getNumSpecies()
    )
    assert species_of(flat.getReaction("DECAY")) == ({"T"}, set())
    assert species_of(flat.getReaction("S2PT"))[1] >= {"T"}
    assert flat.getParameter("DECAY_k") is not None
    assert flat.getSpecies("T").getName() != "T, placeholder"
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
    flat = built.flat.getModel()
    assert species_of(flat.getReaction("DECAY_T")) == ({"T"}, set())
    assert species_of(flat.getReaction("DECAY_P")) == ({"P"}, set())
    assert species_of(flat.getReaction("TRANSPORT")) == ({"S_ext"}, {"S"})
    assert species_of(flat.getReaction("P2T")) == ({"P"}, {"T"})
    assert {"DECAY_T_k", "DECAY_P_k", "TRANSPORT_k", "P2T_Vmax", "P2T_Km"} <= {
        p.getId() for p in flat.getListOfParameters()
    }
    built.flat.setConsistencyChecks(libsbml.LIBSBML_CAT_MODELING_PRACTICE, False)
    built.flat.checkConsistency()
    assert [
        built.flat.getError(k).getMessage()
        for k in range(built.flat.getNumErrors())
        if built.flat.getError(k).getSeverity() >= libsbml.LIBSBML_SEV_ERROR
    ] == []
