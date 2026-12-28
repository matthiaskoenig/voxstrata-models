"""Composition of models through SBML comp: joins, flattening and phase mapping."""

import json
from pathlib import Path
from typing import Any

import pytest
from sbmlsim_core import sbml
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    InitialAssignment,
    Model,
    Parameter,
    Species,
    UnitDefinition,
)
from sbmlutils.metadata import BQB

from voxstrata_models.common import cell, simulation, templates
from voxstrata_models.common.document import flag, ids, real
from voxstrata_models.compose import (
    LIBRARY,
    Composition,
    CompositionError,
    Kind,
    LibraryModel,
    build,
    load,
)
from voxstrata_models.compose.build import write_flat
from voxstrata_models.compose.comp import comp_document, flatten, plan
from voxstrata_models.compose.format import SCHEMA
from voxstrata_models.compose.library import instance_document

FIXTURES = Path(__file__).parents[1] / "data" / "compose"
COMPOSITIONS = sorted(FIXTURES.glob("*/models/*.composition.json"))
U = templates.U
#: every volume of the library models, on no phase
MAPPED = dict.fromkeys(("Vplasma", "Vcell", "Vfat", "Vbaso", "Vbi", "Vbil", "Vfeces"))


def part(sid: str, *species: Species) -> Model:
    """Get a model with the plasma, the liver, another volume and species."""
    model = Model(sid, units=U, model_units=templates.model_units)
    model.compartments = [
        cell.vplasma(U, 0.1),
        cell.vcell(U, 1.5),
        Compartment("Vother", value=1.0, unit=U.liter),
    ]
    model.species = list(species)
    return model


def mmole_species(sid: str, compartment: str, **kwargs: object) -> Species:
    """Get a species in mmole."""
    kwargs.setdefault("initialConcentration", 0)
    return Species(
        sid,
        compartment=compartment,
        substanceUnit="mmole",
        **kwargs,  # ty: ignore[invalid-argument-type]
    )


def library(
    *models: Model, adaptors: tuple[Model, ...] = ()
) -> dict[str, LibraryModel]:
    """Get a library of the models, by their ids."""
    entries = [LibraryModel(m.sid, Kind.METABOLISM, m.sid, m.sid, m) for m in models]
    entries.extend(LibraryModel(m.sid, Kind.ADAPTOR, m.sid, m.sid, m) for m in adaptors)
    return {entry.id: entry for entry in entries}


def composition(*instances: str, **fields: object) -> Composition:
    """Get a composition of instances `id:model`, or of models by their ids."""
    data: dict[str, object] = {
        "schema": SCHEMA,
        "id": "composed",
        "instances": [
            {"id": i.split(":")[0], "model": i.split(":")[-1]} for i in instances
        ],
        **fields,
    }
    return Composition.from_json(data)


def codes(err: pytest.ExceptionInfo[CompositionError]) -> list[str]:
    """Get the codes of the messages of an error."""
    return [m.code for m in err.value.messages]


def flat_model(c: Composition, models: dict[str, LibraryModel]) -> sbml.CompDocument:
    """Get the flat model of a composition."""
    return build(c, library=models).flat


# --- format ------------------------------------------------------------------


@pytest.mark.parametrize("path", COMPOSITIONS, ids=lambda p: p.stem)
def test_composition_round_trip(path: Path) -> None:
    """A composition file reads and writes back to the same JSON."""
    data = json.loads(path.read_text(encoding="utf-8"))
    assert load(path).to_json() == data


