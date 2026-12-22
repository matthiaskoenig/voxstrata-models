"""The liver models of pkdb_models are imported as metabolism models.

The liver submodels of the hand-written models, the synchronization and the
imported models; the liver of a body model is in `test_body.py`.
"""

import json
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from sbmlsim_core import sbml

from voxstrata_models.common.document import real
from voxstrata_models.common.simulation import load_sbml
from voxstrata_models.compose.build import build, volumes
from voxstrata_models.compose.format import SCHEMA, Composition
from voxstrata_models.compose.library import LIBRARY, Kind
from voxstrata_models.compose.matching import suggest_mapping
from voxstrata_models.phases import TEMPLATES
from voxstrata_models.pkdb import importer
from voxstrata_models.pkdb.__main__ import default_source, main

IMPORTED = sorted(k for k in LIBRARY if k.startswith("pkdb."))
#: the imported livers of the PBPK library, taken out of a body model
BODIES = sorted(
    f"pkdb.{entry['id']}"
    for entry in importer.manifest()["models"]
    if entry["layout"] == importer.Layout.BODY
)
LIVER: list[dict[str, Any]] = [
    {"id": p.id, "phase_key": p.phase_key, "name": p.name, "value": p.value}
    for p in TEMPLATES["liver"].phases
]
PATTERN_DIRECTORY = Path("pkdb_models/models/drug/models/output/models")


def liver(
    model_id: str = "drug_liver",
    feces: bool = True,
    rule: str | None = None,
    direct: bool = False,
) -> sbml.CompDocument:
    """Get a liver model: import, export into the bile, from there to feces and lumen.

    With `direct` the metabolite leaves the cell into the feces without the bile.
    """
    compartments = ["Vext", "Vli", "Vbi", *(["Vfeces", "Vlumen"] if feces else [])]
    species = {"drug_ext": "Vext", "drug": "Vli", "drug_bi": "Vbi", "met_bi": "Vbi"}
    if feces:
        species |= {"drug_lumen": "Vlumen", "met_feces": "Vfeces"}
    reactions = {
        "IM": ("drug_ext", "drug", "IM_k * Vli * drug_ext"),
        "EXBI": ("drug", "drug_bi", "f_pgp * EXBI_k * Vli * drug"),
        "MET": ("drug", "met_bi", "f_cyp * MET_k * Vli * drug"),
    }
    if feces:
        reactions |= {
            "BILU": ("drug_bi", "drug_lumen", "BILU_k * Vbi * drug_bi"),
            "METBIFE": ("met_bi", "met_feces", "MET"),
        }
    if direct:
        reactions["MET"] = ("drug", "met_feces", "f_cyp * MET_k * Vli * drug")
    parameters = {"IM_k", "EXBI_k", "MET_k", "f_cyp", "f_pgp", "f_total"}
    if feces:
        parameters |= {"BILU_k", "feces_total"}
    rules = {"f_total": rule or "f_pgp * 2"}
    if feces:
        rules["feces_total"] = "drug_lumen + met_feces"
    document = sbml.CompDocument(
        sbml.build(
            {
                "id": model_id,
                "name": "Model of the drug in the liver.",
                "version": 2,
                "units": [{"id": "m2", "expression": "m^2"}],
                "compartments": [
                    *({"id": sid, "size": 1.0} for sid in compartments),
                    *(
                        {
                            "id": sid,
                            "size": 1.0,
                            "units": "m2",
                            "spatial_dimensions": 2.0,
                        }
                        for sid in importer.MEMBRANES
                    ),
                ],
                "species": [
                    {
                        "id": sid,
                        "compartment": compartment,
                        "initial_concentration": 0.0,
                    }
                    for sid, compartment in species.items()
                ],
                "parameters": [
                    {
                        "id": sid,
                        "value": 1.0,
                        "constant": sid not in {"f_total", "feces_total"},
                    }
                    for sid in sorted(parameters)
                ],
                "rules": [
                    {"kind": "assignment", "variable": variable, "math": formula}
                    for variable, formula in rules.items()
                ],
                "reactions": [
                    {
                        "id": sid,
                        "reversible": False,
                        "equation": f"{substrate} -> {product}",
                        "math": formula,
                    }
                    for sid, (substrate, product, formula) in reactions.items()
                ],
            }
        )
    )
    for sid in [*compartments, "drug_ext", *(["met_feces", "BILU_k"] if feces else [])]:
        document.add_port(sbml.Port(f"{sid}_port", id_ref=sid))
    return document


