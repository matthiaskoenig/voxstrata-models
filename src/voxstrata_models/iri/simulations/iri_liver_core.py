"""Example of the coupling of the IRI liver model to a porous media model.

A point of the porous media (e.g., of FEBio) is simulated with the liver model:
the fluid phase is the plasma compartment `Vext`, the solid phase the liver
compartment `Vli`. The example shows which changes are applied to the model and
which readouts are exchanged, i.e., the concentrations, the rates of change
and the derivatives of the transport rates. The time course is written next to
the model as TSV and PNG.
"""

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.iri import MODEL_LIVER_PATH

# define which subset of variables is part of the readouts
selections: list[str] = [
    # time
    "time",  # [min] model time
    "tsim",  # [min] simulation time (tracked via rate rule)
    # concentrations
    "[glc_ext]",  # [mmole/l] glc concentration in Vext (fluid phase)
    "[o2_ext]",  # [mmole/l]
    "[lac_ext]",  # [mmole/l]
    "[alt_ext]",  # [mmole/l]
    "[ast_ext]",  # [mmole/l]
    "[glc]",  # [mmole/l] glc concentration in Vli (solid phase)
    "[o2]",  # [mmole/l]
    "[lac]",  # [mmole/l]
    "[pyr]",  # [mmole/l]
    "[atp]",  # [mmole/l]
    "[adp]",  # [mmole/l]
    "[nadh]",  # [mmole/l]
    "[nad]",  # [mmole/l]
    "[ros]",  # [mmole/l]
    "[alt]",  # [mmole/l]
    "[ast]",  # [mmole/l]
    # reaction rates
    "GLC2PYR",  # [mmole/min] ATP glycolysis
    "OXPHOS",  # [mmole/min] ATP oxphos
    "ATPU",  # [mmole/min] ATP usage
    # volumes
    "Vext",  # [l] plasma volume (fluid phase)
    "Vli",  # [l] total liver volume (solid + fat)
    # other readouts
    "temperature",  # [Kelvin]
    "necrosis",  # [dimensionless] necrosis of the cell in [0, 1]
    # rate of change (sources and sinks)
    "glc_ext'",  # [mmole/min] rate of change of amounts d glc_ext/dt
    "o2_ext'",  # [mmole/min]
    "lac_ext'",  # [mmole/min]
    "alt_ext'",  # [mmole/min]
    "ast_ext'",  # [mmole/min]
    "glc'",  # [mmole/min]
    "o2'",  # [mmole/min]
    "lac'",  # [mmole/min]
    "pyr'",  # [mmole/min]
    "atp'",  # [mmole/min]
    "adp'",  # [mmole/min]
    "nadh'",  # [mmole/min]
    "nad'",  # [mmole/min]
    "ros'",  # [mmole/min]
    # uec (unscaled elasticity coefficients), tangents
    "uec(GLCIM, glc_ext)",  # [mmole/min/mmole/l] = [l/min] change of rate
    "uec(O2IM, o2_ext)",  # [mmole/min/mmole/l]
    "uec(LACEX, lac_ext)",  # [mmole/min/mmole/l]
]


def point_changes(vol_point: float, f_fluid: float) -> dict[str, float]:
    """Get the changes of the model for a point of the porous media.

    Args:
        vol_point: volume of the point [l], i.e., of the fluid, solid and fat
            phase.
        f_fluid: fluid fraction of the point [dimensionless].

    Returns:
        The volumes, initial concentrations and temperature of the model.
    """
    return {
        **simulation.point_volumes(vol_point, f_fluid),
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
        # set temperature
        "temperature": 37 + 273.15,  # [Kelvin] warm simulation
        # "temperature": 4 + 273.15,  # [Kelvin] cold simulation
    }


def simulate_point(changes: dict[str, float], tend: float = 300) -> pd.DataFrame:
    """Simulate the liver model of a point of the porous media.

    Args:
        changes: the changes of the model.
        tend: end time of the simulation [min].

    Returns:
        The time course of the selections.
    """
    r = simulation.load_model(MODEL_LIVER_PATH, selections)
    # The `time` of a simulation starts at 0 with every call of `simulate`, the
    # simulation time `tsim` continues.
    simulation.set_values(r, changes)

    return r.simulate(start=0.0, end=tend, steps=500)


def plot_point(df: pd.DataFrame) -> None:
    """Plot the concentrations of the time course and save the figure."""
    chart = Chart(10 * 72, 5 * 72, columns=2, wspace=0.3)
    time = ChartAxis(label="time [min]")
    concentration = ChartAxis(label="concentration [mmole/l]")
    ax1 = chart.plot(0, 0, x=time, y=concentration)
    ax2 = chart.plot(0, 1, x=time, y=concentration)

    for k, key in enumerate(["glc", "lac", "o2"]):
        color = f"C{k}"
        ax1.curve(
            df["time"], df[f"[{key}_ext]"], label=f"[{key}_ext]", color=color, width=1.5
        )
        ax2.curve(df["time"], df[f"[{key}]"], label=f"[{key}]", color=color, width=1.5)

    for k, key in enumerate(["atp", "adp", "nadh", "nad", "ros"], start=3):
        ax2.curve(
            df["time"], df[f"[{key}]"], label=f"[{key}]", color=f"C{k}", width=1.5
        )

    chart.save(MODEL_LIVER_PATH.with_suffix(".svg"))


if __name__ == "__main__":
    console.print(MODEL_LIVER_PATH)
    console.print(selections)

    # Volume of the point of the porous media: the fluid phase is `Vext`, the
    # solid phase (cells and fat) is `Vli`; e.g., 1.0302e-12 [l] for a point of
    # a FEM mesh.
    df = simulate_point(point_changes(vol_point=1.0, f_fluid=0.3))
    df.to_csv(MODEL_LIVER_PATH.with_suffix(".tsv"), sep="\t", index=False)
    plot_point(df)
