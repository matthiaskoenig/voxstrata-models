"""Remote compute selection, background jobs and browser Studio delivery."""

import json
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread
from time import sleep

import pytest

from voxstrata_models.compose.compute import Target, remote_roots
from voxstrata_models.compose.runner import Simulator
from voxstrata_models.compose.server import create_server
from voxstrata_models.compose.studies import Geometry, example


def test_compute_targets(tmp_path: Path) -> None:
    """Lock SSH destinations and pass resource options to Slurm."""
    roots = remote_roots(["hu-hpc=/lustre/private", "hu-gpu=/data/private"])
    for entry in ("remote=/etc", "hu-gpu=../../bin", "hu-hpc=/xyz;xyz"):
        with pytest.raises(ValueError):
            remote_roots([entry])
    gpu = {"host": "hu-hpc", "device": "cuda", "threads": 4}
    for change in (
        {"threads": True},
        {"threads": 33},
        {"host": "local"},
        {"device": "auto"},
        {"host": "other"},
        {"path": "/tmp"},
    ):
        with pytest.raises(ValueError):
            Target.parse(gpu | change, roots)
    args = (Path("/root/voxstrata"), Path("study.json"), Path("run"))
    command = Target.parse(gpu, roots).command(*args)
    assert command[0] == "srun"
    assert {"--partition=gpu", "--gres=gpu:1", "--cpus-per-task=4", "cuda"} <= set(
        command
    )
    cpu = Target.parse(gpu | {"device": "cpu"}, roots).command(*args)
    assert "--partition=standard" in cpu and "--gres=gpu:1" not in cpu
    assert Target.parse(gpu | {"host": "hu-gpu"}, roots).command(*args)[0] == str(
        args[0]
    )
    sim = Simulator(Path("/bin/false"), results=tmp_path, remotes=roots)
    with pytest.raises(ValueError, match="sinusoid"):
        sim.simulate(Geometry.CHANNEL, example(Geometry.CHANNEL), target=gpu)


def test_failed_job(tmp_path: Path) -> None:
    """A solver failure survives polling without publishing partial output."""
    sim = Simulator(Path("/bin/false"), results=tmp_path)
    job = sim.simulate(Geometry.CHANNEL, example(Geometry.CHANNEL), background=True)
    for _ in range(500):
        current = sim.status(job["id"])
        if current.get("error"):
            break
        sleep(0.01)
    assert current["status"] == "failed"
    assert "exited" in current["error"]
    assert not sim.history()


def test_studio_ranges(tmp_path: Path) -> None:
    """Read Zarr shards by byte range without exposing files outside the store."""
    web = tmp_path / "web"
    web.mkdir()
    (web / "index.html").write_text("studio")
    sim = Simulator(None, results=tmp_path, studio_web=web)
    name = "20261226T235144204973Z-da0a96e01fda"
    store = tmp_path / name / "run/result.zarr"
    store.mkdir(parents=True)
    (tmp_path / name / "run.json").write_text(json.dumps({}))
    (store / "block").write_bytes(b"0123456789")
    (store / "outside").symlink_to(tmp_path / name / "run.json")
    server = create_server(tmp_path, port=0, simulator=sim)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        url = f"/studio/runs/{name}/result.zarr/"
        conn.request("GET", "/studio/?store=anything")
        assert conn.getresponse().read() == b"studio"
        conn.request("HEAD", url + "block")
        response = conn.getresponse()
        assert response.getheader("Content-Length") == "10" and not response.read()
        for header, expected in (("2-4", b"234"), ("-2", b"89"), ("8-", b"89")):
            conn.request("GET", url + "block", headers={"Range": "bytes=" + header})
            response = conn.getresponse()
            assert response.status == 206 and response.read() == expected
        conn.request("GET", url + "block", headers={"Range": "bytes=10-"})
        assert conn.getresponse().status == 416
        for path in (
            url + "outside",
            url + "%2e%2e/../run.json",
            "/studio/../web/index.html",
        ):
            conn.request("GET", path)
            assert conn.getresponse().status == 404
        conn.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()


def test_published_run_page(tmp_path: Path) -> None:
    """Serve only published stores, study files and solver summaries."""
    sim = Simulator(None, results=tmp_path, studio_web=tmp_path)
    name = "20261226T235144204973Z-da0a96e01fda"
    root = tmp_path / name
    (root / "run/result.zarr").mkdir(parents=True)
    (root / "run.json").write_text(
        json.dumps(
            {
                "geometry": "lobulus",
                "composition": "a<b",
                "created": "2026-12-27",
                "high_quality": True,
            }
        )
    )
    (root / "study.json").write_text(
        json.dumps(
            {
                "time": {"outputs": list(range(181)), "end": 180, "dt": 0.03125},
                "cells": {"split_step": 0.0625},
            }
        )
    )
    (root / "tissue.composition.json").write_text(
        json.dumps(
            {
                "lobulus": {
                    "layers": 3,
                    "rings": 1,
                    "radius_um": 240,
                    "jitter": 0.12,
                    "seed": 42,
                }
            }
        )
    )
    (root / "run/summary.json").write_text(
        json.dumps(
            {
                "grid": {
                    "dims": [163, 162, 137],
                    "voxel_um": 10,
                    "min_um": [-710, -686, -86],
                },
                "phases": {"total": 149},
                "cells": {"split_steps": 2880},
                "transport": [{"residual": 1e-16}],
                "perfusion": {"held": []},
                "device": {"precision": "double"},
            }
        )
    )
    server = create_server(tmp_path, port=0, simulator=sim)
    thread = Thread(target=server.serve_forever)
    thread.start()
    try:
        conn = HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        url = f"/studio/runs/{name}/"
        conn.request("GET", "/studio/runs/")
        listing = conn.getresponse().read()
        assert b"181 frames" in listing and b"3,617,622 voxels" in listing
        conn.request("GET", url)
        body = conn.getresponse().read()
        assert (
            b"a&lt;b" in body and b"p1.lines.flow=1" in body and b"p1.arrows=1" in body
        )
        for file in ("study.json", "summary.json"):
            conn.request("GET", url + file)
            assert conn.getresponse().status == 200
        conn.request("GET", url + "tissue.composition.json")
        assert conn.getresponse().status == 404
        conn.close()
    finally:
        server.shutdown()
        thread.join()
        server.server_close()