def checkout(root: Path, *documents: sbml.CompDocument) -> Path:
    """Write the models into the layout of a checkout of pkdb_models."""
    directory = root / PATTERN_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)
    for document in documents:
        path = directory / f"{document.model_attribute('id')}.xml"
        path.write_text(document.to_xml(), encoding="utf-8")
    return root


def ids(document: sbml.CompDocument, kind: str) -> list[str | None]:
    """Get the ids of the elements of a kind, in the order of the document."""
    return [e.id for e in document.elements() if e.kind == kind]


def set_law(document: sbml.CompDocument, reaction: str, formula: str) -> None:
    """Set the kinetic law of a reaction from a formula."""
    symbols = [e.id for e in document.elements() if e.id is not None]
    document.set_math(reaction, sbml.formula_mathml(formula, symbols=symbols))


# --- translation ---------------------------------------------------------------


def test_translation_removes_the_feces_and_what_only_they_use() -> None:
    """The feces and the lumen go with their species, reactions, parameters and ports."""
    document = liver()
    removed = importer.translate(document)
    assert removed.to_json() == {
        "compartments": ["Vfeces", "Vlumen"],
        "species": ["drug_lumen", "met_feces"],
        "reactions": ["BILU", "METBIFE"],
        "parameters": ["BILU_k", "feces_total"],
        "rules": ["feces_total"],
        "ports": ["BILU_k_port", "Vfeces_port", "Vlumen_port", "met_feces_port"],
    }
    assert ids(document, "compartment") == ["Vext", "Vli", "Vbi", "Vbaso", "Vapical"]
    assert ids(document, "reaction") == ["IM", "EXBI", "MET"]
    assert document.element("f_pgp") is not None
    assert document.element("f_total", by="rule") is not None
    assert document.check() == []
    report = sbml.validate(document.to_xml(), options={"units_consistency": False})
    assert [f for f in report["findings"] if f["severity"] == "error"] == []


def test_translation_keeps_the_bile() -> None:
    """The bile is a phase of the model: what the cell exports into it stays in it."""
    document = liver()
    importer.translate(document)
    used: set[str] = set()
    for species, reaction in (("drug_bi", "EXBI"), ("met_bi", "MET")):
        assert document.attribute(species, "compartment") == "Vbi"
        participants = document.participants(reaction)
        assert [p.species for p in participants if p.role == "product"] == [species]
    for reaction in ids(document, "reaction"):
        assert reaction is not None
        used |= {
            p.species for p in document.participants(reaction) if p.role == "reactant"
        }
    assert not used & {"drug_bi", "met_bi"}


def test_excretion_without_the_bile_is_an_error() -> None:
    """A reaction from the cell into the feces would take its elimination along."""
    document = liver(direct=True)
    before = document.to_xml()
    with pytest.raises(importer.TranslationError, match="'MET' leaves the liver"):
        importer.translate(document)
    assert document.to_xml() == before


def test_model_without_feces_is_unchanged() -> None:
    """A model without feces is translated as it is."""
    document = liver(feces=False)
    before = document.to_xml()
    assert importer.translate(document).to_json() == {}
    assert document.to_xml() == before


