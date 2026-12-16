"""Generate individual model reports from the packaged SBML, without rebuilding it."""

import argparse
import hashlib
import json
import platform
import shutil
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field, replace
from html import escape
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

import libsbml
import numpy as np
import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.common.simulation import load_model
from voxstrata_models.hcc_exclusive import HAZARDS, VOXEL_PHASES
from voxstrata_models.hcc_ged import VOXEL_PHASES as GED_PHASES
from voxstrata_models.hcc_vascular import VOXEL_PHASES as VASCULAR_PHASES

PACKAGE = Path(__file__).parent
REPOSITORY = "https://github.com/matthiaskoenig/voxstrata-models"


@dataclass(frozen=True)
class Scenario:
    """Readouts for the figure and changes relative to the SBML initial state."""

    title: str
    species: tuple[str, ...]
    rates: tuple[str, ...]
    changes: dict[str, float] = field(default_factory=dict)
    end: float = 30
    conserved: tuple[str, ...] = ()
    states: tuple[str, ...] = ()
    state_sum: tuple[str, ...] = ()
    plot_time_factor: float = 1.0
    plot_time_unit: str | None = None
    state_title: str = "State"
    state_volume: str | None = None
    notes: str = ""


FAMILIES = {
    "acetaminophen": Scenario(
        "Acetaminophen metabolism",
        ("apap_ext", "apap", "napqi"),
        ("APAPIM", "APAPD", "NAPQIDETOX"),
        {"[apap_ext]": 1},
    ),
    "fat": Scenario(
        "Fatty acid uptake and lipid storage",
        ("ffa_ext", "ffa", "dg", "tg"),
        ("FFAIM", "BOX", "TGSYN"),
    ),
    "gdeobdtpa": Scenario(
        "Gadoxetate uptake and biliary secretion",
        ("ged_ext", "ged", "ged_bi"),
        ("GEDIM_OATP1B1", "GEDIM_OATP1B3", "GEDEX2PL", "GEDEX"),
        {"[ged_ext]": 0.1},
        conserved=("ged_ext", "ged", "ged_bi"),
    ),
    "hcc": Scenario(
        "HCC tissue fractions under lenvatinib",
        ("lvn_ext",),
        (
            "J_growth_sensitive",
            "J_growth_resistant",
            "J_regression_resistant",
            "J_kill_sensitive",
            "J_clear_dead",
        ),
        {"[lvn_ext]": 4e-6},
        end=168 * 24 * 60,
        states=(
            "f_voxel_ext",
            "f_voxel_sensitive",
            "f_voxel_resistant",
            "f_voxel_dead",
            "f_voxel_liver",
        ),
        state_sum=(
            "f_voxel_ext",
            "f_voxel_sensitive",
            "f_voxel_resistant",
            "f_voxel_dead",
            "f_voxel_liver",
        ),
        plot_time_factor=1 / (24 * 60),
        plot_time_unit="day",
        state_title="Voxel volume fraction",
        state_volume="Vvoxel",
        notes="The transferred thyroid-cancer fit is an illustrative HCC parameterization. "
        "Fractions include extracellular fluid and use the whole voxel volume as denominator.",
    ),
    "hcc_exclusive": Scenario(
        "Exclusive HCC patch hazards under lenvatinib",
        ("lvn_ext",),
        HAZARDS,
        {"[lvn_ext]": 4e-6, "state_code": 1.0},
        end=28 * 1440,
        states=tuple(f"integral_{hazard}" for hazard in HAZARDS),
        state_sum=VOXEL_PHASES,
        plot_time_factor=1 / 1440,
        plot_time_unit="day",
        state_title="Integrated hazard",
        state_volume="Vvoxel",
        notes="This point simulation holds a sensitive patch at 4 nM. "
        "It integrates all potential hazards for the host to select by state and contact. "
        "Only the spatial event scheduler changes identity. "
        "The transferred kinetics are illustrative for HCC.",
    ),
    "icg": Scenario(
        "Indocyanine green transport",
        ("icg_ext", "icg", "icg_bi"),
        ("ICGIM", "ICGLI2CA", "ICGLI2BI"),
        {"[icg_ext]": 0.01},
        conserved=("icg_ext", "icg", "icg_bi", "icg_feces"),
    ),
    "iri": Scenario(
        "Ischemia-reperfusion injury",
        ("o2_ext", "o2", "atp", "lac"),
        ("O2IM", "OXPHOS", "ATPU"),
    ),
    "spt": Scenario(
        "Substrate transport and conversion",
        ("S_ext", "S", "P", "P_ext", "T"),
        ("SIM", "S2PT", "PEX", "TDETOX"),
        {"[S_ext]": 1},
        conserved=("S_ext", "S", "P", "P_ext"),
    ),
    "tumor_growth": Scenario(
        "Tumor growth",
        ("cft",),
        ("CFT_PRODUCTION",),
        {"cft_Vmax": 0.06, "cft_max": 9.8e-7},
        end=300,
    ),
}
FAMILIES["hcc_vascular"] = replace(
    FAMILIES["hcc_exclusive"],
    title="HCC patch hazards under fixed vascular exposure",
    state_sum=VASCULAR_PHASES,
    notes="The local patch sees a constant 4 nM free lenvatinib concentration in porous blood. "
    "The host chooses applicable events. Clearance leaves interstitial fluid and preserves perfused blood volume. "
    "The transferred thyroid cancer kinetics are illustrative for HCC.",
)
FAMILIES["hcc_ged"] = replace(
    FAMILIES["gdeobdtpa"],
    title="Gadoxetate in an HCC patch under fixed vascular exposure",
    # the identity of the patch, which scales the transporters, and both agents
    changes={**FAMILIES["hcc_vascular"].changes, "[ged_ext]": 0.1},
    state_sum=GED_PHASES,
    notes="The patch sees lenvatinib and gadoxetate in the same porous blood, and is "
    "reported here as sensitive tumor, which scales its sinusoidal uptake by "
    "ged_tumor_uptake and its canalicular excretion by ged_tumor_excretion. The "
    "lenvatinib hazards are reported under the vascular patch. The transferred thyroid "
    "cancer kinetics are illustrative for HCC and the gadoxetate capacities are the "
    "adopted pkdb_models liver fit; neither is an HCC calibration.",
)
VARIANTS = {
    "fat_liver": replace(FAMILIES["fat"], title="Hepatic fat accumulation"),
    "fat_liver_fixed": replace(
        FAMILIES["fat"], title="Hepatic fat with fixed plasma inputs"
    ),
    "droplets_liver": replace(
        FAMILIES["fat"], title="Lipid droplet storage", species=("ffa", "tg", "tgd")
    ),
    "droplets_liver_fixed": replace(
        FAMILIES["fat"],
        title="Lipid droplets with fixed plasma inputs",
        species=("ffa", "tg", "tgd"),
    ),
    "droplets_iri_liver": replace(
        FAMILIES["fat"],
        title="Lipid droplets and ischemia-reperfusion injury",
        species=("ffa", "tgd", "atp"),
        rates=("FFAIM", "BOX", "OXPHOS"),
    ),
    "iri_perfusion": replace(
        FAMILIES["iri"], title="Ischemia-reperfusion injury with perfusion"
    ),
    "spt_liver_cell": replace(
        FAMILIES["spt"], title="Substrate transport in the cell variant"
    ),
    "spt_liver_perfusion": replace(
        FAMILIES["spt"], title="Substrate transport with perfusion", conserved=()
    ),
    "spt_liver_tumor": Scenario(
        "Tumor factor secretion",
        ("tfg_ext",),
        ("TFGSEC",),
        {"tumor_init": 1, "[sor_ext]": 1},
    ),
    "droplets_spt_liver": replace(
        FAMILIES["fat"],
        title="Lipid droplets and substrate transport",
        species=("ffa", "tgd", "S", "P"),
        rates=("FFAIM", "BOX", "S2PT"),
        changes={"[S_ext]": 1},
    ),
}


