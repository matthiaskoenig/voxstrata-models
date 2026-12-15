"""Measure the CPU cost of one simulated day on a fixed physical HCC domain."""

import argparse
import hashlib
import json
import math
import os
import shutil
import signal
import subprocess
from copy import deepcopy
from itertools import pairwise
from pathlib import Path
from time import perf_counter
from types import FrameType
from typing import Any

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.hcc import MODEL_PATH
from voxstrata_models.studies.hcc_lenvatinib import (
    DAY,
    SCENE,
    STATES,
    VOXEL_PHASES,
    Benchmark,
    generate,
    write_json,
)

GRIDS = (10, 20, 30, 60, 100)
SPLIT_S = 225
BATH_NM = 4.0


def _sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def prepare(directory: Path, n: int) -> Path:
    """Hold geometry, bath and solve cadence fixed, saving just two frames."""
    if n < 6:
        raise ValueError("Use at least six voxels per edge to resolve the seed.")
    scene: dict[str, Any] = deepcopy(SCENE)
    scene["mesh"]["voxel_um"] = 3000 / n
    study = Benchmark(days=1, split_s=SPLIT_S).study(BATH_NM)
    study["time"]["outputs"] = [0, DAY]
    directory.mkdir(parents=True, exist_ok=False)
    write_json(directory / "scene.json", scene)
    shutil.copyfile(MODEL_PATH, directory / MODEL_PATH.name)
    path = directory / "4nM.study.json"
    write_json(path, study)
    return path


def measure(
    directory: Path, wall: float, n: int, threads: int, *, full_study: bool = False
) -> dict[str, Any]:
    """Read disjoint native step counters, setup and exposed output time."""
    summary = json.loads((directory / "summary.json").read_text())
    store = directory / "result.zarr"
    meta = json.loads((store / "zarr.json").read_text())["attributes"]["voxstrata"]
    provenance = meta["provenance"]
    cells = summary["cells"]
    (transport,) = summary["transport_batches"]
    fields = {
        "lenvatinib",
        *(f"flux.lenvatinib.{axis}" for axis in "xyz"),
        *(f"cells.{key}" for key in (*STATES, *VOXEL_PHASES)),
    }
    if full_study:
        study = Benchmark().study(BATH_NM)
        times = study["time"]["outputs"]
        split = study["cells"]["split_step"]
        steps = sum(math.ceil((b - a) / split) for a, b in pairwise(times))
    else:
        times, split, steps = [0, DAY], SPLIT_S, DAY // SPLIT_S
    if (
        set(meta["fields"]) != fields
        or summary["grid"]["dims"] != [n] * 3
        or summary["threads"]["count"] != threads
        or summary["device"]["used"] != "cpu"
        or summary["grid"]["voxel_um"] != 3000 / n
        or meta["times"] != times
        or cells["split_step"] != split
        or transport["dt"] != split / 2
        or cells["split_steps"] != steps
        or transport["steps"] != 2 * steps
    ):
        raise ValueError(
            f"Unexpected benchmark fields, geometry or schedule in {directory}"
        )
    phases = summary["phases"]
    solve = cells["timings"]["steps"] + transport["timings"]["steps"]
    return {
        "n": n,
        "voxels": n**3,
        "spacing_um": summary["grid"]["voxel_um"],
        "split_steps": cells["split_steps"],
        "transport_steps": transport["steps"],
        "cell_steps_accepted": cells["steps_accepted"],
        "mean_cg_iterations": summary["transport"][0]["diffusion"]["iterations_mean"],
        "wall_s": wall,
        "native_total_s": phases["total"],
        "setup_s": phases["setup"],
        "cell_setup_s": cells["timings"]["setup"],
        "transport_plan_s": transport["timings"]["plan"],
        "cell_s": cells["timings"]["steps"],
        "transport_s": transport["timings"]["steps"],
        "solve_s": solve,
        "observation_s": phases["observation"],
        "output_wait_s": phases["output"],
        "voxel_splits_per_s": n**3 * cells["split_steps"] / solve,
        "peak_host_bytes": provenance["runtimes"]["host_peak_bytes"],
        "store_bytes": sum(p.stat().st_size for p in store.rglob("*") if p.is_file()),
        "started_utc": provenance["run"]["started_utc"],
        "frames": len(meta["times"]),
    }


