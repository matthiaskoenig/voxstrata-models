"""Saved native grids stay full-sized when the editor reads a sampled preview."""

import base64
import json
from math import prod
from pathlib import Path

import numpy as np
import pytest
import zarr

from voxstrata_models.compose.runner import _preview_dims, preview


@pytest.mark.parametrize(
    "dims", [[2000, 1000, 1], [1, 2000, 1000], [1, 1, 500001], [723, 641, 292]]
)
def test_preview_budget(dims: list[int]) -> None:
    reduced = _preview_dims(dims)
    assert 0 < prod(reduced) <= 300_000
    assert all(1 <= n <= source for n, source in zip(reduced, dims, strict=True))
    assert _preview_dims([100, 100, 30]) == [100, 100, 30]


@pytest.mark.parametrize("dims", [[98, 96, 97], [8, 1, 1]])
def test_native_preview(tmp_path: Path, dims: list[int]) -> None:
    output = tmp_path / "run"
    output.mkdir()
    times = [0, 5, 20]
    store = zarr.open_group(output / "result.zarr", mode="w")
    store.attrs["voxstrata"] = {"times": times, "fields": ["S", "cells.dead"]}
    raw = np.arange(len(times) * prod(dims), dtype="<f4").reshape(
        len(times), *reversed(dims)
    )
    raw[:, :, :, 0] = np.nan
    # Match Voxstrata's sharded layout. Each shard covers several chunks.
    for name in ("S", "cells.dead"):
        store.create_array(
            f"fields/{name}/0", data=raw, chunks=(1, 32, 32, 32), shards=(1, 64, 64, 64)
        )
    domains = {"voxel_types": {"tissue": {"states": {"cell": {"necrotic": "dead"}}}}}
    (tmp_path / "domains.json").write_text(json.dumps(domains))
    summary = {
        "grid": {"dims": dims},
        "cells": {"split_steps": 160},
        "transport": [{"residual": -1e-12}],
    }
    result = preview(output, summary)
    sizes = result["dims"]
    assert result["steps"] == 160
    assert result["times"] == times
    assert result["states"] == {"necrotic": "cells.dead"}
    assert result["residual"] == 1e-12
    if prod(dims) <= 300_000:
        assert sizes == dims
        assert "source_dims" not in result
    else:
        assert result["source_dims"] == dims
        assert prod(sizes) <= 300_000
    axes = [
        np.floor((np.arange(n) + 0.5) * source / n).astype(int)
        for n, source in zip(sizes, dims, strict=True)
    ]
    expected = raw[np.ix_(np.arange(len(times)), *reversed(axes))]
    for key in ("S", "cells.dead"):
        field = np.frombuffer(base64.b64decode(result["fields"][key]), dtype="<f4")
        np.testing.assert_array_equal(field.reshape(expected.shape), expected)
        original = store[f"fields/{key}/0"]
        assert isinstance(original, zarr.Array) and original.shape == raw.shape


def test_long_preview(tmp_path: Path) -> None:
    """Retain endpoints and native values while bounding long result payloads."""
    output = tmp_path / "run"
    store = zarr.open_group(output / "result.zarr", mode="w")
    store.attrs["voxstrata"] = {"times": list(range(181)), "fields": ["S"]}
    raw = np.arange(181, dtype="<f4").reshape((181, 1, 1, 1))
    store.create_array("fields/S/0", data=raw)
    (tmp_path / "domains.json").write_text('{"voxel_types":{"tissue":{}}}')
    result = preview(
        output,
        {
            "grid": {"dims": [1, 1, 1]},
            "cells": {"split_steps": 2880},
            "transport": [{"residual": 0}],
        },
    )
    assert result["source_frames"] == 181
    assert len(result["times"]) == 13
    assert result["times"][0] == 0 and result["times"][-1] == 180
    values = np.frombuffer(base64.b64decode(result["fields"]["S"]), dtype="<f4")
    np.testing.assert_array_equal(values, result["times"])
