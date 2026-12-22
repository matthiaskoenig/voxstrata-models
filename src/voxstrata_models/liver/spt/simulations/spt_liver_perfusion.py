"""Simulations of the perfused liver model: timecourses and a scan of perfusion and inflow.

The timecourses and the scan are charts of sbmlsim, the scan as heat maps with
their contour lines and labels.
"""

import math

import numpy as np
import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis, ChartPlot
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.liver.spt import MODEL_BASE_PATH, RESULTS_PATH


def simulate_timecourse(
    r: simulation.CellModel,
    changes: dict[str, float],
    steps: int = 1000,
    tend: float = 60 * 12,  # [min]
) -> pd.DataFrame:
    """Simulate the perfusion model.

    Args:
        r: the perfusion model
        changes: changes of the model
        steps: number of steps
        tend: end time [min]

    Returns:
        The timecourse.
    """
    r.reset(changes)
    return r.simulate(start=0, end=tend, steps=steps)


def plot_timecourse(s: pd.DataFrame, title: str) -> None:
    """Plot a single timecourse.

    Args:
        s: timecourse of the perfusion model
        title: title and name of the figure
    """
    chart = Chart(
        12 * 72,
        8 * 72,
        title=title,
        rows=2,
        columns=3,
        wspace=0.35,
        hspace=0.35,
        fonts={"title": 20, "title_weight": "bold", "label_weight": "bold"},
    )
    names = {
        "S": "substrate",
        "P": "product",
        "T": "toxic product",
    }
    time_hr = s.time / 60  # [min] -> [hr]
    time = ChartAxis(label="time [hr]")
    no_time = ChartAxis(label_visible=False)

    # plasma
    for column, sid in enumerate(["S", "P"]):
        ax = chart.plot(
            0,
            column,
            title="plasma / fluid",
            x=no_time,
            y=ChartAxis(label=f"{names[sid]} (extern) [mM]"),
        )
        ax.curve(
            time_hr,
            s[f"[{sid}_inflow]"],
            label=f"{sid} (periportal)",
            color="tab:blue",
            line="dashed",
            width=1.5,
        )
        ax.curve(time_hr, s[f"[{sid}_ext]"], label=sid, color="black", width=1.5)

    # necrosis
    ax = chart.plot(
        0,
        2,
        title="cell death",
        x=no_time,
        y=ChartAxis(label="necrosis (0 alive, 1 dead)"),
    )
    ax.curve(time_hr, s["necrosis"], label="death", color="black", width=1.5)

    # liver
    for column, sid in enumerate(["S", "P", "T"]):
        ax = chart.plot(
            1,
            column,
            title="liver tissue / solid",
            x=time,
            y=ChartAxis(label=f"{names[sid]} [mM]"),
        )
        ax.curve(time_hr, s[f"[{sid}]"], label=sid, color="black", width=1.5)

    chart.save(RESULTS_PATH / "spt_timecourse.svg")


def simulate_scans(
    r: simulation.CellModel,
    dim1_id: str,
    dim1_data: np.ndarray,
    dim2_id: str,
    dim2_data: np.ndarray,
    changes: dict[str, float],
    tend: float,
    steps: int,
) -> dict[str, np.ndarray]:
    """Simulate a 2 dimensional scan.

    Args:
        r: the perfusion model
        dim1_id: id of the first dimension
        dim1_data: values of the first dimension
        dim2_id: id of the second dimension
        dim2_data: values of the second dimension
        changes: changes of every simulation
        tend: end time [min]
        steps: number of steps

    Returns:
        The values of the readouts at the end time, the first dimension along
        axis 0.
    """
    sids = [
        "[S_inflow]",
        "[S_ext]",
        "[S]",
        "[P_inflow]",
        "[P_ext]",
        "[P]",
        "[T]",
        "necrosis",
    ]
    num_dim1 = len(dim1_data)
    num_dim2 = len(dim2_data)
    data = {sid: np.zeros(shape=(num_dim1, num_dim2)) for sid in sids}

    for k1, v1 in enumerate(dim1_data):
        for k2, v2 in enumerate(dim2_data):
            changes_sim = {
                **changes,
                dim1_id: v1,
                dim2_id: v2,
            }
            s = simulate_timecourse(
                r,
                changes=changes_sim,
                steps=steps,
                tend=tend,
            )

            # process results (readout last value)
            for sid in sids:
                data[sid][k1, k2] = s[sid].to_numpy()[-1]

    console.print("finished scan")
    return data


#: the steps of matplotlib's `MaxNLocator`, which places the levels of contours,
#: a tenth of them below and 15 above (its `_staircase`)
_STEPS = np.array([1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10])
NICE_STEPS = np.concatenate([0.1 * _STEPS[:-1], _STEPS, [10 * _STEPS[1]]])


