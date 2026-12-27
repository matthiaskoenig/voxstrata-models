"""The composition service, its HTTP server and the command line."""

import json
import shutil
import threading
import urllib.request
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.format import Composition, CompositionError, load
from voxstrata_models.compose.server import create_server
from voxstrata_models.compose.service import (
    COMPOSITION_ERROR,
    INVALID_PARAMS,
    METHOD_NOT_FOUND,
    PARSE_ERROR,
    Service,
)

ROOT = Path(__file__).parents[2]
FIXTURES = ROOT / "tests" / "data" / "compose"
SCHEMA = json.loads(
    (
        ROOT / "src" / "voxstrata_models" / "data" / "model_composition.schema.json"
    ).read_text(encoding="utf-8")
)
COMPOSITIONS = sorted(FIXTURES.glob("*/models/*.composition.json"))
SPT = "fat/models/droplets_spt_liver.composition.json"


@pytest.fixture
def root(tmp_path: Path) -> Path:
    """Copy the fat compositions into a temporary editor workspace."""
    shutil.copytree(FIXTURES / "fat", tmp_path / "fat")
    return tmp_path


def call(service: Service, method: str, **params: object) -> dict[str, Any]:
    """Call a method of the service, the whole response."""
    response = service.handle(
        {"jsonrpc": "2.0", "id": 1, "method": method, "params": params}
    )
    assert response is not None
    return response


@pytest.mark.parametrize("path", COMPOSITIONS, ids=lambda p: p.stem)
def test_schema_accepts_the_compositions(path: Path) -> None:
    """The JSON Schema of the format accepts the test compositions."""
    jsonschema.validate(json.loads(path.read_text(encoding="utf-8")), SCHEMA)


def test_schema_and_python_reject_unknown_fields() -> None:
    """The schema and Python both reject an unknown field."""
    data = json.loads((FIXTURES / SPT).read_text(encoding="utf-8")) | {"extra": 1}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(data, SCHEMA)
    with pytest.raises(CompositionError, match="extra"):
        Composition.from_json(data)


def test_library_and_catalog(root: Path) -> None:
    """The library lists the models, the catalog the phase keys."""
    service = Service(root)
    models = call(service, "library.list")["result"]
    assert {"iri.iri_liver", "blocks.necrosis_combine"} <= {m["id"] for m in models}
    native = {
        m["id"]: m["name"]
        for m in models
        if m["kind"] == "metabolism" and m["package"] != "pkdb"
    }
    assert native == {
        "fat.fat_liver": "fat_liver",
        "fat.droplets_liver": "droplets",
        "iri.iri_liver": "iri_liver",
        "spt.spt_liver": "spt_liver",
    }
    spt = next(m for m in models if m["id"] == "spt.spt_liver")
    assert spt == {
        "id": "spt.spt_liver",
        "package": "spt",
        "kind": "metabolism",
        "name": "spt_liver",
        "phase_keys": ["hepatocyte", "plasma"],
        "description": "Substrate, product and toxic byproduct in a hepatocyte.",
        "parameters": {},
    }
    phases = {m["id"]: set(m["phase_keys"]) for m in models}
    assert phases["fat.droplets_liver"] == {"plasma", "hepatocyte", "lipid"}
    assert phases["pkdb.icg_liver"] == {
        "plasma",
        "interstitial_fluid",
        "hepatocyte",
        "bile",
    }
    assert not phases["fat.beta_oxidation_atp"]
    kinds = {m["kind"] for m in models}
    assert kinds == {"metabolism", "adaptor", "block"}
    keys = {p["key"] for p in call(service, "phases.catalog")["result"]}
    assert {"plasma", "hepatocyte", "bile"} <= keys
    assert "necrotic_material" not in keys
    assert "necrotic" in {s["key"] for s in call(service, "phases.states")["result"]}


