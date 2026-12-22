"""Compare diffusion and pressure-driven convection in a vessel-free HCC cube."""

import argparse
import json
import math
import shutil
from copy import deepcopy
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from numpy.typing import ArrayLike, NDArray
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.liver.hcc import COMPOSITION, COMPOSITION_PATH, HCCParameters
from voxstrata_models.studies.hcc_lenvatinib import (
    DAY,
    DEFAULT_BATHS,
    MM_TO_NM,
    Benchmark,
    add_seed_arguments,
    read_case,
    write_json,
)
from voxstrata_models.studies.hcc_lenvatinib import generate as generate_bath
from voxstrata_models.studies.native import run_native, sha256

LENGTH_UM = 3000.0
VOXEL_UM = 100.0
MODES = ("diffusion", "convection")
PALETTE = ("#274b75", "#ba560d", "#007f79", "#962f69")


@dataclass(frozen=True)
class Channel(Benchmark):
    """An illustrative isotropic Darcy channel, with no resolved vessels.

    Pressure is in Pa, permeability in µm² and viscosity in Pa s. Values select
    a transport regime; they are not fitted liver interstitial properties.
    """

    pressure_drop_pa: float = 60.0
    permeability_um2: float = 0.001
    viscosity_pa_s: float = 0.001

    def __post_init__(self) -> None:
        """Require forward flow and positive finite material coefficients."""
        for key in ("pressure_drop_pa", "permeability_um2", "viscosity_pa_s"):
            value = getattr(self, key)
            if (
                not math.isfinite(value)
                or value < 0
                or (key != "pressure_drop_pa" and value == 0)
            ):
                raise ValueError(f"Invalid channel coefficient {key}.")

    @property
    def darcy_velocity(self) -> float:
        """Superficial fluid velocity in µm/s, not the pore velocity."""
        return (
            self.permeability_um2
            / self.viscosity_pa_s
            * self.pressure_drop_pa
            / LENGTH_UM
        )

    @property
    def peclet(self) -> float:
        """Pore-advection to diffusion ratio over the entire cube."""
        return self.darcy_velocity * LENGTH_UM / (self.porosity * self.diffusivity)

    def study(self, bath_nM: float) -> dict[str, Any]:
        """Use a supply reservoir at x_min and drug-free washout at x_max."""
        document = super().study(bath_nM)
        document["fields"][0].update(
            advection=True,
            boundaries=[
                {"tag": "x_min", "dirichlet": bath_nM / MM_TO_NM},
                {"tag": "x_max", "dirichlet": 0.0},
            ],
        )
        document["perfusion"] = {
            "viscosity": self.viscosity_pa_s,
            "k_across": self.permeability_um2,
            "boundaries": [
                {"tag": "x_min", "pressure": self.pressure_drop_pa},
                {"tag": "x_max", "pressure": 0.0},
            ],
        }
        return document


def steady_profile(x_um: ArrayLike, settings: Channel) -> NDArray[np.float64]:
    """Continuous steady concentration divided by inlet concentration."""
    x = np.asarray(x_um, dtype=float)
    if not np.isfinite(x).all() or np.any(x < 0) or np.any(x > LENGTH_UM):
        raise ValueError("Positions must lie inside the channel.")
    if settings.peclet == 0:
        return 1 - x / LENGTH_UM
    return -np.expm1(-settings.peclet * (1 - x / LENGTH_UM)) / -np.expm1(
        -settings.peclet
    )


