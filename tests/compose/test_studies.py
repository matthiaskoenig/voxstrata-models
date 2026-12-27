"""Domain resolution, portable study files and optional native CPU runs."""

import base64
import io
import json
import os
import zipfile
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.format import Composition, Phase
from voxstrata_models.compose.runner import Simulator, preview, run_voxels
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import (
    Geometry,
    example,
    injury_example,
    study_files,
    write_study,
)
from voxstrata_models.domains import VoxelType, domain_map
from voxstrata_models.liver.adaptation import voxel_composition


def test_domains_keep_tissue_and_isolate_lumina() -> None:
    tissue = voxel_composition("fat.droplets_liver")
    labels = {
        "parenchyma": VoxelType.TISSUE,
        "in": VoxelType.VASCULAR,
        "out": VoxelType.VASCULAR,
        "duct": VoxelType.BILIARY,
    }
    plan = domain_map(tissue, labels)
    assert plan["assignments"] == labels
    types = plan["voxel_types"]
    assert types["tissue"] == {
        "composition": tissue.id,
        "phases": {p.id: p.phase_key for p in tissue.phases},
        "states": {"hepatocyte": {"necrotic": "necrosis"}},
    }
    assert "lipid" in types["tissue"]["phases"]
    assert types["vascular"] == {
        "phases": {"plasma": "plasma", "erythrocyte": "erythrocyte"}
    }
    assert types["biliary"] == {"phases": {"bile": "bile"}}
    with pytest.raises(ValueError, match="label"):
        domain_map(tissue, {"": VoxelType.TISSUE})


@pytest.mark.parametrize("geometry", list(Geometry))
def test_export_from_editor(geometry: Geometry, tmp_path: Path) -> None:
    tissue = example(geometry)
    assert tissue.instances[0].id == "spt_liver"
    response = Service(tmp_path).composition_domains(
        {
            "composition": tissue.to_json(),
            "geometry": geometry,
        }
    )
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(response["archive"]))) as bundle:
        assert json.loads(bundle.read("domains.json")) == response["domains"]
        assert (
            Composition.from_json(json.loads(bundle.read("tissue.composition.json")))
            == tissue
        )
        study = json.loads(bundle.read("study.json"))
        mesh = json.loads(bundle.read(study["scene"]))["mesh"]
        cell = bundle.read(study["cells"]["model"])
    edge = (
        study["voxel"]["voxel_um"] if geometry == Geometry.LOBULUS else mesh["voxel_um"]
    )
    assert edge**3 / 1e15 == tissue.voxel_volume
    assert b"distrib:" not in cell and b'id="Vvoxel"' in cell
    assert study["cells"]["volumes"] == {
        "voxel": "Vvoxel",
        "blood": "Vplasma",
        "cells": "Vcell",
    }
    assert [s["species"] for s in study["cells"]["species"]] == ["S_ext", "P_ext"]
    assert all(f["advection"] for f in study["fields"])
    if geometry == Geometry.CHANNEL:
        assert mesh["bounds_um"][1] == [800, 100, 100]
        assert "bile" not in study
        assert set(response["domains"]["assignments"]) == {"tissue"}
    elif geometry == Geometry.LOBULUS:
        assert mesh["format"] == "lobules"
        assert mesh["rings"] == 0
        assert mesh["lobule_radius_um"] == 300
        assert study["fields"][0]["porosity"] == 0.15
        assert study["fields"][0]["boundaries"] == [
            {"tag": "portal_wall", "dirichlet": 5}
        ]
        assert "bile" not in study
        assert set(response["domains"]["assignments"]) == {"tissue"}
    else:
        assert mesh["carve_lumen"]
        assert study["bile"]["fraction"] == 0.004
        assert study["fields"][-1]["phase"] == "bile"
        assert [b["tag"] for b in study["fields"][0]["boundaries"]] == [
            "A_root",
            "P_root",
        ]
        assert response["domains"]["assignments"]["B"] == "biliary"


