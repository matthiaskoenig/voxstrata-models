"""Example of the liver model as cell model of a porous media simulation.

Shows how the liver model is loaded, copied to many instances via its state,
changed for a point of the porous media (volumes, zonation) and simulated for a
time step, and which readouts (concentrations, rates of change, tangents) are
available.
"""

from pathlib import Path

from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.spt import MODEL_BASE_PATH, RESULTS_PATH


def load_liver(model_path: Path) -> simulation.CellModel:
    """Load the liver model on the engine core and set the selections.

    Args:
        model_path: path of the SBML model

    Returns:
        The cell model.
    """
    # define which subset of variables is part of the readouts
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
        "S",  # [mmole] S amount in Vli (solid phase)
        "P",  # [mmole] P amount in Vli (solid phase)
        # volumes
        "Vext",  # [l] plasma volume (fluid phase)
        "Vli",  # [l] liver volume (solid phase)
        # other readouts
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


def point_changes() -> dict[str, float]:
    """Get the changes for a point of the porous media simulation.

    Vext is the fluid phase of the point, Vli the solid phase.
    """
    # [liter] volume of FEM point (volume to simulate, i.e. fluid + solid phase)
    vol_point = 0.1
    f_fluid = 0.2  # [dimensionless] fluid fraction

    return {
        **simulation.point_volumes(vol_point, f_fluid),
        "[S_ext]": 1.0,  # [mM],
        # protein amount based on position
        # (varied with position of grid point between 0.0 periportal and 1.0
        # pericentral)
        "pattern": 0,  # [dimensionless] constant zonation pattern
        "position": 0.5,  # [dimensionless] midzonal point
        # necrosis settings
        "T_threshold": 5.0,  # mM
    }


def simulate_timestep(r: simulation.CellModel) -> None:
    """Simulate a single timestep and print the readouts.

    Args:
        r: the cell model with the changes applied
    """
    time = 0.0  # [min]
    delta_time = 0.1  # [min]
    s = r.simulate(start=time, end=time + delta_time, steps=1)
    console.print(s)

    # source and sink terms (rates)
    console.print("d S_ext/dt", s["S_ext'"].to_numpy(), "[mmole/min]")
    console.print("d P_ext/dt", s["P_ext'"].to_numpy(), "[mmole/min]")

    # concentrations (fluid phase)
    console.print("[S_ext]", s["[S_ext]"].to_numpy(), "[mmole/l]")
    console.print("[P_ext]", s["[P_ext]"].to_numpy(), "[mmole/l]")

    # concentrations (solid phase)
    console.print("[S]", s["[S]"].to_numpy(), "[mmole/l]")
    console.print("[P]", s["[P]"].to_numpy(), "[mmole/l]")
    console.print("[T]", s["[T]"].to_numpy(), "[mmole/l]")

    # necrosis state
    console.print("necrosis", s["necrosis"].to_numpy(), "[dimensionless]")


def plot_timecourses(r: simulation.CellModel, fig_path: Path) -> None:
    """Simulate two timecourses one after the other and plot them.

    The second timecourse continues from the state at the end of the first: the
    model time `time` starts again at 0, the simulation time `tsim` continues.

    Args:
        r: the cell model with the changes applied
        fig_path: path of the figure
    """
    tend = 10  # [min]
    s1 = r.simulate(start=0.0, end=tend, steps=10 * 60)
    s2 = r.simulate(start=0.0, end=tend, steps=10 * 60)

    chart = Chart(10 * 72, 5 * 72, columns=3, wspace=0.3)
    concentration = ChartAxis(label="concentration [mmole/l]")
    ax1 = chart.plot(0, 0, x=ChartAxis(label="tsim [min]"), y=concentration)
    ax2 = chart.plot(
        0, 1, x=ChartAxis(label="time [min]"), y=ChartAxis(label="tsim [min]")
    )
    ax3 = chart.plot(0, 2, x=ChartAxis(label="time [min]"), y=concentration)

    # the colours of matplotlib's cycle, which runs on over both timecourses
    colors = iter(f"C{k}" for k in range(10))
    for k, s in enumerate([s1, s2]):
        for key in ["[S_ext]", "[S]", "[P_ext]", "[P]", "[T]"]:
            color = next(colors)
            ax1.curve(s["tsim"], s[key], label=key, color=color, width=1.5)
            ax3.curve(s["time"], s[key], label=key, color=color, width=1.5)
        ax2.curve(s["time"], s["tsim"], label="tsim", color=f"C{k}", width=1.5)

    chart.save(fig_path)


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    model_path = MODEL_BASE_PATH / "spt_liver.xml"
    console.print(model_path)
    r = load_liver(model_path)
    console.print(f"seed of the draws of distrib: {r.seed}")

    # array of instances, copies of the model state
    r_vector = simulation.load_instances(r, n=10)
    console.print("r_vec selections:", r_vector[0].selections)

    # simulate timestep
    changes = point_changes()
    simulation.set_values(r, changes)
    simulate_timestep(r)

    # full timecourse as reference output; using tsim to track simulation time
    # this example shows the difference between the `time` variable and actual
    # simulation time
    simulation.set_values(r, changes)
    plot_timecourses(r, fig_path=RESULTS_PATH / "spt_liver_core.svg")