def test_dependency_of_a_kept_element_on_the_feces_is_an_error() -> None:
    """A kept reaction which depends on the feces cannot be translated."""
    document = liver()
    set_law(document, "IM", "IM_k * Vli * drug_ext * met_feces")
    before = document.to_xml()
    with pytest.raises(
        importer.TranslationError,
        match=r"what stays of the model depends on the removed.*met_feces",
    ):
        importer.translate(document)
    assert document.to_xml() == before


def test_rule_with_the_feces_takes_its_parameter_along() -> None:
    """A parameter a rule calculates from the feces is removed with what it defines."""
    document = liver(rule="feces_total * f_pgp")
    removed = importer.translate(document)
    assert "f_total" in removed.parameters
    assert document.element("f_total") is None


def test_membranes_are_required() -> None:
    """A liver model has the basolateral and the apical membrane with an area."""
    document = liver()
    importer.check_membranes(document)
    document.set_attribute("Vapical", "size", None)
    with pytest.raises(importer.TranslationError, match="Vapical"):
        importer.check_membranes(document)
    document.remove_element("Vbaso")
    with pytest.raises(importer.TranslationError, match="Vbaso"):
        importer.check_membranes(document)


def test_file_which_is_no_sbml_is_an_error(tmp_path: Path) -> None:
    """A file which is no SBML model fails its model and no other."""
    source = checkout(tmp_path / "pkdb_models", liver("a_liver"))
    (source / PATTERN_DIRECTORY / "b_liver.xml").write_text("<html/>")
    result = importer.synchronize(source, tmp_path / "models")
    assert result.added == ["a_liver"]
    assert "no valid SBML model" in result.failed["b_liver"]


# --- synchronization -----------------------------------------------------------


def test_synchronization_adds_updates_and_removes(tmp_path: Path) -> None:
    """The imported models follow the checkout, and a second run changes nothing."""
    source = checkout(tmp_path / "pkdb_models", liver("a_liver"), liver("b_liver"))
    target = tmp_path / "models"
    first = importer.synchronize(source, target)
    assert (first.added, first.changed) == (["a_liver", "b_liver"], True)
    content = json.loads((target / "manifest.json").read_text())
    assert content["format"] == importer.FORMAT
    assert [e["id"] for e in content["models"]] == ["a_liver", "b_liver"]
    assert content["models"][0]["removed"]["reactions"] == ["BILU", "METBIFE"]
    imported = sbml.CompDocument((target / "a_liver.xml").read_text())
    assert imported.element("Vfeces") is None
    assert imported.element("Vlumen") is None

    again = importer.synchronize(source, target)
    assert (again.changed, again.unchanged) == (False, ["a_liver", "b_liver"])

    directory = source / PATTERN_DIRECTORY
    (directory / "b_liver.xml").unlink()
    changed = liver("a_liver")
    changed.set_attribute("IM_k", "value", "2")
    checkout(source, changed)
    checkout(source, liver("c_liver", feces=False))
    third = importer.synchronize(source, target)
    assert (third.added, third.updated, third.removed) == (
        ["c_liver"],
        ["a_liver"],
        ["b_liver"],
    )
    assert not (target / "b_liver.xml").exists()
    updated = sbml.CompDocument((target / "a_liver.xml").read_text())
    assert updated.attribute("IM_k", "value") == "2"


def test_check_writes_nothing(tmp_path: Path) -> None:
    """A check reports the changes and leaves the imported models as they are."""
    source = checkout(tmp_path / "pkdb_models", liver("a_liver"))
    target = tmp_path / "models"
    result = importer.synchronize(source, target, check=True)
    assert result.added == ["a_liver"]
    assert not target.exists()


def test_selected_models_leave_the_others(tmp_path: Path) -> None:
    """A synchronization of some models neither changes nor removes the others."""
    source = checkout(tmp_path / "pkdb_models", liver("a_liver"), liver("b_liver"))
    target = tmp_path / "models"
    importer.synchronize(source, target)
    (source / PATTERN_DIRECTORY / "b_liver.xml").unlink()
    result = importer.synchronize(source, target, only=["a_liver"])
    assert not result.changed
    assert (target / "b_liver.xml").exists()
    with pytest.raises(KeyError, match="x_liver"):
        importer.synchronize(source, target, only=["x_liver"])


