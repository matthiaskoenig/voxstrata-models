"""Simulate the fat accumulation model.

Scans of insulin, plasma FFA, DGAT2 and the temperature, each from the
minimal and the maximal TG content of the liver. The plasma FFA and insulin are
constant (`fat_liver_fixed.xml`). The timecourses and the dose responses (the
values after 30 days) are plotted per scan. Starting at the capacity of the TG
synthesis (500 mM TG) the DG accumulates and from about 0.8 mM plasma FFA on the
cell dies within days, so these upper branches are frozen at the necrosis and are
no steady states.
"""

from typing import Any

import numpy as np
import pandas as pd
from sbmlsim.engine import import_core
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.liver.fat import MODEL_PATH_FAT_LIVER_FIXED, RESULTS_PATH


def load_model() -> simulation.CellModel:
    """Load the fat model with constant plasma FFA and insulin.

    Returns:
        The model with the concentrations, reaction rates and parameters as
        selections.
    """
    console.rule("load model", style="white")
    r = simulation.load_model(MODEL_PATH_FAT_LIVER_FIXED)
    r.selections = [*r.selections, "protein_dgat2"]
    console.print(r.selections)
    return r


def simulate_dependency(
    r: simulation.CellModel,
    key: str,
    values: np.ndarray,
    changes: dict[str, float],
) -> list[list[pd.DataFrame]]:
    """Simulate the dependency on a parameter or concentration.

    Args:
        r: the model.
        key: the parameter or concentration which is scanned.
        values: the values of the scan.
        changes: the changes applied before every simulation.

    Returns:
        The timecourses of the scan, starting from the minimal and from the
        maximal TG.
    """
    console.print(f"Simulate dependency: {key}={values}")
    all_results = []
    tg_vec = [0, r.value("TGSYN_tg_max")]  # minimal and maximal TG
    for tg in tg_vec:
        results = []
        for value in values:
            r.reset(changes)
            r.set_values({"[tg]": tg, key: value})
            df = r.simulate(start=0, end=30 * 24 * 60, steps=300)  # [min]: 30 [days]
            results.append(df)
        all_results.append(results)

    return all_results


#: the panels: label of the y axis, selection, factor to the unit of the label
PANELS: list[tuple[str, str, float]] = [
    ("Free fatty acids (FFA)\nplasma [mM]", "[ffa_ext]", 1.0),
    ("Triglycerides (TG) [mM]", "[tg]", 1.0),
    ("Fat fraction [%]", "f_fat", 100.0),
    ("Insulin [pM]", "[ins_ext]", 1e9),  # [mM] -> [pM]
    ("Protein [-]", "protein_dgat2", 1.0),
    ("f_temperature [-]", "f_temperature", 1.0),
]


def plot_results(
    plot_type: str,
    title: str,
    values: np.ndarray,
    all_results: list[list[pd.DataFrame]],
    tg_max: float,
    xlabel: str,
    factor: float = 1.0,
) -> Chart:
    """Plot the timecourses or the dose response of a scan.

    Args:
        plot_type: `timecourse` or `dose` (the values at the end of the
            simulations).
        title: title of the figure.
        values: the values of the scan.
        all_results: the timecourses of the scan, see `simulate_dependency`.
        tg_max: the maximal TG [mM].
        xlabel: the label of the scanned value in the dose response.
        factor: the factor from the values to the unit of `xlabel`.

    Returns:
        The chart.
    """
    console.rule("visualization", style="white")
    chart = Chart(
        5 * 6 * 72,
        5 * 72,
        title=title,
        columns=6,
        fonts={"title": 30, "title_weight": "bold", "label_weight": "bold"},
    )
    x = ChartAxis(label="time [day]" if plot_type == "timecourse" else xlabel)
    limits = {"[tg]": (0.0, tg_max), "f_fat": (0.0, 100.0)}
    axes = []
    for label, sid, _ in PANELS:
        low, high = limits.get(sid, (None, None))
        axes.append(
            chart.plot(
                0,
                len(axes),
                x=x,
                y=ChartAxis(label=label, min=low, max=high),
                legend=False,
            )
        )
    colors = import_core().color_scale(
        "magma_r", float(np.nanmin(values)), float(np.nanmax(values)), values.tolist()
    )

    for results in all_results:
        for value, color, df in zip(values, colors, results, strict=True):
            for ax, (_, sid, scale) in zip(axes, PANELS, strict=True):
                if plot_type == "timecourse":
                    time_day = df["time"] / 60 / 24  # [day]
                    ax.curve(time_day, df[sid] * scale, color=color, width=1.5)
                elif plot_type == "dose":
                    # last point of the 30 days, not yet the steady state
                    ax.curve(
                        [value * factor],
                        [df[sid].to_numpy()[-1] * scale],
                        line="none",
                        marker="circle",
                        color=color,
                        marker_edge="black",
                    )

    return chart


if __name__ == "__main__":
    r = load_model()
    tg_max = r.value("TGSYN_tg_max")

    # scan_vectors
    changes = {
        "[ins_ext]": 500e-9,  # [mM] 500 pM, the calibrated state
        "[ffa_ext]": 0.5,  # [mM] fasting
        "[ffa]": 0.35,  # [mM]
        "protein_dgat2": 1.0,  # dimensionless
    }
    scan_infos: list[dict[str, Any]] = [
        {
            "name": "insulin",
            "changes": {**changes},
            "key": "[ins_ext]",
            "values": np.linspace(1, 5000, num=11) * 1e-9,  # [pM]
            "xlabel": "insulin [pM]",
            "factor": 1e9,
        },
        {
            "name": "FFA",
            "changes": {**changes},
            "key": "[ffa_ext]",
            "values": np.linspace(0, 4, num=11),  # [mM]
            "xlabel": "plasma FFA [mM]",
            "factor": 1.0,
        },
        {
            "name": "protein_dgat2",
            "changes": {**changes},
            "key": "protein_dgat2",
            "values": np.linspace(0, 2, num=11),  # [-]
            "xlabel": "DGAT2 protein [-]",
            "factor": 1.0,
        },
        {
            "name": "temperature",
            "changes": {**changes},
            "key": "temperature",
            "values": np.linspace(277.15, 313.15, num=11),  # [K]
            "xlabel": "temperature [K]",
            "factor": 1.0,
        },
    ]

    # simulate dependencies
    results: dict[str, list[list[pd.DataFrame]]] = {}
    for info in scan_infos:
        results[info["name"]] = simulate_dependency(
            r, key=info["key"], values=info["values"], changes=info["changes"]
        )

    # visualize dependencies
    results_dir = RESULTS_PATH / "fat_liver"
    results_dir.mkdir(parents=True, exist_ok=True)
    for info in scan_infos:
        name, key, values = info["name"], info["key"], info["values"]

        # timecourse
        chart = plot_results(
            plot_type="timecourse",
            title=f"Fat accumulation: {key} dependency",
            values=values,
            all_results=results[name],
            tg_max=tg_max,
            xlabel=info["xlabel"],
            factor=info["factor"],
        )
        chart.save(results_dir / f"{name}_timecourse.svg")

        # dose response
        chart = plot_results(
            plot_type="dose",
            title=f"Fat accumulation: {key} dependency",
            values=values,
            all_results=results[name],
            tg_max=tg_max,
            xlabel=info["xlabel"],
            factor=info["factor"],
        )
        chart.save(results_dir / f"{name}_dose.svg")
