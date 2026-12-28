"""Simulate the ischemia and reperfusion with the IRI perfusion model.

Time courses of a warm and a cold ischemia between a perfusion before and a
reperfusion after it, and a scan of the duration and the temperature of the
ischemia. The figures are written to `RESULTS_PATH`.
"""

from dataclasses import dataclass

import numpy as np
import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis, LineType
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.liver.iri import MODEL_PERFUSION_PATH, RESULTS_PATH


@dataclass
class TimecourseData:
    """Ischemia and reperfusion: the changes of the model and the durations [min]."""

    title: str
    changes: dict[str, float]
    t_ischemia: float
    t_perfusion_pre: float = 1.0 * 60
    t_perfusion_post: float = 1.0 * 60


def load_model() -> simulation.CellModel:
    """Load the perfusion model with all concentrations, rates and parameters."""
    model = simulation.load_model(MODEL_PERFUSION_PATH)
    # Resolve ischemia and reperfusion on the one-minute sampling scale.
    # Larger adaptive steps can fail in the duration and temperature scan.
    model.set_integrator_settings(maximum_time_step=1.0)
    return model


def simulate_ischemia(
    r: simulation.CellModel, data: TimecourseData
) -> list[pd.DataFrame]:
    """Simulate the perfusion, the ischemia and the reperfusion.

    The time of the model is in minutes. The time of the perfusion before the
    ischemia is negative, the ischemia starts at 0.

    Args:
        r: the perfusion model.
        data: the changes of the model and the durations.

    Returns:
        The results of the perfusion, the ischemia and the reperfusion.

    Raises:
        RuntimeError: the integration failed, the message names the point of a scan.
    """
    try:
        r.reset(data.changes)

        # pre-simulation (steady state)
        perfusion = r.value("perfusion")
        _ = r.simulate(start=0, end=24 * 60, steps=2)

        # pre-simulation (perfusion)
        s_pre = r.simulate(
            start=0, end=data.t_perfusion_pre, steps=int(data.t_perfusion_pre + 1)
        )
        s_pre["time"] = s_pre["time"] - data.t_perfusion_pre

        # ischemia
        r.set_values({"perfusion": 0.0})  # [ml/min/ml]
        s_is = r.simulate(start=0, end=data.t_ischemia, steps=int(data.t_ischemia + 1))

        # reperfusion
        r.set_values({"perfusion": perfusion})  # [ml/min/ml]
        s_post = r.simulate(
            start=0, end=data.t_perfusion_post, steps=int(data.t_perfusion_post + 1)
        )
        s_post["time"] = s_post["time"] + data.t_ischemia

        return [s_pre, s_is, s_post]
    except RuntimeError as err:
        msg = (
            f"The simulation failed at t_ischemia={data.t_ischemia} min with the "
            f"changes {data.changes}."
        )
        raise RuntimeError(msg) from err


#: the curves of a panel of the time course: selection, factor, label, color, line
type Curve = tuple[str, float, str | None, str, LineType]

#: the panels of the time course: title, label of the y axis, upper limit, curves
TIMECOURSE_PANELS: list[tuple[str, str, float | None, list[Curve]]] = [
    (
        "Metabolites plasma",
        "concentration [mM]",
        None,
        [
            ("[glc_ext]", 1.0, "glucose", "C0", "solid"),
            ("[o2_ext]", 1.0, "oxygen", "C1", "solid"),
            ("[lac_ext]", 1.0, "lactate", "C2", "solid"),
            ("[glc_inflow]", 1.0, None, "tab:blue", "dashed"),
            ("[o2_inflow]", 1.0, None, "tab:orange", "dashed"),
            ("[lac_inflow]", 1.0, None, "tab:green", "dashed"),
        ],
    ),
    (
        "Metabolites hepatocytes",
        "concentration [mM]",
        None,
        [
            ("[glc]", 1.0, "glucose", "C0", "solid"),
            ("[o2]", 1.0, "oxygen", "C1", "solid"),
            ("[lac]", 1.0, "lactate", "C2", "solid"),
            ("[pyr]", 1.0, "pyruvate", "C3", "solid"),
        ],
    ),
    (
        "Energy ATP",
        "concentration [mM]",
        None,
        [
            ("[atp]", 1.0, "ATP", "C0", "solid"),
            ("[adp]", 1.0, "ADP", "C1", "solid"),
        ],
    ),
    (
        "Energy NADH",
        "concentration [mM]",
        None,
        [
            ("[nadh]", 1.0, "NADH", "C0", "solid"),
            ("[nad]", 1.0, "NAD", "C1", "solid"),
        ],
    ),
    (
        "ATP rates",
        "rate [mmole/min]",
        None,
        [
            ("GLC2PYR", 2.0, "ATP glycolysis", "C0", "solid"),
            ("OXPHOS", 3.0, "ATP oxphos", "C1", "solid"),
            ("ATPU", 1.0, "ATP usage", "C2", "solid"),
        ],
    ),
    (
        "Reactive oxygen species",
        "concentration [mM]",
        0.11,
        [("[ros]", 1.0, "ROS", "black", "solid")],
    ),
    ("Cell Death", "necrosis [-]", 1.1, [("necrosis", 1.0, "death", "black", "solid")]),
    (
        "ALT & AST",
        "concentration [mM]",
        5.0,
        [
            ("[alt_ext]", 1.0, "ALT plasma", "black", "dotted"),
            ("[ast_ext]", 1.0, "AST plasma", "black", "dashed"),
        ],
    ),
]