def test_library_info(root: Path) -> None:
    """The information of a model has its class, its metadata and its counts."""
    service = Service(root)
    result = call(service, "library.info", model="spt.spt_liver")["result"]
    assert result["kind"] == "metabolism"
    assert result["kind_description"]
    assert result["name"] == "spt_liver"
    assert result["counts"]["reactions"] == 8
    assert result["counts"]["species"] > 0
    sbml = result["sbml"]
    assert (sbml["id"], sbml["level"], sbml["version"]) == ("spt_liver", 3, 2)
    assert sbml["notes"].startswith("<body")
    assert sbml["creators"][0]["family"] == "König"
    assert "email" not in sbml["creators"][0]
    assert sbml["created"] is not None
    assert result["units"] == {
        "time": "min",
        "substance": "mmole",
        "extent": "mmole",
        "volume": "litre",
    }
    block = call(
        service,
        "library.info",
        model="blocks.decay",
        args={"species": "P", "reaction": "PDEC"},
    )["result"]
    assert block["kind"] == "block"
    assert set(block["parameters"]) == {"species", "compartment", "reaction"}
    assert block["counts"]["reactions"] == 1
    assert call(service, "library.info", model="x")["error"]["code"] == INVALID_PARAMS
    bad = call(service, "library.info", model="blocks.decay", args={"species": "1"})
    assert bad["error"]["code"] == INVALID_PARAMS


def test_library_equations(root: Path) -> None:
    """The equations of a model have its ODEs, its reactions and its symbols."""
    service = Service(root)
    response = service.handle_json(
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "library.equations",
                "params": {"model": "spt.spt_liver"},
            }
        ).encode()
    )
    assert response is not None
    result = json.loads(
        response, parse_constant=lambda name: pytest.fail(f"no JSON: {name}")
    )["result"]
    sections = result["sections"]
    assert set(sections) == {
        "initial",
        "assignments",
        "reactions",
        "odes",
        "algebraic",
        "events",
        "functions",
    }
    ode = next(e for e in sections["odes"] if e["variable"] == "T")
    assert set(ode) == {"lhs", "lines", "origin", "variable"}
    assert "\\htmlData{pk=S2PT}" in "".join(ode["lines"])
    assert "S2PT" in {e["variable"] for e in sections["reactions"]}
    assert result["symbols"]["S"]["kind"] == "species"
    assert result["symbols"]["S2PT"]["kind"] == "reaction"
    assert result["symbols"]["Vcell"]["kind"] == "compartment"
    assert isinstance(result["warnings"], list)
    assert isinstance(result["unsupported"], list)
    missing = call(service, "library.equations", model="nowhere")
    assert missing["error"]["code"] == INVALID_PARAMS


def test_composition_equations(root: Path) -> None:
    """The equations of a composition are those of its flat model."""
    service = Service(root)
    data = call(service, "composition.open", path=SPT)["result"]["composition"]
    result = call(service, "composition.equations", composition=data, path=SPT)
    sections = result["result"]["sections"]
    assert "S" in {e["variable"] for e in sections["odes"]}
    reactions = {e["variable"] for e in sections["reactions"]}
    assert {"S2PT", "SIM", "BOX"} <= reactions
    assert "Vvoxel" in result["result"]["symbols"]
    broken = data | {"instances": [{"id": "a", "model": "nowhere"}]}
    error = call(service, "composition.equations", composition=broken)["error"]
    assert error["code"] == COMPOSITION_ERROR
    assert error["data"][0]["code"] == "unknown-model"


def test_inventory_has_ports(root: Path) -> None:
    """The inventory of a model lists ports of every kind."""
    service = Service(root)
    result = call(service, "library.inventory", model="iri.iri_liver")["result"]
    kinds = {p["kind"] for p in result["ports"]}
    assert kinds == {"compartment", "species", "input", "output"}
    glc = next(p for p in result["ports"] if p["id"] == "glc_ext")
    assert any("CHEBI" in a["resource"] for a in glc["annotations"])
    block = call(
        service,
        "library.inventory",
        model="blocks.necrosis_combine",
        args={"causes": ["a", "b"]},
    )["result"]
    assert "necrosis_trigger" in {p["id"] for p in block["ports"]}


