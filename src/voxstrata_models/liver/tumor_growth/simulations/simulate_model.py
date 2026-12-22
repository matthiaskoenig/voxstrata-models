"""Simulate the tumor growth model.

The logistic growth of the tumor over 5 hours; the figure is written to
`RESULTS_PATH`.
"""

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.liver.tumor_growth import MODEL_PATH, RESULTS_PATH


def simulate_tumor_growth() -> pd.DataFrame:
    """Simulate the tumor growth over 5 hours.

    Returns:
        The time course of the species, parameters and reactions.
    """
    console.rule("load model", style="white")
    # the tolerances for the concentrations in the order of 1e-8 mM
    r = simulation.load_model(
        MODEL_PATH, absolute_tolerance=1e-18, relative_tolerance=1e-10
    )
    r.reset()
    console.print(r.selections)
    console.rule("run simulation", style="white")

    # set parameters
    r.set_values({"cft_Vmax": 0.06})  # [1/min]
    r.set_values({"cft_max": 9.8e-7})  # [mmole/l]

    df = r.simulate(start=0, end=5 * 60, steps=200)  # [min]: 5 [hr]
    console.print(df)

    console.rule("readout values", style="white")
    for key in ["time", "[cft]", "CFT_PRODUCTION"]:
        console.print(f"{key}: {r.value(key)}")

    return df


def plot_tumor_growth(df: pd.DataFrame) -> None:
    """Plot the tumor and its growth and save the figure."""
    console.rule("visualization", style="white")
    chart = Chart(7 * 72, 10 * 72, title="Tumor growth model", rows=2)
    time_hr = df["time"] / 60  # [hr]
    time = ChartAxis(label="time [hr]")

    ax1 = chart.plot(0, 0, x=time, y=ChartAxis(label="CFT [nmol/l]"), legend=False)
    ax1.curve(time_hr, df["[cft]"] * 1e6, color="C0", width=1.5)  # [nmole/l]

    ax2 = chart.plot(
        1, 0, x=time, y=ChartAxis(label="CFT production [nmol/min]"), legend=False
    )
    ax2.curve(time_hr, df["CFT_PRODUCTION"] * 1e6, color="C0", width=1.5)

    RESULTS_PATH.mkdir(parents=True, exist_ok=True)
    chart.save(RESULTS_PATH / "tumor_growth_equation.svg")


if __name__ == "__main__":
    plot_tumor_growth(simulate_tumor_growth())
