"""Run native voxel studies and read their native concentration grids."""

import base64
import json
import os
import re
import subprocess
from collections.abc import Callable
from dataclasses import asdict, dataclass, field
from datetime import UTC, datetime
from math import prod
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock, Thread
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

from voxstrata_models.compose.compute import Target, execute, remote_roots, remote_run
from voxstrata_models.compose.format import Composition
from voxstrata_models.compose.studies import Geometry, cube_available, write_study


def run_voxels(binary: Path, study: Path, output: Path) -> dict[str, Any]:
    """Run a local CPU study with the default settings."""
    output.mkdir(parents=True, exist_ok=False)
    execute(Target().command(binary, study, output))
    return _summary(output, "cpu")


def _summary(output: Path, device: str) -> dict[str, Any]:
    summary = json.loads((output / "summary.json").read_text())
    if summary.get("version") != "voxel-summary/3":
        raise ValueError("Expected a Voxstrata voxel-summary/3 result.")
    if summary["device"]["used"] != device:
        raise ValueError(f"Voxstrata did not use the requested {device} device.")
    return summary


_PREVIEW_VOXELS = 300_000


def _preview_dims(source: list[int], budget: int = _PREVIEW_VOXELS) -> list[int]:
    """Fit the same extent into the preview budget, keeping thin axes visible."""
    if len(source) != 3 or any(type(n) is not int or n <= 0 for n in source):
        raise ValueError("Invalid Voxstrata grid dimensions.")
    if prod(source) <= budget:
        return source
    longest = max(source)

    def scaled(side: int) -> list[int]:
        return [max(1, round(n * side / longest)) for n in source]

    # Find the largest common scale that fits, including rounding and singleton axes.
    low, high = 1, longest
    while high - low > 1:
        mid = (low + high) // 2
        if prod(scaled(mid)) <= budget:
            low = mid
        else:
            high = mid
    return scaled(low)


def _flow_view(grid: dict[str, Any], high_quality: bool) -> dict[str, str]:
    """Start the reference volumes during the inlet transient, with a translucent scalar."""
    view = {
        "p1.view": "3d",
        "p1.mode": "volume",
        "clip": "0",
        "p1.lines.flow": "1",
        "p1.arrows": "1",
    }
    if high_quality:
        edge = grid["voxel_um"]
        center = [
            lo + 0.5 * n * edge
            for lo, n in zip(grid["min_um"], grid["dims"], strict=True)
        ]
        distance = 1.65 * max(grid["dims"]) * edge
        view.update(
            {
                "cam": ",".join(f"{v:.6g}" for v in [*center, 36, 23, distance]),
                "volume.density": "0.012",
                "bounds.shown": "0",
                "time": "8",
            }
        )
    return view


