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
from numpy.typing import NDArray
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.identities import CompositionDefinition
from voxstrata_models.liver.hcc import (
    COMPOSITION,
    COMPOSITION_PATH,
    MODEL_PATH,
    HCCParameters,
)
from voxstrata_models.liver.hcc.parameters import TISSUE_PHASES

DAY = 86400
MM_TO_NM = 1e6
DEFAULT_BATHS = (0.0, 0.4, 4.0, 40.0)
STATES = ("f_sensitive", "f_resistant", "f_dead")
VOXEL_PHASES = ("f_voxel_ext", *(f"f_voxel_{name}" for name in TISSUE_PHASES))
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


def seed_mask(profile: dict[str, Any]) -> NDArray[np.bool_]:
    """Evaluate the physical seed at voxel centres in result/5 storage order (z,y,x)."""
    z, y, x = np.ogrid[50:3000:100, 50:3000:100, 50:3000:100]
    cx, cy, cz = profile["center_um"]
    x, y, z = x - cx, y - cy, z - cz
    if "radius_um" in profile:
        if "semiaxes_um" in profile or "rotation_deg" in profile:
            raise ValueError("A sphere takes only radius_um.")
        axes = [profile["radius_um"]] * 3
    else:
        axes = profile.get("semiaxes_um", [])
    if len(axes) != 3 or not all(math.isfinite(a) and 0 < a < 1500 for a in axes):
        raise ValueError("Seed lengths must be finite and between 0 and 1500 µm.")
    angles = profile.get("rotation_deg", [0, 0, 0])
    if len(angles) != 3 or not all(map(math.isfinite, angles)):
        raise ValueError("Expected three finite rotation angles.")
    a, b, c = axes
    if a == b == c:
        mask = np.hypot(np.hypot(x, y), z) <= a
    else:
        # Project onto the local axes, the columns of Rz Ry Rx.
        (sx, cx), (sy, cy), (sz, cz) = [
            (math.sin(t), math.cos(t))
            for t in (math.radians(math.fmod(d, 360)) for d in angles)
        ]
        u = cz * cy * x + sz * cy * y - sy * z
        v = (cz * sy * sx - sz * cx) * x + (sz * sy * sx + cz * cx) * y + cy * sx * z
        w = (cz * sy * cx + sz * sx) * x + (sz * sy * cx - cz * sx) * y + cy * cx * z
        mask = np.hypot(np.hypot(u / a, v / b), w / c) <= 1
    if not mask.any():
        raise ValueError("The seed must contain a voxel centre.")
    return mask


def add_seed_arguments(parser: argparse.ArgumentParser) -> None:
    """Expose the same initial geometry on bath and channel generators."""
    shape = parser.add_mutually_exclusive_group()
    shape.add_argument(
        "--radius-um", type=float, help="Sphere radius (default 500 µm)."
    )
    shape.add_argument("--semiaxes-um", nargs=3, type=float, metavar=("A", "B", "C"))
    parser.add_argument("--rotation-deg", nargs=3, type=float, metavar=("X", "Y", "Z"))