@pytest.mark.parametrize(
    ("data", "code"),
    [
        (
            {"schema": "other", "id": "a", "instances": [{"id": "a", "model": "m"}]},
            "schema",
        ),
        ({"schema": SCHEMA, "id": "a", "instances": [{"id": "a"}]}, "instance"),
        (
            {
                "schema": SCHEMA,
                "id": "a",
                "instances": [{"id": "a", "model": "m"}],
                "extra": 1,
            },
            "unknown-field",
        ),
        (
            {
                "schema": SCHEMA,
                "id": "a",
                "instances": [{"id": "a", "model": "m"}],
                "auto_join": "x",
            },
            "auto_join",
        ),
        (
            {
                "schema": SCHEMA,
                "id": "a",
                "instances": [{"id": "a", "model": "m"}],
                "mapping": {"V": 1},
            },
            "mapping",
        ),
    ],
)
def test_malformed_composition(data: dict[str, Any], code: str) -> None:
    """A malformed composition is one error naming what is wrong."""
    with pytest.raises(CompositionError) as err:
        Composition.from_json(data)
    assert code in codes(err)


def test_unknown_model_instance_member_and_keep() -> None:
    """Unknown names are errors which name them, no traceback."""
    models = library(part("a", mmole_species("x", "Vcell")))
    with pytest.raises(CompositionError) as err:
        plan(composition("a", "b:nowhere"), models)
    assert codes(err) == ["unknown-model"]
    assert "nowhere" in str(err.value)

    for join, code in [
        ({"id": "x", "members": ["c.x"]}, "unknown-instance"),
        ({"id": "x", "members": ["a.y"]}, "unknown-element"),
        ({"id": "x", "members": ["a.x"], "keep": "c"}, "unknown-keep"),
    ]:
        with pytest.raises(CompositionError) as err:
            plan(composition("a", joins=[join]), models)
        assert code in codes(err), join


# --- joins -------------------------------------------------------------------


def test_equal_elements_are_joined_once() -> None:
    """Instances which share equal elements have each of them once."""
    models = library(
        part("a", mmole_species("x", "Vcell")), part("b", mmole_species("y", "Vcell"))
    )
    flat = flat_model(
        composition("a", "b", mapping={"Vplasma": None, "Vcell": None, "Vother": None}),
        models,
    )
    assert sorted(ids(flat, "compartment")) == sorted(
        ["Vplasma", "Vcell", "Vother", "Vvoxel"]
    )
    assert sorted(ids(flat, "species")) == ["x", "y"]
    assert not [e.id for e in flat.elements() if e.id and "__" in e.id]


@pytest.mark.parametrize(
    ("first", "second", "differing"),
    [
        (mmole_species("x", "Vplasma"), mmole_species("x", "Vcell"), "x"),
        (
            mmole_species("x", "Vcell", name="glucose"),
            mmole_species("x", "Vcell", name="lactate"),
            "x",
        ),
    ],
    ids=["compartment", "substance"],
)
def test_differing_definitions_are_errors(
    first: Species, second: Species, differing: str
) -> None:
    """Shared ids of differing definitions are not joined silently."""
    models = library(part("a", first), part("b", second))
    with pytest.raises(CompositionError) as err:
        plan(composition("a", "b"), models)
    assert codes(err) == ["differs"]
    assert f"{differing}" in str(err.value)


def test_constant_against_rule_and_kind_conflict_are_errors() -> None:
    """A constant is not replaced by the rule of another model, nor a species by a parameter."""
    first = part("a", mmole_species("x", "Vcell"))
    first.parameters = [Parameter("p", 5.0, U.dimensionless)]
    second = part("b", mmole_species("y", "Vcell"))
    second.parameters = [
        Parameter("p", None, U.dimensionless, constant=False),
        Parameter("x", 5.0, U.dimensionless),
    ]
    second.rules = [AssignmentRule("p", "2 dimensionless", U.dimensionless)]
    with pytest.raises(CompositionError) as err:
        plan(composition("a", "b"), library(first, second))
    assert codes(err) == ["differs", "differs"]
    assert [m.target for m in err.value.messages] == ["p", "x"]


