"""The liver models of pkdb_models are imported as metabolism models.

The command line and the imported models; the translation of a body model and the
synchronization are in `test_body.py`.
"""

from pathlib import Path
from typing import Any

import numpy as np
import pytest
from sbmlsim_core import sbml

from voxstrata_models.common.document import real
from voxstrata_models.common.simulation import load_sbml
from voxstrata_models.compose.build import build, volumes
from voxstrata_models.compose.format import SCHEMA, Composition
from voxstrata_models.compose.library import LIBRARY, Kind, instance_document
from voxstrata_models.compose.matching import default_mapping, parts, suggest_mapping
from voxstrata_models.phases import TEMPLATES
from voxstrata_models.pkdb import importer
from voxstrata_models.pkdb.__main__ import default_source, main

IMPORTED = sorted(k for k in LIBRARY if k.startswith("pkdb."))
#: the compartments of the gut, which are no part of the liver
OUTSIDE = {"Vfeces", "Vlumen", "Vduodenum"}
LIVER: list[dict[str, Any]] = [
    {"id": p.id, "phase_key": p.phase_key, "name": p.name, "value": p.value}
    for p in TEMPLATES["liver"].phases
]


def ids(document: sbml.CompDocument, kind: str) -> list[str | None]:
    """Get the ids of the elements of a kind, in the order of the document."""
    return [e.id for e in document.elements() if e.kind == kind]


def test_command_line(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """The command reports a missing checkout with the exit code 2."""
    assert main(["sync", "--source", str(tmp_path), "--check"]) == 2
    assert "pkdb_models" in capsys.readouterr().err
    assert main(["list"]) == 0
    listed = capsys.readouterr().out
    assert "pkdb.icg_liver  without GU__J_bile_icg" in listed
    assert "pkdb.gdeobdtpa_liver  without GU__J_bile_ged" in listed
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
    assert "fu_lng" in LIBRARY["pkdb.levonorgestrel_liver"].description
    assert "GU__J_bile_ged" in LIBRARY["pkdb.gdeobdtpa_liver"].description
    assert {"pkdb.glucose_liver", "pkdb.limax_liver"} <= set(IMPORTED)
    for entry in entries:
        assert entry["source"].endswith(
            f"{entry['id'].removesuffix('_liver')}_body_flat.xml"
        )
        assert entry["name"].startswith("Liver of ")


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
    """An imported model has no compartment of the gut and builds as a composition."""
    standalone = instance_document(LIBRARY[model])
    assert standalone.attribute("Vplasma", "name") == "plasma"
    if standalone.element("Vcell"):
        assert standalone.attribute("Vcell", "name") == "hepatocytes"
    assert all(parts(standalone, sid) is None for sid in volumes(standalone))
    composition = Composition.from_json(
        {"schema": SCHEMA, "id": "one", "instances": [{"id": "m", "model": model}]}
    )
    built = build(composition)
    flat = built.flat
    assert not OUTSIDE & set(ids(flat, "compartment"))
    species = [sid for sid in ids(flat, "species") if sid]
    assert not [sid for sid in species if sid.endswith(("_feces", "_lumen"))]
    # the composition maps no compartment onto a phase, which is its only finding
    assert {m.code for m in built.messages} <= {"unmapped"}
    # the model simulates
    point = load_sbml(flat.to_xml())
    states = [f"[{sid}]" for sid in species]
    assert np.isfinite(point.simulate(0, 10, 10, states).to_numpy()).all()


@pytest.mark.parametrize("model", IMPORTED)
def test_imported_liver_maps_onto_the_liver_template(model: str) -> None:
    """Every volume of a library liver maps onto a phase, whose fraction sizes it."""
    data = {
        "schema": SCHEMA,
        "id": "voxel",
        "instances": [{"id": "m", "model": model}],
        "phases": LIVER,
    }
    draft = Composition.from_json(data)
    known = {p["id"]: p for p in LIVER}
    source = build(draft).flat
    suggested = suggest_mapping(draft, source, known)
    assert default_mapping(draft, source, known) == suggested
    built = build(Composition.from_json(data | {"mapping": suggested}))
    assert built.messages == []
    flat = built.flat
    assert set(suggested) == set(volumes(flat))
    fractions = {p["id"]: p["value"] for p in LIVER}
    expected = {
        "Vplasma": "plasma",
        "Vinterstitial": "interstitial_fluid",
        "Vcell": "hepatocyte",
    }
    expected |= {"Verythrocytes": "erythrocyte", "Vbile": "bile"}
    for sid, phase in suggested.items():
        if sid in expected:
            assert phase == expected[sid]
            assert real(flat, sid, "size") == pytest.approx(fractions[phase])
        elif sid.startswith("Vplasma_"):
            # the plasma concentrations of a substance in the capacity of its
            # blood, which follows the plasma and is not sized
            assert phase == "plasma"
            assert flat.attribute(sid, "size") is None
        elif sid == "Vtissue" and "Vcell" in suggested:
            assert phase == ["Vcell", "Vinterstitial"]
        elif sid == "Vtissue":
            # the merged tissue stands for the cells
            assert phase == "hepatocyte"
            assert real(flat, sid, "size") == pytest.approx(fractions[phase])
        elif sid in ("Vcyto", "Vmito"):
            # the cytosol and the mitochondria subdivide the cells, which they
            # follow, and are not sized
            assert (model, phase) == ("pkdb.glucose_liver", "hepatocyte")
            assert flat.attribute(sid, "size") is None
        else:
            # the flow limited organ follows the liver volume and is not sized
            assert (sid, phase) == ("Vorgan", "hepatocyte")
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