def _table(headers: str, rows: Iterable[Sequence[str]]) -> str:
    lines = [headers, " | ".join(["---"] * (headers.count("|") + 1))]
    for row in rows:
        lines.append(
            " | ".join(
                escape(value).replace("|", "&#124;").replace("\n", " ") for value in row
            )
        )
    return "\n".join(f"| {line} |" for line in lines)


def _plot(
    df: pd.DataFrame, scenario: Scenario, units: dict[str, str], path: Path
) -> None:
    panels = [
        ("Concentration", [f"[{s}]" for s in scenario.species]),
        ("Amount", tuple(dict.fromkeys((*scenario.species, *scenario.conserved)))),
        ("Process rate", scenario.rates),
    ]
    states = scenario.states or tuple(
        key for key in ("necrosis", "ltx", "tumor") if key in units
    )
    if states:
        panels.append((scenario.state_title, states))
    chart = Chart(590, 250 * len(panels), rows=len(panels))
    for row, (title, columns) in enumerate(panels):
        (unit,) = {units[col] for col in columns}
        ax = chart.plot(
            row,
            0,
            x=ChartAxis(label=f"Time [{scenario.plot_time_unit or units['time']}]"),
            y=ChartAxis(label=f"{title} [{unit}]"),
        )
        for i, col in enumerate(columns):
            ax.curve(
                df["time"] * scenario.plot_time_factor,
                df[col],
                label=col.strip("[]"),
                color=f"C{i}",
                width=1.6,
            )
    chart.save(path)


