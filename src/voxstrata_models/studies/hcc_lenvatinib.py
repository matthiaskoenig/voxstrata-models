"""Generate, run and summarize the avascular HCC benchmark with Voxstrata."""

import argparse
import json
import math
import shutil
import subprocess
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.hcc import MODEL_PATH, HCCParameters

DAY = 86400
MM_TO_NM = 1e6
DEFAULT_BATHS = (0.0, 0.4, 4.0, 40.0)
STATES = ("f_sensitive", "f_resistant", "f_dead")
SCENE = {
    "version": "scene/1",
    "dimension": 3,
    "units": {"length": "um"},
    "mesh": {
        "format": "avascular",
        "bounds_um": [[0, 0, 0], [3000, 3000, 3000]],
        "voxel_um": 100,
    },
}


@dataclass(frozen=True)
class Benchmark:
    """Spatial settings. Kinetic constants retain their SBML units."""

    days: int = 168
    split_s: int = 21600
    diffusivity: float = 100.0
    porosity: float = 0.2
    radius_um: float = 500.0
    parameters: HCCParameters = field(default_factory=HCCParameters)

    def study(self, bath_nM: float) -> dict[str, Any]:
        """Build a study/1 document with a spherical seed and no perfusion."""
        if not math.isfinite(bath_nM) or bath_nM < 0:
            raise ValueError("The bath concentration must be finite and nonnegative.")
        if self.days < 1 or self.split_s < 1 or DAY % self.split_s:
            raise ValueError("Use positive days and a split interval dividing a day.")
        if not 0 < self.porosity < 1 or not 50 * math.sqrt(3) < self.radius_um < 1500:
            raise ValueError("Invalid porosity or radius.")
        if not math.isfinite(self.diffusivity) or self.diffusivity <= 0:
            raise ValueError("Diffusivity must be positive and finite.")
        p = self.parameters
        if p.f_tumor_initial == 0:
            raise ValueError("A nonempty seed is required for regional averages.")
        initial = [
            p.f_tumor_initial * (1 - p.f_res_tumor),
            p.f_tumor_initial * p.f_res_tumor,
            0.0,
        ]
        # Native output times cut the split step. Resolve the initial gradient
        # at 225 s for six hours and then 900 s until the end of day one.
        times = [
            *range(0, DAY // 4, min(225, self.split_s)),
            *range(DAY // 4, DAY, min(900, self.split_s)),
            *range(DAY, (self.days + 1) * DAY, DAY),
        ]
        return {
            "version": "study/1",
            "scene": "scene.json",
            "fields": [
                {
                    "id": "lenvatinib",
                    "diffusion": self.diffusivity,
                    "porosity": self.porosity,
                    "initial": 0.0,
                    "advection": False,
                    "boundaries": [{"tag": "bath", "dirichlet": bath_nM / MM_TO_NM}],
                }
            ],
            "cells": {
                "model": MODEL_PATH.name,
                "time_unit_s": 60,
                "species": [{"species": "lvn_ext", "field": "lenvatinib"}],
                "volumes": {"blood": "Vext", "cells": "Vli"},
                "parameters": [{"id": k, "value": v} for k, v in asdict(p).items()],
                "split_step": self.split_s,
                "rtol": 1e-8,
                "atol": 1e-12,
                "outputs": [],
            },
            "voxel": {
                "initial_states": [
                    {
                        "id": key,
                        "center_um": [1500, 1500, 1500],
                        "radius_um": self.radius_um,
                        "inside": value,
                        "outside": 0.0,
                    }
                    for key, value in zip(STATES, initial, strict=True)
                ]
            },
            "time": {
                "end": self.days * DAY,
                "dt": self.split_s / 2,
                "adaptive": False,
                "outputs": times,
            },
        }


def write_json(path: Path, data: object) -> None:
    """Write a reproducible UTF-8 input or summary."""
    path.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def generate(
    directory: Path, benchmark: Benchmark, baths: tuple[float, ...]
) -> list[Path]:
    """Write a self-contained native input directory shared by all cases."""
    if not baths or len(set(baths)) != len(baths):
        raise ValueError("Provide distinct bath concentrations.")
    documents = [(bath, benchmark.study(bath)) for bath in baths]
    directory.mkdir(parents=True, exist_ok=True)
    if any(directory.glob("*.study.json")):
        raise FileExistsError(
            f"Choose a fresh inputs directory for each study: {directory}"
        )
    write_json(directory / "scene.json", SCENE)
    shutil.copyfile(MODEL_PATH, directory / MODEL_PATH.name)
    paths = []
    for bath, doc in documents:
        path = directory / (str(float(bath)).removesuffix(".0") + "nM.study.json")
        write_json(path, doc)
        paths.append(path)
    return paths


def run(path: Path, binary: str, threads: int) -> Path:
    """Run one study in a new directory, keeping the native result/5 store."""
    out = path.parent.parent / "runs" / path.name.removesuffix(".study.json")
    if out.exists():
        raise FileExistsError(f"Native run directory already exists: {out}")
    subprocess.run(
        [
            binary,
            "run",
            str(path),
            "--out",
            str(out),
            "--device",
            "cpu",
            "--threads",
            str(threads),
        ],
        check=True,
    )
    return out / "result.zarr"


def read_case(
    store: Path,
) -> tuple[pd.DataFrame, dict[str, Any], dict[str, np.ndarray]]:
    """Reduce native float32 images in double precision, one time at a time."""
    import zarr

    root = zarr.open_group(store, mode="r")
    meta: Any = root.attrs["voxstrata"]
    if meta["contract"] != "result/5" or meta["grid"] != {
        "dims": [30] * 3,
        "voxel_um": 100,
        "min_um": [0] * 3,
    }:
        raise ValueError(f"{store}: expected result/5 on the 30³ benchmark grid.")
    provenance = meta["provenance"]
    study = provenance["settings"]
    field = study["fields"][0]
    bath = field["boundaries"][0]["dirichlet"] * MM_TO_NM
    voxel_mm3 = (meta["grid"]["voxel_um"] / 1000) ** 3 * (1 - field["porosity"])
    times = meta["times"]
    if times != study["time"]["outputs"]:
        raise ValueError(f"{store}: incomplete time series.")
    names = ["lenvatinib", *("cells." + s for s in STATES)]
    arrays: list[Any] = [root[f"fields/{name}/0"] for name in names]
    rows = []
    slices = {}
    # Check the native initial conditions against the requested occupancy.
    initial = study["voxel"]["initial_states"]
    axes = np.ogrid[50:3000:100, 50:3000:100, 50:3000:100]
    distance2 = sum((axis - 1500) ** 2 for axis in axes)
    seed = np.less_equal(distance2, initial[0]["radius_um"] ** 2)
    for i, t in enumerate(times):
        drug, s, r, d = (np.asarray(a[i], dtype=float) for a in arrays)
        drug *= MM_TO_NM
        viable = s + r
        tumor = viable + d
        liver = 1 - tumor
        phases = np.stack((s, r, d, liver))
        if not (
            np.isfinite(phases).all()
            and phases.min() >= -1e-6
            and phases.max() <= 1 + 1e-6
        ):
            raise ValueError(f"{store} at {t}s: nonphysical tissue fractions.")
        if not (
            np.isfinite(drug).all()
            and drug.min() >= -1e-7
            and drug.max() <= bath * 1.00001
        ):
            raise ValueError(f"{store} at {t}s: drug outside bath bounds.")
        if i == 0:
            expected = {state["id"]: state["inside"] for state in initial}
            for key, phase in zip(STATES, (s, r, d), strict=True):
                if not np.allclose(phase, seed * expected[key], atol=1e-8, rtol=1e-6):
                    raise ValueError(f"{store}: wrong initial fraction for {key}.")
        if np.any(np.abs(tumor[~seed]) > 1e-7):
            raise ValueError(f"{store} at {t}s: tumor outside the initial seed.")
        rows.append(
            {
                "bath_nM": bath,
                "day": t / DAY,
                "center_nM": drug[15, 15, 15],
                "seed_nM": drug[seed].mean(),
                "seed_voxels": seed.sum(),
                **{
                    name + "_mm3": phase.sum() * voxel_mm3
                    for name, phase in zip(
                        ("sensitive", "resistant", "dead", "liver", "viable", "tumor"),
                        (s, r, d, liver, viable, tumor),
                        strict=True,
                    )
                },
                **{
                    key: a[seed].mean()
                    for key, a in zip((*STATES, "f_liver"), phases, strict=True)
                },
            }
        )
        if i == 1:
            slices["early"] = drug[15].copy()
        if t == min(10 * DAY, times[-1]):
            slices["dead"] = d[15].copy()
        if i == len(times) - 1:
            slices["viable"] = viable[15].copy()
    record = {key: provenance[key] for key in ("engine", "simulation")}
    record.update(
        {
            "grid": meta["grid"],
            "bath_nM": bath,
            "contract": meta["contract"],
            "device": provenance["run"]["device_used"],
            "threads": provenance["run"]["threads"],
        }
    )
    return pd.DataFrame(rows), record, slices


def plot_curves(frame: pd.DataFrame, path: Path) -> None:
    """Compare viable and total burdens and the individual tumor phases."""
    chart = Chart(845, 800, rows=3, columns=2)
    palette = ("#274b75", "#ba560d", "#007f79", "#962f69")
    for i, (key, title) in enumerate(
        (
            ("viable_mm3", "Viable tumor"),
            ("tumor_mm3", "Total tumor including dead tissue"),
            ("f_sensitive", "Sensitive tumor"),
            ("f_resistant", "Resistant tumor"),
            ("f_dead", "Dead tissue"),
            ("f_liver", "Background liver"),
        )
    ):
        ax = chart.plot(
            i // 2,
            i % 2,
            title=title,
            x=ChartAxis(label="Time [days]", min=0),
            y=ChartAxis(
                label="Volume [mm³]" if i < 2 else "Seed fraction",
                min=0 if i < 5 else None,
            ),
            legend=i == 0,
        )
        for j, (bath, case) in enumerate(frame.groupby("bath_nM")):
            ax.curve(
                case.day,
                case[key],
                label=f"{bath:g} nM",
                color=palette[j] if j < len(palette) else f"C{j % 10}",
                width=1.8,
            )
    chart.save(path)


def plot_slices(frame: pd.DataFrame, images: dict[str, np.ndarray], path: Path) -> None:
    """Render the central z plane at known times using physical voxel edges."""
    bath = frame.bath_nM.iloc[0]
    last = frame.day.iloc[-1]
    chart = Chart(990, 310, columns=3)
    edges = np.linspace(0, 3, 31)
    for col, (key, title, label, high) in enumerate(
        (
            (
                "early",
                f"Free drug at {frame.day.iloc[1] * 1440:g} min",
                "nM",
                max(bath, 1e-6),
            ),
            (
                "dead",
                f"Dead fraction at day {min(10, last):g}",
                "fraction",
                max(0.01, images["dead"].max()),
            ),
            (
                "viable",
                f"Viable fraction at day {last:g}",
                "fraction",
                max(0.01, images["viable"].max()),
            ),
        )
    ):
        axis = chart.plot(
            column=col,
            title=title,
            aspect="equal",
            x=ChartAxis(label="x [mm]", min=0, max=3),
            y=ChartAxis(label="y [mm]", min=0, max=3),
            legend=False,
        )
        axis.heatmap(
            None, None, images[key], x_edges=edges, y_edges=edges, low=0, high=high
        )
        axis.colorbar("viridis", 0, high, label=label)
    chart.save(path)


def summarize(stores: list[Path], destination: Path) -> None:
    """Write a compact report without copying the large native stores."""
    destination.mkdir(parents=True, exist_ok=True)
    results = sorted(
        (read_case(store) for store in stores), key=lambda r: r[1]["bath_nM"]
    )
    frame = pd.concat([r[0] for r in results], ignore_index=True)
    frame.to_csv(destination / "timecourses.csv", index=False, float_format="%.10g")
    records = [r[1] for r in results]
    plot_curves(frame, destination / "burden.svg")
    case, _, images = min(results, key=lambda r: abs(r[1]["bath_nM"] - 4))
    write_json(destination / "provenance.json", records)
    plot_slices(case, images, destination / "slices.svg")


def main() -> None:
    """Run the study driver on a directory holding inputs and native runs."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    inputs = commands.add_parser("generate", help="write native inputs")
    inputs.add_argument(
        "--baths", type=float, nargs="+", default=DEFAULT_BATHS, metavar="NM"
    )
    inputs.add_argument("--days", type=int, default=168)
    inputs.add_argument("--split-s", type=int, default=21600)
    inputs.add_argument("--diffusivity", type=float, default=100.0)
    inputs.add_argument("--porosity", type=float, default=0.2)
    inputs.add_argument("--radius-um", type=float, default=500.0)
    inputs.add_argument(
        "--parameter", action="append", default=[], metavar="SBML_ID=VALUE"
    )
    execute = commands.add_parser("run", help="run each native input with Voxstrata")
    execute.add_argument("--binary", default="voxstrata")
    execute.add_argument("--threads", type=int, default=4)
    report = commands.add_parser("summarize", help="read completed result/5 stores")
    report.add_argument("--destination", type=Path)
    for command in (inputs, execute, report):
        command.add_argument("directory", type=Path)
    args = parser.parse_args()
    directory = args.directory
    if args.action == "generate":
        overrides = {}
        for item in args.parameter:
            key, _, value = item.partition("=")
            if key not in asdict(HCCParameters()):
                parser.error(f"Unknown parameter {key}")
            try:
                overrides[key] = float(value)
            except ValueError:
                parser.error(f"Expected SBML_ID=VALUE, got {item!r}.")
        benchmark = Benchmark(
            days=args.days,
            split_s=args.split_s,
            diffusivity=args.diffusivity,
            porosity=args.porosity,
            radius_um=args.radius_um,
            parameters=HCCParameters(**overrides),
        )
        generate(directory / "inputs", benchmark, tuple(args.baths))
    else:
        paths = sorted((directory / "inputs").glob("*.study.json"))
        if not paths:
            parser.error("Generate the inputs first.")
        if args.action == "run":
            for path in paths:
                run(path, args.binary, args.threads)
        else:
            stores = [
                directory
                / "runs"
                / path.name.removesuffix(".study.json")
                / "result.zarr"
                for path in paths
            ]
            summarize(stores, args.destination or directory / "report")


if __name__ == "__main__":
    main()