def test_conflicting_initial_assignments_are_errors() -> None:
    """Two initial assignments of one symbol have to be equal."""
    first = part("a", mmole_species("x", "Vcell"))
    first.assignments = [InitialAssignment("x", "1 mM", U.mM)]
    second = part("b", mmole_species("x", "Vcell"))
    second.assignments = [InitialAssignment("x", "2 mM", U.mM)]
    with pytest.raises(CompositionError) as err:
        plan(composition("a", "b"), library(first, second))
    assert codes(err) == ["differs"]


@pytest.mark.parametrize(
    "model", sorted(k for k, e in LIBRARY.items() if not e.kind.couples)
)
def test_model_with_its_copy_has_each_element_once(model: str) -> None:
    """A model composed with its copy has each reaction and species once."""
    alone = flat_model(composition(f"a:{model}", mapping=MAPPED), LIBRARY)
    twice = flat_model(composition(f"a:{model}", f"b:{model}", mapping=MAPPED), LIBRARY)
    assert ids(twice, "reaction") == ids(alone, "reaction")
    assert ids(twice, "species") == ids(alone, "species")


@pytest.mark.parametrize("fat", ["fat.fat_liver", "fat.droplets_liver"])
def test_fixed_lipid_rejects_growing_lipid(fat: str) -> None:
    """An initial assignment conflicts with the growing lipid volume."""
    fixed = part("fixed")
    fixed.compartments.append(cell.vfat(U, 0.1))
    fixed.assignments = [InitialAssignment("Vfat", "0.1 litre", U.liter)]
    models = {**library(fixed), fat: LIBRARY[fat]}
    for first, second in ((fat, "fixed"), ("fixed", fat)):
        with pytest.raises(CompositionError, match=r"\bVfat\b"):
            plan(composition(f"a:{first}", f"b:{second}"), models)


def test_auto_join_first_keeps_the_first_definition() -> None:
    """With `first`, the definition of the first instance wins."""
    models = library(
        part("a", mmole_species("x", "Vcell", initialConcentration=1.0)),
        part("b", mmole_species("x", "Vcell", initialConcentration=2.0)),
    )
    flat = flat_model(
        composition(
            "a",
            "b",
            auto_join="first",
            mapping={"Vplasma": None, "Vcell": None, "Vother": None},
        ),
        models,
    )
    assert real(flat, "x", "initialConcentration") == 1.0


def test_kept_member_brings_its_rule_and_drops_the_others() -> None:
    """A join keeps the rule of the kept member and deletes the rules of the others."""
    first = part("a", mmole_species("x", "Vcell"))
    first.compartments.append(Compartment("Vfat", value=0.0, unit=U.liter))
    second = part("b", mmole_species("y", "Vcell"))
    second.compartments.append(
        Compartment("Vfat", value=None, unit=U.liter, constant=False)
    )
    second.rules = [AssignmentRule("Vfat", "2 litre", U.liter)]
    flat = flat_model(
        composition(
            "a",
            "b",
            joins=[{"id": "Vfat", "keep": "b"}],
            mapping={"Vplasma": None, "Vcell": None, "Vother": None, "Vfat": None},
        ),
        library(first, second),
    )
    assert not flag(flat, "Vfat", "constant")
    assert flat.element("Vfat", by="rule") is not None


def test_join_of_different_ids_moves_the_species() -> None:
    """A join of `Vcell` onto `Vother` moves the species of `Vcell` and its formulas."""
    first = part("a", mmole_species("x", "Vcell"))
    first.parameters = [Parameter("y", "Vcell * 1 mM", U.mmole, constant=False)]
    second = part("b", mmole_species("z", "Vother"))
    flat = flat_model(
        composition(
            "a",
            "b",
            joins=[
                {"id": "Vother", "members": ["a.Vcell", "b.Vother"], "keep": "b"},
                {"id": "Vcell", "members": ["b.Vcell"]},
                {"id": "Vfree", "members": ["a.Vother"]},
            ],
            mapping={"Vplasma": None, "Vcell": None, "Vother": None, "Vfree": None},
        ),
        library(first, second),
    )
    assert flat.attribute("x", "compartment") == "Vother"
    assert sbml.mathml_formula(flat.math("y", by="rule") or "") == "Vother * 1 mM"