def preview(output: Path, summary: dict[str, Any]) -> dict[str, Any]:
    """Read native values in t, z, y, x order, sampling large grids at bin centers."""
    import numpy as np
    import zarr

    store = zarr.open_group(output / "result.zarr", mode="r")
    metadata = store.attrs["voxstrata"]
    if not isinstance(metadata, dict):
        raise ValueError("Invalid Voxstrata store metadata.")
    times, names = metadata.get("times"), metadata.get("fields")
    if not isinstance(times, list) or not isinstance(names, list):
        raise ValueError("Missing Voxstrata output times or fields.")
    source_dims = summary["grid"]["dims"]
    if not times:
        raise ValueError("The simulation has no output frames.")
    # Keep short studies intact. For long runs resolve the early inlet transient
    # more densely, while keeping both endpoints and the same total byte budget.
    frames = list(range(len(times)))
    if len(times) > 13:
        frames = sorted({round((len(times) - 1) * (i / 12) ** 2) for i in range(13)})
    budget = min(_PREVIEW_VOXELS, 4 * _PREVIEW_VOXELS // len(frames))
    dims = _preview_dims(source_dims, budget)
    # Match the probe and Studio slice in VoxelResults.vue. Coarser Zarr levels
    # contain block means, which do not identify a single native voxel.
    indices = tuple(
        ((2 * np.arange(size) + 1) * original) // (2 * size)
        for size, original in zip(reversed(dims), reversed(source_dims), strict=True)
    )
    array = np.empty((len(frames), *reversed(dims)), dtype="<f4")
    fields = {}
    for key in names:
        source = store[f"fields/{key}/0"]
        if not isinstance(source, zarr.Array) or source.shape != (
            len(times),
            *reversed(source_dims),
        ):
            raise ValueError(f"Unexpected grid shape for {key}.")
        if dims == source_dims and len(frames) == len(times):
            array[:] = source[:]
        else:
            # Select before materializing. Never load a full-resolution time series.
            for row, frame in enumerate(frames):
                array[row] = source.oindex[frame, *indices]
        fields[key] = base64.b64encode(array).decode()
    domains = json.loads((output.parent / "domains.json").read_text())
    bindings = domains["voxel_types"]["tissue"].get("states", {})
    states = {
        key: f"cells.{sid}"
        for phase in bindings.values()
        for key, sid in phase.items()
        if f"cells.{sid}" in fields
    }
    return {
        "states": states,
        "dims": dims,
        **({"source_dims": source_dims} if dims != source_dims else {}),
        **({"source_frames": len(times)} if len(frames) != len(times) else {}),
        "times": [times[i] for i in frames],
        "fields": fields,
        "residual": max(abs(t["residual"]) for t in summary["transport"]),
        "steps": summary["cells"]["split_steps"],
    }


@dataclass
class Simulator:
    """Server-owned executable and vessel fixture, never supplied by a browser."""

    binary: Path | None
    vessels: Path | None = None
    results: Path = Path("build/runs")
    studio: Path | None = None
    studio_web: Path | None = None
    remotes: dict[str, Path] = field(default_factory=dict)
    _job: dict[str, Any] = field(default_factory=dict, init=False)

    def __post_init__(self) -> None:
        """Permit one native test at a time."""
        self.remotes = remote_roots(
            [f"{host}={root}" for host, root in self.remotes.items()]
        )
        self._lock = Lock()
        self._state = Lock()
        self.results = self.results.resolve()

    def available(self, geometry: Geometry) -> bool:
        """Whether the server is configured to run this geometry."""
        return (
            self.binary is not None
            and self.binary.is_file()
            and os.access(self.binary, os.X_OK)
            and (geometry != Geometry.TREES or cube_available(self.vessels))
        )

    @property
    def has_studio(self) -> bool:
        """Whether the server can launch its local Studio viewer."""
        return bool(
            self.studio and self.studio.is_file() and os.access(self.studio, os.X_OK)
        )

    def _directory(self, run_id: object) -> Path:
        if not isinstance(run_id, str) or not re.fullmatch(
            r"[0-9]{8}T[0-9]{12}Z-[a-f0-9]{12}", run_id
        ):
            raise ValueError("Invalid run ID.")
        directory = self.results / run_id
        store = directory / "run/result.zarr"
        if store.resolve() != store or not store.is_dir():
            raise ValueError("Saved result is unavailable.")
        return directory

    def store(self, run_id: object) -> Path:
        """Resolve only a published run's native store."""
        directory = self._directory(run_id)
        if not (directory / "run.json").is_file():
            raise ValueError("Unpublished result.")
        return directory / "run/result.zarr"

    def _info(self, directory: Path) -> dict[str, Any]:
        info = json.loads((directory / "run.json").read_text())
        study = json.loads((directory / "study.json").read_text())
        summary = json.loads((directory / "run/summary.json").read_text())
        tissue = json.loads((directory / "tissue.composition.json").read_text())
        schedule = study["time"]
        return {
            "id": directory.name,
            "geometry": info["geometry"],
            "composition": info["composition"],
            "created": info["created"],
            "store": str(directory / "run/result.zarr"),
            "studio": self.has_studio,
            "web": self.studio_web is not None,
            **info.get("target", asdict(Target())),
            "grid": summary["grid"],
            "lobulus": tissue.get("lobulus"),
            "high_quality": info.get("high_quality", False),
            "flow_view": _flow_view(summary["grid"], info.get("high_quality", False)),
            "frames": len(schedule["outputs"]),
            "duration_s": schedule["end"],
            "dt_s": schedule["dt"],
            "split_step_s": study["cells"]["split_step"],
            "runtime_s": summary["phases"]["total"],
            "precision": summary["device"]["precision"],
        }

    def details(self, run_id: object) -> dict[str, Any]:
        """Return the saved schedule and size without decoding voxel fields."""
        return self._info(self._directory(run_id))

    def history(self) -> list[dict[str, Any]]:
        """Newest completed runs first, skipping incomplete or removed stores."""
        entries = []
        for manifest in sorted(self.results.glob("*/run.json"), reverse=True):
            try:
                entries.append(self._info(self._directory(manifest.parent.name)))
            except ValueError, KeyError, TypeError, OSError:
                continue
        return entries

    def reopen(self, run_id: object) -> dict[str, Any]:
        """Reconstruct a preview directly from a completed store."""
        directory = self._directory(run_id)
        output = directory / "run"
        info = self._info(directory)
        summary = json.loads((output / "summary.json").read_text())
        data = preview(output, summary)
        return {**data, "saved": info}

    def launch(
        self, run_id: object, field: object, time: object, depth: object
    ) -> None:
        """Open an existing field with the configured local desktop application."""
        if not self.studio or not self.has_studio:
            raise ValueError("Configure --studio to launch Voxstrata Studio.")
        info = self._info(self._directory(run_id))
        store = Path(info["store"])
        metadata = json.loads((store / "zarr.json").read_text())["attributes"][
            "voxstrata"
        ]
        if (
            not isinstance(field, str)
            or not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_.]*", field)
            or field not in metadata["fields"]
        ):
            raise ValueError("Unknown result field.")
        if type(time) not in (int, float) or time not in metadata["times"]:
            raise ValueError("Unknown output time.")
        grid = metadata["grid"]
        if type(depth) is not int or not 0 <= depth < grid["dims"][2]:
            raise ValueError("Unknown slice.")
        z = grid["min_um"][2] + (depth + 0.5) * grid["voxel_um"]
        link = "?" + urlencode(
            {"store": str(store), "p1.var": field, "time": time, "slice": f"z:{z}"}
        )
        subprocess.Popen(
            [str(self.studio), link],
            start_new_session=True,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    def status(self, job_id: object = None) -> dict[str, Any]:
        """Return a consistent snapshot, including after a browser reconnect."""
        with self._state:
            if job_id is not None and job_id != self._job.get("id"):
                raise ValueError("Unknown simulation job.")
            return self._job.copy()

    def _publish(
        self,
        geometry: Geometry,
        composition: Composition,
        target: Target,
        progress: Callable[[str], None],
        high_quality: bool,
    ) -> dict[str, Any]:
        if self.binary is None:
            raise ValueError("Configure --simulator to run a new study.")
        self.results.mkdir(parents=True, exist_ok=True)
        with TemporaryDirectory(dir=self.results, prefix=".running-") as directory:
            vessels = self.vessels if geometry == Geometry.TREES else None
            path = write_study(
                geometry,
                Path(directory),
                composition,
                vessels,
                portable=target.host != "local",
                high_quality=high_quality,
            )
            output = path.parent / "run"
            if target.host == "local":
                progress("Running locally · CPU")
                output.mkdir()
                execute(target.command(self.binary, path, output))
            else:
                remote_run(self.remotes[target.host], target, path, output, progress)
            summary = _summary(output, target.device)
            if not (output / "result.zarr/zarr.json").is_file():
                raise ValueError("Missing native result store.")
            now = datetime.now(UTC)
            saved = self.results / f"{now:%Y%m%dT%H%M%S%fZ}-{uuid4().hex[:12]}"
            info = {
                "geometry": geometry,
                "composition": composition.id,
                "created": now.isoformat(),
                "target": asdict(target),
                "high_quality": high_quality,
                "grid": summary["grid"],
            }
            (path.parent / "run.json").write_text(json.dumps(info))
            path.parent.rename(saved)
            return self._info(saved)

    def simulate(
        self,
        geometry: Geometry,
        composition: Composition,
        *,
        target: object = None,
        background: bool = False,
        high_quality: bool = False,
    ) -> dict[str, Any]:
        """Serialize solver jobs and publish complete native stores atomically."""
        request = Target.parse(target, self.remotes)
        if geometry == Geometry.CHANNEL and request.device == "cuda":
            raise ValueError("The avascular 1D sinusoid requires a CPU.")
        if not self._lock.acquire(blocking=False):
            raise ValueError("A voxel simulation is already running.")
        if not background:
            try:
                saved = self._publish(
                    geometry, composition, request, lambda _: None, high_quality
                )
                return self.reopen(saved["id"])
            finally:
                self._lock.release()

        def update(status: str, **details: object) -> None:
            with self._state:
                self._job.update(status=status, **details)

        def work() -> None:
            try:
                saved = self._publish(
                    geometry, composition, request, update, high_quality
                )
                update("complete", saved=saved)
            except Exception as err:
                update("failed", error=str(err) or type(err).__name__)
            finally:
                self._lock.release()

        job = {"id": uuid4().hex, "status": "Preparing study"}
        with self._state:
            self._job = job.copy()
        try:
            Thread(target=work, name="voxel-run").start()
        except RuntimeError as err:
            update("failed", error=str(err))
            self._lock.release()
            raise
        return job