def test_custom_assignment_service(tmp_path: Path) -> None:
    service = Service(tmp_path)
    params = {
        "geometry": "custom",
        "composition": example(Geometry.CHANNEL).to_json(),
        "assignments": {"duct": "biliary"},
    }
    result = service.composition_domains(params)
    assert list(result["domains"]["voxel_types"]) == ["biliary"]
    assert "archive" not in result
    bad = service.handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "composition.domains",
            "params": {**params, "assignments": {"duct": "unknown"}},
        }
    )
    assert bad and bad["error"]["code"] == -32602


def test_reject_incompatible_grid_or_mixture(tmp_path: Path) -> None:
    c = example(Geometry.CHANNEL)
    for wrong, message in [
        (replace(c, voxel_volume=1e-8), "Vvoxel"),
        (
            replace(c, phases=(*c.phases, Phase("extra", "lipid", value=0.1))),
            "exactly",
        ),
        (replace(c, mapping={"Vplasma": "hepatocyte"}), "Map Vplasma"),
        (replace(c, phases=(replace(c.phases[0], value=0.3), c.phases[1])), "sum"),
    ]:
        with pytest.raises(ValueError, match=message):
            study_files(Geometry.CHANNEL, wrong)
    assert main(["study", "trees", "-o", str(tmp_path)]) == 1
    assert not (tmp_path / "study.json").exists()


def test_study_cli_reuses_editor_mapping(tmp_path: Path) -> None:
    c = example(Geometry.CHANNEL)
    c = replace(
        c,
        phases=(
            Phase("sinusoid", "plasma", value=0.1),
            Phase("cells", "hepatocyte", value=0.9),
        ),
        mapping={"Vplasma": "sinusoid", "Vcell": "cells"},
    )
    path = tmp_path / "input.composition.json"
    path.write_text(json.dumps(c.to_json()))
    assert (
        main(["study", "channel", "--composition", str(path), "-o", str(tmp_path)]) == 0
    )
    study = json.loads((tmp_path / "study.json").read_text())
    assert [f["porosity"] for f in study["fields"]] == [0.1, 0.1]


@pytest.mark.parametrize("geometry", list(Geometry))
def test_native_transport(geometry: Geometry, tmp_path: Path) -> None:
    """Exercise Voxstrata when configured, including the actual SBML loader."""
    binary = os.environ.get("VOXSTRATA_BIN")
    if not binary:
        pytest.skip("Set VOXSTRATA_BIN to run the CPU integration tests.")
    vessels = None
    if geometry == Geometry.TREES:
        if not (root := os.environ.get("VOXSTRATA_VESSELS")):
            pytest.skip("Set VOXSTRATA_VESSELS to Cube_quad_10.")
        vessels = Path(root)
    study = write_study(geometry, tmp_path, vessels=vessels)
    output = tmp_path / "run"
    summary = run_voxels(Path(binary), study, output)
    data = preview(output, summary)
    assert data["times"] == [0, 5, 10, 20]
    substrate = np.frombuffer(base64.b64decode(data["fields"]["S"]), dtype="<f4")
    if geometry == Geometry.CHANNEL:
        assert data["dims"] == [8, 1, 1]
        assert np.all(np.diff(substrate[-8:]) < 0)
    elif geometry == Geometry.LOBULUS:
        assert data["dims"] == [29, 33, 1]
        flow = {r["tag"]: r["flow_um3_per_s"] for r in summary["perfusion"]["held"]}
        assert flow["portal_wall"] > 0 > flow["central_wall"]
        assert flow["portal_wall"] == pytest.approx(-flow["central_wall"])
        assert np.nanmax(substrate) > 0
    else:
        assert data["dims"] == [58, 58, 58]
        assert "tracer" in data["fields"]
    assert summary["cells"]["split_steps"] == (
        160 if geometry == Geometry.LOBULUS else 20
    )
    transport = {row["field"]: row["phase"] for row in summary["transport"]}
    assert transport["S"] == transport["P"] == "blood"
    assert all(abs(row["residual"]) < 1e-10 for row in summary["transport"])

    import zarr

    totals = zarr.open_group(output / "result.zarr" / "totals", mode="r")

    def series(name: str) -> np.ndarray:
        return np.asarray(totals[name])

    assert series("cells.P.amount")[-1] > 0
    outlet = {
        Geometry.CHANNEL: "x_max",
        Geometry.LOBULUS: "central_wall",
        Geometry.TREES: "V_root",
    }[geometry]
    for species in ("S", "P"):
        assert series(f"{species}.outflow.{outlet}")[-1] > 0
    if vessels:
        assert transport["tracer"] == "bile"
        stored = series("tracer.amount.bile") + series("tracer.amount.lumen")
        drained = series("tracer.outflow.B_root")
        assert drained[-1] > 0 and stored[-1] < stored[0]
        np.testing.assert_allclose(stored + drained, stored[0], rtol=1e-9)


