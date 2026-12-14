"""Simulate the lipid droplet model.

A reference simulation of 60 days of the healthy fasting state (0.5 mM plasma
FFA and 500 pM insulin, the calibrated scenario of the model) and scans of
insulin, the protein of the droplet synthesis and plasma FFA, with constant
plasma FFA and insulin (`droplets_liver_fixed.xml`) in the volumes of a point of
a finite element model.

The figures are charts of sbmlsim, drawn by the renderer of sbmlsim-core in the
sizes of the former matplotlib figures; the droplet classes are stacked bars.
"""

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import numpy as np
import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis, ChartPlot
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.fat import MODEL_PATH_DROPLETS_LIVER_FIXED, RESULTS_PATH

#: the pixels of a chart per inch
INCH: Final = 72.0
#: the fonts of matplotlib: the title, the labels `large` and bold, the titles of
#: the rows bold
FONTS: Final[Mapping[str, float | str]] = {
    "title": 12.0,
    "title_weight": "normal",
    "plot_title": 12.0,
    "plot_title_weight": "bold",
    "label": 12.0,
    "label_weight": "bold",
    "tick": 10.0,
    "legend": 10.0,
}
#: the line width of matplotlib [points]
LINE_WIDTH: Final = 1.5
colors = {
    "tg": "black",
    "tg1": "tab:blue",
    "tg2": "tab:orange",
    "tg3": "tab:green",
    "tg4": "tab:red",
    "tgd": "black",
    "ins_ext": "black",
}
labels = {
    "tg": "TG",
    "tg1": "LD1",
    "tg2": "LD2",
    "tg3": "LD3",
    "tg4": "LD4",
    "tgd": "LD1+LD2+LD3+LD4",
    "ins_ext": "insulin",
}
droplet_sids = [f"tg{k}" for k in range(1, 5)] + ["tgd"]


@dataclass
class ScanInfo:
    """Scan of a parameter or concentration.

    Attributes:
        name: name of the scan, used in the title and the file name.
        key: the parameter or concentration which is scanned.
        values: the values of the scan.
        unit: the unit of the scan in the figures.
        factor: the factor from the values to the unit of the figures.
    """

    name: str
    key: str
    values: np.ndarray
    unit: str
    factor: float = 1.0


#: the relative tolerance of the simulations of 60 days, the one of a point: the
#: continuous integration fails at 1e-8 (the corrector does not converge at t =
#: 30877.5 min, CV_CONV_FAILURE, matthiaskoenig/sbmlsim-core#215) and completes from
#: 1e-9 on, so it may follow a looser point tolerance only once #215 is fixed
RELATIVE_TOLERANCE = simulation.POINT_RELATIVE_TOLERANCE


def load_droplet_model_with_defaults() -> simulation.CellModel:
    """Load the droplet model with constant plasma FFA and insulin.

    Returns:
        The model with the concentrations, reaction rates and parameters as
        selections.
    """
    console.rule("load model", style="white")
    model_path: Path = MODEL_PATH_DROPLETS_LIVER_FIXED
    console.print(model_path)
    r = simulation.load_model(
        model_path,
        absolute_tolerance=simulation.POINT_ABSOLUTE_TOLERANCE,
        relative_tolerance=RELATIVE_TOLERANCE,
    )
    console.print(r.selections)

    return r


def set_initial_model_changes(r: simulation.CellModel) -> None:
    """Reset the model and set the volumes and the initial concentrations.

    Args:
        r: the model.
    """
    # volume of the FEM point (volume to simulate, i.e. fluid + solid phase)
    vol_point = 1.0302e-12  # [l]
    f_fluid = 0.3  # [dimensionless] fluid fraction

    changes = {
        "Vext": vol_point * f_fluid,  # [l] fluid phase
        "Vli_nofat": vol_point * (1 - f_fluid),  # [l] solid phase, Vli is calculated
        "[acoa]": 0.1,  # [mmol/l] Vli_nofat
        "[dg]": 0.8,  # [mmol/l] Vli_nofat
        "[ffa]": 0.35,  # [mmol/l] Vli_nofat
        "[ffa_ext]": 0.5,  # [mmol/l] Vext, fasting
        "[ins_ext]": 500e-9,  # [mmol/l] Vext, the calibrated state, 500 pM
        "[tg]": 0.8,  # [mmol/l] Vli_nofat
    }
    simulation.set_values(r, changes)


def stacked_droplet_plot(
    plot: ChartPlot, t: pd.Series, df: pd.DataFrame, n_stacks: int = 25
) -> None:
    """Plot the TG of the droplet classes as stacked bars, in % of the capacity.

    Args:
        plot: the plot.
        t: the time.
        df: the timecourse.
        n_stacks: number of bars.
    """
    # interpolate time for the stacked plot
    sids = ["tg1", "tg2", "tg3", "tg4"]
    x = np.linspace(start=t.values[0], stop=t.values[-1], num=n_stacks)
    base = np.zeros_like(x)
    width = x[1] - x[0]
    for sid in sids:
        y = df[f"{sid}_f"].values * 100  # [-] -> [%]
        # interpolate to the stack positions
        ldf = np.interp(x=x, xp=t, fp=y)
        plot.bar(
            x,
            ldf,
            base=base.copy(),
            bar_width=width,
            color=colors[sid],
            label=labels[sid],
        )
        base += ldf