def _limits(values: list[np.ndarray], top: float | None) -> tuple[float, float]:
    """Get the limits of an axis of values with the margins of 5 %.

    The upper limit is `top` where it is given.
    """
    low = float(min(np.nanmin(v) for v in values))
    high = float(max(np.nanmax(v) for v in values))
    margin = 0.05 * (high - low) if high > low else 0.05 * max(abs(high), 1.0)
    return low - margin, high + margin if top is None else top


def plot_ischemia(
    s_pre: pd.DataFrame, s_is: pd.DataFrame, s_post: pd.DataFrame, data: TimecourseData
) -> None:
    """Plot the time course of the ischemia and reperfusion.

    The perfusion before the ischemia is shaded grey, the reperfusion red; the
    shades span the panels, whose y axes have the limits of their data.
    """
    s = pd.concat([s_pre, s_is, s_post])
    title = data.title
    chart = Chart(
        18 * 72,
        8 * 72,
        title=title,
        rows=2,
        columns=4,
        wspace=0.35,
        hspace=0.3,
        fonts={"title": 20, "title_weight": "bold", "label_weight": "bold"},
    )
    t_start = -data.t_perfusion_pre
    t_end = data.t_ischemia + data.t_perfusion_post
    for k, (panel_title, ylabel, top, curves) in enumerate(TIMECOURSE_PANELS):
        values = [factor * s[sid].to_numpy() for sid, factor, *_ in curves]
        low, high = _limits(values, top)
        ax = chart.plot(
            k // 4,
            k % 4,
            title=panel_title,
            x=ChartAxis(label="time [min]", min=t_start, max=t_end),
            y=ChartAxis(label=ylabel, min=low, max=high),
        )
        for start, end, color in [
            (t_start, 0.0, "darkgrey"),
            (data.t_ischemia, t_end, "tab:red"),
        ]:
            ax.area(
                [start, end], [low, low], [high, high], color=color, fill_opacity=0.2
            )
        for (_, _, label, color, line), y in zip(curves, values, strict=True):
            ax.curve(s.time, y, label=label, color=color, line=line, width=1.5)

    RESULTS_PATH.mkdir(parents=True, exist_ok=True)
    chart.save(RESULTS_PATH / f"{title}.svg")


def _edges(centers: np.ndarray) -> np.ndarray:
    """Get the edges of cells around their centers, matplotlib's `nearest` shading."""
    middles = 0.5 * (centers[1:] + centers[:-1])
    return np.concatenate(
        [
            [centers[0] - (middles[0] - centers[0])],
            middles,
            [centers[-1] + (centers[-1] - middles[-1])],
        ]
    )


def simulate_timecourses(r: simulation.CellModel, changes: dict[str, float]) -> None:
    """Simulate and plot a warm and a cold ischemia."""
    changes_37 = {
        **changes,
        "temperature": 37 + 273.15,
    }
    changes_4 = {
        **changes,
        "temperature": 4 + 273.15,
    }

    timecourse_simulations: list[TimecourseData] = [
        TimecourseData(
            title="Warm ischemia (37°C)",
            changes=changes_37,
            t_ischemia=3 * 60,
        ),
        TimecourseData(
            title="Cold ischemia (4°C)",
            changes=changes_4,
            t_ischemia=3 * 60,
        ),
        TimecourseData(
            title="Cold ischemia (4°C) long",
            changes=changes_4,
            t_ischemia=15 * 60,
        ),
    ]
    for data in timecourse_simulations:
        [s_pre, s_is, s_post] = simulate_ischemia(r=r, data=data)
        plot_ischemia(s_pre=s_pre, s_is=s_is, s_post=s_post, data=data)