def test_one_member_join_renames() -> None:
    """A join with one member renames the element."""
    models = library(
        part("a", mmole_species("x", "Vcell")), part("b", mmole_species("x", "Vother"))
    )
    flat = flat_model(
        composition(
            "a",
            "b",
            joins=[{"id": "x_b", "members": ["b.x"]}],
            mapping={"Vplasma": None, "Vcell": None, "Vother": None},
        ),
        models,
    )
    assert flat.attribute("x", "compartment") == "Vcell"
    assert flat.attribute("x_b", "compartment") == "Vother"


def test_join_id_of_an_unjoined_element_is_an_error() -> None:
    """A join's id which an element outside the join has collides."""
    models = library(
        part("a", mmole_species("x", "Vcell")), part("b", mmole_species("y", "Vother"))
    )
    with pytest.raises(CompositionError) as err:
        plan(composition("a", "b", joins=[{"id": "y", "members": ["a.x"]}]), models)
    assert "id-collision" in codes(err)


def test_units_of_one_id_must_agree() -> None:
    """A unit of one id has one definition."""

    class Other(templates.U):
        """The units of the models with another definition of `mM`."""

        mM = UnitDefinition("mM", "mole/liter")

    first = part("a", mmole_species("x", "Vcell"))
    second = part("b", mmole_species("y", "Vcell"))
    second.units = Model("other", units=Other).units
    with pytest.raises(CompositionError, match="'mM'"):
        build(composition("a", "b"), library=library(first, second))


def necrosis_part(sid: str, threshold: str) -> Model:
    """Get a model with a necrosis which a parameter `x` above `threshold` causes."""
    model = Model(sid, units=U, model_units=templates.model_units)
    model.compartments = [cell.vplasma(U, 0.1), cell.vcell(U, 1.5)]
    parameters, rules, rate_rules = cell.necrosis_elements(
        U, cell.above("x", threshold), name="cause", cause=sid
    )
    model.parameters = [
        Parameter("x", 0.0, U.mM, constant=False),
        Parameter(threshold, 1.0, U.mM),
        *parameters,
    ]
    model.rules = rules
    model.rate_rules = rate_rules
    return model


def test_necrosis_combines_three_causes(tmp_path: Path) -> None:
    """A cause of any of three models triggers the necrosis of the composition."""
    c = Composition.from_json(
        {
            "schema": SCHEMA,
            "id": "composed",
            "instances": [
                *({"id": f"m{k}", "model": f"m{k}"} for k in (1, 2, 3)),
                {
                    "id": "necrosis",
                    "model": "blocks.necrosis_combine",
                    "args": {"causes": ["m1", "m2", "m3"]},
                },
            ],
            "joins": [{"id": "necrosis_trigger", "keep": "necrosis"}],
            "mapping": {"Vplasma": None, "Vcell": None},
        }
    )
    models = {
        **library(*(necrosis_part(f"m{k}", f"thr{k}") for k in (1, 2, 3))),
        "blocks.necrosis_combine": LIBRARY["blocks.necrosis_combine"],
    }
    path = write_flat(build(c, library=models).flat, tmp_path / "composed.xml")
    r = simulation.load_model(path)
    assert r.value("necrosis_trigger") == 0
    for k in (1, 2, 3):
        r.reset({f"thr{other}": 1e6 for other in (1, 2, 3)})
        r.set_values({f"thr{k}": 1.0, "x": 2.0})
        assert r.value("necrosis_trigger") == 1