def transient_profile(
    x_um: ArrayLike, time_s: float, settings: Channel
) -> NDArray[np.float64]:
    """One-dimensional continuum reference, initially drug-free, 80 sine modes.

    The extracellular concentration obeys dc/dt = D*c_xx - (u/phi)*c_x.
    The supply and washout concentrations are fixed at one and zero.
    """
    x = np.asarray(x_um, dtype=float)
    steady = steady_profile(x, settings)
    if not math.isfinite(time_s) or time_s < 0:
        raise ValueError("Time must be finite and nonnegative.")
    if time_s == 0:
        return np.zeros_like(x)
    a = settings.peclet / 2
    k = np.arange(1, 81, dtype=float) * np.pi
    decay = np.exp(-(a * a + k * k) * settings.diffusivity * time_s / LENGTH_UM**2)
    modes = (k / (a * a + k * k) * decay).reshape((-1,) + (1,) * x.ndim)
    wave = np.sin(k.reshape((-1,) + (1,) * x.ndim) * x / LENGTH_UM)
    return steady - 2 * np.exp(a * x / LENGTH_UM) * np.sum(modes * wave, axis=0)


def discrete_steady(settings: Channel, n: int = 30) -> NDArray[np.float64]:
    """Independent finite-volume upwind reference with half-cell reservoirs."""
    if n < 2:
        raise ValueError("Resolve the channel with at least two cells.")
    d = settings.porosity * settings.diffusivity / (LENGTH_UM / n)
    u = settings.darcy_velocity
    matrix = np.diag(np.full(n, u + 2 * d))
    matrix += np.diag(np.full(n - 1, -(u + d)), -1)
    matrix += np.diag(np.full(n - 1, -d), 1)
    matrix[0, 0] += d
    matrix[-1, -1] += d
    rhs = np.zeros(n)
    rhs[0] = u + 2 * d
    return np.linalg.solve(matrix, rhs)


def generate(
    directory: Path, settings: Channel, baths: tuple[float, ...] = DEFAULT_BATHS
) -> list[Path]:
    """Write matched controls and flow cases without changing the bath example."""
    if not baths or len(set(baths)) != len(baths):
        raise ValueError("Provide distinct bath concentrations.")
    if settings.pressure_drop_pa == 0:
        raise ValueError("Use a positive pressure drop for the convection comparison.")
    for bath in baths:
        settings.study(bath)
    directory.mkdir(parents=True, exist_ok=False)
    paths = []
    for mode in MODES:
        config = (
            replace(settings, pressure_drop_pa=0) if mode == "diffusion" else settings
        )
        paths.extend(generate_bath(directory / mode / "inputs", config, baths))
    write_json(
        directory / "protocol.json",
        {
            "schema": "voxstrata.hcc-channel/1",
            "settings": asdict(settings),
            "baths_nM": baths,
        },
    )
    return paths


def run(directory: Path, binary: Path, threads: int = 4) -> None:
    """Run each case with isolated cancellation and retain native viewer stores."""
    binary = Path(shutil.which(str(binary)) or binary).resolve(strict=True)
    digest = sha256(binary)
    for mode in MODES:
        paths = sorted((directory / mode / "inputs").glob("*.study.json"))
        if not paths:
            raise ValueError(f"Missing generated inputs for {mode}.")
        for path in paths:
            out = directory / mode / "runs" / path.name.removesuffix(".study.json")
            if out.exists():
                raise FileExistsError(f"Choose a fresh run directory: {out}.")
            out.parent.mkdir(exist_ok=True)
            wall = run_native(binary, digest, path, out, threads)
            shutil.copyfile(
                path.parent / COMPOSITION_PATH.name, out / COMPOSITION_PATH.name
            )
            write_json(
                out / "timing.json",
                {"wall_s": wall, "binary_sha256": digest, "threads": threads},
            )
            print(f"{mode}/{out.name}: {wall:.3f} s", flush=True)


def validate_pair(control: dict[str, Any], convection: dict[str, Any]) -> None:
    """Require pressure to be the only changed input in a matched comparison."""
    normalized = deepcopy(convection)
    if (
        control["perfusion"]["boundaries"][0]["pressure"] != 0
        or normalized["perfusion"]["boundaries"][0]["pressure"] <= 0
    ):
        raise ValueError("Compare a zero-pressure control with positive convection.")
    normalized["perfusion"]["boundaries"][0]["pressure"] = 0
    if normalized != control:
        raise ValueError("Matched cases must differ only in pressure drop.")