def simulate_scans(
    r: simulation.CellModel,
    xid: str,
    yid: str,
    xtitle: str,
    ytitle: str,
    xvalues: np.ndarray,
    yvalues: np.ndarray,
    changes: dict[str, float],
) -> None:
    """Scan two of: duration of the ischemia, perfusion and temperature.

    The values at the end of the ischemia are plotted.

    Args:
        r: the perfusion model.
        xid: the scanned quantity on the x-axis, one of `ischemia_time`
            [min], `perfusion` [ml/min/ml] and `temperature` [°C].
        yid: the scanned quantity on the y-axis.
        xtitle: label of the x-axis.
        ytitle: label of the y-axis.
        xvalues: the values of `xid`.
        yvalues: the values of `yid`.
        changes: the changes of the model applied to every simulation.
    """
    # readouts at the end of the ischemia: title, selection, colormap
    readouts: list[tuple[str, str, str]] = [
        ("Glucose blood [mM]", "[glc_ext]", "RdBu"),
        ("Oxygen blood [mM]", "[o2_ext]", "RdBu"),
        ("Lactate blood [mM]", "[lac_ext]", "RdBu"),
        ("ATP [mM]", "[atp]", "RdBu"),
        ("ROS [mM]", "[ros]", "RdBu"),
        ("Cell death", "necrosis", "binary"),
        ("ALT blood [mM]", "[alt_ext]", "binary"),
        ("AST blood [mM]", "[ast_ext]", "binary"),
    ]
    sim_data: dict[str, np.ndarray] = {
        key: np.full(shape=(len(xvalues), len(yvalues)), fill_value=np.nan)
        for _, key, _ in readouts
    }

    for kx, xvalue in enumerate(xvalues):
        for ky, yvalue in enumerate(yvalues):
            console.print(f"{kx}: {xid}={xvalue}, {ky}: {yid}={yvalue}")

            # ischemia time
            t_duration = 180  # [min] (default ischemia)
            if xid == "ischemia_time":
                t_duration = xvalue
            if yid == "ischemia_time":
                t_duration = yvalue

            sim_changes = {
                **changes,
            }
            if xid == "perfusion":
                sim_changes["perfusion"] = xvalue
            if yid == "perfusion":
                sim_changes["perfusion"] = yvalue
            if xid == "temperature":
                sim_changes["temperature"] = xvalue + 273.15  # [K]
            if yid == "temperature":
                sim_changes["temperature"] = yvalue + 273.15  # [K]

            data = TimecourseData(
                title="",
                changes=sim_changes,
                t_ischemia=t_duration,
                t_perfusion_post=10,
            )
            [_, s_is, _] = simulate_ischemia(r, data)

            # process results
            for key, values in sim_data.items():
                values[kx, ky] = s_is[key].to_numpy()[-1]

    chart = Chart(
        18 * 72,
        8 * 72,
        rows=2,
        columns=4,
        wspace=0.35,
        hspace=0.3,
        fonts={"label_weight": "bold", "plot_title": 12, "title_weight": "bold"},
    )
    x_edges, y_edges = _edges(xvalues), _edges(yvalues)
    for k, (ax_title, key, cmap) in enumerate(readouts):
        ax = chart.plot(
            k // 4,
            k % 4,
            title=ax_title,
            x=ChartAxis(label=xtitle),
            y=ChartAxis(label=ytitle),
            legend=False,
        )
        values = np.transpose(sim_data[key])
        low, high = float(np.nanmin(values)), float(np.nanmax(values))
        ax.heatmap(
            None,
            None,
            values,
            x_edges=x_edges,
            y_edges=y_edges,
            scale=cmap,
            low=low,
            high=high,
        )
        ax.colorbar(cmap, low, high)
        # the default ischemia of 180 min, cold (4°C) and warm (37°C)
        for temperature, color in [(4, "tab:blue"), (37, "tab:red")]:
            ax.curve(
                [180],
                [temperature],
                line="none",
                marker="star",
                size=20,
                color=color,
                marker_edge="white",
                marker_edge_width=1,
            )

    RESULTS_PATH.mkdir(parents=True, exist_ok=True)
    chart.save(RESULTS_PATH / f"{xid}_{yid}.svg")


if __name__ == "__main__":
    r_perfusion = load_model()

    vol_point = 1.0  # [l]
    f_fluid = 0.3  # [dimensionless] fluid fraction
    f_solid = 1 - f_fluid  # [dimensionless] solid fraction

    changes = {
        # setting volumes
        "Vplasma": vol_point * f_fluid,  # [liter] fluid phase volume
        "Vcell": vol_point * f_solid,  # [liter] solid phase volume
        # concentrations of external concentrations in fluid phase
        "[glc_ext]": 5.0,  # [mM]
        "[lac_ext]": 1.0,  # [mM]
        "[o2_ext]": 1.2,  # [mM]
        "[alt_ext]": 0.0,  # [mM]
        "[ast_ext]": 0.0,  # [mM]
        "[glc]": 5.0,  # [mM]
        "[lac]": 1.0,  # [mM]
        "[o2]": 1.2,  # [mM]
        "[alt]": 1.0,  # [mM]
        "[ast]": 0.7,  # [mM]
        "[pyr]": 0.8,  # [mM]
        "[atp]": 3.0,  # [mM]
        "[adp]": 1.0,  # [mM]
        "[nadh]": 3.9,  # [mM]
        "[nad]": 0.1,  # [mM]
        "[ros]": 0.0,  # [mM]
    }

    simulate_timecourses(r_perfusion, changes)

    simulate_scans(
        r_perfusion,
        xid="ischemia_time",
        yid="temperature",
        xtitle="Ischemia time [min]",
        ytitle="Temperature [°C]",
        xvalues=np.linspace(1, 7 * 60, num=31),
        yvalues=np.linspace(1, 42, num=31),
        changes=changes,
    )