def test_all_cell_models_compose(tmp_path: Path) -> None:
    """The biochemical models compose with the droplets on the volume of the cell."""
    cells = ["iri.iri_liver", "spt.spt_liver"]
    instances = [{"id": "droplets", "model": "fat.droplets_liver"}]
    instances.extend({"id": m.split(".")[1], "model": m} for m in cells)
    instances.append(
        {
            "id": "necrosis",
            "model": "blocks.necrosis_combine",
            "args": {"causes": ["fat", "iri", "spt"]},
        }
    )
    c = Composition.from_json(
        {
            "schema": SCHEMA,
            "id": "all_cells",
            "instances": instances,
            "auto_join": "first",
            "joins": [
                {"id": "necrosis_trigger", "keep": "necrosis"},
            ],
            "phases": [
                {"id": "plasma", "phase_key": "plasma", "fraction": "f_voxel_ext"},
                {"id": "cell", "phase_key": "hepatocyte"},
                {"id": "lipid", "phase_key": "lipid"},
            ],
            "mapping": {
                "Vplasma": "plasma",
                "Vcell": "cell",
                "Vfat": "lipid",
            },
        }
    )
    built = build(c)
    assert not built.errors, built.errors
    path = write_flat(built.flat, tmp_path / "all_cells.xml")
    s = simulation.load_model(path).simulate(0, 10, 10)
    assert len(s) == 11


# --- phases and package compositions -----------------------------------------


def test_unmapped_and_unknown_phases_are_errors() -> None:
    """Every volume is mapped onto a phase or null, and only onto known phases."""
    models = library(part("a", mmole_species("x", "Vcell")))
    built = build(
        composition(
            "a",
            phases=[
                {"id": "plasma", "phase_key": "plasma"},
                {"id": "odd", "phase_key": "Odd"},
            ],
            mapping={"Vplasma": "plasma", "Vcell": "nowhere", "Vmissing": None},
        ),
        library=models,
    )
    assert sorted(m.code for m in built.errors) == [
        "phase-key",
        "unknown-compartment",
        "unknown-phase",
        "unmapped",
    ]
    assert {m.target for m in built.errors if m.code == "unmapped"} == {"Vother"}


@pytest.mark.parametrize("path", COMPOSITIONS, ids=lambda p: p.stem)
def test_composition_is_valid_comp(path: Path) -> None:
    """The comp document of a test composition is valid and its phases are mapped."""
    c = load(path)
    built = build(c, path.parent)
    assert not built.messages, built.messages
    doc = comp_document(plan(c))
    assert doc.check() == []
    report = sbml.validate(
        doc.to_xml(),
        options={"units_consistency": False, "modeling_practice": False},
    )
    assert not [f for f in report["findings"] if f["severity"] == "error"]
    assert len(built.comp.submodels()) == len(c.instances)
    assert set(built.comp.model_definitions()) == {
        f"{instance.id}__model" for instance in c.instances
    }


def test_comp_document_joins_equal_members() -> None:
    """A join is an element of the top model which replaces the one of every member."""
    first = part("a", mmole_species("x", "Vcell"))
    first.rules = [AssignmentRule("Vother", "2 litre", U.liter)]
    first.compartments[2] = Compartment(
        "Vother", value=None, unit=U.liter, constant=False
    )
    second = part("b", mmole_species("x", "Vcell"))
    second.rules = [AssignmentRule("Vother", "3 litre", U.liter)]
    second.compartments[2] = Compartment(
        "Vother", value=None, unit=U.liter, constant=False
    )
    doc = comp_document(
        plan(
            composition("a", "b", joins=[{"id": "Vother", "keep": "b"}]),
            library(first, second),
        )
    )
    assert [(s.id, s.model_ref) for s in doc.submodels()] == [
        ("a", "a__model"),
        ("b", "b__model"),
    ]
    for sid in ("Vother", "Vcell", "x"):
        assert doc.attribute(sid, "metaid") == f"join__{sid}"
        assert [r.submodel_ref for r in doc.replaced_elements(sid)] == ["a", "b"]
    # a member is named by its port if it has one, else by its id
    ports = {p.id_ref: p.id for p in doc.ports(model="a__model")}
    assert "Vcell" in ports
    assert [r.port_ref for r in doc.replaced_elements("Vcell")] == [ports["Vcell"]] * 2
    assert [r.id_ref for r in doc.replaced_elements("x")] == ["x", "x"]
    assert doc.attribute("x", "compartment") == "Vcell"
    # the rule of the member which is not kept is deleted, by the metaid it gets
    deletions = {s.id: [d.meta_id_ref for d in s.deletions] for s in doc.submodels()}
    assert deletions == {"a": ["a__deleted_1"], "b": []}
    rule = doc.element("Vother", by="rule", model="a__model")
    assert rule is not None
    assert rule.meta_id == "a__deleted_1"


