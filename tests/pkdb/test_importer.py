"""The liver models of pkdb_models are imported as metabolism models."""

import json
from pathlib import Path

import libsbml
import pytest

from voxstrata_models.compose.build import build
from voxstrata_models.compose.format import SCHEMA, Composition
from voxstrata_models.compose.library import LIBRARY, Kind
from voxstrata_models.pkdb import importer
from voxstrata_models.pkdb.__main__ import default_source, main

IMPORTED = sorted(k for k in LIBRARY if k.startswith("pkdb."))
PATTERN_DIRECTORY = Path("pkdb_models/models/drug/models/output/models")


def liver(
    model_id: str = "drug_liver",
    feces: bool = True,
    rule: str | None = None,
    direct: bool = False,
) -> libsbml.SBMLDocument:
    """Get a liver model: import, export into the bile, from there to feces and lumen.

    With `direct` the metabolite leaves the cell into the feces without the bile.
    """
    document = libsbml.SBMLDocument(3, 2)
    document.enablePackage(libsbml.CompExtension.getXmlnsL3V1V1(), "comp", True)
    document.setPackageRequired("comp", True)
    model = document.createModel()
    model.setId(model_id)
    model.setName("Model of the drug in the liver.")
    compartments = ["Vext", "Vli", "Vbi", *(["Vfeces", "Vlumen"] if feces else [])]
    for sid in compartments:
        compartment = model.createCompartment()
        compartment.setId(sid)
        compartment.setSize(1.0)
        compartment.setConstant(True)
    area = model.createUnitDefinition()
    area.setId("m2")
    unit = area.createUnit()
    unit.setKind(libsbml.UNIT_KIND_METRE)
    unit.setExponent(2.0)
    unit.setScale(0)
    unit.setMultiplier(1.0)
    for sid in importer.MEMBRANES:
        membrane = model.createCompartment()
        membrane.setId(sid)
        membrane.setUnits("m2")
        membrane.setSpatialDimensions(2)
        membrane.setSize(1.0)
        membrane.setConstant(True)
    species = {"drug_ext": "Vext", "drug": "Vli", "drug_bi": "Vbi", "met_bi": "Vbi"}
    if feces:
        species |= {"drug_lumen": "Vlumen", "met_feces": "Vfeces"}
    for sid, compartment_id in species.items():
        s = model.createSpecies()
        s.setId(sid)
        s.setCompartment(compartment_id)
        s.setInitialConcentration(0.0)
        s.setHasOnlySubstanceUnits(False)
        s.setBoundaryCondition(False)
        s.setConstant(False)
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
    for sid in sorted(parameters):
        p = model.createParameter()
        p.setId(sid)
        p.setValue(1.0)
        p.setConstant(sid not in {"f_total", "feces_total"})
    for sid, (substrate, product, formula) in reactions.items():
        reaction = model.createReaction()
        reaction.setId(sid)
        reaction.setReversible(False)
        reaction.createReactant().setSpecies(substrate)
        reaction.createProduct().setSpecies(product)
        for reference in (reaction.getReactant(0), reaction.getProduct(0)):
            reference.setStoichiometry(1.0)
            reference.setConstant(True)
        reaction.createKineticLaw().setMath(libsbml.parseL3Formula(formula))
    rules = {"f_total": rule or "f_pgp * 2"}
    if feces:
        rules["feces_total"] = "drug_lumen + met_feces"
    for variable, formula in rules.items():
        assignment = model.createAssignmentRule()
        assignment.setVariable(variable)
        assignment.setMath(libsbml.parseL3Formula(formula))
    plugin = model.getPlugin("comp")
    for sid in [*compartments, "drug_ext", *(["met_feces", "BILU_k"] if feces else [])]:
        port = plugin.createPort()
        port.setId(f"{sid}_port")
        port.setIdRef(sid)
    return document


def checkout(root: Path, *documents: libsbml.SBMLDocument) -> Path:
    """Write the models into the layout of a checkout of pkdb_models."""
    directory = root / PATTERN_DIRECTORY
    directory.mkdir(parents=True, exist_ok=True)
    for document in documents:
        path = directory / f"{document.getModel().getId()}.xml"
        libsbml.writeSBMLToFile(document, str(path))
    return root


# --- translation ---------------------------------------------------------------


def test_translation_removes_the_feces_and_what_only_they_use() -> None:
    """The feces and the lumen go with their species, reactions, parameters and ports."""
    document = liver()
    removed = importer.translate(document)
    model = document.getModel()
    assert removed.to_json() == {
        "compartments": ["Vfeces", "Vlumen"],
        "species": ["drug_lumen", "met_feces"],
        "reactions": ["BILU", "METBIFE"],
        "parameters": ["BILU_k", "feces_total"],
        "rules": ["feces_total"],
        "ports": ["BILU_k_port", "Vfeces_port", "Vlumen_port", "met_feces_port"],
    }
    assert [c.getId() for c in model.getListOfCompartments()] == [
        "Vext",
        "Vli",
        "Vbi",
        "Vbaso",
        "Vapical",
    ]
    assert [r.getId() for r in model.getListOfReactions()] == ["IM", "EXBI", "MET"]
    assert model.getParameter("f_pgp") is not None
    assert model.getRule("f_total") is not None
    document.checkConsistency()
    assert not document.getNumErrors(libsbml.LIBSBML_SEV_ERROR)