def test_model_which_does_not_translate_keeps_its_import(tmp_path: Path) -> None:
    """A model which fails is reported, its imported version stays."""
    source = checkout(tmp_path / "pkdb_models", liver("a_liver"))
    target = tmp_path / "models"
    importer.synchronize(source, target)
    before = (target / "a_liver.xml").read_text()
    broken = liver("a_liver")
    set_law(broken, "IM", "IM_k * Vli * met_feces")
    checkout(source, broken)
    result = importer.synchronize(source, target)
    assert list(result.failed) == ["a_liver"]
    assert not result.changed
    assert (target / "a_liver.xml").read_text() == before


def test_zonated_livers_and_other_directories_are_no_source(tmp_path: Path) -> None:
    """Only the liver models of a single cell are imported."""
    source = checkout(
        tmp_path / "pkdb_models", liver("a_liver"), liver("a_liver_zonated__10")
    )
    assert [s.id for s in importer.sources(source)] == ["a_liver"]
    with pytest.raises(FileNotFoundError, match="pkdb_models"):
        importer.sources(tmp_path / "nothing")


def test_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The command reports a missing checkout with the exit code 2."""
    assert main(["sync", "--source", str(tmp_path), "--check"]) == 2
    assert "pkdb_models" in capsys.readouterr().err
    assert main(["list"]) == 0
    listed = capsys.readouterr().out
    assert "pkdb.icg_liver  without GU__J_bile_icg" in listed
    assert "pkdb.gdeobdtpa_liver  without GEDBIEX" in listed
    assert "excluded inulin_liver: the liver has neither a metabolism" in listed


# --- the imported models -------------------------------------------------------


def test_imported_models_are_metabolism_models_of_the_library() -> None:
    """The library lists every model of the manifest, with its SBML file."""
    entries = importer.manifest()["models"]
    assert sorted(f"pkdb.{e['id']}" for e in entries) == IMPORTED
    assert len(IMPORTED) >= 40
    files = sorted(p.stem for p in importer.MODELS.glob("*.xml"))
    assert files == sorted(k.removeprefix("pkdb.") for k in IMPORTED)
    assert all(LIBRARY[k].kind is Kind.METABOLISM for k in IMPORTED)
    description = LIBRARY["pkdb.icg_liver"].description
    assert "GU__J_bile_icg" in description
    assert "Without the blood flow" in description
    assert "fu_lng" in LIBRARY["pkdb.ethinylestradiol_liver"].description
    assert "GEDBIEX" in LIBRARY["pkdb.gdeobdtpa_liver"].description
    assert len(BODIES) >= 39
    assert set(IMPORTED) - set(BODIES) == {
        "pkdb.gdeobdtpa_liver",
        "pkdb.glucose_liver",
        "pkdb.limax_liver",
    }


def test_models_without_a_liver_to_import_are_listed() -> None:
    """A model which is not imported is in the manifest with its reason."""
    content = importer.manifest()
    assert content["format"] == importer.FORMAT
    excluded = {entry["id"]: entry for entry in content["excluded"]}
    assert excluded.keys().isdisjoint(k.removeprefix("pkdb.") for k in IMPORTED)
    assert set(excluded) >= {"hctz_liver", "inulin_liver"}
    for entry in excluded.values():
        assert entry["source"].endswith("_body_flat.xml")
        assert "neither a metabolism nor a transport" in entry["reason"]


@pytest.mark.parametrize("model", IMPORTED)
def test_imported_model_has_no_feces_and_composes(model: str) -> None:
    """An imported model has neither feces nor lumen and builds as a composition."""
    composition = Composition.from_json(
        {"schema": SCHEMA, "id": "one", "instances": [{"id": "m", "model": model}]}
    )
    built = build(composition)
    flat = built.flat
    assert not set(importer.OUTSIDE) & set(ids(flat, "compartment"))
    species = [sid for sid in ids(flat, "species") if sid]
    assert not [sid for sid in species if sid.endswith(("_feces", "_lumen"))]
    if model not in BODIES:
        for sid in importer.MEMBRANES:
            assert real(flat, sid, "size") == 1.0
    # the composition maps no compartment onto a phase, which is its only finding
    assert {m.code for m in built.messages} <= {"unmapped"}
    # the model simulates
    point = load_sbml(flat.to_xml())
    states = [f"[{sid}]" for sid in species]
    assert np.isfinite(point.simulate(0, 10, 10, states).to_numpy()).all()


@pytest.mark.parametrize("model", BODIES)
def test_imported_liver_of_a_body_maps_onto_the_liver_template(model: str) -> None:
    """Every volume of a library liver maps onto a phase, whose fraction sizes it."""
    data = {
        "schema": SCHEMA,
        "id": "voxel",
        "instances": [{"id": "m", "model": model}],
        "phases": LIVER,
    }
    draft = Composition.from_json(data)
    known = {p["id"]: p for p in LIVER}
    suggested = suggest_mapping(draft, build(draft).flat, known)
    built = build(Composition.from_json(data | {"mapping": suggested}))
    assert built.messages == []
    flat = built.flat
    assert set(suggested) == set(volumes(flat))
    fractions = {p["id"]: p["value"] for p in LIVER}
    expected = {"Vpl": "plasma", "Vis": "interstitial_fluid", "Vic": "hepatocyte"}
    expected |= {"Vbc": "erythrocyte", "Vbile": "bile"}
    for sid, phase in suggested.items():
        if sid in expected:
            assert phase == expected[sid]
            assert real(flat, sid, "size") == pytest.approx(fractions[phase])
        elif sid.startswith("Vpl_"):
            # the plasma concentrations of a substance in the capacity of its
            # blood, which follows the plasma and is not sized
            assert phase == "plasma"
            assert flat.attribute(sid, "size") is None
        elif sid == "Vti" and "Vic" in suggested:
            assert phase == ["Vic", "Vis"]
        elif sid == "Vti":
            # the merged tissue stands for the cells
            assert phase == "hepatocyte"
            assert real(flat, sid, "size") == pytest.approx(fractions[phase])
        else:
            # the flow limited organ follows the liver volume and is not sized
            assert (sid, phase) == ("Vor", "hepatocyte")
            assert flat.attribute(sid, "size") is None
    assert real(flat, "Vvoxel", "size") == 1.0

    # the concentrations do not depend on the size of the voxel
    species = [sid for sid in ids(flat, "species") if sid]
    runs = []
    for voxel in (1.0, 8.0):
        point = load_sbml(
            flat.to_xml(), absolute_tolerance=1e-22, relative_tolerance=1e-11
        )
        point.reset({"Vvoxel": voxel})
        point.set_values(
            {f"[{sid}]": 0.1 for sid in species if sid.startswith(("Cpl_", "Cor_"))}
        )
        runs.append(point.simulate(0, 60, 12, [f"[{s}]" for s in species]).to_numpy())
    assert np.isfinite(runs[0]).all()
    assert np.abs(runs[0][-1] - runs[0][0]).max() > 1e-6
    assert runs[1] == pytest.approx(runs[0], rel=1e-6, abs=1e-15)


def test_imported_models_are_what_the_importer_writes() -> None:
    """The tracked models are in line with the checkout of pkdb_models at their commit."""
    source = default_source()
    if not source.exists():
        pytest.skip(f"no checkout of pkdb_models at '{source}'")
    if importer.revision(source) != importer.manifest()["revision"]:
        pytest.skip("the checkout of pkdb_models is at another commit")
    result = importer.synchronize(source, check=True)
    assert not result.failed
    assert not result.changed