def test_responses_are_strict_json(root: Path) -> None:
    """A value which SBML leaves unset (NaN) is null in strict JSON."""
    response = Service(root).handle_json(
        json.dumps(
            {
                "jsonrpc": "2.0",
                "id": 1,
                "method": "library.inventory",
                "params": {"model": "spt.spt_liver"},
            }
        ).encode()
    )
    assert response is not None
    json.loads(response, parse_constant=lambda name: pytest.fail(f"no JSON: {name}"))


def test_unknown_method_and_model(root: Path) -> None:
    """Unknown methods and models are errors of the protocol."""
    service = Service(root)
    assert call(service, "nothing")["error"]["code"] == METHOD_NOT_FOUND
    response = call(service, "library.inventory", model="nowhere")
    assert response["error"]["code"] == INVALID_PARAMS
    parsed = service.handle_json(b"{")
    assert parsed is not None
    assert json.loads(parsed)["error"]["code"] == PARSE_ERROR


def test_open_validate_build_save_round_trip(root: Path) -> None:
    """A composition opens, validates, builds and saves back unchanged."""
    service = Service(root)
    listed = {c["path"] for c in call(service, "composition.list")["result"]}
    assert SPT in listed
    data = call(service, "composition.open", path=SPT)["result"]["composition"]
    before = (root / SPT).read_text(encoding="utf-8")

    result = call(service, "composition.validate", composition=data, path=SPT)
    assert result["result"]["messages"] == []
    built = call(service, "composition.build", composition=data, path=SPT)["result"]
    assert "Vvoxel" in {c["id"] for c in built["flat"]["compartments"]}
    assert {p["id"] for p in built["phases"]} == {"plasma", "hepatocyte", "lipid"}

    assert "result" in call(service, "composition.save", path=SPT, composition=data)
    assert (root / SPT).read_text(encoding="utf-8") == before
    assert load(root / SPT).to_json() == data


def test_phases_come_from_the_source(root: Path) -> None:
    """Resolve an external pool relative to the composition file."""
    service = Service(root)
    data = call(service, "composition.open", path=SPT)["result"]["composition"]
    data["phases"] = [p for p in data["phases"] if p["id"] != "plasma"]
    data["phase_source"] = "../pools.json"
    pool = {
        "id": "plasma",
        "phase_key": "plasma",
        "kind": "material",
        "fraction_symbol": "f_voxel_ext",
    }
    (root / "fat" / "pools.json").write_text(
        json.dumps({"pools": [pool]}), encoding="utf-8"
    )
    result = call(service, "composition.validate", composition=data, path=SPT)["result"]
    assert result["messages"] == []
    plasma = next(p for p in result["phases"] if p["id"] == "plasma")
    assert plasma["fraction"] == "f_voxel_ext"


def test_messages_of_a_broken_composition(root: Path) -> None:
    """A composition with an unknown model and an unmapped volume reports both."""
    service = Service(root)
    data = call(service, "composition.open", path=SPT)["result"]["composition"]
    unknown = data | {"instances": [*data["instances"], {"id": "x", "model": "no.pe"}]}
    messages = call(service, "composition.validate", composition=unknown)["result"]
    assert [m["code"] for m in messages["messages"]] == ["unknown-model"]
    assert messages["messages"][0]["target"] == "x"

    unmapped = data | {"mapping": {}}
    messages = call(service, "composition.validate", composition=unmapped)["result"]
    assert {m["code"] for m in messages["messages"]} == {"unmapped"}

    malformed = data | {"auto_join": "sometimes"}
    response = call(service, "composition.validate", composition=malformed)
    assert response["error"]["code"] == COMPOSITION_ERROR
    assert response["error"]["data"][0]["code"] == "auto_join"


@pytest.mark.parametrize(
    "path", ["../outside.composition.json", "/etc/passwd", "fat/models/factory.py"]
)
def test_paths_stay_under_the_root(root: Path, path: str) -> None:
    """The service opens and saves composition files under its root only."""
    service = Service(root)
    data = call(service, "composition.open", path=SPT)["result"]["composition"]
    assert call(service, "composition.open", path=path)["error"]["code"] == (
        INVALID_PARAMS
    )
    response = call(service, "composition.save", path=path, composition=data)
    assert response["error"]["code"] == INVALID_PARAMS
    assert not (root.parent / "outside.composition.json").exists()