def _units(model: libsbml.Model) -> dict[str, str]:
    units = {"time": model.getTimeUnits()}
    for c in model.getListOfCompartments():
        units[c.getId()] = c.getUnits()
    for s in model.getListOfSpecies():
        sid = s.getId()
        units[sid] = s.getSubstanceUnits()
        if not s.getHasOnlySubstanceUnits():
            units[f"[{sid}]"] = f"{units[sid]}/{units[s.getCompartment()]}"
    for r in model.getListOfReactions():
        units[r.getId()] = f"{model.getExtentUnits()}/{model.getTimeUnits()}"
    for p in model.getListOfParameters():
        units[p.getId()] = p.getUnits() or "unspecified"
    return units


def _report(path: Path, family: str, scenario: Scenario, dest: Path) -> None:
    sid = path.stem
    doc = libsbml.readSBMLFromFile(str(path))
    model = doc.getModel()
    units = _units(model)
    cell = load_model(path)
    if family in {"hcc_exclusive", "hcc_vascular"}:
        cell.reset(scenario.changes)
    else:
        cell.set_values(scenario.changes)
    steps = 120
    df = cell.simulate(0, scenario.end, steps, list(units))
    if not np.isfinite(df.to_numpy()).all():
        raise ValueError("Non-finite simulation output")
    shutil.copyfile(path, dest / path.name)
    df.to_csv(dest / f"{sid}.csv", index=False)
    _plot(df, scenario, units, dest / f"{sid}.svg")
    metadata = {
        "model": sid,
        "family": family,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "start": 0,
        "end": scenario.end,
        "steps": steps,
        "changes": scenario.changes,
        "seed": cell.seed,
        "solver": cell.settings,
        "units": units,
        "figure_time": {
            "unit": scenario.plot_time_unit or units["time"],
            "factor_from_native": scenario.plot_time_factor,
        },
        "versions": {
            "python": platform.python_version(),
            **{
                name: version(name)
                for name in (
                    "voxstrata-models",
                    "sbmlsim",
                    "sbmlsim-core",
                    "python-libsbml",
                    "numpy",
                    "pandas",
                )
            },
        },
    }
    settings = ", ".join(
        f"`{key}` = {value:g} {units[key]}" for key, value in scenario.changes.items()
    )
    links = [
        f"[SBML]({path.name})",
        f"[Time course (CSV)]({sid}.csv)",
        f"[Run settings and units (JSON)]({sid}.json)",
        f"[Figure (SVG)]({sid}.svg)",
    ]
    if path.with_suffix(".md").exists():
        links.append(
            f"[Equations]({REPOSITORY}/blob/main/src/voxstrata_models/{path.with_suffix('.md').relative_to(PACKAGE)})"
        )
    sections = [
        f"# {scenario.title}",
        f"`{sid}` · {escape(model.getName())}",
        " · ".join(links),
        "## Simulation",
        (
            f"Initial overrides on SBML defaults are {settings}. "
            if settings
            else "The run uses SBML defaults. "
        )
        + f"The simulation covers 0 to {scenario.end:g} {units['time']} in {steps} intervals. "
        "This illustrative run does not assess agreement with experimental data.",
        f"![{scenario.title} over time]({sid}.svg)",
    ]
    if scenario.notes:
        sections.insert(-1, scenario.notes)
    if scenario.plot_time_factor != 1:
        sections.insert(
            -1,
            f"The figure displays time in {scenario.plot_time_unit}; "
            f"the CSV retains the native {units['time']} time unit.",
        )
    if family in {"hcc_exclusive", "hcc_vascular"}:
        from voxstrata_models.hcc_exclusive.reference import isolated_patches

        count, seed = 100_000, 42
        ensemble = isolated_patches(df, count=count, seed=seed)
        ensemble.to_csv(dest / "isolated.csv", index=False)
        last = ensemble.iloc[-1]
        metadata["isolated"] = {"count": count, "seed": seed}
        sections.extend(
            [
                "## Isolated patch events",
                f"An independent continuous-time check starts {count:,} isolated sensitive "
                f"patches at constant exposure with random seed {seed}. Each draws exponential "
                "waiting times from the SBML rates. No division target is available. "
                "These are counts across realizations, each with a single identity.",
                f"At day {scenario.end / 1440:g}, {int(last.sensitive):,} are sensitive, "
                f"{int(last.resistant):,} are resistant, {int(last.dead):,} retain dead material "
                f"and {int(last.vacant):,} are cleared. "
                "[Download counts over time (CSV)](isolated.csv).",
            ]
        )
    if scenario.state_sum:
        fractions = df[list(scenario.state_sum)]
        drift = float((fractions.sum(axis=1) - 1).abs().max())
        lower = float(fractions.min().min())
        upper = float(fractions.max().max())
        if drift > 1e-8 or lower < -1e-8 or upper > 1 + 1e-8:
            raise ValueError(f"Invalid tissue fractions in {sid}")
        fraction_balance: dict[str, object] = {
            "states": scenario.state_sum,
            "max_abs_drift": drift,
            "minimum": lower,
            "maximum": upper,
        }
        if scenario.state_volume:
            fraction_balance["volume_compartment"] = scenario.state_volume
        metadata["fraction_balance"] = fraction_balance
        sections.extend(
            [
                "## Volume fraction balance",
                f"The dimensionless fractions `{' + '.join(scenario.state_sum)}` sum to one. "
                f"The largest absolute deviation is {drift:.3g}. "
                "See the model guide for the volume closure and configurable parameters.",
            ]
        )
    if scenario.conserved:
        total = df[list(scenario.conserved)].sum(axis=1)
        initial = float(total.iloc[0])
        drift = float((total - initial).abs().max())
        (unit,) = {units[s] for s in scenario.conserved}
        metadata["balance"] = {
            "species": scenario.conserved,
            "unit": unit,
            "initial": initial,
            "max_abs_drift": drift,
        }
        sections.extend(
            [
                "## Amount balance",
                f"The sum of `{' + '.join(scenario.conserved)}` starts at {initial:.6g} {unit}. "
                f"The largest absolute deviation at the sampled times is {drift:.3g} {unit}.",
            ]
        )
    (dest / f"{sid}.json").write_text(
        json.dumps(metadata, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )

    def values(key: str) -> tuple[str, str, str]:
        return units[key], f"{df[key].iloc[0]:.6g}", f"{df[key].iloc[-1]:.6g}"

    sections.extend(
        [
            "## Compartments",
            _table(
                "ID | Name | Unit | Initial | Final",
                (
                    (f"`{c.getId()}`", c.getName(), *values(c.getId()))
                    for c in model.getListOfCompartments()
                ),
            ),
            "## Species",
            "Plain identifiers denote amounts. Brackets denote concentrations in the indicated compartment.",
            _table(
                "Column | Name | Compartment | Boundary | Unit | Initial | Final",
                (
                    (
                        f"`{key}`",
                        s.getName(),
                        s.getCompartment(),
                        "yes" if s.getBoundaryCondition() else "no",
                        *values(key),
                    )
                    for s in model.getListOfSpecies()
                    for key in (s.getId(), f"[{s.getId()}]")
                    if key in units
                ),
            ),
            "## Reaction rates",
            _table(
                "ID | Process | Unit | Initial | Final",
                (
                    (f"`{r.getId()}`", r.getName(), *values(r.getId()))
                    for r in model.getListOfReactions()
                ),
            ),
            "## Parameters and states",
            _table(
                "ID | Name | Unit | Initial | Final",
                (
                    (f"`{p.getId()}`", p.getName(), *values(p.getId()))
                    for p in model.getListOfParameters()
                ),
            ),
            "## Reproduction",
            f"Run `python -m voxstrata_models.reports --output-dir reports --models {family}`. "
            "The JSON file records package versions, the SBML checksum, random seed and solver settings.",
            f"[Model source and references]({REPOSITORY}/tree/main/src/voxstrata_models/{family}) · "
            + (
                "[MIT model](https://opensource.org/license/mit) · [CC BY 4.0 documentation](https://creativecommons.org/licenses/by/4.0/)"
                if family == "spt"
                else "[CC BY-SA 4.0 model](https://creativecommons.org/licenses/by-sa/4.0/)"
            ),
        ]
    )
    (dest / f"{sid}.md").write_text("\n\n".join(sections) + "\n", encoding="utf-8")


def generate_reports(output_dir: Path, models: Sequence[str] = tuple(FAMILIES)) -> None:
    """Simulate each packaged variant and publish only after all runs succeed."""
    if not models or set(models).difference(FAMILIES):
        raise ValueError(f"Choose one or more of {', '.join(FAMILIES)}")
    output_dir = output_dir.resolve()
    if output_dir.is_relative_to(PACKAGE.resolve()):
        raise ValueError("Choose an output directory outside the package")
    output_dir.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output_dir) as tmp:
        stage = Path(tmp)
        index = ["# Model reports", ""]
        for family in dict.fromkeys(models):
            dest = stage / family
            dest.mkdir()
            title = FAMILIES[family].title
            index.append(f"- [{title}]({family}/index.md)")
            variants = [
                f"# {title}",
                "",
                "Select a model to view the simulation, parameters and downloads.",
                "",
            ]
            paths = sorted((PACKAGE / family / "models" / "output").rglob("*.xml"))
            if not paths:
                raise FileNotFoundError(f"No SBML for {family}")
            for path in paths:
                scenario = VARIANTS.get(path.stem, FAMILIES[family])
                try:
                    _report(path, family, scenario, dest)
                except Exception as exc:
                    raise RuntimeError(
                        f"Failed to report {family}/{path.stem} with {scenario.changes}"
                    ) from exc
                variants.append(f"- [{scenario.title}]({path.stem}.md) · `{path.stem}`")
            if len(paths) == 1:
                (dest / paths[0].with_suffix(".md").name).rename(dest / "index.md")
            else:
                (dest / "index.md").write_text(
                    "\n".join(variants) + "\n", encoding="utf-8"
                )
        (stage / "index.md").write_text("\n".join(index) + "\n", encoding="utf-8")
        for path in stage.glob("*/*"):
            target = output_dir / path.relative_to(stage)
            target.parent.mkdir(exist_ok=True)
            path.replace(target)
        (stage / "index.md").replace(output_dir / "index.md")


def main() -> None:
    """Build the complete report collection or only the requested families."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument(
        "--models", help="Comma-separated families: " + ", ".join(FAMILIES)
    )
    args = parser.parse_args()
    models = (
        [s.strip() for s in args.models.split(",")]
        if args.models is not None
        else list(FAMILIES)
    )
    if set(models).difference(FAMILIES):
        parser.error(f"Choose from {', '.join(FAMILIES)}")
    generate_reports(args.output_dir, models)


if __name__ == "__main__":
    main()