@dataclass(frozen=True)
class Benchmark:
    """Spatial settings. Kinetic constants retain their SBML units."""

    days: int = 168
    split_s: int = 21600
    diffusivity: float = 100.0
    radius_um: float | None = None
    parameters: HCCParameters = field(default_factory=HCCParameters)

    semiaxes_um: tuple[float, float, float] | None = field(default=None, kw_only=True)
    rotation_deg: tuple[float, float, float] | None = field(default=None, kw_only=True)

    @property
    def porosity(self) -> float:
        """Share the SBML extracellular fraction with the transport solver."""
        return self.parameters.phi_ext

    def study(self, bath_nM: float) -> dict[str, Any]:
        """Build a study/1 document with a spatial seed and no perfusion."""
        if not math.isfinite(bath_nM) or bath_nM < 0:
            raise ValueError("The bath concentration must be finite and nonnegative.")
        if self.days < 1 or self.split_s < 1 or DAY % self.split_s:
            raise ValueError("Use positive days and a split interval dividing a day.")
        profile: dict[str, Any] = {"center_um": [1500, 1500, 1500]}
        if self.radius_um is not None or self.semiaxes_um is None:
            profile["radius_um"] = 500.0 if self.radius_um is None else self.radius_um
        if self.semiaxes_um is not None:
            profile["semiaxes_um"] = list(self.semiaxes_um)
        if self.rotation_deg is not None:
            profile["rotation_deg"] = list(self.rotation_deg)
        seed_mask(profile)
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
                "volumes": {"blood": "Vext", "cells": "Vli", "voxel": "Vvoxel"},
                "parameters": [{"id": k, "value": v} for k, v in asdict(p).items()],
                "split_step": self.split_s,
                "rtol": 1e-8,
                "atol": 1e-12,
                "outputs": [],
            },
            "voxel": {
                "cell_outputs": list(VOXEL_PHASES),
                "fluxes": ["lenvatinib"],
                "initial_states": [
                    {
                        "id": key,
                        **profile,
                        "inside": value,
                        "outside": 0.0,
                    }
                    for key, value in zip(STATES, initial, strict=True)
                ],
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
    # A portable semantic sidecar, separate from the native study/1 execution
    # contract. It describes existing readouts and adds no simulation states.
    shutil.copyfile(COMPOSITION_PATH, directory / COMPOSITION_PATH.name)
    paths = []
    for bath, doc in documents:
        path = directory / (str(float(bath)).removesuffix(".0") + "nM.study.json")
        write_json(path, doc)
        paths.append(path)
    return paths


def _composition_sidecar(path: Path) -> bytes | None:
    """Keep the fixed HCC reducer and any recorded interpretation consistent.

    Legacy stores have no sidecar and retain the packaged HCC interpretation.
    This driver is specific to HCC; other compositions need their own reducer.
    """
    if not path.exists():
        return None
    payload = path.read_bytes()
    definition = CompositionDefinition.from_json(payload.decode("utf-8"))
    if definition != COMPOSITION:
        raise ValueError(f"{path}: composition differs from the HCC readout contract.")
    return payload


def run(path: Path, binary: str, threads: int) -> Path:
    """Run one study in a new directory, keeping the native result/5 store."""
    out = path.parent.parent / "runs" / path.name.removesuffix(".study.json")
    if out.exists():
        raise FileExistsError(f"Native run directory already exists: {out}")
    composition = _composition_sidecar(path.parent / COMPOSITION_PATH.name)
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
    if composition is not None:
        # Keep interpretation beside the store without changing result/5 metadata.
        (out / COMPOSITION_PATH.name).write_bytes(composition)
    return out / "result.zarr"


def read_case(
    store: Path,
) -> tuple[pd.DataFrame, dict[str, Any], dict[str, np.ndarray]]:
    """Reduce native float32 images in double precision, one time at a time."""
    import zarr

    _composition_sidecar(store.parent / COMPOSITION_PATH.name)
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
    porosity = field["porosity"]
    voxel_liters = meta["grid"]["voxel_um"] ** 3 * 1e-15
    tissue_mm3 = voxel_liters * 1e6 * (1 - porosity)
    times = meta["times"]
    if times != study["time"]["outputs"]:
        raise ValueError(f"{store}: incomplete time series.")
    names = ["lenvatinib", *("cells." + s for s in (*STATES, *VOXEL_PHASES))]
    missing = set(names).difference(meta["fields"])
    if missing:
        raise ValueError(
            f"{store}: regenerate and rerun the study to include {sorted(missing)}."
        )
    arrays: list[Any] = [root[f"fields/{name}/0"] for name in names]
    rows = []
    slices = {}
    # Check the native initial conditions against the requested occupancy.
    initial = study["voxel"]["initial_states"]
    seed = seed_mask(initial[0])
    if any(not np.array_equal(seed_mask(state), seed) for state in initial[1:]):
        raise ValueError(f"{store}: inconsistent tumor seed regions.")
    for i, t in enumerate(times):
        drug, s, r, d, *whole = (np.asarray(a[i], dtype=float) for a in arrays)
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
        # Read the SBML assignments from result/5 and independently verify
        # their denominators using transport porosity and the native states.
        if not (
            np.allclose(whole[0], porosity, rtol=1e-6)
            and np.allclose(whole[1:], (1 - porosity) * phases, rtol=1e-6, atol=1e-7)
            and np.allclose(np.sum(whole, axis=0), 1.0, rtol=0, atol=1e-6)
        ):
            raise ValueError(f"{store} at {t}s: inconsistent whole-voxel fractions.")
        COMPOSITION.evaluate(dict(zip(VOXEL_PHASES, whole, strict=True)), atol=1e-6)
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
                "voxel_liters": voxel_liters,
                "ext_mm3": drug.size * voxel_liters * 1e6 * porosity,
                **{
                    f"center_{name}": phase[15, 15, 15]
                    for name, phase in zip(VOXEL_PHASES, whole, strict=True)
                },
                **{
                    name: phase[seed].mean()
                    for name, phase in zip(VOXEL_PHASES, whole, strict=True)
                },
                **{
                    name + "_mm3": phase.sum() * tissue_mm3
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
        _, sensitive, resistant, dead, _ = whole
        if i == 1:
            slices["early"] = drug[15].copy()
        if t == min(10 * DAY, times[-1]):
            slices["dead"] = dead[15].copy()
        if i == len(times) - 1:
            slices["viable"] = sensitive[15] + resistant[15]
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


def plot_composition(frame: pd.DataFrame, path: Path) -> None:
    """Compare the five phase percentages in one voxel at the tumor center."""
    groups = frame.groupby("bath_nM")
    columns = min(2, len(groups))
    rows = math.ceil(len(groups) / columns)
    chart = Chart(
        450 * columns,
        275 * rows + 25,
        title="Tumor voxel at (1550, 1550, 1550) µm",
        rows=rows,
        columns=columns,
        legend_position="bottom",
        legend_columns=5 if columns == 2 else 2,
    )
    palette = (
        ("f_voxel_sensitive", "Sensitive tumor", "#db6737"),
        ("f_voxel_resistant", "Resistant tumor", "#674692"),
        ("f_voxel_dead", "Dead tumor", "#d9ab39"),
        ("f_voxel_liver", "Background liver", "#79b899"),
        ("f_voxel_ext", "Extracellular fluid", "#76b7e5"),
    )
    for i, (bath, case) in enumerate(groups):
        axis = chart.plot(
            i // columns,
            i % columns,
            title=f"{bath:g} nM bath",
            x=ChartAxis(label="Time [days]", min=0, max=float(case.day.max())),
            y=ChartAxis(label="Share of voxel [%]", min=0, max=100),
        )
        lower = np.zeros(len(case))
        for key, label, color in palette:
            upper = lower + 100 * case[f"center_{key}"].to_numpy()
            axis.area(
                case.day,
                lower,
                upper,
                label=label if i == 0 else None,
                color=color,
                fill=color,
                fill_opacity=1,
            )
            lower = upper
    chart.save(path)


def plot_curves(frame: pd.DataFrame, path: Path) -> None:
    """Compare viable and total burdens and the individual tumor phases."""
    chart = Chart(845, 800, rows=3, columns=2)
    palette = ("#274b75", "#ba560d", "#007f79", "#962f69")
    for i, (key, title) in enumerate(
        (
            ("viable_mm3", "Viable tumor"),
            ("tumor_mm3", "Total tumor including dead tissue"),
            ("f_voxel_sensitive", "Sensitive tumor"),
            ("f_voxel_resistant", "Resistant tumor"),
            ("f_voxel_dead", "Dead tissue"),
            ("f_voxel_liver", "Background liver"),
        )
    ):
        ax = chart.plot(
            i // 2,
            i % 2,
            title=title,
            x=ChartAxis(label="Time [days]", min=0),
            y=ChartAxis(
                label="Volume [mm³]" if i < 2 else "Voxel fraction",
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
    chart = Chart(990, 332, columns=3, title=f"{bath:g} nM bath at z = 1.55 mm")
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


def transport_profile(store: Path) -> pd.DataFrame:
    """Read the native x profile nearest 15 minutes through y = z = 1550 µm."""
    import zarr

    root = zarr.open_group(store, mode="r")
    meta: Any = root.attrs["voxstrata"]
    field = meta["provenance"]["settings"]["fields"][0]
    bath = field["boundaries"][0]["dirichlet"] * MM_TO_NM
    times = np.asarray(meta["times"])
    i = int(np.argmin(np.abs(times - 900)))
    h = meta["grid"]["voxel_um"]
    centers = h * (np.arange(30) + 0.5)
    result = {"bath_nM": bath, "time_s": times[i], "x_um": centers}
    drug: Any = root["fields/lenvatinib/0"]
    result["concentration_nM"] = np.asarray(drug[i, 15, 15, :], dtype=float) * MM_TO_NM
    for axis in "xyz":
        velocity = np.asarray(root[f"properties/velocity_{axis}/0"], dtype=float)
        if not np.all(velocity == 0):
            raise ValueError(f"{store}: nonzero fluid velocity in avascular model.")
        vector: Any = root[f"fields/flux.lenvatinib.{axis}/0"]
        flux = np.asarray(vector[i], dtype=float) * MM_TO_NM
        if not np.isfinite(flux).all():
            raise ValueError(f"{store}: nonfinite flux at {times[i]} s.")
        result[f"velocity_{axis}_um_s"] = velocity[15, 15, :]
        result[f"flux_{axis}_nM_um_s"] = flux[15, 15, :]
    return pd.DataFrame(result)


def plot_transport(profiles: pd.DataFrame, path: Path) -> None:
    """Show the concentration, signed drug flux and stationary fluid together."""
    bath = min(profiles.bath_nM.unique(), key=lambda b: abs(b - 4))
    profile = profiles[profiles.bath_nM == bath]
    chart = Chart(
        960,
        315,
        columns=3,
        title=f"{bath:g} nM bath at {profile.time_s.iloc[0] / 60:g} min",
    )
    for i, (key, title, label, color) in enumerate(
        (
            ("concentration_nM", "Free drug", "Concentration [nM]", "#274b75"),
            ("flux_x_nM_um_s", "Drug flux along x", "Flux [nM µm/s]", "#962f69"),
            ("velocity_x_um_s", "Fluid velocity along x", "Velocity [µm/s]", "#007f79"),
        )
    ):
        axis = chart.plot(
            column=i,
            title=title,
            legend=False,
            x=ChartAxis(label="x [mm]", min=0, max=3),
            y=ChartAxis(
                label=label,
                min=-1 if i == 2 else None,
                max=1 if i == 2 else None,
                grid=True,
            ),
        )
        axis.curve(profile.x_um / 1000, profile[key], color=color, width=2)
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
    plot_composition(frame, destination / "composition.svg")
    case, _, images = min(results, key=lambda r: abs(r[1]["bath_nM"] - 4))
    write_json(destination / "provenance.json", records)
    write_json(destination / COMPOSITION_PATH.name, COMPOSITION.to_dict())
    plot_slices(case, images, destination / "slices.svg")
    profiles = pd.concat(
        [transport_profile(store) for store in stores], ignore_index=True
    ).sort_values(["bath_nM", "x_um"])
    profiles.to_csv(destination / "transport.csv", index=False, float_format="%.10g")
    plot_transport(profiles, destination / "transport.svg")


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
    inputs.add_argument(
        "--porosity", type=float, help="Override the extracellular fraction phi_ext."
    )
    add_seed_arguments(inputs)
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
        if args.porosity is not None:
            if "phi_ext" in overrides:
                parser.error(
                    "Use only one of --porosity and --parameter phi_ext=VALUE."
                )
            overrides["phi_ext"] = args.porosity
        benchmark = Benchmark(
            days=args.days,
            split_s=args.split_s,
            diffusivity=args.diffusivity,
            radius_um=args.radius_um,
            semiaxes_um=tuple(args.semiaxes_um) if args.semiaxes_um else None,
            rotation_deg=tuple(args.rotation_deg) if args.rotation_deg else None,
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