def test_simulation_requires_server_configuration(tmp_path: Path) -> None:
    response = Service(tmp_path).handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "composition.simulate",
            "params": {
                "composition": example(Geometry.CHANNEL).to_json(),
                "geometry": "channel",
                "simulator": "ignored",
            },
        }
    )
    assert response and "Configure" in response["error"]["message"]


def test_board_domains(tmp_path: Path) -> None:
    service = Service(tmp_path)
    catalog = service.methods["domains.catalog"]({})
    assert [row["id"] for row in catalog] == ["parenchyma", "tumor", "A", "P", "V", "B"]
    tissue = replace(
        example(Geometry.TREES),
        phases=(
            Phase("sinusoid", "blood"),
            Phase("cells", "hepatocyte"),
            Phase("duct", "bile"),
        ),
    )
    doc = tissue.to_json()
    assert "domains" not in doc

    def export() -> dict:
        return service.composition_domains({"geometry": "custom", "composition": doc})[
            "domains"
        ]

    resolved = export()
    assert resolved["schema"] == "voxstrata.domains/2"
    assert resolved["phase_mapping"] == {
        "parenchyma": {"sinusoid": "blood", "cells": "hepatocyte", "duct": "bile"},
        "tumor": {"sinusoid": "blood", "cells": "hepatocyte", "duct": "bile"},
        "A": {"sinusoid": "blood"},
        "P": {"sinusoid": "blood"},
        "V": {"sinusoid": "blood"},
        "B": {"duct": "bile"},
    }
    doc["domains"] = {"tumor": ["cells"], "A": None, "P": []}
    assert Composition.from_json(doc).to_json() == doc
    assert export()["phase_mapping"] == {
        "tumor": {"cells": "hepatocyte"},
        "A": {"sinusoid": "blood"},
        "P": {},
    }
    doc["domains"] = {}
    assert export()["assignments"] == {}


@pytest.mark.parametrize(
    "domains",
    [None, {"other": None}, {"A": "blood"}, {"A": ["p", "p"]}, {"A": [["p"]]}],
)
def test_bad_domains(domains: object) -> None:
    with pytest.raises(ValueError, match=r"[Dd]omain"):
        Composition.from_json(
            {**example(Geometry.CHANNEL).to_json(), "domains": domains}
        )


def test_board_validation(tmp_path: Path) -> None:
    service = Service(tmp_path)
    doc = example(Geometry.TREES).to_json()
    doc["domains"] = {"tumor": ["missing"]}
    validation = service.composition_validate({"composition": doc})
    assert any(msg["code"] == "domain-phase" for msg in validation["messages"])
    selected: dict[str, list[str] | None] = {"parenchyma": None}
    doc["domains"] = selected
    result = service.composition_domains({"geometry": "trees", "composition": doc})
    assert "Arterial tree" in result["reason"]
    assert "archive" not in result
    selected.update({"A": [], "P": None, "V": None, "B": None})
    result = service.composition_domains({"geometry": "trees", "composition": doc})
    assert "default phases" in result["reason"]
    selected["A"] = ["plasma"]
    result = service.composition_domains({"geometry": "trees", "composition": doc})
    assert "archive" in result


