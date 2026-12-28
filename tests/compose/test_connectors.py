"""Connector round trips using the actual SBML comp interfaces from sbmlutils."""

import json
from dataclasses import replace
from pathlib import Path

import pytest
import sbmlutils
from sbmlsim_core import sbml

from voxstrata_models.compose import (
    Composition,
    CompositionError,
    Kind,
    LibraryModel,
    build,
)
from voxstrata_models.compose.format import Instance, Join
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import (
    SPT,
    Geometry,
    example,
    injury_example,
    study_files,
)

FIXTURES = Path(sbmlutils.__file__).parent / "resources/models/comp"


@pytest.mark.parametrize(("drug", "count"), [("spt", 4), ("icg", 6), ("dex", 4)])
def test_existing_liver_replacements(drug: str, count: int) -> None:
    """Rebuild the liver boundary of a shipped hierarchy, including L3V1 sources."""
    body = sbml.CompDocument((FIXTURES / f"{drug}_body.xml").read_bytes())
    ref = next(s.model_ref for s in body.submodels() if s.id == "LI")
    path = FIXTURES / next(
        m.source for m in body.external_model_definitions() if m.id == ref
    )
    entry = LibraryModel("source.liver", Kind.METABOLISM, "Liver", "", path)
    source = sbml.CompDocument(path.read_bytes())
    ports = {p.id: p.id_ref for p in source.ports()}
    expected = {
        e.id: r.port_ref
        for e in body.elements()
        if e.id and e.kind in ("species", "compartment")
        for r in body.replaced_elements(e.id)
        if r.submodel_ref == "LI" and r.port_ref
    }
    assert len(expected) == count
    c = Composition(
        "boundary",
        (Instance("LI", entry.id, prefix="LI"),),
        joins=tuple(
            Join(key, (f"LI.{ports[port]}",)) for key, port in expected.items()
        ),
        mapping={key: None for key in expected if key.startswith("V")},
    )
    built = build(c, library={entry.id: entry})
    assert not built.errors
    assert {
        key: built.comp.replaced_elements(key)[0].port_ref for key in expected
    } == expected
    assert all(built.flat.element(key) is not None for key in expected)
    assert not built.comp.check()


def test_connectors_round_trip_and_export(tmp_path: Path) -> None:
    original = example(Geometry.CHANNEL)
    model = replace(
        original,
        instances=(
            Instance(
                "cell",
                SPT,
                ports={"export_S": "S", "detox": "TDETOX"},
                deletions=("port:detox", "rule:necrosis"),
            ),
        ),
        joins=(Join("substrate", ("cell.S",), "cell", "replacedBy"),),
        ports={"substrate_out": "substrate", "product_out": "cell.P"},
    )
    assert Composition.from_json(model.to_json()) == model
    result = Service(tmp_path).composition_export({"composition": model.to_json()})
    comp = sbml.CompDocument(result["comp"])
    flat = sbml.CompDocument(result["flat"])
    assert not comp.check()
    replacement = comp.replaced_by("substrate")
    assert replacement and replacement.port_ref == "export_S"
    assert {p.id: p.id_ref for p in comp.ports()} == {
        "substrate_out": "substrate",
        "product_out": "cell",
    }
    nested = next(p for p in comp.ports() if p.id == "product_out").sbase_ref
    assert nested and nested.id_ref == "P"
    assert len(comp.submodels()[0].deletions) == 2
    assert flat.element("substrate") and not flat.element("S")
    assert not flat.element("TDETOX")
    assert not flat.element("necrosis", by="rule")
    assert build(original).flat.element("TDETOX")


def test_private_submodels_shared_top_compartment() -> None:
    c = Composition(
        "pair",
        (
            Instance("first", SPT, prefix="left"),
            Instance("second", SPT, prefix="right"),
        ),
        joins=(
            Join(
                "blood",
                ("first.Vplasma", "second.Vplasma"),
                "second",
                "replacedElement",
            ),
        ),
        mapping={"blood": None, "left__Vcell": None, "right__Vcell": None},
    )
    built = build(c)
    assert not built.errors
    assert len(built.comp.replaced_elements("blood")) == 2
    assert built.comp.replaced_by("blood") is None
    for side in ["left", "right"]:
        assert built.flat.attribute(side + "__S_ext", "compartment") == "blood"
        assert built.flat.attribute(side + "__S", "compartment") == side + "__Vcell"
        assert built.flat.element(side + "__necrosis", by="rule")
        assert built.flat.element(side + "__SIM")
    assert built.flat.attribute("left__S", "substanceUnits") == "mmole"
    assert not built.flat.element("S")


def test_native_connected_namespaces() -> None:
    c = injury_example()
    c = replace(
        c,
        instances=(replace(c.instances[0], prefix="zone"), c.instances[1]),
        joins=tuple(
            Join(s, (f"{c.instances[0].id}.{s}", f"tumor_cells.{s}"), c.instances[0].id)
            for s in ("necrosis_k", "necrosis_trigger")
        ),
        mapping={"zone__Vcell": "hepatocyte", "zone__Vplasma": "plasma"},
        phases=(
            c.phases[0],
            replace(
                c.phases[1], states={"necrotic": "zone__necrosis", "tumor": "tumor"}
            ),
        ),
        fields=(replace(c.fields[0], targets=("zone__T_threshold",)),),
    )
    study = json.loads(study_files(Geometry.CHANNEL, c)["study.json"])
    assert study["cells"]["volumes"]["cells"] == "zone__Vcell"
    assert study["cells"]["species"][0]["species"] == "zone__S_ext"
    assert study["cells"]["parameters"][0]["id"] == "zone__T_threshold"


@pytest.mark.parametrize(
    "patch",
    [
        {"ports": {"bad": "missing"}},
        {"deletions": ["port:Vcell_port"]},
        {"deletions": ["missing"]},
        {"deletions": ["initial:missing"]},
        {"prefix": "7bad"},
    ],
)
def test_bad_connectors_cannot_export(tmp_path: Path, patch: dict) -> None:
    c = example(Geometry.CHANNEL).to_json()
    c["instances"][0].update(patch)
    result = Service(tmp_path).handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "composition.export",
            "params": {"composition": c},
        }
    )
    assert result and "error" in result


def test_top_port_cannot_expose_deleted_reaction() -> None:
    c = example(Geometry.CHANNEL)
    model = replace(
        c,
        instances=(replace(c.instances[0], deletions=("TDETOX",)),),
        ports={"detox": f"{c.instances[0].id}.TDETOX"},
    )
    with pytest.raises(CompositionError, match="exposes deleted target"):
        build(model)


def test_duplicate_namespace() -> None:
    with pytest.raises(CompositionError, match="unique"):
        build(
            Composition(
                "test",
                (Instance("a", SPT, prefix="copy"), Instance("b", SPT, prefix="copy")),
            )
        )
