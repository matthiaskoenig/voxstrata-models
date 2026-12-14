"""Simulations of the simple tumor model: tumor growth factor and sorafenib."""

from pathlib import Path

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.spt import MODEL_BASE_PATH, RESULTS_PATH


def load_tumor_model() -> simulation.CellModel:
    """Load the tumor model and set the selections.

    Returns:
        The cell model.
    """
    model_path: Path = MODEL_BASE_PATH / "spt_liver_tumor.xml"
    selections = [
        # time
        "time",  # [min] model time
        "tsim",  # [min] simulation time (tracked via rate rule)
        # concentrations
        "[sor_ext]",  # [mmole/l] sorafenib in Vext (fluid phase)
        "[tfg_ext]",  # [mmole/l] tumor growth factor in Vext (fluid phase)
        "Vext",  # [l] plasma volume (fluid phase)
        "Vli",  # [l] total liver volume (solid + fat)
        # other readouts
        "tumor_init",  # [dimensionless] initial tumor state {0, 1}
        "tumor",  # [dimensionless] boolean flag for tumor state {0, 1}
        "TFGSEC",  # [mmole/min] secretion of TFG
    ]
    return simulation.load_model(model_path, selections)


def plot_timecourses(simulations: dict[str, pd.DataFrame], fig_path: Path) -> None:
    """Plot the timecourses of the tumor growth factor and the tumor state.

    Args:
        simulations: timecourses of the simulations
        fig_path: path of the figure
    """
    chart = Chart(15 * 72, 5 * 72, columns=3, wspace=0.3)
    time = ChartAxis(label="time [min]")
    panels = [
        ("tumor growth factor [mmole/l]", "[tfg_ext]"),
        ("tumor [-]", "tumor"),
        ("TFG secretion [mmole/min]", "TFGSEC"),
    ]
    for column, (label, sid) in enumerate(panels):
        ax = chart.plot(0, column, x=time, y=ChartAxis(label=label))
        for k, (key, s) in enumerate(simulations.items()):
            ax.curve(s["time"], s[sid], label=key, color=f"C{k}", width=1.5)

    chart.save(fig_path)


def simulate_model(r: simulation.CellModel, changes: dict[str, float]) -> pd.DataFrame:
    """Simulate the tumor model for 10 min.

    Args:
        r: the tumor model
        changes: changes of the model

    Returns:
        The timecourse.
    """
    tend = 10  # [min]

    # setting all the changes
    r.reset(changes)
    return r.simulate(start=0.0, end=tend, steps=10)


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    # volumes based on FEM point
    # Vext is fluid phase of the point, Vli the solid phase
    # [liter] volume of FEM point (volume to simulate, i.e. fluid + solid phase)
    vol_point = 0.1
    f_fluid = 0.2  # [dimensionless] fluid fraction
    f_solid = 1 - f_fluid  # [dimensionless] solid fraction
    default_changes = {
        # volumes
        "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
        "Vli": vol_point * f_solid,  # [liter] solid phase volume
        # initial concentrations
        "[sor_ext]": 0.0,  # [mM],
        "[tfg_ext]": 0.0,  # [mM],
        # tumor state
        "tumor_init": 0.0,  # no tumor
        # secretion rate growth factor (increase if growth too slow, decrease if
        # tumor growth too fast)
        "TFGSEC_k": 1.0,
    }

    # load model
    r = load_tumor_model()
    simulations: dict[str, pd.DataFrame] = {}

    # no tumor
    simulations["no_tumor"] = simulate_model(
        r,
        changes={
            **default_changes,
            "tumor_init": 0.0,
        },
    )
    simulations["no_tumor_tfg"] = simulate_model(
        r,
        changes={
            **default_changes,
            "tumor_init": 0.0,
            "[tfg_ext]": 1.0,
        },
    )
    simulations["tumor_sorafenib"] = simulate_model(
        r,
        changes={
            **default_changes,
            "tumor_init": 1.0,
            "[sor_ext]": 1.0,
        },
    )
    simulations["no_tumor_tfg_sorafenib"] = simulate_model(
        r,
        changes={
            **default_changes,
            "tumor_init": 0.0,
            "[tfg_ext]": 1.0,
            "[sor_ext]": 1.0,
        },
    )

    for key, s in simulations.items():
        console.rule(key, align="left", style="white")
        console.print(s)

    plot_timecourses(simulations, fig_path=RESULTS_PATH / "spt_liver_tumor.svg")
