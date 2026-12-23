"""Run the two fixed voxel tests and read their native concentration grids."""

import base64
import json
import os
import re
import subprocess
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Lock
from typing import Any
from urllib.parse import urlencode
from uuid import uuid4

from voxstrata_models.compose.format import Composition
from voxstrata_models.compose.studies import Geometry, write_study


def run_voxels(binary: Path, study: Path, output: Path) -> dict[str, Any]:
    """Run on a CPU, explicitly selecting the voxel engine and a fresh output."""
    output.mkdir(parents=True, exist_ok=False)
    command = [
        str(binary),
        "run",
        str(study),
        "--engine",
        "voxel",
        "--device",
        "cpu",
        "--threads",
        "2",
        "--out",
        str(output),
    ]
    completed = subprocess.run(command, capture_output=True, text=True, timeout=120)
    if completed.returncode:
        raise ValueError((completed.stderr or completed.stdout).strip()[-1000:])
    summary = json.loads((output / "summary.json").read_text())
    if summary.get("version") != "voxel-summary/3":
        raise ValueError("Expected a Voxstrata voxel-summary/3 result.")
    return summary


def preview(output: Path, summary: dict[str, Any]) -> dict[str, Any]:
    """Read the fixed output frames in t, z, y, x order, as native concentrations or dimensionless fractions."""
    import numpy as np
    import zarr

    store = zarr.open_group(output / "result.zarr", mode="r")
    metadata = store.attrs["voxstrata"]
    if not isinstance(metadata, dict):
        raise ValueError("Invalid Voxstrata store metadata.")
    times, names = metadata.get("times"), metadata.get("fields")
    if not isinstance(times, list) or not isinstance(names, list):
        raise ValueError("Missing Voxstrata output times or fields.")
    dims = summary["grid"]["dims"]
    fields = {}
    for key in names:
        array = np.asarray(store[f"fields/{key}/0"], dtype="<f4")
        if array.shape != (len(times), *reversed(dims)):
            raise ValueError(f"Unexpected grid shape for {key}.")
        fields[key] = base64.b64encode(array.tobytes()).decode()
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
        "times": times,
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

    def __post_init__(self) -> None:
        """Permit one native test at a time."""
        self._lock = Lock()
        self.results = self.results.resolve()

    def available(self, geometry: Geometry) -> bool:
        """Whether the server is configured to run this geometry."""
        return (
            self.binary is not None
            and self.binary.is_file()
            and os.access(self.binary, os.X_OK)
            and (
                geometry == Geometry.CHANNEL
                or (
                    self.vessels is not None
                    and all(
                        (self.vessels / "graphs" / f"{tag}.arrow").is_file()
                        for tag in "APVB"
                    )
                )
            )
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

    def _info(self, directory: Path) -> dict[str, Any]:
        info = json.loads((directory / "run.json").read_text())
        return {
            "id": directory.name,
            "geometry": info["geometry"],
            "composition": info["composition"],
            "created": info["created"],
            "store": str(directory / "run/result.zarr"),
            "studio": self.has_studio,
        }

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
        data = preview(output, json.loads((output / "summary.json").read_text()))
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

    def simulate(self, geometry: Geometry, composition: Composition) -> dict[str, Any]:
        """Publish the inputs and native store atomically after a successful run."""
        if self.binary is None:
            raise ValueError("Configure --simulator to run a new study.")
        if not self._lock.acquire(blocking=False):
            raise ValueError("A voxel simulation is already running.")
        try:
            self.results.mkdir(parents=True, exist_ok=True)
            with TemporaryDirectory(dir=self.results, prefix=".running-") as directory:
                vessels = self.vessels if geometry == Geometry.TREES else None
                path = write_study(geometry, Path(directory), composition, vessels)
                output = path.parent / "run"
                data = preview(output, run_voxels(self.binary, path, output))
                now = datetime.now(UTC)
                target = self.results / f"{now:%Y%m%dT%H%M%S%fZ}-{uuid4().hex[:12]}"
                info = {
                    "geometry": geometry,
                    "composition": composition.id,
                    "created": now.isoformat(),
                }
                (path.parent / "run.json").write_text(json.dumps(info))
                path.parent.rename(target)
                return {**data, "saved": self._info(target)}
        finally:
            self._lock.release()
