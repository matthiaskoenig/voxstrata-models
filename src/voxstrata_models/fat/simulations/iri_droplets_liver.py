"""Example of the porous media coupling of the droplet ischemia-reperfusion model.

The model is integrated step by step with the stepper of the engine core, as the
coupling with the finite element model (FEBio) does, and the readouts are
collected after every step. The simulation time `tsim` is tracked by a rate rule
in the model, which shows the difference between the `time` of the steps and the
simulation time. The readouts are written as TSV and plotted.

Every step starts the integrator again from the state the step before ended in,
as a step of a tissue simulation which changes the state between the steps, at
the relative tolerance of a point (`POINT_RELATIVE_TOLERANCE`, the default of a
cell model), where the steps agree with a single
simulation within the tolerance of the integrator.
"""

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.common import simulation
from voxstrata_models.fat import MODEL_PATH_DROPLETS_IRI_LIVER, RESULTS_PATH

# readouts of the model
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
    "[ffa_ext]",  # [mmole/l]
    "[vldl_ext]",  # [mmole/l]
    "[ins_ext]",  # [mmole/l]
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
    "[acoa]",  # [mmole/l]
    "[dg]",  # [mmole/l]
    "[ffa]",  # [mmole/l]
    "[tg]",  # [mmole/l]
    "[tg1]",  # [mmole/l]
    "[tg2]",  # [mmole/l]
    "[tg3]",  # [mmole/l]
    "[tg4]",  # [mmole/l]
    "[tgd]",  # [mmole/l]
    # reaction rates
    "GLC2PYR",  # [mmole/min] ATP glycolysis
    "OXPHOS",  # [mmole/min] ATP oxphos
    "ATPU",  # [mmole/min] ATP usage
    "TGSYN",  # [mmole/min] TG synthesis
    "TGDEG",  # [mmole/min] TG degradation
    "LDH",  # [mmole/min] lactate dehydrogenase
    "TCA",  # [mmole/min] TCA cycle
    "ROSP",  # [mmole/min] ROS production
    "ROSD",  # [mmole/min] ROS degradation
    "DGSYN",  # [mmole/min] DG synthesis
    "BOX",  # [mmole/min] beta-oxidation
    "DNL",  # [mmole/min] de novo lipogenesis
    # volumes
    "Vext",  # [l] plasma volume (fluid phase)
    "Vli",  # [l] total liver volume (solid + fat)
    # other readouts
    "temperature",  # [Kelvin]
    "necrosis",  # [dimensionless] necrosis of the cell in [0, 1]
    "protein_dgat2",
    "protein_ldsyn",
    # rate of change (sources and sinks)
    "glc_ext'",  # [mmole/min] rate of change of amounts d glc_ext/dt
    "o2_ext'",  # [mmole/min]
    "lac_ext'",  # [mmole/min]
    "alt_ext'",  # [mmole/min]
    "ast_ext'",  # [mmole/min]
    "ffa_ext'",  # [mmole/min]
    "vldl_ext'",  # [mmole/min]
    "ins_ext'",  # [mmole/min]
    "glc'",  # [mmole/min]
    "o2'",  # [mmole/min]
    "lac'",  # [mmole/min]
    "pyr'",  # [mmole/min]
    "atp'",  # [mmole/min]
    "adp'",  # [mmole/min]
    "nadh'",  # [mmole/min]
    "nad'",  # [mmole/min]
    "ros'",  # [mmole/min]
    "alt'",  # [mmole/min]
    "ast'",  # [mmole/min]
    "acoa'",  # [mmole/min]
    "dg'",  # [mmole/min]
    "ffa'",  # [mmole/min]
    "tg'",  # [mmole/min]
    "tg1'",  # [mmole/min]
    "tg2'",  # [mmole/min]
    "tg3'",  # [mmole/min]
    "tg4'",  # [mmole/min]
    # uec (unscaled elasticity coefficients), tangents
    # [mmole/min/mmole/l] = [l/min] change of rate with metabolites
    "uec(GLCIM, glc_ext)",
    "uec(O2IM, o2_ext)",
    "uec(LACEX, lac_ext)",
    "uec(ALTR, alt_ext)",
    "uec(ASTR, ast_ext)",
    "uec(FFAIM, ffa_ext)",
    "uec(VLDLS, vldl_ext)",
]