def test_comp_document_which_cannot_be_assembled_is_an_error() -> None:
    """An edit the comp document refuses is an error of the composition."""
    models = library(part("a", mmole_species("x", "Vcell")), part("b"))
    resolved = plan(composition("a", "b"), models)
    resolved.submodels["b"] = resolved.submodels["a"]
    with pytest.raises(CompositionError, match="cannot be assembled") as err:
        comp_document(resolved)
    assert codes(err) == ["flatten"]


def test_comp_document_which_cannot_be_flattened_is_an_error() -> None:
    """A reference which does not resolve is an error of the flattening."""
    models = library(part("a", mmole_species("x", "Vcell")), part("b"))
    resolved = plan(composition("a", "b"), models)
    instances = list(resolved.submodels.values())

    unresolved = comp_document(resolved)
    unresolved.remove_element("Vother", model="b__model")
    with pytest.raises(
        CompositionError, match="no element with the id 'Vother'"
    ) as err:
        flatten(unresolved, instances)
    assert codes(err) == ["flatten"]


def test_replacement_of_another_class_is_refused_as_it_is_added() -> None:
    """A replacement of another class is no edit of the comp document.

    The comp document refuses it as it is added, so that no document with it gets
    to the flattening; the composition reports it as it assembles the document.
    """
    models = library(
        part("a", mmole_species("x", "Vcell")), part("b", mmole_species("y", "Vother"))
    )
    resolved = plan(composition("a", "b"), models)

    document = comp_document(resolved)
    with pytest.raises(ValueError, match="cannot replace the species 'y'"):
        document.add_replaced_element("Vcell", sbml.ReplacedElement("b", id_ref="y"))

    join = next(j for j in resolved.joins if j.id == "Vcell")
    assert join.keep == "a"
    join.members["b"] = "y"
    with pytest.raises(
        CompositionError, match=r"cannot be assembled.*cannot replace the species 'y'"
    ) as err:
        comp_document(resolved)
    assert codes(err) == ["flatten"]


def test_flat_model_keeps_math_and_annotations() -> None:
    """The flat model has the nested products and the annotations of its members."""
    first = part(
        "a",
        mmole_species("x", "Vcell", annotations=[(BQB.IS, "chebi/CHEBI:17234")]),
    )
    first.parameters = [
        Parameter("k", 2.0, U.dimensionless),
        Parameter("p", None, U.dimensionless, constant=False),
        Parameter("q", None, U.dimensionless, constant=False),
    ]
    first.rules = [
        AssignmentRule("p", "k * k * (k * k)", U.dimensionless),
        AssignmentRule("q", "k + k + (k + k) + (k * k) * k", U.dimensionless),
    ]
    built = build(
        composition("a", "b", mapping={"Vplasma": None, "Vcell": None, "Vother": None}),
        library=library(first, part("b")),
    )
    source = instance_document(library(first)["a"])
    flat = built.flat
    for sid in ("p", "q"):
        stated = source.math(sid, by="rule")
        assert stated is not None
        assert sbml.mathml_formula(flat.math(sid, by="rule") or "") == (
            sbml.mathml_formula(stated)
        )
    annotation = flat.annotation("x")
    assert annotation is not None
    (term,) = annotation["cv_terms"]
    assert term["resources"][0].endswith("CHEBI:17234")
    assert f'rdf:about="#{flat.attribute("x", "metaid")}"' in (
        flat.annotation_xml("x") or ""
    )
    assert (flat.history() is None) == (source.history() is None)


