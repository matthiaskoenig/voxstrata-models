"""Dose scans of the substrate S with the whole-body model (oral and iv)."""

from pathlib import Path

import numpy as np
import pandas as pd
from sbmlsim.engine import import_core
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.deprecated.spt import MODEL_SPT_PATH, RESULTS_PATH
from voxstrata_models.deprecated.spt.simulations import plots


def load_model(model_path: Path) -> simulation.CellModel:
    """Load the model on the engine core and set the selections.

    Args:
        model_path: path of the SBML model

    Returns:
        The model.
    """
    # define subset of variables as selections
    selections = [
        # time
        "time",  # [min] model time
        "LI__tsim",  # [min] simulation time (tracked via rate rule)
        # concentrations
        "[Cve_S]",  # [mmole/l] substrate concentration in Vext (fluid phase)
        "[LI__S]",  # [mmole/l] substrate concentration in Vli_nofat (solid phase)
        "[Cve_P]",  # [mmole/l] product concentration in Vext (fluid phase)
        "[LI__P]",  # [mmole/l] product concentration in Vli_nofat (solid phase)
        "[LI__T]",  # [mmole/l] toxic concentration in Vli_nofat (solid phase)
        # other readouts
        "LI__T_threshold",  # [dimensionless]
        "LI__necrosis",  # [dimensionless] boolean flat to set cell necrosis in {0, 1}
        "LI__protein",  # [dimensionless] amount of protein catalyzing reaction
        "GU__absorption",
        "Aurine_P",
    ]
    return simulation.load_model(model_path, selections)


def default_changes() -> dict[str, float]:
    """Get the default changes of the model."""
    return {
        # flags
        "LI__f_metabolism": 1,  # [dimensionless]
        # protein amount based on position
        "LI__pattern": 0,  # [dimensionless] constant zonation pattern
        "LI__position": 0.5,  # [dimensionless] midzonal point
    }


def run_1d_scan(
    r: simulation.CellModel, changes: dict[str, float], parameter: str
) -> list[pd.DataFrame]:
    """Scan the dose of the substrate.

    Args:
        r: the whole-body model
        changes: changes of every simulation
        parameter: the dose parameter which is scanned in [mg]

    Returns:
        The timecourses of the doses.
    """
    results: list[pd.DataFrame] = []
    doses = 3000 * np.linspace(0, 1, num=11)  # [mg]
    for dose in doses:
        sim_changes = {
            **changes,
            parameter: dose,
        }
        console.print(sim_changes)

        r.reset(sim_changes)

        tend = 10 * 60  # [min]
        results.append(r.simulate(start=0.0, end=tend, steps=1000))

    return results


def plot_scan(
    results: list[pd.DataFrame], fig_path: Path, title: str | None = None
) -> None:
    """Plot the 1D scan.

    Args:
        results: timecourses of the scan
        fig_path: path of the figure
        title: title of the figure
    """
    if not title:
        title = "SPT model, dose dependency substrate (extern)"

    chart = Chart(
        20 * 72,
        10 * 72,
        title=title,
        rows=2,
        columns=4,
        wspace=0.3,
        hspace=0.1,
        fonts={**plots.FONTS, "label_weight": "bold"},
    )
    keys = [
        "[Cve_S]",
        "[LI__S]",
        "[LI__T]",
        "GU__absorption",
        "[Cve_P]",
        "[LI__P]",
        "LI__necrosis",
        "Aurine_P",
    ]
    names = [
        "Substrate (plasma)",
        "Substrate (liver)",
        "Toxic compound (liver)",
        "Absorption",
        "Product (plasma)",
        "Product (liver)",
        "Necrosis (0=no, 1=yes)",
        "P urine",
    ]
    units = ["mM", "mM", "mM", "mmole/min", "mM", "mM", "-", "mmole"]
    colors = import_core().color_scale(
        "coolwarm", 0.0, 1.0, np.linspace(0, 1, len(results)).tolist()
    )

    for k_info, key in enumerate(keys):
        ax = chart.plot(
            k_info // 4,
            k_info % 4,
            x=ChartAxis(label="time [min]" if k_info >= 4 else None),
            y=ChartAxis(label=f"{names[k_info]} [{units[k_info]}]"),
            legend=False,
        )
        for s, color in zip(results, colors, strict=True):
            ax.curve(s["time"], s[key], color=color, width=1.5)

    chart.save(fig_path)


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    changes: dict[str, float] = default_changes()
    console.print(changes)

    r = load_model(MODEL_SPT_PATH)
    for parameter in ["PODOSE_S", "IVDOSE_S"]:
        fig_path = RESULTS_PATH / f"spt_body_substrate_scan_{parameter}.svg"
        results = run_1d_scan(r=r, changes=changes, parameter=parameter)
        plot_scan(results=results, fig_path=fig_path, title=f"{parameter} scan")
        console.print("-" * 80)
