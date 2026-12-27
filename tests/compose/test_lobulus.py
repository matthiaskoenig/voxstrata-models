"""The board, CLI and comparison use the same physical lobulus."""

import json
from dataclasses import replace
from pathlib import Path

import jsonschema
import pytest

from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.format import Composition, CompositionError
from voxstrata_models.compose.lobule_catalog import export_lobules
from voxstrata_models.compose.lobulus import Lobulus
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import Geometry, example, study_files


def test_slab_cli_and_export(tmp_path: Path) -> None:
    """Customized axes and reference volume survive a board round trip."""
    assert (
        main(
            [
                "study",
                "lobulus",
                "--rings",
                "1",
                "--height-um",
                "120",
                "--voxel-um",
                "15",
                "--radius-um",
                "240",
                "-o",
                str(tmp_path),
            ]
        )
        == 0
    )
    data = json.loads((tmp_path / "tissue.composition.json").read_text())
    schema = (
        Path(__file__).parents[2]
        / "src/voxstrata_models/data/model_composition.schema.json"
    )
    jsonschema.validate(data, json.loads(schema.read_text()))
    tissue = Composition.from_json(data)
    assert tissue.lobulus == Lobulus(rings=1, height_um=120, voxel_um=15, radius_um=240)
    assert tissue.voxel_volume == 15**3 / 1e15
    response = Service(tmp_path).composition_domains(
        {"geometry": "lobulus", "composition": data}
    )
    assert response["edge_um"] == 15
    assert "archive" in response
    files = study_files(Geometry.LOBULUS, tissue)
    scene = json.loads(files["scene.json"])
    assert scene["dimension"] == 3
    assert scene["mesh"]["axial"]["height_um"] == 120
    assert scene["mesh"]["rings"] == 1
    assert scene["mesh"]["lobule_radius_um"] == 240
    voxel = json.loads(files["study.json"])
    fem = json.loads(files["comparison.study.json"])
    assert voxel.pop("voxel")["voxel_um"] == 15
    assert voxel["cells"]["volumes"].pop("voxel") == "Vvoxel"
    assert fem == voxel
    assert "direction" not in fem["perfusion"]
    assert "k_along" not in fem["perfusion"]
    assert (
        fem["cells"]["parameters"][1]["value"]["map"]
        == scene["mesh"]["zonation"]["map"]
    )
    assert fem["cells"]["split_step"] == 2 * fem["time"]["dt"]
    with pytest.raises(ValueError, match="Vvoxel"):
        study_files(Geometry.LOBULUS, replace(tissue, voxel_volume=1e-9))


@pytest.mark.parametrize(
    "invalid",
    [
        {"layers": True},
        {"layers": -1},
        {"layers": 9},
        {"layers": 2, "height_um": 100},
        {"rings": True},
        {"rings": 5},
        {"jitter": 0.26},
        {"jitter": True},
        {"jitter": 0.25, "radius_um": 220},
        {"spacing_um": 0},
        {"seed": -1},
        {"voxel_um": 0},
        {"radius_um": 150},
        {"height_um": 101},
        {"mesh": "file"},
    ],
)
def test_bad_lobulus_settings(invalid: dict) -> None:
    data = example(Geometry.LOBULUS).to_json()
    with pytest.raises(CompositionError):
        Composition.from_json({**data, "lobulus": invalid})


def test_lobule_catalog(tmp_path: Path) -> None:
    """Copy the solver inputs and align transport halves without changing the source."""
    src = tmp_path / "testdata/studies/lobules"
    src.mkdir(parents=True)
    (src / "scene.json").write_text(json.dumps(Lobulus().scene()))
    (src / "source.xml").write_text("<sbml/>")
    study = {
        "version": "study/1",
        "scene": "scene.json",
        "perfusion": {
            "k_across": 0.0175,
            "k_along": 0.0156,
            "direction": {"map": "zonation"},
        },
        "fields": [{"id": "S", "boundaries": [{"tag": "portal_wall", "dirichlet": 5}]}],
        "cells": {
            "solver": "engine",
            "model": "source.xml",
            "outputs": ["protein"],
            "split_step": 15,
        },
        "time": {"dt": 10, "end": 300, "outputs": [0, 150, 300]},
        "mesh": {"refinements": 1},
    }
    source = src / "spt_flow.study.json"
    source.write_text(json.dumps(study))
    out = tmp_path / "voxel"
    assert export_lobules(tmp_path / "testdata", out) == 1
    index = json.loads((out / "index.json").read_text())
    entry = index["studies"]["lobules/spt_flow"]
    target = out / entry["voxel"]
    voxel = json.loads(target.read_text())
    assert voxel["voxel"] == {"voxel_um": 10, "precision": "double"}
    assert voxel["cells"] == {
        "solver": "batched",
        "model": "cell.xml",
        "split_step": 15,
    }
    assert (target.parent / "cell.xml").read_text() == "<sbml/>"
    assert voxel["time"]["dt"] == 2.5
    assert voxel["perfusion"] == {"k_across": 0.0175}
    assert "mesh" not in voxel
    comparison = json.loads((out / entry["comparison"]).read_text())
    assert "voxel" not in comparison
    assert comparison["cells"]["outputs"] == ["protein"]
    assert comparison["time"] == voxel["time"]
    assert json.loads(source.read_text()) == study
    with pytest.raises(ValueError, match="fresh"):
        export_lobules(tmp_path / "testdata", out)
    source.write_text(json.dumps({**study, "scene": "missing.json"}))
    failed = tmp_path / "failed"
    with pytest.raises(ValueError, match="Missing"):
        export_lobules(tmp_path / "testdata", failed)
    assert not failed.exists()


