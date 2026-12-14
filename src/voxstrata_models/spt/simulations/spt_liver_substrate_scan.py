"""Scan of the substrate concentration with the liver model (cell model of the coupling)."""

from pathlib import Path

import numpy as np
import pandas as pd
from sbmlsim.engine import import_core
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.spt import MODEL_BASE_PATH, RESULTS_PATH
from voxstrata_models.spt.simulations import plots


def load_liver(model_path: Path) -> simulation.CellModel:
    """Load the liver model on the engine core and set the selections.

    Args:
        model_path: path of the SBML model

    Returns:
        The cell model.
    """
    # define subset of variables as selections
    selections = [
        # time
        "time",  # [min] model time
        "tsim",  # [min] simulation time (tracked via rate rule)
        # concentrations
        "[S_ext]",  # [mmole/l] substrate concentration in Vext (fluid phase)
        "[S]",  # [mmole/l] substrate concentration in Vli (solid phase)
        "[P_ext]",  # [mmole/l] product concentration in Vext (fluid phase)
        "[P]",  # [mmole/l] product concentration in Vli (solid phase)
        "[T]",  # [mmole/l] toxic concentration in Vli (solid phase)
        # amounts
        "S_ext",  # [mmole] S amount in Vext (fluid phase)
        "P_ext",  # [mmole] P amount in Vext (fluid phase)
        "S",  # [mmole] S amount in Vli (solid phase)
        "P",  # [mmole] P amount in Vli (solid phase)
        # volumes
        "Vext",  # [l] plasma volume (fluid phase)
        "Vli",  # [l] total liver volume (solid)
        # other readouts
        "T_threshold",  # [dimensionless]
        "necrosis",  # [dimensionless] necrosis of the cell in [0, 1]
        "protein",  # [dimensionless] amount of protein catalyzing reaction in [0, 1]
        # rate of change (sources and sinks)
        "S_ext'",  # [mmole/min] rate of change of amounts d S_ext/dt
        "S'",  # [mmole/min] rate of change of amounts d S/dt
        "P_ext'",  # [mmole/min] rate of change of amounts d P_ext/dt
        "P'",  # [mmole/min] rate of change of amounts d P/dt
        "T'",  # [mmole/min] rate of change of amounts d T/dt
        # uec (unscaled elasticity coefficients), tangents
        # [mmole/min/mmole/l] = [l/min] change of rate with metabolites
        "uec(SIM, S_ext)",
    ]
    return simulation.load_model(model_path, selections)


def default_changes() -> dict[str, float]:
    """Get the default changes of the model: the volumes of a point."""
    # [liter] volume of FEM point (volume to simulate, i.e. fluid + solid phase)
    vol_point = 0.001
    f_fluid = 0.2  # [dimensionless] fluid fraction
    f_solid = 1 - f_fluid  # [dimensionless] solid fraction

    return {
        # flags
        "f_metabolism": 1,  # [dimensionless]
        "f_tpm": 0,  # [dimensionless]
        # protein amount based on position
        "pattern": 0,  # [dimensionless] constant zonation pattern
        "position": 0.5,  # [dimensionless] midzonal point
        # setting volumes
        "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
        "Vli": vol_point * f_solid,  # [liter] solid phase volume
    }


def run_1d_scan_liver(
    r: simulation.CellModel, changes: dict[str, float], doses: np.ndarray
) -> list[pd.DataFrame]:
    """Scan the substrate concentration.

    Args:
        r: the liver model
        changes: changes of every simulation
        doses: substrate concentrations [mM]

    Returns:
        The timecourses of the substrate concentrations.
    """
    results: list[pd.DataFrame] = []
    for S in doses:
        sim_changes = {
            **changes,
            "[S_ext]": S,
            "[S]": S,
            "[P]": 0.0,
            "[P_ext]": 0.0,
        }
        console.print(sim_changes)

        r.reset(sim_changes)

        tend = 24 * 60  # [min]
        results.append(r.simulate(start=0.0, end=tend, steps=1000))

    return results


def _limits(
    values: list[np.ndarray], top: float | None = None, bottom: float | None = None
) -> tuple[float, float]:
    """Get the limits of an axis which starts 5 % of its range below zero.

    The range is that of the values with matplotlib's margins of 5 %, from
    `bottom` and to `top` where they are given.
    """
    low = float(min(np.nanmin(v) for v in values))
    high = float(max(np.nanmax(v) for v in values))
    margin = 0.05 * (high - low) if high > low else 0.05 * abs(high)
    low = low - margin if bottom is None else bottom
    high = high + margin if top is None else top
    return -0.05 * (high - low), high


def plot_scan(results: list[pd.DataFrame], doses: np.ndarray, fig_path: Path) -> None:
    """Plot the 1D scan: the timecourses and the values at the end time.

    Args:
        results: timecourses of the scan
        doses: substrate concentrations [mM]
        fig_path: path of the figure
    """
    panel_width = 3.0 * 72
    chart = Chart(
        5 * panel_width,
        2 * panel_width,
        rows=2,
        columns=5,
        fonts={**plots.FONTS, "label": 13, "label_weight": "bold"},
    )

    keys = ["[S_ext]", "[P]", "protein", "[T]", "necrosis"]
    names = ["Substrate", "Product", "Protein", "Toxic compound", "Necrosis"]
    units = ["mM", "mM", "-", "mM", "-"]
    colors = import_core().color_scale(
        "coolwarm", 0.0, 1.0, np.linspace(0, 1, len(results)).tolist()
    )

    for k_info, key in enumerate(keys):
        label = f"{names[k_info]} [{units[k_info]}]"
        top = 1.0 if key == "protein" else None
        # time dependency
        timecourses = [s[key].to_numpy() for s in results]
        low, high = _limits(timecourses, top=top, bottom=0.0)
        ax = chart.plot(
            0,
            k_info,
            x=ChartAxis(label="Time [hr]"),
            y=ChartAxis(label=label, min=low, max=high),
            legend=False,
        )
        for s, y, color in zip(results, timecourses, colors, strict=True):
            ax.curve(s["time"] / 60, y, color=color, width=2.0)  # [min] -> [hr]

        # dose dependency: the final points (steady state)
        y = np.array([v[-1] for v in timecourses])
        low, high = _limits([y], top=top)
        ax = chart.plot(
            1,
            k_info,
            x=ChartAxis(label="Substrate [mM]"),
            y=ChartAxis(label=label, min=low, max=high),
            legend=False,
        )
        ax.curve(doses, y, color="black", width=2.0)
        for dose, value, color in zip(doses, y, colors, strict=True):
            ax.curve(
                [dose],
                [value],
                line="none",
                marker="circle",
                size=8,
                color=color,
                marker_edge="black",
            )

    chart.save(fig_path)


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    changes: dict[str, float] = default_changes()
    console.print(changes)

    # model spt_liver
    doses: np.ndarray = np.linspace(0, 10, num=11)
    r = load_liver(MODEL_BASE_PATH / "spt_liver.xml")
    console.print(f"seed of the draws of distrib: {r.seed}")
    results = run_1d_scan_liver(r=r, changes=changes, doses=doses)
    plot_scan(
        results=results,
        doses=doses,
        fig_path=RESULTS_PATH / "spt_liver_substrate_scan.svg",
    )
    console.print("-" * 80)