# Volumes of the FEM point: Vext is the fluid phase of the point, Vli_nofat the
# cell phase; Vli (cell and fat phase) is calculated.
vol_point = 1.0  # [l] volume of FEM point (fluid + solid + fat phase)
f_fluid = 0.3  # [dimensionless] fluid fraction
f_solid = 1 - f_fluid  # [dimensionless] solid fraction

# changes which are applied before the simulation
changes: dict[str, float] = {
    # setting volumes
    "Vext": vol_point * f_fluid,  # [liter] fluid phase volume
    "Vli_nofat": vol_point * f_solid,  # [liter] solid phase volume
    # concentrations of external concentrations in fluid phase
    "[glc_ext]": 5.0,  # [mM]
    "[lac_ext]": 1.0,  # [mM]
    "[o2_ext]": 1.2,  # [mM]
    "[alt_ext]": 0.0,  # [mM]
    "[ast_ext]": 0.0,  # [mM]
    "[vldl_ext]": 0.0,  # [mM]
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
    # fat state of the calibrated scenario, set after the volumes (the amounts are kept)
    "[ffa_ext]": 0.5,  # [mM] fasting plasma FFA
    "[ffa]": 0.5,  # [mM]
    "[dg]": 0.8,  # [mM]
    "[tg]": 0.8,  # [mM]
    "[ins_ext]": 5e-7,  # [mM] 500 pM, the calibrated state
    # set temperature
    "temperature": 37 + 273.15,  # [Kelvin] warm simulation
    # "temperature": 4 + 273.15,  # [Kelvin] cold simulation
}


def plot_steps(df: pd.DataFrame) -> Chart:
    """Plot the concentrations of the timecourse.

    Args:
        df: the readouts, see `simulate_steps`.

    Returns:
        The chart.
    """
    chart = Chart(10 * 72, 10 * 72, rows=2, columns=2, wspace=0.3)
    time = ChartAxis(label="time [min]")
    concentration = ChartAxis(label="concentration [mmole/l]")
    # the legends where matplotlib's `best` puts them
    ax1, ax2, ax3, ax4 = (
        chart.plot(k // 2, k % 2, x=time, y=concentration, legend_loc=loc)
        for k, loc in enumerate(["center left", "center right", "best", "best"])
    )
    # the selections of every panel in the order of matplotlib's colour cycle
    panels = [
        (ax1, [f"[{key}_ext]" for key in ["glc", "lac", "o2", "alt", "ast"]]),
        (
            ax2,
            [
                f"[{key}]"
                for key in [
                    *["glc", "lac", "o2", "alt", "ast"],
                    *["atp", "adp", "nadh", "nad", "ros"],
                ]
            ],
        ),
        (ax3, [f"[{key}_ext]" for key in ["ffa", "vldl", "ins"]]),
        (
            ax4,
            [
                f"[{key}]"
                for key in [
                    "ffa",
                    "acoa",
                    "dg",
                    "tg",
                    "tg1",
                    "tg2",
                    "tg3",
                    "tg4",
                    "tgd",
                ]
            ],
        ),
    ]
    for ax, sids in panels:
        for k, sid in enumerate(sids):
            ax.curve(df["time"], df[sid], label=sid, color=f"C{k}", width=1.5)

    return chart


if __name__ == "__main__":
    results_dir = RESULTS_PATH / "iri_droplets_liver"
    results_dir.mkdir(parents=True, exist_ok=True)

    r = simulation.load_model(MODEL_PATH_DROPLETS_IRI_LIVER, selections)
    simulation.set_values(r, changes)
    df = simulation.simulate_steps(r, tend=600, steps=100, selections=selections)
    df.to_csv(results_dir / "iri_droplets_liver.tsv", sep="\t", index=False)

    plot_steps(df).save(results_dir / "iri_droplets_liver.svg")
