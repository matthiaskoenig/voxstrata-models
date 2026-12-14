"""Zonation patterns of the protein of the liver model depending on the position."""

from pathlib import Path

import numpy as np
import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.spt import MODEL_BASE_PATH, RESULTS_PATH
from voxstrata_models.spt.models import zonation
from voxstrata_models.spt.simulations import plots

pattern_colors = {
    0: "darkgrey",
    1: "tab:blue",
    2: "tab:purple",
    3: "tab:red",
    4: "tab:orange",
    5: "tab:green",
    6: "tab:brown",
}


def load_liver(
    model_path: Path, seed: int = simulation.DRAW_SEED
) -> simulation.CellModel:
    """Load the liver model on the engine core and set the selections.

    Args:
        model_path: path of the SBML model
        seed: the seed of the random pattern (5), drawn when the model is reset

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
        "pattern",  # [dimensionless]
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
    return simulation.load_model(model_path, selections, seed=seed)


def default_changes() -> dict[str, float]:
    """Get the default changes of the model: the volumes of a point."""
    # [liter] volume of FEM point (volume to simulate, i.e. fluid + solid phase)
    vol_point = 0.1
    f_fluid = 0.2  # [dimensionless] fluid fraction
    f_solid = 1 - f_fluid  # [dimensionless] solid fraction

    return {
        # setting volumes
        "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
        "Vli": vol_point * f_solid,  # [liter] solid phase volume
        # Necrosis settings
        "T_threshold": 5.0,  # mM
    }


def run_patterns(
    r: simulation.CellModel,
    changes: dict[str, float],
    patterns: dict[int, str],
    positions: np.ndarray,
) -> pd.DataFrame:
    """Scan the zonation patterns over the positions.

    Args:
        r: the liver model
        changes: changes of every simulation
        patterns: the patterns with their names
        positions: positions between periportal (0) and perivenous (1)

    Returns:
        The protein of the patterns (columns) at the positions (rows).
    """
    results: dict[str, list[float] | np.ndarray] = {"position": positions}
    for k_pattern, pattern in patterns.items():
        proteins = []
        for pos in positions:
            sim_changes = {
                **changes,
                "pattern": k_pattern,
                "position": pos,
            }
            r.reset(sim_changes)

            df = r.simulate(start=0.0, end=1.0, steps=2)
            proteins.append(df.protein.to_numpy()[-1])

        results[f"{pattern} ({k_pattern})"] = proteins

    return pd.DataFrame(results)


def plot_patterns(data: pd.DataFrame, fig_path: Path) -> None:
    """Plot the zonation patterns with the measured CYP2E1 profile.

    The measured profile of the mouse liver, which pattern 6 is fitted to, is
    drawn as rings (see `data/README.md`).

    Args:
        data: protein of the patterns at the positions
        fig_path: path of the figure
    """
    # the legend right of the panel, so that it covers no curve
    chart = Chart(
        7 * 72,
        7 * 72,
        fonts={**plots.FONTS, "label_weight": "bold"},
        legend_position="outside",
    )
    ticks = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]
    ax = chart.plot(
        x=ChartAxis(
            label="position p [-]",
            min=0,
            max=1,
            ticks=ticks,
            tick_labels=["PP", "0.2", "0.4", "0.6", "0.8", "PV"],
        ),
        y=ChartAxis(label="protein [-]"),
    )
    for kcol, col in enumerate(data.columns):
        if col == "position":
            continue
        ax.curve(
            data.position.to_numpy(),
            data[col].to_numpy(),
            marker="circle",
            label=col[:-4],
            marker_edge="black",
            color=pattern_colors[kcol - 1],
            width=1.5,
        )

    positions, values = zonation.load_cyp2e1()
    ax.curve(
        positions,
        values,
        line="none",
        marker="circle",
        size=10,
        marker_fill="none",
        marker_edge="black",
        color="black",
        label="CYP2E1 measured",
    )
    chart.save(fig_path)


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    changes: dict[str, float] = default_changes()

    patterns = {
        0: "0: constant",
        1: "1: linear increase",
        2: "2: sharp perivenous",
        3: "3: linear decrease",
        4: "4: sharp periportal",
        5: "5: random",
        6: "6: CYP2E1 mouse",
    }
    positions = np.linspace(0, 1, num=40)

    # model spt_liver
    r = load_liver(MODEL_BASE_PATH / "spt_liver.xml", seed=42)
    console.print(f"seed of the random pattern (5): {r.seed}")

    df = run_patterns(r=r, changes=changes, patterns=patterns, positions=positions)
    console.print(df)

    plot_patterns(data=df, fig_path=RESULTS_PATH / "spt_liver_zonation_patterns.svg")
