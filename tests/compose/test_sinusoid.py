"""One physical sinusoid, independent of the chosen voxel count."""

import json
import os
from dataclasses import replace
from pathlib import Path

import numpy as np
import pytest

from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.format import Composition, CompositionError
from voxstrata_models.compose.runner import run_voxels
from voxstrata_models.compose.sinusoid import Sinusoid
from voxstrata_models.compose.studies import Geometry, example, write_study


@pytest.mark.parametrize("voxels", [2, 13, 128])
def test_sinusoid_cli(tmp_path: Path, voxels: int) -> None:
    assert (
        main(
            [
                "study",
                "channel",
                "--voxels",
                str(voxels),
                "--portal",
                "0.9",
                "--central",
                "0.2",
                "-o",
                str(tmp_path),
            ]
        )
        == 0
    )
    tissue = Composition.from_json(
        json.loads((tmp_path / "tissue.composition.json").read_text())
    )
    assert tissue.sinusoid == Sinusoid(voxels, 0.9, 0.2)
    edge = 800 / voxels
    assert tissue.voxel_volume == edge**3 / 1e15
    mesh = json.loads((tmp_path / "scene.json").read_text())["mesh"]
    assert mesh["bounds_um"][1] == [800, edge, edge]
    assert mesh["voxel_um"] == edge
    study = json.loads((tmp_path / "study.json").read_text())
    params = {p["id"]: p["value"] for p in study["cells"]["parameters"]}
    assert params["pattern"] == 7
    assert params["position"]["points"] == [[0, 0], [1, 1]]
    assert params["protein_ext"] == {"map": "zonation", "points": [[0, 0.9], [1, 0.2]]}
    assert study["time"]["dt"] * 10 <= edge * 0.2


@pytest.mark.parametrize(
    "settings",
    [
        {"voxels": 1},
        {"voxels": 129},
        {"voxels": 3.5},
        {"portal": -1},
        {"central": 2},
        {"portal": True},
        {"extra": 0},
    ],
)
def test_invalid_profile(settings: dict) -> None:
    with pytest.raises(CompositionError):
        Composition.from_json(
            {**example(Geometry.CHANNEL).to_json(), "sinusoid": settings}
        )


def test_native_sinusoid_zonation(tmp_path: Path) -> None:
    """Exercise the voxel-centre coordinate and its effect on SPT product."""
    import zarr

    if not (binary := os.environ.get("VOXSTRATA_BIN")):
        pytest.skip("Set VOXSTRATA_BIN to test sinusoid zonation.")
    product = []
    for case, endpoints in enumerate(((0.1, 1.0), (1.0, 0.1))):
        folder = tmp_path / str(case)
        profile = Sinusoid(13, *endpoints)
        model = replace(
            example(Geometry.CHANNEL),
            sinusoid=profile,
            voxel_volume=profile.voxel_um**3 / 1e15,
        )
        path = write_study(Geometry.CHANNEL, folder, model)
        summary = run_voxels(Path(binary), path, folder / "run")
        assert summary["grid"]["dims"] == [13, 1, 1]
        store = zarr.open_group(folder / "run/result.zarr", mode="r")
        position = np.asarray(store["properties/zonation/0"]).ravel()
        np.testing.assert_allclose(position, (np.arange(13) + 0.5) / 13)
        product.append(np.asarray(store["fields/cells.P/0"])[-1].ravel())
    assert not np.allclose(*product)
