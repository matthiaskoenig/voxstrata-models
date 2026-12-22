"""Test the fixed work schedule and native timing accounting."""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from voxstrata_models.liver.hcc import MODEL_PATH
from voxstrata_models.studies import benchmark_hcc
from voxstrata_models.studies.benchmark_hcc import GRIDS, benchmark, measure, prepare
from voxstrata_models.studies.hcc_lenvatinib import SCENE, VOXEL_PHASES, write_json


def test_same_domain_and_schedule(tmp_path: Path) -> None:
    """Changing resolution only changes the scene's voxel spacing."""
    original = json.dumps(SCENE)
    studies = []
    for n in GRIDS:
        inputs = tmp_path / str(n)
        path = prepare(inputs, n)
        scene = json.loads((inputs / "scene.json").read_text())
        assert scene["mesh"]["voxel_um"] * n == pytest.approx(3000)
        assert scene["mesh"]["bounds_um"] == [[0, 0, 0], [3000, 3000, 3000]]
        assert (inputs / MODEL_PATH.name).read_bytes() == MODEL_PATH.read_bytes()
        studies.append(path.read_bytes())
    assert len(set(studies)) == 1
    assert json.dumps(SCENE) == original
    study = json.loads(studies[0])
    assert study["time"] == {
        "end": 86400,
        "dt": 112.5,
        "adaptive": False,
        "outputs": [0, 86400],
    }
    assert study["cells"]["split_step"] == 225
    assert study["voxel"]["cell_outputs"] == list(VOXEL_PHASES)
    assert study["voxel"]["fluxes"] == ["lenvatinib"]


def test_reject_duplicate_grids(tmp_path: Path) -> None:
    """Never overwrite benchmark results for an earlier case."""
    with pytest.raises(ValueError, match="distinct"):
        benchmark(tmp_path / "out", tmp_path / "binary", (20, 20))
    assert not (tmp_path / "out").exists()


def _write_result(tmp_path: Path) -> None:
    summary = {
        "grid": {"dims": [30, 30, 30], "voxel_um": 100},
        "threads": {"count": 4},
        "device": {"used": "cpu"},
        "cells": {
            "timings": {"setup": 0.1, "steps": 2.0},
            "split_steps": 384,
            "split_step": 225,
            "steps_accepted": 12000000,
        },
        "transport_batches": [
            {
                "steps": 768,
                "dt": 112.5,
                "timings": {"plan": 0.2, "steps": 6.0, "output": 0.4},
            }
        ],
        "transport": [{"diffusion": {"iterations_mean": 5.2}}],
        "phases": {"total": 10.0, "setup": 0.1, "observation": 0.1, "output": 1.5},
    }
    write_json(tmp_path / "summary.json", summary)
    store = tmp_path / "result.zarr"
    store.mkdir()
    meta = {
        "fields": [
            "lenvatinib",
            "flux.lenvatinib.x",
            "flux.lenvatinib.y",
            "flux.lenvatinib.z",
            "cells.f_sensitive",
            "cells.f_resistant",
            "cells.f_dead",
            *(f"cells.{key}" for key in VOXEL_PHASES),
        ],
        "times": [0, 86400],
        "provenance": {
            "runtimes": {"host_peak_bytes": 10000},
            "run": {"started_utc": "2026-01-01T00:00:00Z", "precision_used": "double"},
            "engine": {"profile": "release"},
            "infrastructure": dict.fromkeys(
                ("cpu", "cores", "os", "kernel", "memory_bytes"), 1
            ),
        },
    }
    write_json(store / "zarr.json", {"attributes": {"voxstrata": meta}})


def test_native_timings(tmp_path: Path) -> None:
    """Only cell and transport step times contribute to solver throughput."""
    _write_result(tmp_path)
    store = tmp_path / "result.zarr"
    meta = json.loads((store / "zarr.json").read_text())["attributes"]["voxstrata"]
    row = measure(tmp_path, 10.5, 30, 4)
    assert row["solve_s"] == 8.0
    assert row["voxel_splits_per_s"] == 30**3 * 384 / 8.0
    assert row["wall_s"] == 10.5
    assert row["output_wait_s"] == 1.5
    assert row["store_bytes"] == (store / "zarr.json").stat().st_size
    with pytest.raises(ValueError, match="schedule"):
        measure(tmp_path, 10.5, 30, 1)
    write_json(
        store / "zarr.json", {"attributes": {"voxstrata": {**meta, "fields": []}}}
    )
    with pytest.raises(ValueError, match="fields"):
        measure(tmp_path, 10.5, 30, 4)


def test_resume_validates_completed_runs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Reuse complete records, retry partial outputs and reject changed input or counts."""
    runs = []
    root = tmp_path / "results"
    binary = tmp_path / "voxstrata"
    binary.write_text("test")

    def execute(
        binary: Path, digest: str, study: Path, out: Path, threads: int
    ) -> float:
        runs.append(out.name)
        out.mkdir()
        if out.name == "run2":
            raise KeyboardInterrupt
        _write_result(out)
        return 10.5

    monkeypatch.setattr(benchmark_hcc, "_run", execute)
    with pytest.raises(KeyboardInterrupt):
        benchmark(root, binary, (30,), repeats=2)
    benchmark(root, binary, (30,), repeats=2, resume=True)
    assert runs == ["warmup", "run1", "run2", "run2-retry2"]
    assert len((root / "measurements.csv").read_text().splitlines()) == 3
    with pytest.raises(ValueError, match="hashes"):
        benchmark(root, binary, (30,), threads=3, repeats=2, resume=True)
    summary = root / "n30/run1/summary.json"
    changed = json.loads(summary.read_text())
    changed["cells"]["split_steps"] -= 1
    write_json(summary, changed)
    with pytest.raises(ValueError, match="schedule"):
        benchmark(root, binary, (30,), repeats=2, resume=True)
    binary.write_text("modified")
    with pytest.raises(ValueError, match="hashes"):
        benchmark(root, binary, (30,), repeats=2, resume=True)


@pytest.mark.skipif(os.name != "posix", reason="Uses POSIX signals and process groups")
@pytest.mark.parametrize("interrupt", [signal.SIGINT, signal.SIGTERM])
def test_interrupt_reaps_solver(tmp_path: Path, interrupt: signal.Signals) -> None:
    """A fake solver interrupts its controller, which must stop and reap the child."""
    binary = tmp_path / "fake"
    binary.write_text(
        f"#!/bin/sh\necho $$ > pid\nkill -{int(interrupt)} $PPID\nexec sleep 20\n"
    )
    binary.chmod(0o700)
    code = """
import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from voxstrata_models.studies.benchmark_hcc import _run, _sha256
binary = Path("fake").resolve()
try:
    _run(binary, _sha256(binary), Path("study"), Path("test"), 4)
except KeyboardInterrupt:
    sys.exit(0)
sys.exit(1)
"""
    source = Path(benchmark_hcc.__file__).resolve().parents[2]
    subprocess.run(
        [sys.executable, "-c", code, str(source)], cwd=tmp_path, check=True, timeout=15
    )
    with pytest.raises(ProcessLookupError):
        os.kill(int((tmp_path / "pid").read_text()), 0)