def _validate_stores(directory: Path) -> None:
    paths = [
        {p.name for p in (directory / mode / "inputs").glob("*.study.json")}
        for mode in MODES
    ]
    if not paths[0] or paths[0] != paths[1]:
        raise ValueError("Generate the same dose set for both transport arms.")
    for name in paths[0]:
        metadata = []
        for mode in MODES:
            path = (
                directory
                / mode
                / "runs"
                / name.removesuffix(".study.json")
                / "result.zarr/zarr.json"
            )
            metadata.append(
                json.loads(path.read_text())["attributes"]["voxstrata"]["provenance"]
            )
        left, right = metadata
        validate_pair(left["settings"], right["settings"])
        if left["engine"] != right["engine"] or any(
            left["simulation"][key]["sha256"] != right["simulation"][key]["sha256"]
            for key in ("cell_model", "scene")
        ):
            raise ValueError(
                "Matched runs must use the same engine, SBML model and geometry."
            )


def _settings(study: dict[str, Any]) -> Channel:
    parameters = {item["id"]: item["value"] for item in study["cells"]["parameters"]}
    if set(parameters) != {item.name for item in fields(HCCParameters)}:
        raise ValueError("Expected the HCC parameter set.")
    pressure = study["perfusion"]
    profile = study["voxel"]["initial_states"][0]
    return Channel(
        days=int(study["time"]["end"] / DAY),
        split_s=int(study["cells"]["split_step"]),
        diffusivity=study["fields"][0]["diffusion"],
        parameters=HCCParameters(**parameters),
        radius_um=profile.get("radius_um"),
        semiaxes_um=tuple(profile["semiaxes_um"]) if "semiaxes_um" in profile else None,
        rotation_deg=tuple(profile["rotation_deg"])
        if "rotation_deg" in profile
        else None,
        pressure_drop_pa=pressure["boundaries"][0]["pressure"],
        permeability_um2=pressure["k_across"],
        viscosity_pa_s=pressure["viscosity"],
    )


