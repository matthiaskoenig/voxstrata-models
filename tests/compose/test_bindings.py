"""Model and geometry travel separately through Python, JSON-RPC and the CLI."""

import json
from dataclasses import replace
from pathlib import Path

import pytest

from voxstrata_models.compose import (
    BINDINGS_SCHEMA,
    CompositionError,
    apply_bindings,
    load,
    save,
    split_composition,
)
from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import Geometry, example, study_files


def test_pieces_round_trip() -> None:
    model = load(
        Path(__file__).parents[1]
        / "data/compose/fat/models/droplets_spt_liver.composition.json"
    )
    point = {"x": 7, "y": 2}
    source = replace(
        model,
        pbpk={"model": "icg", "liver": "sinusoid", "kidney": "lumped"},
        domains={"parenchyma": None, "A": ("plasma",), "B": ()},
        layout={
            "view": "fields",
            "fields": {"f:protein": point},
            "wiring": {"top": point, "geometry": point, "domains": point},
        },
    )
    tissue, bindings = split_composition(source)
    assert tissue.pbpk == source.pbpk
    assert tissue.layout == {"wiring": {"top": point}}
    assert tissue.mapping == model.mapping
    assert not tissue.fields and tissue.domains is None
    assert bindings["domains"] == {"parenchyma": None, "A": ["plasma"], "B": []}
    assert bindings["fields"] == model.to_json()["fields"]
    assert apply_bindings(tissue, json.loads(json.dumps(bindings))) == source
    assert apply_bindings(source, {"schema": BINDINGS_SCHEMA}) == tissue


@pytest.mark.parametrize(
    "bad",
    [
        {},
        {"schema": BINDINGS_SCHEMA, "instances": []},
        {"schema": BINDINGS_SCHEMA, "positions": {"top": {"x": 2, "y": 3}}},
        {"schema": BINDINGS_SCHEMA, "domain_library": "missing"},
        {"schema": BINDINGS_SCHEMA, "domains": {"A": ["id", "id"]}},
    ],
)
def test_bad_bindings(bad: dict) -> None:
    with pytest.raises(CompositionError):
        apply_bindings(example(Geometry.CHANNEL), bad)


def test_cli_reuses_graph(tmp_path: Path) -> None:
    path = tmp_path / "source.composition.json"
    original = replace(example(Geometry.CHANNEL), phase_source="pools.json")
    save(original, path)
    parts = tmp_path / "parts"
    assert main(["split", str(path), "-o", str(parts)]) == 0
    graph = parts / f"{original.id}.composition.json"
    assert load(graph).phase_source == "../pools.json"
    output = tmp_path / "roundtrip.composition.json"
    assert (
        main(
            [
                "bind",
                str(graph),
                str(parts / f"{original.id}.bindings.json"),
                "-o",
                str(output),
            ]
        )
        == 0
    )
    assert load(output) == original
    assert main(["split", str(graph), "-o", str(parts)]) == 1


def test_reuse_one_graph_for_two_studies(tmp_path: Path) -> None:
    service = Service(tmp_path)

    def call(method: str, **params: object) -> dict:
        response = service.handle(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "composition." + method,
                "params": params,
            }
        )
        assert response and "result" in response, response
        return response["result"]

    channel = example(Geometry.CHANNEL)
    graph = call("split", composition=channel.to_json())["composition"]
    assert "Vvoxel" not in graph and "sinusoid" not in graph
    for grid in [Geometry.CHANNEL, Geometry.LOBULUS]:
        profile = call("split", composition=example(grid).to_json())["bindings"]
        bound = call("bind", composition=graph, bindings=profile)["composition"]
        assert call("split", composition=bound)["composition"] == graph
        study = json.loads(
            study_files(grid, type(channel).from_json(bound))["study.json"]
        )
        assert study["cells"]["volumes"]["cells"] == "Vcell"
    report = call("build", composition=graph, readiness="model")["readiness"]
    assert report["grids"] is None and report["tissue"] is None