def plot(frame: pd.DataFrame, path: Path) -> None:
    """Compare median time and solver throughput on each measured grid."""
    data = frame.groupby("n").median(numeric_only=True)
    chart = Chart(900, 355, rows=1, columns=2)
    x = ChartAxis(label="Voxels per edge", ticks=list(data.index))
    time = chart.plot(
        0,
        0,
        title="Time for 24 simulated hours",
        x=x,
        y=ChartAxis(label="Seconds", scale="log", grid=True),
    )
    for key, label, color in (
        ("wall_s", "Wall", "#283f6f"),
        ("transport_s", "Transport", "#007f79"),
        ("cell_s", "Cells", "#bf5824"),
    ):
        time.curve(data.index, data[key], label=label, color=color, marker="circle")
    rate = chart.plot(
        0,
        1,
        title="Combined solver throughput",
        x=x,
        y=ChartAxis(label="Million voxel splits/s", min=0, grid=True),
    )
    rate.curve(
        data.index, data.voxel_splits_per_s / 1e6, color="#007f79", marker="circle"
    )
    chart.save(path)


def _run(binary: Path, digest: str, study: Path, out: Path, threads: int) -> float:
    if _sha256(binary) != digest:
        raise ValueError("Engine changed during benchmark.")
    command = [
        str(binary),
        "run",
        str(study),
        "--out",
        str(out),
        "--device",
        "cpu",
        "--threads",
        str(threads),
    ]
    # Isolate this invocation so cancellation never signals unrelated runs.
    child: subprocess.Popen[bytes] | None = None
    interrupted = False

    def stop(signum: int, frame: FrameType | None) -> None:
        nonlocal interrupted
        if not interrupted:
            interrupted = True
            if child is not None:
                raise KeyboardInterrupt

    old_term = signal.signal(signal.SIGTERM, stop)
    old_int = signal.signal(signal.SIGINT, stop)
    try:
        with out.with_suffix(".log").open("x") as log:
            start = perf_counter()
            child = subprocess.Popen(
                command,
                stdout=log,
                stderr=subprocess.STDOUT,
                start_new_session=True,
            )
            try:
                if interrupted:
                    raise KeyboardInterrupt
                code = child.wait()
                if code:
                    raise subprocess.CalledProcessError(code, command)
                return perf_counter() - start
            finally:
                if child.poll() is None:
                    if os.name == "posix":
                        os.killpg(child.pid, signal.SIGTERM)
                    else:
                        child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        if os.name == "posix":
                            os.killpg(child.pid, signal.SIGKILL)
                        else:
                            child.kill()
                        child.wait()
    finally:
        signal.signal(signal.SIGINT, old_int)
        signal.signal(signal.SIGTERM, old_term)


def _trial(
    binary: Path,
    digest: str,
    study: Path,
    out: Path,
    n: int,
    threads: int,
    *,
    full_study: bool = False,
) -> tuple[Path, dict[str, Any]]:
    """Reuse only finished, validated measurements, preserving incomplete attempts."""
    signature = {
        "binary": digest,
        "study": _sha256(study),
        "scene": _sha256(study.parent / "scene.json"),
        "model": _sha256(study.parent / MODEL_PATH.name),
        "threads": threads,
        "n": n,
    }
    attempt = out
    index = 1
    while attempt.exists() or attempt.with_suffix(".log").exists():
        checkpoint = attempt / "measurement.json"
        if checkpoint.is_file():
            saved = json.loads(checkpoint.read_text())
            if saved["signature"] != signature:
                raise ValueError(f"Benchmark input changed for {attempt}")
            counters = saved["counters"]
            break
        index += 1
        attempt = out.with_name(f"{out.name}-retry{index}")
    else:
        counters = {}
        if os.name == "posix":
            import resource

            counters["load_1m_start"] = os.getloadavg()[0]
            before = resource.getrusage(resource.RUSAGE_CHILDREN)
        counters["wall_s"] = _run(binary, digest, study, attempt, threads)
        if os.name == "posix":
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            counters.update(
                {
                    "load_1m_end": os.getloadavg()[0],
                    "cpu_user_s": after.ru_utime - before.ru_utime,
                    "cpu_system_s": after.ru_stime - before.ru_stime,
                }
            )

    row = measure(attempt, counters["wall_s"], n, threads, full_study=full_study)
    checkpoint = attempt / "measurement.json"
    record = {
        "signature": signature,
        "counters": counters,
        "summary": _sha256(attempt / "summary.json"),
        "metadata": _sha256(attempt / "result.zarr/zarr.json"),
        "store_bytes": row["store_bytes"],
    }
    if checkpoint.exists():
        if json.loads(checkpoint.read_text()) != record:
            raise ValueError(f"Native results changed for {attempt}")
    else:
        pending = checkpoint.with_suffix(".tmp")
        write_json(pending, record)
        pending.replace(checkpoint)
    return attempt, {**row, **counters}