def test_translation_keeps_the_bile() -> None:
    """The bile is a phase of the model: what the cell exports into it stays in it."""
    document = liver()
    importer.translate(document)
    model = document.getModel()
    for species, reaction in (("drug_bi", "EXBI"), ("met_bi", "MET")):
        assert model.getSpecies(species).getCompartment() == "Vbi"
        assert model.getReaction(reaction).getProduct(0).getSpecies() == species
    used = {
        ref.getSpecies()
        for r in model.getListOfReactions()
        for ref in r.getListOfReactants()
    }
    assert not used & {"drug_bi", "met_bi"}


def test_excretion_without_the_bile_is_an_error() -> None:
    """A reaction from the cell into the feces would take its elimination along."""
    with pytest.raises(importer.TranslationError, match="'MET' leaves the liver"):
        importer.translate(liver(direct=True))


def test_model_without_feces_is_unchanged() -> None:
    """A model without feces is translated as it is."""
    document = liver(feces=False)
    before = libsbml.writeSBMLToString(document)
    assert importer.translate(document).to_json() == {}
    assert libsbml.writeSBMLToString(document) == before


def test_dependency_of_a_kept_element_on_the_feces_is_an_error() -> None:
    """A kept reaction which depends on the feces cannot be translated."""
    document = liver()
    law = document.getModel().getReaction("IM").getKineticLaw()
    law.setMath(libsbml.parseL3Formula("IM_k * Vli * drug_ext * met_feces"))
    with pytest.raises(importer.TranslationError, match="met_feces"):
        importer.translate(document)


def test_rule_with_the_feces_takes_its_parameter_along() -> None:
    """A parameter a rule calculates from the feces is removed with what it defines."""
    document = liver(rule="feces_total * f_pgp")
    removed = importer.translate(document)
    assert "f_total" in removed.parameters
    assert document.getModel().getParameter("f_total") is None


def test_membranes_are_required() -> None:
    """A liver model has the basolateral and the apical membrane with an area."""
    model = liver().getModel()
    importer.check_membranes(model)
    model.getCompartment("Vapical").unsetSize()
    with pytest.raises(importer.TranslationError, match="Vapical"):
        importer.check_membranes(model)
    model.removeCompartment("Vbaso")
    with pytest.raises(importer.TranslationError, match="Vbaso"):
        importer.check_membranes(model)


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
    imported = libsbml.readSBMLFromFile(str(target / "a_liver.xml")).getModel()
    assert imported.getCompartment("Vfeces") is None
    assert imported.getCompartment("Vlumen") is None

    again = importer.synchronize(source, target)
    assert (again.changed, again.unchanged) == (False, ["a_liver", "b_liver"])

    directory = source / PATTERN_DIRECTORY
    (directory / "b_liver.xml").unlink()
    changed = liver("a_liver")
    changed.getModel().getParameter("IM_k").setValue(2.0)
    libsbml.writeSBMLToFile(changed, str(directory / "a_liver.xml"))
    checkout(source, liver("c_liver", feces=False))
    third = importer.synchronize(source, target)
    assert (third.added, third.updated, third.removed) == (
        ["c_liver"],
        ["a_liver"],
        ["b_liver"],
    )
    assert not (target / "b_liver.xml").exists()
    model = libsbml.readSBMLFromFile(str(target / "a_liver.xml")).getModel()
    assert model.getParameter("IM_k").getValue() == 2.0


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
    law = broken.getModel().getReaction("IM").getKineticLaw()
    law.setMath(libsbml.parseL3Formula("IM_k * Vli * met_feces"))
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
    assert "pkdb.icg_liver  without ICGLI2BI" in capsys.readouterr().out


# --- the imported models -------------------------------------------------------


def test_imported_models_are_metabolism_models_of_the_library() -> None:
    """The library lists every model of the manifest, with its SBML file."""
    entries = importer.manifest()["models"]
    assert sorted(f"pkdb.{e['id']}" for e in entries) == IMPORTED
    assert len(IMPORTED) >= 40
    files = sorted(p.stem for p in importer.MODELS.glob("*.xml"))
    assert files == sorted(k.removeprefix("pkdb.") for k in IMPORTED)
    assert all(LIBRARY[k].kind is Kind.METABOLISM for k in IMPORTED)
    assert "ICGLI2BI" in LIBRARY["pkdb.icg_liver"].description


@pytest.mark.parametrize("model", IMPORTED)
def test_imported_model_has_no_feces_and_composes(model: str) -> None:
    """An imported model has neither feces nor lumen and builds as a composition."""
    composition = Composition.from_json(
        {"schema": SCHEMA, "id": "one", "instances": [{"id": "m", "model": model}]}
    )
    built = build(composition)
    flat = built.flat.getModel()
    assert not [sid for sid in importer.OUTSIDE if flat.getCompartment(sid)]
    species = [s.getId() for s in flat.getListOfSpecies()]
    assert not [sid for sid in species if sid.endswith(("_feces", "_lumen"))]
    for sid in importer.MEMBRANES:
        assert flat.getCompartment(sid).getSize() == 1.0
    # the composition maps no compartment onto a phase, which is its only finding
    assert {m.code for m in built.messages} <= {"unmapped"}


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