@pytest.mark.parametrize("geometry", list(Geometry))
def test_injury_study(geometry: Geometry) -> None:
    tissue = injury_example(geometry)
    files = study_files(geometry, tissue)
    phase = json.loads(files["domains.json"])["voxel_types"]["tissue"]
    assert phase["states"] == {"hepatocyte": {"necrotic": "necrosis", "tumor": "tumor"}}
    params = json.loads(files["study.json"])["cells"]["parameters"]
    assert params[:1] == [{"id": "T_threshold", "value": 0.001}]
    control = json.loads(study_files(geometry, example(geometry))["study.json"])
    assert params[1:] == control["cells"]["parameters"]
    if geometry in (Geometry.LOBULUS, Geometry.CHANNEL):
        assert [p["id"] for p in params[1:]] == ["pattern", "position", "protein_ext"]
    else:
        assert len(params) == 1
    with pytest.raises(ValueError, match="tumor block"):
        study_files(geometry, replace(tissue, instances=tissue.instances[:1]))
    with pytest.raises(ValueError, match="positive threshold"):
        study_files(
            geometry, replace(tissue, fields=(replace(tissue.fields[0], default=0),))
        )


def test_native_injury_history(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """A fresh service can reopen native fractions and pass a stored frame to Studio."""
    from urllib.parse import parse_qs

    binary = os.environ.get("VOXSTRATA_BIN")
    if not binary:
        pytest.skip("Set VOXSTRATA_BIN to run the CPU integration tests.")

    def service() -> Service:
        return Service(
            tmp_path,
            Simulator(Path(binary), results=tmp_path / "runs", studio=Path(binary)),
        )

    catalog = service().runs_list({})
    assert catalog["available"] == ["lobulus", "channel"]
    assert len(catalog["examples"]) == 6
    response = service().composition_simulate(
        {"geometry": "channel", "composition": injury_example().to_json()}
    )
    info = response["saved"]
    assert service().composition_list({}) == []
    assert service().runs_list({})["runs"] == [info]
    reader = Service(
        tmp_path, Simulator(None, results=tmp_path / "runs", studio=Path(binary))
    )
    assert not reader.runs_list({})["available"]
    assert reader.runs_open({"id": info["id"]}) == response
    assert (Path(info["store"]).parents[1] / "cell.xml").is_file()

    def fraction(key: str) -> np.ndarray:
        return np.frombuffer(
            base64.b64decode(response["fields"]["cells." + key]), dtype="<f4"
        ).reshape(4, 8)

    dead, tumor = fraction("necrosis"), fraction("tumor")
    # Rising protein and falling substrate give a mid-sinusoid toxicity maximum.
    toxin = fraction("T")[-1]
    assert 0 < toxin.argmax() < len(toxin) - 1
    assert dead[-1].argmax() == toxin.argmax()
    np.testing.assert_array_equal(dead[-1] > 0, toxin > 0.001)
    assert np.all(np.diff(dead, axis=0) >= 0)
    np.testing.assert_allclose(tumor, 0.25 * (1 - dead), atol=1e-6)
    assert np.all((dead + tumor) <= 1)
    commands = []
    monkeypatch.setattr(
        "subprocess.Popen", lambda args, **kwargs: commands.append(args)
    )
    params = {"id": info["id"], "field": "cells.tumor", "time": 20, "depth": 0}
    assert service().runs_open(params) == {"launched": True}
    assert commands[0][0] == binary
    assert parse_qs(commands[0][1].removeprefix("?")) == {
        "store": [info["store"]],
        "p1.var": ["cells.tumor"],
        "time": ["20"],
        "slice": ["z:50.0"],
    }
    for bad in [
        {"id": "../foo"},
        {"field": "--help"},
        {"field": "unknown"},
        {"time": 3},
        {"depth": 1},
    ]:
        reply = service().handle(
            {"jsonrpc": "2.0", "id": 1, "method": "runs.open", "params": params | bad}
        )
        assert reply and "error" in reply
    assert len(commands) == 1


def test_failed_simulation_leaves_no_history(tmp_path: Path) -> None:
    simulator = Simulator(tmp_path / "absent", results=tmp_path / "runs")
    with pytest.raises(FileNotFoundError):
        simulator.simulate(Geometry.CHANNEL, example(Geometry.CHANNEL))
    assert not list(simulator.results.iterdir())
    assert simulator.history() == []