def run_full_study(root: Path, binary: Path) -> None:
    """Time one isolated production study with the same engine, model and host settings."""
    info = json.loads((root / "environment.json").read_text())
    if _sha256(MODEL_PATH) != info["sbml_sha256"]:
        raise ValueError("SBML changed during benchmark.")
    folder = root / "full"
    folder.mkdir(exist_ok=True)
    study = folder / "inputs/4nM.study.json"
    if not study.exists():
        (study,) = generate(folder / "inputs", Benchmark(), (BATH_NM,))
    if (
        json.loads(study.read_text()) != Benchmark().study(BATH_NM)
        or json.loads((study.parent / "scene.json").read_text()) != SCENE
        or _sha256(study.parent / MODEL_PATH.name) != info["sbml_sha256"]
    ):
        raise ValueError("Full study inputs differ from the reference protocol.")
    out = folder / "run"
    threads = info["threads"]
    out, row = _trial(
        binary, info["binary_sha256"], study, out, 30, threads, full_study=True
    )
    shutil.copyfile(out / "summary.json", root / "study-summary.json")
    write_json(
        root / "study-timing.json",
        {
            "study_sha256": _sha256(study),
            "scene_sha256": _sha256(study.parent / "scene.json"),
            **row,
        },
    )
    print(f"30³, full study, {row['wall_s']:.3f} s", flush=True)


def benchmark(
    root: Path,
    binary: Path,
    grids: tuple[int, ...] = GRIDS,
    threads: int = 4,
    repeats: int = 3,
    *,
    resume: bool = False,
) -> None:
    """Run a separate warm-up, then sequential measured rounds in fresh processes."""
    if (
        threads < 1
        or repeats < 1
        or not grids
        or len(set(grids)) != len(grids)
        or min(grids) < 6
    ):
        raise ValueError(
            "Use distinct grid sizes >= 6 and positive thread and repeat counts."
        )
    binary_hash = _sha256(binary)
    model_hash = _sha256(MODEL_PATH)
    manifest = root / "protocol.json"
    protocol = {
        "binary": binary_hash,
        "model": model_hash,
        "grids": list(grids),
        "threads": threads,
        "repeats": repeats,
    }
    if resume:
        inputs = {n: root / f"n{n}/inputs/4nM.study.json" for n in grids}
    else:
        root.mkdir(parents=True, exist_ok=False)
        inputs = {n: prepare(root / f"n{n}" / "inputs", n) for n in grids}
    protocol["inputs"] = {
        str(n): [_sha256(study), _sha256(study.parent / "scene.json")]
        for n, study in inputs.items()
    }
    if resume:
        if json.loads(manifest.read_text()) != protocol:
            raise ValueError(
                "Benchmark settings or hashes differ from the original run."
            )
    else:
        write_json(manifest, protocol)
    if any(
        _sha256(path.parent / MODEL_PATH.name) != model_hash for path in inputs.values()
    ):
        raise ValueError("SBML changed while preparing inputs.")
    rows = []
    for repeat in range(repeats + 1):
        for n in grids if repeat else (min(grids),):
            out = inputs[n].parent.parent / ("warmup" if not repeat else f"run{repeat}")
            out, row = _trial(binary, binary_hash, inputs[n], out, n, threads)
            print(f"{n}³, round {repeat}, {row['wall_s']:.3f} s", flush=True)
            if not repeat:
                meta = json.loads((out / "result.zarr/zarr.json").read_text())
                info = meta["attributes"]["voxstrata"]["provenance"]
                host = info["infrastructure"]
                write_json(
                    root / "environment.json",
                    {
                        "engine": info["engine"],
                        "fields": meta["attributes"]["voxstrata"]["fields"],
                        "binary_sha256": binary_hash,
                        "sbml_sha256": model_hash,
                        "hardware": {
                            k: host[k]
                            for k in ("cpu", "cores", "os", "kernel", "memory_bytes")
                        },
                        "precision": info["run"]["precision_used"],
                        "threads": threads,
                        "warmup": row,
                        "study_sha256": _sha256(inputs[n]),
                        "scene_sha256": {
                            str(k): _sha256(p.parent / "scene.json")
                            for k, p in inputs.items()
                        },
                    },
                )
                continue
            rows.append({"repeat": repeat, **row})
            pd.DataFrame(rows).to_csv(root / "measurements.csv", index=False)
    plot(pd.DataFrame(rows), root / "scaling.png")


def main() -> None:
    """Benchmark a specified local Voxstrata executable."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--grids", nargs="+", type=int, default=GRIDS)
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Verify and reuse completed trials in this directory.",
    )
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument(
        "--full-study",
        action="store_true",
        help="Also time one 168-day study on the 30³ grid.",
    )
    args = parser.parse_args()
    benchmark(
        args.directory,
        args.binary.resolve(),
        tuple(args.grids),
        args.threads,
        args.repeats,
        resume=args.resume,
    )
    if args.full_study:
        run_full_study(args.directory, args.binary.resolve())


if __name__ == "__main__":
    main()