def contour_levels(d: np.ndarray, n: int) -> list[float]:
    """Get the levels of matplotlib's `contour(..., levels=n)` of the values.

    The ticks of `MaxNLocator(n + 1)` from the smallest to the largest value (the
    first step of its steps which is at least the range per bin, the ticks from a
    multiple of it at or below the smallest value to one at or above the
    largest); the value of values which are all equal.

    Args:
        d: the values.
        n: the number of levels matplotlib takes.
    """
    zmin, zmax = float(np.nanmin(d)), float(np.nanmax(d))
    if zmax > zmin:
        nbins = n + 1
        scale = 10 ** math.floor(math.log10((zmax - zmin) / nbins))
        steps = NICE_STEPS * scale
        step = float(steps[np.nonzero(steps >= (zmax - zmin) / nbins)[0][0]])
        best_min = (zmin // step) * step

        def edge(x: float, below: bool) -> int:
            """The multiples of the step at or below (above) x, with a tolerance."""
            k, rest = divmod(x, step)
            if below:
                return int(k + 1) if abs(rest / step - 1) < 1e-10 else int(k)
            return int(k) if abs(rest / step) < 1e-10 else int(k + 1)

        low = edge(zmin - best_min, below=True)
        high = edge(zmax - best_min, below=False)
        return [float(v) for v in np.arange(low, high + 1) * step + best_min]
    return [zmin]


def plot_scans(
    data: dict[str, np.ndarray],
    x_id: str,
    x_data: np.ndarray,
    y_id: str,
    y_data: np.ndarray,
    title: str,
) -> None:
    """Plot a 2D scan.

    Every readout as a heat map with its contour lines, labelled by their levels.

    Args:
        data: values of the readouts of the scan
        x_id: id of the first dimension of the scan
        x_data: values of the first dimension
        y_id: id of the second dimension of the scan
        y_data: values of the second dimension
        title: title of the figure
    """
    chart = Chart(
        16 * 72,
        8 * 72,
        title=title,
        rows=2,
        columns=4,
        wspace=0.35,
        hspace=0.35,
        fonts={
            "title": 20,
            "title_weight": "bold",
            "plot_title": 12,
            "plot_title_weight": "bold",
            "label": 10,
            "label_weight": "bold",
            "tick": 10,
        },
    )

    names = {
        "S": "substrate",
        "P": "product",
        "T": "toxic product",
    }

    def edges(values: np.ndarray) -> np.ndarray:
        """The edges of the cells around the values, matplotlib's `nearest`."""
        middles = (values[1:] + values[:-1]) / 2
        return np.concatenate(
            [
                [values[0] - (middles[0] - values[0])],
                middles,
                [values[-1] + (values[-1] - middles[-1])],
            ]
        )

    def heatmap_with_contours(
        row: int, column: int, title: str, d: np.ndarray, cmap: str, levels: int = 5
    ) -> ChartPlot:
        """Plot heatmap with contours."""
        # the axes span the cells, as matplotlib's `pcolormesh`
        x_edges, y_edges = edges(x_data), edges(y_data)
        plot = chart.plot(
            row,
            column,
            title=title,
            x=ChartAxis(label=x_id, min=x_edges[0], max=x_edges[-1]),
            y=ChartAxis(label=y_id, min=y_edges[0], max=y_edges[-1]),
            legend=False,
        )
        # values which are all equal take the lowest colour, as by matplotlib
        low = float(np.nanmin(d))
        high = max(float(np.nanmax(d)), low + 1.0) if np.ptp(d) == 0 else None
        plot.heatmap(
            None,
            None,
            d,
            x_edges=x_edges,
            y_edges=y_edges,
            scale=cmap,
            low=low,
            high=high,
        )
        plot.contour(
            x_data,
            y_data,
            d,
            levels=contour_levels(d, levels),
            labels=True,
            label_size=10,
            color="k",
            opacity=0.7,
        )
        return plot

    # plasma
    for column, sid in enumerate(["S", "P"]):
        d = np.transpose(data[f"[{sid}_ext]"])
        heatmap_with_contours(0, column, f"{names[sid]} plasma / fluid", d, "Greens")

    for row, sid in enumerate(["S", "P"]):
        d = np.transpose(data[f"[{sid}_inflow]"])
        heatmap_with_contours(row, 3, f"{names[sid]} inflow boundary", d, "Greens")

    # necrosis
    d = np.transpose(data["necrosis"])
    heatmap_with_contours(0, 2, "necrosis (0 alive, 1 dead)", d, "binary", levels=0)

    # liver
    for column, sid in enumerate(["S", "P", "T"]):
        d = np.transpose(data[f"[{sid}]"])
        cmap = "Oranges" if sid == "T" else "Blues"
        heatmap_with_contours(1, column, f"{names[sid]} liver tissue / solid", d, cmap)

    chart.save(RESULTS_PATH / "spt_liver_perfusion.svg")


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)
    r_perfusion = simulation.load_model(MODEL_BASE_PATH / "spt_liver_perfusion.xml")
    console.print(f"seed of the draws of distrib: {r_perfusion.seed}")

    changes = {
        "TDETOX_Vmax": 0.001,  # [mmole/min/l],
    }
    tend = 60 * 8  # [min]

    # Systematic analysis of the perfusion and inflow substrate concentration
    changes_baseline = {
        **changes,
        # [mM] (concentration boundary condition for lobulus)
        "[S_inflow]": 4,
        # [ml/min/ml(tissue)] (pressure boundary conditions for lobulus)
        "perfusion": 0.5,
    }
    changes_1 = {
        **changes,
        "[S_inflow]": 1.0,  # [mM]
        "perfusion": 0.5,  # [ml/min/ml(tissue)]
    }

    # single timecourse
    for changes_tc in [changes_baseline, changes_1]:
        s = simulate_timecourse(
            r=r_perfusion, changes=changes_tc, steps=1000, tend=tend
        )
        plot_timecourse(s, title="SPT_test_simulations")

    # scan
    dim1_id = "perfusion"
    dim1_data = np.linspace(0, 1.1, num=21)  # [ml/min/ml],
    dim2_id = "[S_inflow]"
    dim2_data = np.linspace(0, 5, num=21)  # [mM]

    s_scan: dict[str, np.ndarray] = simulate_scans(
        r=r_perfusion,
        dim1_id=dim1_id,
        dim1_data=dim1_data,
        dim2_id=dim2_id,
        dim2_data=dim2_data,
        changes=changes,
        steps=10,
        tend=tend,
    )

    # plot can have other axis as the scan
    plot_scans(
        data=s_scan,
        x_id=dim1_id,
        x_data=dim1_data,
        y_id=dim2_id,
        y_data=dim2_data,
        title="SPT_scans",
    )