def plot_row(chart: Chart, row: int, df: pd.DataFrame, title: str | None) -> None:
    """Plot a simulation in a row of four panels.

    The TG of the droplet classes, their stacked bars, the TG and the insulin.

    Args:
        chart: the chart.
        row: the row.
        df: the timecourse.
        title: the title of the row, on its first panel.
    """
    # time conversion
    t = df.time / 60 / 24  # [min] -> [day]
    time = ChartAxis(label="Time [day]")
    plots = [
        chart.plot(row, 0, title=title, x=time, y=ChartAxis(label="TG droplet [mM]")),
        chart.plot(
            row,
            1,
            x=time,
            y=ChartAxis(label="Droplet TG [% of tg_max]", min=-5, max=105),
        ),
        chart.plot(row, 2, x=time, y=ChartAxis(label="TG [mM]", min=0)),
        chart.plot(row, 3, x=time, y=ChartAxis(label="Insulin [pM]", min=0, max=1100)),
    ]
    for sid in droplet_sids:
        plots[0].curve(
            t, df[f"[{sid}]"], width=LINE_WIDTH, label=labels[sid], color=colors[sid]
        )

    # stacked plot
    stacked_droplet_plot(plots[1], t=t, df=df)

    plots[2].curve(
        t, df["[tg]"], width=LINE_WIDTH, label=labels["tg"], color=colors["tg"]
    )
    plots[3].curve(
        t,
        df["[ins_ext]"] * 1e9,  # [mM] -> [pM]
        width=LINE_WIDTH,
        label=labels["ins_ext"],
        color=colors["ins_ext"],
    )


def plot_single_simulation(df: pd.DataFrame, results_dir: Path) -> None:
    """Plot the reference simulation.

    Args:
        df: the timecourse.
        results_dir: directory of the figure.
    """
    chart = Chart(
        20 * INCH,
        5 * INCH,
        title="Fat accumulation in lipid droplets",
        columns=4,
        fonts=FONTS,
    )
    plot_row(chart, 0, df, title=None)
    chart.save(results_dir / "single_simulation.svg")


def plot_scan_simulation(
    info: ScanInfo, dfs: list[pd.DataFrame], results_dir: Path
) -> None:
    """Plot the simulations of a scan, one row per value.

    Args:
        info: the scan.
        dfs: the timecourses of the scan.
        results_dir: directory of the figure.
    """
    chart = Chart(
        20 * INCH,
        5 * INCH * len(dfs),
        title=f"Fat accumulation: Scan {info.name}",
        rows=len(dfs),
        columns=4,
        fonts=FONTS,
    )
    for krow, df in enumerate(dfs):
        plot_row(
            chart,
            krow,
            df,
            title=f"{info.name} = {info.values[krow] * info.factor:g} {info.unit}",
        )
    chart.save(results_dir / f"scan_{info.name}.svg")


def run_single_simulation(tend: float, steps: int, results_dir: Path) -> None:
    """Run and plot the reference simulation.

    Args:
        tend: end time [min].
        steps: number of steps.
        results_dir: directory of the figure.
    """
    r = load_droplet_model_with_defaults()
    set_initial_model_changes(r)
    df = r.simulate(start=0, end=tend, steps=steps)
    plot_single_simulation(df=df, results_dir=results_dir)


if __name__ == "__main__":
    results_dir = RESULTS_PATH / "droplets_liver"
    results_dir.mkdir(parents=True, exist_ok=True)

    tend = 60 * 24 * 60  # [min]
    steps = 240

    # reference simulation
    run_single_simulation(tend=tend, steps=steps, results_dir=results_dir)

    # scan simulations
    r = load_droplet_model_with_defaults()
    scan_infos: list[ScanInfo] = [
        ScanInfo(
            name="insulin",
            key="[ins_ext]",
            values=np.linspace(250, 1000, num=4) * 1e-9,  # [pM]
            unit="pM",
            factor=1e9,
        ),
        ScanInfo(
            name="protein_ldsyn",
            key="protein_ldsyn",
            values=np.linspace(0, 2.5, num=5),  # [-]
            unit="-",
        ),
        ScanInfo(
            name="FFA",
            key="[ffa_ext]",
            values=np.linspace(0, 4, num=5),  # [mM]
            unit="mM",
        ),
    ]
    # run simulations
    for info in scan_infos:
        dfs: list[pd.DataFrame] = []
        for value in info.values:
            set_initial_model_changes(r)
            r.set_values({info.key: value})
            dfs.append(r.simulate(start=0, end=tend, steps=steps))

        plot_scan_simulation(info=info, dfs=dfs, results_dir=results_dir)