def test_native_lobulus_history(tmp_path: Path) -> None:
    """Reopen a three-dimensional injury study with native zonation and masks."""
    import os
    from base64 import b64decode

    import numpy as np
    import zarr

    from voxstrata_models.compose.runner import Simulator
    from voxstrata_models.compose.studies import injury_example

    binary = os.environ.get("VOXSTRATA_BIN")
    if not binary:
        pytest.skip("Set VOXSTRATA_BIN for the native lobulus simulation.")
    tissue = replace(injury_example(Geometry.LOBULUS), lobulus=Lobulus(height_um=100))
    result = Simulator(Path(binary), results=tmp_path).simulate(
        Geometry.LOBULUS, tissue
    )
    assert result["dims"] == [29, 33, 5]
    assert result["saved"]["geometry"] == "lobulus"
    assert result["residual"] < 1e-10
    assert Simulator(None, results=tmp_path).reopen(result["saved"]["id"]) == result
    store = zarr.open_group(result["saved"]["store"], mode="r")
    position = np.asarray(store["properties/zonation/0"])
    assert np.nanmin(position) < 0.1 and np.nanmax(position) > 0.9
    states = result["states"]
    dead = np.frombuffer(b64decode(result["fields"][states["necrotic"]]), dtype="<f4")
    tumor = np.frombuffer(b64decode(result["fields"][states["tumor"]]), dtype="<f4")
    assert np.isnan(dead).any() and np.nanmax(dead) > 0
    np.testing.assert_allclose(tumor, 0.25 * (1 - dead), atol=1e-6, equal_nan=True)


def test_seeded_four_ring_lobulus(tmp_path: Path) -> None:
    """Keep control heights and seed identical in voxel and comparison inputs."""
    out = tmp_path / "seeded"
    assert (
        main(
            [
                "study",
                "lobulus",
                "--rings",
                "4",
                "--seed",
                "42",
                "--jitter",
                "0.15",
                "--height-um",
                "100",
                "--spacing-um",
                "200",
                "-o",
                str(out),
            ]
        )
        == 0
    )
    data = json.loads((out / "tissue.composition.json").read_text())
    spec = Lobulus(rings=4, seed=42, jitter=0.15, height_um=100, spacing_um=200)
    assert Composition.from_json(data).lobulus == spec
    scene = json.loads((out / "scene.json").read_text())
    assert scene == spec.scene()
    mesh = scene["mesh"]
    assert mesh["jitter"] == 0.15 and mesh["seed"] == 42
    assert mesh["rings"] == 4 and mesh["axial"]["spacing_um"] == 200


def test_packed_export(tmp_path: Path) -> None:
    """A packed stack derives its height and has no finite-element representation."""
    from base64 import b64decode
    from io import BytesIO
    from zipfile import ZipFile

    assert (
        main(
            [
                "study",
                "lobulus",
                "--layers",
                "3",
                "--rings",
                "1",
                "--radius-um",
                "200",
                "--voxel-um",
                "25",
                "-o",
                str(tmp_path),
            ]
        )
        == 0
    )
    data = json.loads((tmp_path / "tissue.composition.json").read_text())
    spec = Lobulus(layers=3, rings=1, radius_um=200, voxel_um=25)
    assert Composition.from_json(data).lobulus == spec
    assert spec.stack_grid() == (49, 48, 40)
    schema = (
        Path(__file__).parents[2]
        / "src/voxstrata_models/data/model_composition.schema.json"
    )
    jsonschema.validate(data, json.loads(schema.read_text()))
    bundle = Service(tmp_path).composition_domains(
        {"geometry": "lobulus", "composition": data}
    )
    with ZipFile(BytesIO(b64decode(bundle["archive"]))) as archive:
        assert "comparison.study.json" not in archive.namelist()
        assert json.loads(archive.read("study.json"))["voxel"]["voxel_um"] == 25
        mesh = json.loads(archive.read("scene.json"))
        assert mesh["dimension"] == 3
        assert mesh["mesh"]["axial"] == {
            "layers": 3,
            "height_um": pytest.approx(700 * 2**0.5),
        }