def test_flat_model_keeps_the_nested_expression_of_a_model() -> None:
    """The kinetic law of a model is in the flat model as its SBML states it."""
    entry = LIBRARY["pkdb.gdeobdtpa_liver"]
    stated = instance_document(entry).math("J_is_ged")
    assert stated is not None
    assert "* (Cpl_ged - Cis_ged / K_int_pls_ged)" in sbml.mathml_formula(stated)
    built = build(
        Composition.from_json(
            {
                "schema": SCHEMA,
                "id": "one",
                "instances": [{"id": "m", "model": entry.id}],
            }
        )
    )
    assert sbml.mathml_formula(built.flat.math("J_is_ged") or "") == (
        sbml.mathml_formula(stated)
    )


def test_library_models_build() -> None:
    """Every library model without arguments builds its document."""
    for entry in LIBRARY.values():
        args = {"causes": ["a", "b"]} if entry.id == "blocks.necrosis_combine" else None
        assert instance_document(entry, args).model_attribute("id"), entry.id


def test_replacement_converts_local_reference_and_round_trips() -> None:
    """A local equation in seconds still reads 120 when the top variable holds two minutes."""
    a, b = part("a"), part("b")
    a.parameters = [Parameter("minutes", 2, U.min)]
    b.parameters = [
        Parameter("seconds", 120, U.second),
        Parameter("duration", "seconds", U.second, constant=False),
    ]
    models = library(a, b)
    join = {"id": "period", "members": ["a.minutes", "b.seconds"], "keep": "a"}
    c = composition(
        "a", "b", joins=[join], mapping={"Vplasma": None, "Vcell": None, "Vother": None}
    )
    with pytest.raises(CompositionError, match="conversion factor"):
        build(c, library=models)
    data = c.to_json()
    for factor in [60, 0, -1, float("inf"), False, "1"]:
        data["joins"][0]["conversion_factors"] = {"b": factor}
        with pytest.raises(CompositionError, match=r"(?i)conversion factor"):
            build(Composition.from_json(data), library=models)
    data["joins"][0]["conversion_factors"] = {"b": 1 / 60}
    c = Composition.from_json(data)
    assert c.to_json() == data
    built = build(c, library=models)
    assert not built.errors
    ref = next(
        r for r in built.comp.replaced_elements("period") if r.submodel_ref == "b"
    )
    assert ref.conversion_factor
    assert real(built.flat, ref.conversion_factor, "value") == pytest.approx(1 / 60)
    assert flag(built.flat, ref.conversion_factor, "constant")
    assert (
        sbml.mathml_formula(built.flat.math("duration", by="rule") or "")
        == f"period / {ref.conversion_factor}"
    )


def test_replacement_rejects_different_dimensions_even_with_factor() -> None:
    a, b = part("a"), part("b")
    a.parameters = [Parameter("p", 1, U.mmole)]
    b.parameters = [Parameter("q", 1, U.second)]
    with pytest.raises(CompositionError, match="incompatible units"):
        plan(
            composition(
                "a",
                "b",
                joins=[
                    {
                        "id": "p",
                        "members": ["a.p", "b.q"],
                        "conversion_factors": {"b": 1},
                    }
                ],
            ),
            library(a, b),
        )


def test_replacement_checks_species_symbol_units() -> None:
    """Equal substance units do not imply compatible amount and concentration symbols."""
    a = part("a", mmole_species("x", "Vcell", hasOnlySubstanceUnits=True))
    b = part("b", mmole_species("y", "Vcell", hasOnlySubstanceUnits=False))
    with pytest.raises(CompositionError, match="incompatible units"):
        plan(
            composition("a", "b", joins=[{"id": "x", "members": ["a.x", "b.y"]}]),
            library(a, b),
        )
