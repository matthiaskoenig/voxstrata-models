"""Common vessel sets, local preview data and native study compatibility."""

import json
from pathlib import Path

import jsonschema
import numpy as np
import pytest

from voxstrata_models.compose.format import Composition
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import Geometry, example, study_files
from voxstrata_models.domain_library import (
    CHANNEL,
    CUBE,
    LOBULUS,
    _main_branches,
    domain_preview,
)


def test_catalog(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("VOXSTRATA_DOMAIN_ROOT", raising=False)
    service = Service(tmp_path)
    catalog = {row["id"]: row for row in service.methods["domains.library"]({})}
    schema = json.loads(
        (
            Path(__file__).parents[2]
            / "src/voxstrata_models/data/model_composition.schema.json"
        ).read_text()
    )
    assert set(schema["properties"]["domain_library"]["enum"]) == catalog.keys()
    assert catalog[CHANNEL]["labels"] == ["parenchyma"]
    assert catalog[CHANNEL]["size"] == 8
    assert catalog[CHANNEL]["trees"] == []
    assert domain_preview(CHANNEL)["segments"] == {}
    channel = {**example(Geometry.CHANNEL).to_json(), "domain_library": CHANNEL}
    jsonschema.validate(channel, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate({**channel, "domains": {"A": None}}, schema)
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(
            {**channel, "pbpk": {"model": "icg", "liver": CHANNEL, "kidney": "lumped"}},
            schema,
        )
    assert catalog["Liver_100"]["edges"]["V"] == 203
    assert not catalog["Liver_100"]["preview"]
    assert domain_preview("Liver_100")["segments"] == {}
    assert "Rectangle_quad_10" not in catalog
    assert catalog[CHANNEL]["name"] == "1D sinusoid"
    assert catalog[CUBE]["preview"]
    trees = service.methods["domains.preview"]({"id": CUBE})["segments"]
    assert list(trees) == ["A", "P", "V", "B"]
    for segments in trees.values():
        assert len(segments) == 21
        for line in segments:
            assert len(line) == 6 and 0 <= min(line) <= max(line) <= 1
    response = service.handle(
        {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "domains.preview",
            "params": {"id": "../unknown"},
        }
    )
    assert response and response["error"]["code"] == -32602


def test_local_preview(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VOXSTRATA_DOMAIN_ROOT", str(tmp_path))
    folder = tmp_path / "Liver_10/julia"
    folder.mkdir(parents=True)
    for tag in "APVB":
        (folder / f"{tag}_nodes.csv").write_text("node_idx,x,y,z\n1,-1,0,0\n2,1,1,0\n")
        (folder / f"{tag}.lg").write_text("2,1,d,graph,2,Int64,simplegraph\n1,2\n")
    assert domain_preview("Liver_10")["segments"]["A"] == [[0, 0.25, 0.5, 1, 0.75, 0.5]]


def test_broken_preview(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("VOXSTRATA_DOMAIN_ROOT", str(tmp_path))
    folder = tmp_path / "Liver_10/julia"
    folder.mkdir(parents=True)
    for tag in "APVB":
        (folder / f"{tag}_nodes.csv").write_text("header\ninvalid row\n")
        (folder / f"{tag}.lg").touch()
    with pytest.raises(ValueError, match="Cannot read"):
        domain_preview("Liver_10")


def test_library_selection(tmp_path: Path) -> None:
    service = Service(tmp_path)
    doc = {**example(Geometry.TREES).to_json(), "domain_library": "Liver_10"}
    assert Composition.from_json(doc).to_json() == doc
    exported = service.composition_domains({"geometry": "custom", "composition": doc})[
        "domains"
    ]
    assert exported["domain_library"] == "Liver_10"
    assert list(exported["assignments"]) == ["parenchyma", "A", "P", "V", "B"]
    for geometry in Geometry:
        result = service.composition_domains({"geometry": geometry, "composition": doc})
        assert "archive" not in result and not result["runnable"]
        assert "Liver_10" in result["reason"]
    with pytest.raises(ValueError, match="absent"):
        Composition.from_json({**doc, "domains": {"tumor": None}})
    with pytest.raises(ValueError, match="Unknown"):
        Composition.from_json({**doc, "domain_library": "other"})
    cube = Composition.from_json({**doc, "domain_library": CUBE})
    files = study_files(Geometry.TREES, cube)
    assert json.loads(files["domains.json"])["domain_library"] == CUBE
    mesh = json.loads(files["scene.json"])["mesh"]
    assert mesh["path"] == CUBE
    assert mesh["bounds_um"] == [[0, 0, 0], [116000, 116000, 116000]]
    with pytest.raises(ValueError, match=CUBE):
        study_files(Geometry.CHANNEL, cube)


def test_retired_preset(tmp_path: Path) -> None:
    old = "Rectangle_quad_10"
    doc = {
        **example(Geometry.TREES).to_json(),
        "domain_library": old,
        "pbpk": {"model": "icg", "liver": old, "kidney": old},
    }
    path = tmp_path / "old.composition.json"
    path.write_text(json.dumps(doc))
    opened = Service(tmp_path).composition_open({"path": path.name})["composition"]
    assert opened["domain_library"] == CUBE
    assert opened["pbpk"] == {"model": "icg", "liver": CUBE, "kidney": CUBE}
    assert Composition.from_json(doc).to_json() == opened
    assert domain_preview(old) == domain_preview(CUBE)
    assert json.loads(path.read_text()) == doc


@pytest.mark.parametrize("layout", ["", "graphs"])
def test_arrow_preview(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, layout: str
) -> None:
    pa = pytest.importorskip("pyarrow")
    monkeypatch.setenv("VOXSTRATA_DOMAIN_ROOT", str(tmp_path))
    folder = tmp_path / "Cube_quad_100000" / layout
    folder.mkdir(parents=True)
    table = pa.table(
        {
            "nodes_ids": [5, 2, None],
            "nodes_coordinates": [[1.0, 0.0, 0.0], [-1.0, 0.0, 0.0], None],
            "all_edges": [[0, 5], [2, 5], [2, 2]],
        }
    )
    for tag in "APVB":
        with pa.ipc.new_file(str(folder / f"{tag}.arrow"), table.schema) as writer:
            writer.write_table(table)
    result = domain_preview("Cube_quad_100000")
    assert result["segments"]["P"] == [[0, 0.5, 0.5, 1, 0.5, 0.5]]


@pytest.mark.parametrize("reverse", [False, True])
def test_preview_preserves_short_connecting_branches(reverse: bool) -> None:
    points = np.array([[0, 0, 0], [1, 0, 0], [2, 0, 0], [90, 1, 0], [90, -1, 0]])
    tree = points[[[0, 1], [1, 2], [2, 3], [2, 4]]]
    if reverse:
        tree = tree[:, ::-1]
    result = _main_branches(tree, limit=2)
    assert np.array_equal(result, tree[[1, 0]])


def test_native_example_geometries(tmp_path: Path) -> None:
    service = Service(tmp_path)
    for entry in service.runs_list({})["examples"]:
        geometry = Geometry(entry["geometry"])
        doc = entry["composition"]
        tissue = Composition.from_json(doc)
        board = service.composition_domains({"composition": doc, "geometry": "custom"})[
            "domains"
        ]
        assert tissue.domain_library == board["domain_library"]
        files = study_files(geometry, tissue)
        if geometry == Geometry.CHANNEL:
            assert tissue.domain_library == CHANNEL
            assert list(board["assignments"]) == ["parenchyma"]
            assert json.loads(files["scene.json"])["mesh"]["bounds_um"] == [
                [0, 0, 0],
                [800, 100, 100],
            ]
            with pytest.raises(ValueError, match=CHANNEL):
                study_files(Geometry.TREES, tissue)
            with pytest.raises(ValueError, match="absent"):
                Composition.from_json({**doc, "domains": {"A": None}})
            with pytest.raises(ValueError, match="parenchyma"):
                study_files(geometry, Composition.from_json({**doc, "domains": {}}))
            with pytest.raises(ValueError, match="Unknown domain library"):
                Composition.from_json({**doc, "domain_library": []})
        elif geometry == Geometry.LOBULUS:
            assert tissue.domain_library == LOBULUS
            assert list(board["assignments"]) == ["parenchyma"]
            assert domain_preview(LOBULUS)["segments"] == {}
            with pytest.raises(ValueError, match=LOBULUS):
                study_files(Geometry.CHANNEL, tissue)
        else:
            assert tissue.domain_library == CUBE
            assert list(board["assignments"]) == ["parenchyma", "A", "P", "V", "B"]