def read_channel(store: Path) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Check physical flows, material budget, solute balance and analytic limits."""
    import zarr

    trace, record, _ = read_case(store)
    root = zarr.open_group(store, mode="r")
    meta: Any = root.attrs["voxstrata"]
    study = meta["provenance"]["settings"]
    settings = _settings(study)
    bath = float(trace.bath_nM.iloc[0])
    expected = settings.study(bath)
    perfusion, field = study["perfusion"], study["fields"][0]
    if (
        len(study["fields"]) != 1
        or any(
            perfusion.get(key) != value for key, value in expected["perfusion"].items()
        )
        or any(field.get(key) != value for key, value in expected["fields"][0].items())
        or field.get("decay", 0) != 0
        or field.get("source", 0) != 0
        or field.get("phase", "blood") != "blood"
    ):
        raise ValueError(
            "Expected uniform x reservoirs and isotropic forward Darcy flow."
        )
    times = np.asarray(meta["times"])
    centers = (np.arange(30) + 0.5) * VOXEL_UM
    pressure = np.asarray(root["properties/pressure/0"], dtype=float)
    if not np.allclose(
        pressure,
        settings.pressure_drop_pa * (1 - centers / LENGTH_UM),
        atol=1e-5,
        rtol=1e-6,
    ):
        raise ValueError("Unexpected Darcy pressure profile.")
    velocities = {}
    for axis in "xyz":
        velocity = np.asarray(root[f"properties/velocity_{axis}/0"], dtype=float)
        velocities[axis] = velocity[15, 15, :]
        if not np.allclose(
            velocity,
            settings.darcy_velocity if axis == "x" else 0,
            atol=1e-10,
            rtol=1e-6,
        ):
            raise ValueError(f"Unexpected {axis} velocity.")
    summary = json.loads((store.parent / "summary.json").read_text())
    q = settings.darcy_velocity * LENGTH_UM**2
    if summary["transport"][0]["diffusion"]["method"] != "directional_implicit":
        raise ValueError("Expected combined axial advection-diffusion integration.")
    faces = summary["perfusion"]["faces"]
    if [face["tag"] for face in faces] != ["x_min", "x_max"] or not np.allclose(
        [face["flow_um3_per_s"] for face in faces], [q, -q], atol=1e-8, rtol=1e-9
    ):
        raise ValueError("Fluid inflow and outflow must balance.")
    residual = np.asarray(root["totals/lenvatinib.residual"], dtype=float)
    if not np.isfinite(residual).all() or np.max(np.abs(residual)) > 1e-9:
        raise ValueError("The solute amount balance did not close.")
    frames = []
    indices = sorted(
        {
            int(np.argmin(abs(times - t)))
            for t in (0, 900, 3600, 21600, DAY, 7 * DAY, times[-1])
        }
    )
    drug: Any = root["fields/lenvatinib/0"]
    max_transient_error = 0.0
    for index in indices:
        concentration = np.asarray(drug[index], dtype=float) * MM_TO_NM
        profile = concentration[15, 15, :]
        if not np.allclose(concentration, profile, atol=1e-6, rtol=1e-6):
            raise ValueError(
                "Uniform transverse forcing must preserve planar concentration."
            )
        row = pd.DataFrame(
            {"time_s": times[index], "x_um": centers, "concentration_nM": profile}
        )
        row["pressure_pa"] = pressure[15, 15, :]
        row["velocity_x_um_s"] = velocities["x"]
        for axis in "xyz":
            flux_array: Any = root[f"fields/flux.lenvatinib.{axis}/0"]
            flux = np.asarray(flux_array[index], dtype=float) * MM_TO_NM
            if not np.isfinite(flux).all() or (
                axis != "x" and not np.allclose(flux, 0, atol=1e-7)
            ):
                raise ValueError("Invalid flux vector.")
            row[f"flux_{axis}_nM_um_s"] = flux[15, 15, :]
        row["continuum_nM"] = bath * transient_profile(
            centers, float(times[index]), settings
        )
        row["steady_nM"] = bath * steady_profile(centers, settings)
        max_transient_error = max(
            max_transient_error,
            float(np.max(np.abs(profile - row.continuum_nM))) / bath if bath > 0 else 0,
        )
        frames.append(row)
    if max_transient_error > 0.04:
        raise ValueError(
            "The sampled concentration profiles exceed 4% of inlet error; refine the grid or time steps."
        )
    last = frames[-1]
    discrete = bath * discrete_steady(settings)
    if times[-1] >= 7 * DAY and not np.allclose(
        last.concentration_nM, discrete, atol=max(1e-7, bath * 1e-5), rtol=1e-5
    ):
        raise ValueError(
            "The final profile does not match the discrete stationary balance."
        )
    expected_flux = (
        settings.darcy_velocity * bath
        + 2 * settings.porosity * settings.diffusivity / VOXEL_UM * (bath - discrete[0])
    )
    if times[-1] >= 7 * DAY and not np.allclose(
        last.flux_x_nM_um_s, expected_flux, atol=1e-7, rtol=2e-5
    ):
        raise ValueError(
            "Stationary total solute flux must be constant through the cube."
        )
    record.update(
        pressure_drop_pa=settings.pressure_drop_pa,
        darcy_velocity_um_s=settings.darcy_velocity,
        pore_velocity_um_s=settings.darcy_velocity / settings.porosity,
        peclet=settings.peclet,
        max_relative_balance_residual=float(np.max(abs(residual))),
        max_profile_error_fraction_of_inlet=max_transient_error,
        profile_times_s=[float(times[i]) for i in indices],
    )
    return trace, pd.concat(frames, ignore_index=True), record


def plot_results(
    trace: pd.DataFrame, profiles: pd.DataFrame, out: Path, *, image_format: str = "svg"
) -> None:
    """Show delivery, burden, relative composition and actual flow readouts."""
    if image_format not in {"svg", "png"}:
        raise ValueError("Use SVG or PNG figures.")
    chart = Chart(900, 340, columns=2)
    for col, mode in enumerate(MODES):
        axis = chart.plot(
            column=col,
            title="Diffusion" if mode == "diffusion" else "Diffusion + convection",
            x=ChartAxis(label="Time [days]", min=0),
            y=ChartAxis(label="Viable volume [mm³]", min=0),
            legend=col == 0,
        )
        for j, (bath, group) in enumerate(
            trace[trace["mode"] == mode].groupby("bath_nM")
        ):
            axis.curve(
                group.day,
                group.viable_mm3,
                label=f"{bath:g} nM",
                color=PALETTE[j % len(PALETTE)],
                width=2,
            )
    chart.save(out / f"burden.{image_format}")
    delivery = Chart(900, 350, columns=2)
    representative_bath = min(trace.bath_nM.unique(), key=lambda value: abs(value - 4))
    representative = profiles[profiles.bath_nM == representative_bath]
    for col, mode in enumerate(MODES):
        axis = delivery.plot(
            column=col,
            title="Diffusion" if mode == "diffusion" else "Diffusion + convection",
            x=ChartAxis(label="x [mm]", min=0, max=3),
            y=ChartAxis(
                label="Free lenvatinib [nM]",
                min=0,
                max=max(1e-3, 1.025 * representative_bath),
            ),
            legend=col == 0,
        )
        selected = representative[
            (representative["mode"] == mode)
            & representative.time_s.isin([900, 3600, 21600, DAY])
        ]
        for j, (time, group) in enumerate(selected.groupby("time_s")):
            if time in {900, 3600, 21600, DAY}:
                axis.curve(
                    group.x_um / 1000,
                    group.concentration_nM,
                    label=f"{time / 3600:g} h",
                    color=PALETTE[j],
                    width=2,
                )
        last = representative[
            (representative["mode"] == mode)
            & (representative.time_s == representative.time_s.max())
        ]
        axis.curve(
            last.x_um / 1000,
            last.steady_nM,
            label="Continuum steady",
            color="#222222",
            line="dashed",
            width=1.5,
        )
    delivery.save(out / f"delivery.{image_format}")
    composition = Chart(900, 380, columns=2, legend_position="bottom", legend_columns=5)
    components = (
        ("sensitive", "Sensitive tumor", "#db6737"),
        ("resistant", "Resistant tumor", "#674692"),
        ("dead", "Dead tumor", "#d9ab39"),
        ("liver", "Background liver", "#79b899"),
        ("ext", "Extracellular fluid", "#76b7e5"),
    )
    for col, mode in enumerate(MODES):
        group = trace[(trace["mode"] == mode) & (trace.bath_nM == representative_bath)]
        axis = composition.plot(
            column=col,
            title=f"{representative_bath:g} nM: {mode}",
            x=ChartAxis(label="Time [days]", min=0),
            y=ChartAxis(label="Share of central voxel [%]", min=0, max=100),
        )
        low = np.zeros(len(group))
        for component, label, color in components:
            high = low + group[f"center_f_voxel_{component}"].to_numpy() * 100
            axis.area(
                group.day,
                low,
                high,
                label=label if col == 0 else None,
                color=color,
                fill=color,
                fill_opacity=1,
            )
            low = high
    composition.save(out / f"composition.{image_format}")
    flow = Chart(990, 330, columns=3)
    for col, (key, title, unit) in enumerate(
        (
            ("pressure_pa", "Interstitial pressure", "Pa"),
            ("velocity_x_um_s", "Superficial fluid velocity", "µm/s"),
            ("flux_x_nM_um_s", "Total drug flux at final time", "nM µm/s"),
        )
    ):
        axis = flow.plot(
            column=col,
            title=title,
            x=ChartAxis(label="x [mm]", min=0, max=3),
            y=ChartAxis(label=unit, min=0),
            legend=col == 0,
        )
        for mode, color in zip(MODES, (PALETTE[0], PALETTE[2]), strict=True):
            data = representative[
                (representative["mode"] == mode)
                & (representative.time_s == representative.time_s.max())
            ]
            axis.curve(data.x_um / 1000, data[key], label=mode, color=color, width=2)
    flow.save(out / f"flow.{image_format}")


def summarize(directory: Path, destination: Path | None = None) -> None:
    """Reduce all paired native runs and retain per-case verification evidence."""
    _validate_stores(directory)
    out = destination or directory / "report"
    out.mkdir(parents=True, exist_ok=True)
    traces, profiles, records = [], [], []
    for mode in MODES:
        paths = sorted((directory / mode / "inputs").glob("*.study.json"))
        if not paths:
            raise ValueError(f"Missing {mode} inputs.")
        for path in paths:
            store = (
                directory
                / mode
                / "runs"
                / path.name.removesuffix(".study.json")
                / "result.zarr"
            )
            trace, profile, record = read_channel(store)
            trace["mode"], profile["mode"] = mode, mode
            profile["bath_nM"] = trace.bath_nM.iloc[0]
            traces.append(trace)
            profiles.append(profile)
            records.append({"mode": mode, **record})
    trace, profile = (
        pd.concat(traces, ignore_index=True),
        pd.concat(profiles, ignore_index=True),
    )
    trace.to_csv(out / "timecourses.csv", index=False, float_format="%.10g")
    profile.to_csv(out / "profiles.csv", index=False, float_format="%.10g")
    trace[trace.day == trace.day.max()].to_csv(
        out / "final.csv", index=False, float_format="%.10g"
    )
    write_json(out / "provenance.json", records)
    write_json(out / COMPOSITION_PATH.name, COMPOSITION.to_dict())
    plot_results(trace, profile, out)


def main() -> None:
    """Generate, execute or summarize the paired convection example."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    configure = commands.add_parser("generate")
    add_seed_arguments(configure)
    configure.add_argument("--days", type=int, default=168)
    configure.add_argument("--split-s", type=int, default=21600)
    configure.add_argument("--baths", nargs="+", type=float, default=DEFAULT_BATHS)
    configure.add_argument("--pressure-drop", type=float, default=60)
    configure.add_argument("--permeability", type=float, default=0.001)
    configure.add_argument("--viscosity", type=float, default=0.001)
    configure.add_argument("--diffusivity", type=float, default=100)
    configure.add_argument("--porosity", type=float, default=0.2)
    configure.add_argument(
        "--parameter", action="append", default=[], metavar="SBML_ID=VALUE"
    )
    execute = commands.add_parser("run")
    execute.add_argument("--binary", type=Path, default=Path("voxstrata"))
    execute.add_argument("--threads", type=int, default=4)
    report = commands.add_parser("summarize")
    report.add_argument("--destination", type=Path)
    for command in (configure, execute, report):
        command.add_argument("directory", type=Path)
    args = parser.parse_args()
    if args.action == "generate":
        overrides = {"phi_ext": args.porosity}
        for entry in args.parameter:
            key, separator, value = entry.partition("=")
            if not separator or key not in asdict(HCCParameters()) or key == "phi_ext":
                parser.error("Use SBML_ID=VALUE, and --porosity for phi_ext.")
            overrides[key] = float(value)
        generate(
            args.directory,
            Channel(
                days=args.days,
                radius_um=args.radius_um,
                semiaxes_um=tuple(args.semiaxes_um) if args.semiaxes_um else None,
                rotation_deg=tuple(args.rotation_deg) if args.rotation_deg else None,
                split_s=args.split_s,
                diffusivity=args.diffusivity,
                parameters=HCCParameters(**overrides),
                pressure_drop_pa=args.pressure_drop,
                permeability_um2=args.permeability,
                viscosity_pa_s=args.viscosity,
            ),
            tuple(args.baths),
        )
    elif args.action == "run":
        run(args.directory, args.binary, args.threads)
    else:
        summarize(args.directory, args.destination)


if __name__ == "__main__":
    main()