def test_packed_native_volume(tmp_path: Path) -> None:
    """Check total occupied volume against 21 FCC primitive cells, including lumina."""
    import os

    import numpy as np
    import zarr

    from voxstrata_models.compose.runner import Simulator

    if not (binary := os.environ.get("VOXSTRATA_BIN")):
        pytest.skip("Set VOXSTRATA_BIN to run a packed lobulus study.")
    spec = Lobulus(layers=3, rings=1, radius_um=200, voxel_um=25)
    tissue = replace(
        example(Geometry.LOBULUS), lobulus=spec, voxel_volume=spec.voxel_um**3 / 1e15
    )
    sim = Simulator(Path(binary), results=tmp_path)
    run = sim.simulate(Geometry.LOBULUS, tissue)
    assert tuple(run["dims"]) == spec.stack_grid()
    assert run["residual"] < 1e-10
    props = zarr.open_group(run["saved"]["store"], mode="r")["properties"]
    assert isinstance(props, zarr.Group)
    occupied = np.asarray(props["tissue_fraction/0"]) + np.asarray(
        props["lumen_fraction/0"]
    )
    assert np.all((occupied >= 0) & (occupied <= 1))
    # Area of the equatorial hexagon times interlayer pitch.
    exact = 21 * 1.5 * np.sqrt(6) * spec.radius_um**3
    assert occupied.sum() * spec.voxel_um**3 == pytest.approx(exact, rel=0.005)
    zone = np.asarray(props["zonation/0"])
    for layer in (8, 19, 31):
        assert np.nanmin(zone[layer]) < 0.1 and np.nanmax(zone[layer]) > 0.9


def test_large_jittered_stack() -> None:
    """The preview budget does not constrain the study or board."""
    spec = Lobulus(layers=3, rings=1, radius_um=240, voxel_um=20, seed=42, jitter=0.12)
    model = replace(example(Geometry.LOBULUS), lobulus=spec, voxel_volume=20**3 / 1e15)
    assert Composition.from_json(model.to_json()).lobulus == spec
    assert spec.stack_grid() == (82, 81, 69)
    mesh = json.loads(study_files(Geometry.LOBULUS, model)["scene.json"])["mesh"]
    assert mesh["jitter"] == 0.12 and mesh["seed"] == 42
    assert mesh["axial"]["layers"] == 3


def test_long_study(tmp_path: Path) -> None:
    """High-quality mode refines space and time, preserving the short default."""
    assert (
        main(
            [
                "study",
                "lobulus",
                "--layers",
                "3",
                "--rings",
                "1",
                "--radius-um",
                "240",
                "--jitter",
                "0.12",
                "--seed",
                "42",
                "--high-quality",
                "-o",
                str(tmp_path),
            ]
        )
        == 0
    )
    study = json.loads((tmp_path / "study.json").read_text())
    assert study["time"] == {"dt": 0.03125, "end": 180, "outputs": list(range(181))}
    assert study["cells"]["split_step"] == 0.0625
    assert study["voxel"]["voxel_um"] == 10
    tissue = json.loads((tmp_path / "tissue.composition.json").read_text())
    assert tissue["Vvoxel"] == 1e-12
    with pytest.raises(ValueError, match="3D lobulus"):
        study_files(Geometry.LOBULUS, example(Geometry.LOBULUS), high_quality=True)


def test_long_study_export(tmp_path: Path) -> None:
    """The Run dialog ZIP and solver use the same timeline."""
    from base64 import b64decode
    from io import BytesIO
    from zipfile import ZipFile

    grid = Lobulus(layers=3, voxel_um=10, radius_um=240, rings=1)
    model = replace(example(Geometry.LOBULUS), lobulus=grid, voxel_volume=1e-12)
    service = Service(tmp_path)
    for long, count in [(False, 4), (True, 181)]:
        bundle = service.composition_domains(
            {
                "composition": model.to_json(),
                "geometry": "lobulus",
                "high_quality": long,
            }
        )
        with ZipFile(BytesIO(b64decode(bundle["archive"]))) as archive:
            times = json.loads(archive.read("study.json"))["time"]
            assert len(times["outputs"]) == count
            assert times["end"] == (180 if long else 20)
