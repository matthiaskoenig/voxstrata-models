"""Example of the coupling of the acetaminophen liver model with a tissue model.

The liver model is simulated in every point of a spatial (FEM) tissue model: the
volumes of the fluid, solid and fat phase and the CYP2E1 amount are set per point,
and the model returns the rates of change (sources and sinks) and the tangents for
the coupling.
"""

from sbmlsim.plot.chart import Chart, ChartAxis
from sbmlutils.console import console

from voxstrata_models.acetaminophen import MODEL_PATH
from voxstrata_models.common import simulation

# define which subset of variables is part of the readouts
SELECTIONS: list[str] = [
    # time
    "time",  # [min] model time
    "tsim",  # [min] simulation time (tracked via rate rule)
    # concentrations
    "[apap_ext]",  # [mmole/l] apap concentration in Vext (fluid phase)
    "[apap]",  # [mmole/l] apap concentration in Vli_nofat (solid phase)
    "[napqi]",  # [mmole/l] napqi concentration in Vli_nofat (solid phase)
    # amounts
    "apap_ext",  # [mmole] apap amount in Vext (fluid phase)
    "apap",  # [mmole] apap amount in Vli_nofat (solid phase)
    "napqi",  # [mmole] napqi amount in Vli_nofat (solid phase)
    # volumes
    "Vext",  # [l] plasma volume (fluid phase)
    "Vli_fat",  # [l] liver fat volume (fat phase)
    "Vli_nofat",  # [l] liver no fat volume (solid phase)
    "Vli",  # [l] total liver volume (solid + fat)
    # other readouts
    "necrosis",  # [dimensionless] necrosis of the cell in [0, 1]
    "CYP2E1",  # [dimensionless] amount of CYP2E1 protein in [0, 1]
    "f_fat",  # [dimensionless] fat fraction
    # rate of change (sources and sinks)
    "apap_ext'",  # [mmole/min] rate of change of amounts d apap_ext/dt
    "apap'",  # [mmole/min] rate of change of amounts d apap/dt
    "napqi'",  # [mmole/min] rate of change of amounts d napqi/dt
    # uec (unscaled elasticity coefficients), tangents
    # [mmole/min/mmole/l] = [l/min] change of rate with metabolites
    "uec(APAPIM, apap_ext)",
    # manual tangent (same as above, but via analytical solution)
    # [mmole/min/mmole/l] = [l/min] change of rate with metabolites
    "d_vapap_ext__d_apap_ext",
]


def point_changes(
    vol_point: float, f_fluid: float, f_fat: float, cyp2e1: float, apap_ext: float
) -> dict[str, float]:
    """Get the changes of the model for a point of the tissue model.

    The fluid phase of the point is the plasma `Vext`, the solid and fat phase are
    the liver `Vli = Vli_nofat + Vli_fat`.

    Args:
        vol_point: [liter] volume of the point (fluid + solid + fat phase).
        f_fluid: [dimensionless] fluid fraction.
        f_fat: [dimensionless] fat fraction.
        cyp2e1: [dimensionless] protein amount based on the position of the point
            between 0.0 (periportal) and 1.0 (pericentral).
        apap_ext: [mmole/liter] apap concentration in the fluid phase.

    Returns:
        The values of the model by id.
    """
    f_solid = 1 - f_fluid - f_fat  # [dimensionless] solid fraction
    return {
        # setting volumes
        "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
        "Vli_fat": vol_point * f_fat,  # [liter] fat phase volume
        "Vli_nofat": vol_point * f_solid,  # [liter] solid phase volume
        # protein amount based on position
        "CYP2E1": cyp2e1,  # [dimensionless]
        # concentration of apap in the local fluid phase
        "[apap_ext]": apap_ext,  # [mM] = [mmole/liter]
    }


def plot_timecourse(r: simulation.CellModel, changes: dict[str, float]) -> Chart:
    """Simulate and plot a full timecourse as reference output.

    The timecourse is simulated twice without reset, the second simulation
    continues from the state at the end of the first, which shows the difference
    between the `time` of a simulation and the simulation time `tsim`.

    Args:
        r: the cell model.
        changes: values of the model by id.

    Returns:
        The chart.
    """
    simulation.set_values(r, changes)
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

    # the colours of matplotlib's cycle, which runs on over both simulations
    colors = iter(f"C{k}" for k in range(10))
    color2 = iter(f"C{k}" for k in range(10))
    for s in [s1, s2]:
        for sid in ["[apap_ext]", "[apap]", "[napqi]"]:
            color = next(colors)
            ax1.curve(s["tsim"], s[sid], label=sid, color=color, width=1.5)
            ax3.curve(s["time"], s[sid], label=sid, color=color, width=1.5)
        ax2.curve(s["time"], s["tsim"], label="tsim", color=next(color2), width=1.5)

    return chart


if __name__ == "__main__":
    console.print(MODEL_PATH)
    # the tolerances for very small FEM volumes
    r = simulation.load_model(MODEL_PATH, SELECTIONS, 1e-14, 1e-14)

    # array of instances (copies of the state)
    r_vector = simulation.load_instances(r, n=10)
    console.print("r_vec selections:", r_vector[0].selections)

    # changes for a pericentral point of a FEM model
    changes = point_changes(
        vol_point=0.1, f_fluid=0.2, f_fat=0.0, cyp2e1=1.0, apap_ext=1.0
    )

    # simulate a timestep
    simulation.set_values(r, changes)
    time = 0.0  # [min]
    delta_time = 0.1  # [min]
    s = r.simulate(start=time, end=time + delta_time, steps=1)
    console.print(s)

    # labels in square brackets are not rich markup
    readouts = [
        # source and sink terms (rates)
        ("d apap_ext/dt", "apap_ext'", "[mmole/min]"),
        # concentrations (fluid phase)
        ("[apap_ext]", "[apap_ext]", "[mmole/l]"),
        # concentrations (solid phase)
        ("[napqi]", "[napqi]", "[mmole/l]"),
        ("[apap]", "[apap]", "[mmole/l]"),
        # tangents dv/dc = [mmole/min]/[mmole/liter], the manual tangent differs
        # from the elasticity, see `d_vapap_ext__d_apap_ext` in the model
        ("d_vapap_ext__d_apap_ext", "d_vapap_ext__d_apap_ext", "[l/min]"),
        ("uec", "uec(APAPIM, apap_ext)", "[l/min]"),
        # necrosis state
        ("necrosis", "necrosis", "[dimensionless]"),
    ]
    for label, key, unit in readouts:
        console.print(label, s[key].to_numpy(), unit, markup=False)

    # full timecourse as reference output
    plot_timecourse(r, changes).save(MODEL_PATH.parent / f"{MODEL_PATH.name}.svg")
