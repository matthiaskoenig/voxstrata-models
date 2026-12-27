"""PBPK organ partition, reconnection and spatial blood paths."""

import base64
import io
import json
import zipfile
from pathlib import Path

import numpy as np
import pytest
from sbmlsim_core import sbml

from voxstrata_models.common.document import ids
from voxstrata_models.common.simulation import load_sbml
from voxstrata_models.compose.format import SCHEMA, Composition, CompositionError
from voxstrata_models.compose.service import RpcError, Service
from voxstrata_models.liver.adaptation import voxel_composition
from voxstrata_models.pkdb import importer
from voxstrata_models.pkdb.system import sources, split


@pytest.fixture
def source(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Small closed circulation with shunting, urine and two independent inlets."""
    monkeypatch.setenv("PKDB_MODELS", str(tmp_path))
    path = tmp_path / "pkdb_models/models/drug/models/output/models/drug_body_flat.xml"
    path.parent.mkdir(parents=True)
    reactions = {
        "LI__J_in_ar_pl_icg": ("Car_icg", "LI__Cpl_icg", "Qha * Car_icg"),
        "LI__J_in_po_pl_icg": ("Cpo_icg", "LI__Cpl_icg", "Qpo * Cpo_icg"),
        "LI__J_shunt_ar_pl_icg": ("Car_icg", "Cve_icg", "0.05 * Car_icg"),
        "LI__J_out_pl_icg": ("LI__Cpl_icg", "Cve_icg", "Qh * Cout_li_icg"),
        "KI__J_in_ar_pl_icg": ("Car_icg", "KI__Cpl_icg", "Qki * Car_icg"),
        "KI__J_out_pl_icg": ("KI__Cpl_icg", "Cve_icg", "Qki * KI__Cpl_icg"),
        "LI__ICGBIL": ("LI__Cpl_icg", "Cbile_icg", "0.1 * LI__Cpl_icg"),
        "GU__J_bile_icg": (
            "Cbile_icg",
            "GU__Clumen_du_icg",
            "k_bile * Vbile * Cbile_icg",
        ),
        "KI__J_gfr_icg": ("KI__Cpl_icg", "Aurine_icg", "0.1 * KI__Cpl_icg"),
    }
    species = {
        "Car_icg": "Var",
        "Cpo_icg": "Vpo",
        "Cve_icg": "Vve",
        "LI__Cpl_icg": "LI__Vplasma",
        "KI__Cpl_icg": "KI__Vplasma",
        "Aurine_icg": "Vurine",
        "Cbile_icg": "Vbile",
        "GU__Clumen_du_icg": "GU__Vlumen_du",
    }
    text = sbml.build(
        {
            "id": "drug_body",
            "version": 2,
            "units": [
                {"id": "l_per_min", "expression": "l/min"},
                {"id": "min", "expression": "min"},
            ],
            "compartments": [
                {"id": v, "units": "litre", "size": 1.0} for v in species.values()
            ],
            "species": [
                {
                    "id": sid,
                    "compartment": c,
                    "initial_concentration": float(sid in ("Car_icg", "Cpo_icg")),
                }
                for sid, c in species.items()
            ],
            "parameters": [
                {"id": k, "value": v, "constant": True}
                for k, v in {
                    "Qha": 0.2,
                    "Qpo": 0.8,
                    "Qh": 1,
                    "Qki": 0.4,
                    "k_bile": 0.2,
                    "FED": 0.0,
                }.items()
            ]
            + [{"id": s, "constant": False} for s in ("Cout_li_icg", "Rurine_icg")],
            "rules": [
                {
                    "kind": "assignment",
                    "variable": "Cout_li_icg",
                    "math": "LI__Cpl_icg",
                },
                {
                    "kind": "assignment",
                    "variable": "Rurine_icg",
                    "math": "KI__J_gfr_icg",
                },
            ],
            "reactions": [
                {"id": s, "equation": f"{a} -> {b}", "math": rate, "reversible": False}
                for s, (a, b, rate) in reactions.items()
            ],
        }
    )
    doc = sbml.CompDocument(text)
    doc.set_model_attribute("timeUnits", "min")
    path.write_text(doc.to_xml())
    return path


def test_osp_body_source(source: Path, tmp_path: Path) -> None:
    """A converted OSP body is available for the same organ partition."""
    package = tmp_path / "pkdb_models/osp/digoxin"
    path = package / "models/digoxin_body_flat.xml"
    path.parent.mkdir(parents=True)
    (package / "study.json").write_text("{}")
    path.write_bytes(source.read_bytes())
    assert sources(tmp_path) == {"drug": source, "digoxin": path}
    assert set(split(path).plan.documents) == {"body", "liver", "kidney"}


def test_reassembly(source: Path, tmp_path: Path) -> None:
    """Each rate occurs once and a changing arterial signal drives both organs."""
    assert sources(tmp_path) == {"drug": source}
    system = split(source)
    parts = system.plan.documents
    assert ids(parts["body"], "reaction") == ["LI__J_shunt_ar_pl_icg", "GU__J_bile_icg"]
    assert "KI__J_gfr_icg" in ids(parts["kidney"], "reaction")
    assert "LI__Cpl_icg" not in ids(parts["body"], "species")
    assert parts["liver"].attribute("Car_icg", "boundaryCondition") == "true"
    for name, doc in parts.items():
        importer._check(doc, name)
    files = system.files()
    assert len(sbml.CompDocument(files["system.xml"]).submodels()) == 3
    keys = [
        "[Car_icg]",
        "[LI__Cpl_icg]",
        "[KI__Cpl_icg]",
        "[Cve_icg]",
        "Rurine_icg",
        "Cbile_icg",
        "GU__Clumen_du_icg",
    ]
    original, flat = [
        load_sbml(text).simulate(0, 4, 20, keys)
        for text in (source.read_text(), files["flat.xml"])
    ]
    np.testing.assert_allclose(original, flat, atol=1e-10)
    assert flat.iloc[-1, 3] > 0


@pytest.mark.parametrize(
    ("geometry", "width", "steps"), [("lobulus", 6, 3), ("sinusoid", 1, 7)]
)
def test_paths(source: Path, geometry: str, width: int, steps: int) -> None:
    """Paths conserve both source volume and amount over time."""
    system = split(source, geometry, "capillary")
    flat = system.files()["flat.xml"]
    initial = importer.initial_values(flat, "paths")
    assert initial["LI__Vplasma_terminal"] + steps * width * initial[
        "LI__Vplasma_transit"
    ] == pytest.approx(1)
    assert initial["KI__Vplasma_terminal"] + 7 * initial[
        "KI__Vplasma_transit"
    ] == pytest.approx(1)
    states = ids(sbml.CompDocument(flat), "species")
    assert len(states) == 8 + steps * width + 7
    trace = load_sbml(flat).simulate(0, 5, 50, states)
    np.testing.assert_allclose(trace.sum(axis=1), 2, atol=1e-7)
    assert trace["Cve_icg"].iloc[-1] > 0


def test_tree_interface(source: Path, tmp_path: Path) -> None:
    """Export a one-sided driver coupled to a matching tissue through named ports."""
    service = Service(tmp_path)
    spec = {
        "model": "drug",
        "liver": "Liver_10",
        "kidney": "Cube_quad_10",
        "liver_tissue": "@board",
    }
    data = voxel_composition("pkdb.icg_liver").to_json() | {"pbpk": spec}
    with pytest.raises(RpcError, match=r"Enable .*B"):
        service.pbpk_build(
            {
                "pbpk": spec,
                "composition": dict(
                    data, domains={"A": None, "V": None, "P": None, "parenchyma": None}
                ),
            }
        )
    with pytest.raises(RpcError, match="phase present on tree B"):
        service.pbpk_build(
            {
                "pbpk": spec,
                "composition": dict(
                    data,
                    domains={
                        "A": None,
                        "V": None,
                        "P": None,
                        "parenchyma": None,
                        "B": ["plasma"],
                    },
                ),
            }
        )
    with pytest.raises(RpcError, match="phase present on tree A"):
        service.pbpk_build(
            {
                "pbpk": spec,
                "composition": dict(
                    data,
                    domains={
                        "A": [],
                        "B": None,
                        "V": None,
                        "P": None,
                        "parenchyma": None,
                    },
                ),
            }
        )
    assert Composition.from_json(data).to_json()["pbpk"] == spec
    assert service.handle({"jsonrpc": "2.0", "id": 1, "method": "pbpk.list"}) == {
        "jsonrpc": "2.0",
        "id": 1,
        "result": ["drug"],
    }
    response = service.pbpk_build({"pbpk": spec, "composition": data, "archive": True})
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(response["archive"]))) as bundle:
        doc = sbml.CompDocument(bundle.read("flat.xml"))
        assert "LI__Cpl_icg" not in ids(doc, "species")
        assert "KI__Cpl_icg" not in ids(doc, "species")
        assert set(ids(doc, "parameter")) >= {
            "flux_LI__J_out_pl_icg",
            "flux_KI__J_out_pl_icg",
            "flux_KI__J_gfr_icg",
        }
        assert "tissues/liver/model.xml" in bundle.namelist()
        interface = json.loads(bundle.read("interface.json"))
        assert [p["tree"] for p in interface["ports"] if p["organ"] == "kidney"] == [
            "A",
            "V",
        ]
        assert interface["ports"][0]["tissue_species"] == "Cpl_icg"
        [outlet] = [p for p in interface["ports"] if p["tree"] == "B"]
        assert outlet["flux"] == "flux_LI__ICGBIL"
        assert outlet["tissue_phase"] == "bile"
        assert outlet["tissue_species"] == "Cbile_icg"
        assert interface["bile"]["drains"]["Cbile_icg"]["target"] == "GU__Clumen_du_icg"
        model = load_sbml(bundle.read("flat.xml").decode())
        model.reset(
            {
                "flux_LI__J_out_pl_icg": 0.2,
                "flux_LI__ICGBIL": 0.15,
                "flux_KI__J_out_pl_icg": 0.3,
                "flux_KI__J_gfr_icg": 0.1,
            }
        )
        frame = model.simulate(
            0, 1, 1, ["Cve_icg", "Aurine_icg", "Cbile_icg", "GU__Clumen_du_icg"]
        )
        assert frame.iloc[-1, 2] + frame.iloc[-1, 3] == pytest.approx(0.15)
        assert frame.iloc[-1, 3] > 0
        assert frame.iloc[-1, 0] > 0.5
        assert frame.iloc[-1, 1] == pytest.approx(0.1)
    invalid = service.handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "pbpk.build",
            "params": {"pbpk": dict(spec, liver_tissue="../escape.composition.json")},
        }
    )
    assert invalid and invalid["error"]["code"] == -32602


def test_reject_wrong_organ_geometry() -> None:
    """Liver-specific geometries cannot be selected for the renal circulation."""
    with pytest.raises(CompositionError, match="kidney geometry"):
        Composition.from_json(
            {
                "schema": SCHEMA,
                "id": "x",
                "instances": [],
                "pbpk": {"model": "icg", "liver": "lumped", "kidney": "lobulus"},
            }
        )


def test_bile_response(source: Path) -> None:
    """Meals empty the pool without changing liver secretion or creating mass."""
    system = split(
        source,
        bile_settings={"mode": "meals", "times": [2, 3, 7], "duration": 2, "factor": 3},
    )
    model = load_sbml(system.files()["flat.xml"])
    model.set_values({"Cbile_icg": 1, "Car_icg": 0, "Cpo_icg": 0})
    frame = model.simulate(
        0, 10, 20, ["bile_food", "Q_bile", "Cbile_icg", "GU__Clumen_du_icg"]
    )
    np.testing.assert_allclose(
        frame.iloc[[1, 5, 7, 9, 11, 15, 19], 0], [0, 1, 1, 1, 0, 1, 0]
    )
    np.testing.assert_allclose(frame["Q_bile"], 0.2 * (1 + 2 * frame["bile_food"]))
    np.testing.assert_allclose(
        frame["Cbile_icg"] + frame["GU__Clumen_du_icg"], 1, atol=1e-8
    )
    assert frame["Cbile_icg"].iloc[-1] == pytest.approx(np.exp(-4), rel=1e-4)
    baseline = load_sbml(split(source).files()["flat.xml"])
    assert baseline.value("Q_bile") == pytest.approx(0.2)
    baseline.reset({"FED": 1})
    assert baseline.value("Q_bile") == pytest.approx(0.4)


@pytest.mark.parametrize(
    "bad",
    [
        {"mode": "x"},
        {"factor": 0.8},
        {"duration": 0},
        {"times": [-3]},
        {"times": [1, 1]},
        {"times": [True]},
    ],
)
def test_bile_settings(bad: dict) -> None:
    """Reject invalid food signals before passing any formulas to SBML."""
    with pytest.raises(CompositionError):
        Composition.from_json(
            {
                "schema": SCHEMA,
                "id": "x",
                "instances": [],
                "pbpk": {
                    "model": "drug",
                    "liver": "lumped",
                    "kidney": "lumped",
                    "bile": bad,
                },
            }
        )


def test_polarized_transport_across_body_modules(source: Path) -> None:
    """Transport uses the facing surface, without rerouting flow or changing kinetics."""
    doc = sbml.CompDocument(source.read_text())
    for site, species in (
        ("LI__Vcell", "LI__Cic"),
        ("LI__Vinterstitial", "LI__Cis"),
        ("KI__Vcell", "KI__Cic"),
        ("KI__Vinterstitial", "KI__Cis"),
        ("KI__Vtub_pt", "KI__Ctub_pt"),
        ("GU__Vmu_du", "GU__Cmu_du"),
    ):
        doc.add_element(
            "compartment",
            site,
            attributes={"size": "1", "units": "litre", "constant": "true"},
        )
        doc.add_element(
            "species",
            species,
            attributes={"compartment": site, "initialConcentration": "1"},
        )
    doc.add_element(
        "compartment",
        "KI__Vbaso",
        attributes={"size": "4", "spatialDimensions": "2", "constant": "true"},
    )
    reactions = {
        "LI__uptake": ("LI__Cis", "LI__Cic", "LI__Vbaso"),
        "LI__efflux": ("LI__Cic", "LI__Cis", "LI__Vbaso"),
        "LI__secretion": ("LI__Cic", "Cbile_icg", "LI__Vapical"),
        "KI__uptake": ("KI__Cis", "KI__Cic", "KI__Vbaso"),
        "KI__secretion": ("KI__Cic", "Aurine_icg", "KI__Vapical"),
        "KI__reabsorption": ("KI__Ctub_pt", "KI__Cic", "KI__Vapical"),
        "GU__efflux_du": ("GU__Cmu_du", "GU__Clumen_du_icg", "GU__Vapical_du"),
    }
    template = sbml.CompDocument(
        sbml.build(
            {
                "id": "carrier",
                "version": 2,
                "reactions": [
                    {
                        "id": r,
                        "equation": f"{a} -> {b}",
                        "math": f"0.1 * {a}",
                        "reversible": False,
                    }
                    for r, (a, b, _) in reactions.items()
                ],
            }
        )
    )
    for reaction in reactions:
        doc.copy_element(reaction, source=template)
        doc.set_attribute(reaction, "sboTerm", "SBO:0000655")
    for reaction in ("LI__J_in_ar_pl_icg", "GU__J_bile_icg", "KI__J_gfr_icg"):
        doc.set_attribute(reaction, "sboTerm", "SBO:0000655")
    doc.set_attribute("LI__uptake", "compartment", "LI__Vcell")
    source.write_text(doc.to_xml())
    system = split(source)
    parts = system.plan.documents
    flat = sbml.CompDocument(system.files()["flat.xml"])
    for reaction, (_, _, surface) in reactions.items():
        module = parts[{"LI": "liver", "KI": "kidney", "GU": "body"}[reaction[:2]]]
        assert module.attribute(reaction, "compartment") == surface
        assert flat.attribute(reaction, "compartment") == surface
        assert flat.attribute(surface, "spatialDimensions") == "2"
        assert sbml.mathml_formula(flat.math(reaction) or "") == sbml.mathml_formula(
            doc.math(reaction) or ""
        )
    assert flat.attribute("KI__Vbaso", "size") == "4"
    assert "GO:0016323" in (flat.annotation_xml("KI__Vbaso") or "")
    assert "GO:0016324" in (flat.annotation_xml("GU__Vapical_du") or "")
    assert flat.attribute("LI__Vapical", "units") == "m2"
    assert flat.attribute("KI__J_gfr_icg", "compartment") is None
    assert flat.attribute("GU__J_bile_icg", "compartment") is None
    assert flat.attribute("LI__J_in_ar_pl_icg", "compartment") is None
    keys = ["[LI__Cic]", "[KI__Cic]", "[GU__Cmu_du]", "Cbile_icg"]
    actual, expected = (
        load_sbml(model.to_xml()).simulate(0, 4, 20, keys) for model in (flat, doc)
    )
    np.testing.assert_allclose(actual, expected, atol=1e-10)