@pytest.fixture
def server(root: Path, tmp_path: Path) -> Iterator[str]:
    """Get the URL of a server on a free port with a built editor."""
    static = tmp_path / "dist"
    static.mkdir()
    (static / "index.html").write_text("<!doctype html><title>editor</title>")
    httpd = create_server(root, port=0, static=static)
    thread = threading.Thread(target=httpd.serve_forever, daemon=True)
    thread.start()
    host, port = httpd.server_address[:2]
    yield f"http://{host}:{port}"
    httpd.shutdown()
    httpd.server_close()


def test_server_answers_rpc_and_serves_the_editor(server: str) -> None:
    """The server answers JSON-RPC on /rpc and serves the editor elsewhere."""
    body = json.dumps(
        [
            {"jsonrpc": "2.0", "id": 1, "method": "composition.list"},
            {"jsonrpc": "2.0", "method": "library.list"},
        ]
    ).encode()
    request = urllib.request.Request(
        f"{server}/rpc", body, {"Content-Type": "application/json"}
    )
    with urllib.request.urlopen(request) as response:
        answers = json.loads(response.read())
    assert [a["id"] for a in answers] == [1]
    assert SPT in {c["path"] for c in answers[0]["result"]}
    for path in ("/", "/views/wiring"):
        with urllib.request.urlopen(f"{server}{path}") as response:
            assert b"<title>editor</title>" in response.read()


def test_cli_validates_and_builds(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    """The command line validates and builds a composition."""
    path = FIXTURES / SPT
    assert main(["validate", str(path)]) == 0
    assert main(["build", str(path), "-o", str(tmp_path), "--comp"]) == 0
    assert (tmp_path / "droplets_spt_liver.xml").is_file()
    assert (tmp_path / "droplets_spt_liver_comp.xml").is_file()
    assert main(["inventory", "spt.spt_liver"]) == 0
    assert '"ports"' in capsys.readouterr().out
    assert main(["equations", "spt.spt_liver"]) == 0
    assert "## Reactions" in capsys.readouterr().out
    assert main(["equations", "blocks.decay", "--args", '{"species": "P"}']) == 0
    assert "P" in capsys.readouterr().out
    assert main(["equations", str(path)]) == 0
    assert "Vcell" in capsys.readouterr().out

    broken = tmp_path / "broken.composition.json"
    data = json.loads(path.read_text(encoding="utf-8")) | {"mapping": {}}
    broken.write_text(json.dumps(data))
    assert main(["validate", str(broken)]) == 1
    assert "unmapped" in capsys.readouterr().err


def test_composition_from_scratch_is_a_draft(root: Path) -> None:
    """A composition without an instance saves and reads; it does not build yet."""
    service = Service(root)
    draft = {
        "schema": "voxstrata.model-composition/1",
        "id": "fresh",
        "phases": [{"id": "plasma", "phase_key": "plasma"}],
        "instances": [],
    }
    jsonschema.validate(draft, SCHEMA)
    path = "new/fresh.composition.json"
    saved = call(service, "composition.save", path=path, composition=draft)["result"]
    assert saved["composition"]["instances"] == []
    assert not load(root / path).instances
    listed = call(service, "composition.list")["result"]
    assert path in [entry["path"] for entry in listed]

    built = call(service, "composition.build", path=path, composition=draft)["result"]
    assert [m["code"] for m in built["messages"]] == ["instances"]
    assert [p["id"] for p in built["phases"]] == ["plasma"]
    assert "flat" not in built

    draft["instances"] = [{"id": "spt", "model": "spt.spt_liver"}]
    built = call(service, "composition.build", path=path, composition=draft)["result"]
    assert "instances" not in [m["code"] for m in built["messages"]]
    assert built["flat"]["compartments"]
