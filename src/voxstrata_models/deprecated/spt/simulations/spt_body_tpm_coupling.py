"""Coupling of the whole-body model with a liver model, as in the porous media coupling.

The liver of the whole-body model is replaced by a separate liver model, which is
simulated stepwise with the whole-body model; the fluxes between body and liver
are exchanged after every step.

1. couple whole liver
2. couple many volumes with sampling from position
3. couple the sinusoidal model;
4. couple multiple sinusoidal models;
"""

from pathlib import Path

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis, LineType
from sbmlutils.console import console

from voxstrata_models.common import simulation
from voxstrata_models.deprecated.spt import MODEL_BASE_PATH, MODEL_SPT_PATH, RESULTS_PATH
from voxstrata_models.deprecated.spt.simulations import plots

TEND = 12 * 60  # [min]
STEPS = 1440


#: the panels of the figure: label of the y axis and the curves (selection,
#: label, color, line)
PANELS: list[tuple[str, list[tuple[str, str, str, LineType]]]] = [
    (
        "concentration [mM]",
        [
            ("[Cve_S]", "S venous", "tab:red", "solid"),
            ("[Cve_P]", "P venous", "tab:green", "solid"),
        ],
    ),
    ("amount [mmole]", [("Aurine_P", "P urine", "tab:orange", "solid")]),
    ("rate [mmole/min]", [("LI__S2PT", "S2PT", "black", "solid")]),
    (
        "concentration [mM]",
        [
            ("[LI__S]", "S liver", "tab:red", "solid"),
            ("[LI__P]", "P liver", "tab:green", "solid"),
        ],
    ),
    (
        "flux [mmole/min]",
        [
            ("BODY2LIVER_S", "BODY2LIVER_S", "tab:blue", "solid"),
            ("BODY2LIVER_P", "BODY2LIVER_P", "tab:orange", "solid"),
            ("LIVER2BODY_S", "LIVER2BODY_S", "tab:blue", "dashed"),
            ("LIVER2BODY_P", "LIVER2BODY_P", "tab:orange", "dashed"),
        ],
    ),
]


def plot_results_body(results: pd.DataFrame, fig_path: Path) -> None:
    """Plot the results of the whole-body model.

    Args:
        results: timecourse of the whole-body model
        fig_path: path of the figure
    """
    chart = Chart(5 * 72, 20 * 72, rows=5, fonts=plots.FONTS)
    s = results
    for row, (ylabel, curves) in enumerate(PANELS):
        ax = chart.plot(
            row, 0, x=ChartAxis(label="time [min]"), y=ChartAxis(label=ylabel)
        )
        for sid, label, color, line in curves:
            ax.curve(s.time, s[sid], label=label, color=color, line=line, width=1.5)

    chart.save(fig_path)


def load_models() -> tuple[simulation.CellModel, simulation.CellModel]:
    """Load the whole-body model and the liver model.

    Returns:
        The whole-body model and the liver model on the engine core.
    """
    # whole-body model: all species, parameters and reactions (for debugging)
    rr_body = simulation.load_model(MODEL_SPT_PATH)

    # liver model
    rr_liver = simulation.load_model(MODEL_BASE_PATH / "spt_liver.xml")
    rr_liver.selections = [
        "time",
        # liver variables
        "[S_ext]",
        "[P_ext]",
        "[S]",
        "[P]",
        "[T]",
        "necrosis",
        "S2PT",
        # coupling interface
        "BODY2LIVER_S",  # [mmole/min] flux S body -> liver
        "BODY2LIVER_P",  # [mmole/min] flux P body -> liver
        "BODY2LIVER_S_flux",  # [mmole/min] flux S body -> liver parameter
        "BODY2LIVER_P_flux",  # [mmole/min] flux P body -> liver parameter
        "LIVER2BODY_S",  # [mmole/min] flux S liver -> body
        "LIVER2BODY_P",  # [mmole/min] flux P liver -> body
        # flags
        "f_metabolism",
        "f_tpm",
    ]
    return rr_body, rr_liver


def simulate_single_model(rr_body: simulation.CellModel) -> pd.DataFrame:
    """Simulate the whole-body model with its liver (no coupling).

    Args:
        rr_body: the whole-body model

    Returns:
        The timecourse of the whole-body model.
    """
    rr_body.set_values({"f_tpm": 0})  # [dimensionless], no porous media
    rr_body.set_values({"PODOSE_S": 200})  # [mg]

    return rr_body.simulate(start=0, end=TEND, steps=STEPS)


def simulate_coupled_models(
    rr_body: simulation.CellModel, rr_liver: simulation.CellModel
) -> pd.DataFrame:
    """Simulate the whole-body model coupled stepwise with the liver model.

    Args:
        rr_body: the whole-body model
        rr_liver: the liver model

    Returns:
        The timecourse of the whole-body model with the values of the liver model.
    """
    # reset models
    rr_body.reset()
    rr_liver.reset()

    # set dose
    rr_body.set_values({"PODOSE_S": 200})  # [mg] dosing

    # initialize body (deactivate liver of body model)
    # [dimensionless], activate porous media changes (fluxes)
    rr_body.set_values({"f_tpm": 1})
    # [dimensionless], deactivate liver model (part of whole-body)
    rr_body.set_values({"LI__f_metabolism": 0})

    # init liver (activate TPM, volume changes, concentration synchronization)
    rr_liver.set_values({"f_tpm": 1})
    rr_liver.set_values({"f_metabolism": 1})  # [dimensionless], activate metabolism

    # set volumes (geometry volume)
    Vli_total = rr_body.value("Vli")  # [l]
    Vli_plasma_total = rr_body.value("Vli_plasma")  # [l]
    Vli = 0.01  # [l] FIXME: smaller volume
    f_volume = Vli / Vli_total  # volume fraction of geometry

    Vext = Vli_plasma_total * f_volume  # [l] (scale plasma volume)
    rr_liver.set_values({"Vli": Vli})  # [l]
    rr_liver.set_values({"Vext": Vext})  # [l]

    # set bloodflow (ml/min): (1-f_shunts)*(Qpo+Qha)
    Qli_total = (1 - rr_body.value("f_shunts")) * (
        rr_body.value("Qpo") + rr_body.value("Qha")
    )
    Qli = Qli_total * f_volume  # [l/min]

    # set initial concentrations
    rr_liver.set_values({"[S_ext]": rr_body.value("Cmix_S")})
    rr_liver.set_values({"[P_ext]": rr_body.value("Cmix_P")})
    rr_liver.set_values({"[S]": rr_body.value("Cmix_S")})
    rr_liver.set_values({"[P]": rr_body.value("Cmix_P")})

    # synchronize boundaries (body -> liver) (flux boundary condition input)
    # [mmole/min]
    rr_liver.set_values({"BODY2LIVER_S_flux": rr_body.value("BODY2LIVER_S")})
    rr_liver.set_values({"BODY2LIVER_P_flux": rr_body.value("BODY2LIVER_P")})

    # store initial values
    body_results = [{key: rr_body.value(key) for key in rr_body.selections}]
    liver_results = [{key: rr_liver.value(key) for key in rr_liver.selections}]

    # simulate stepwise
    dt = TEND / STEPS  # [min]
    t_model = 0.0
    while t_model < TEND:
        console.print(f"{t_model}")

        # simulate body
        rr_body.step(t_model, dt)
        body_results.append({key: rr_body.value(key) for key in rr_body.selections})

        # set metabolite fluxes in liver from whole body [mmole/min]
        rr_liver.set_values({"BODY2LIVER_S_flux": rr_body.value("BODY2LIVER_S") * f_volume})
        rr_liver.set_values({"BODY2LIVER_P_flux": rr_body.value("BODY2LIVER_P") * f_volume})

        # simulate liver
        rr_liver.step(t_model, dt)
        liver_results.append(
            {key: rr_liver.value(key) for key in rr_liver.selections}
        )

        # Calculate outflow. This is what the submodel is calculating for the time
        # step. FIXME??? ~Integral(outflux(t))/Delta t ~
        # [mmole/min]
        rr_liver.set_values({"LIVER2BODY_S_flux": Qli * rr_liver.value("[S_ext]")})
        rr_liver.set_values({"LIVER2BODY_P_flux": Qli * rr_liver.value("[P_ext]")})

        # set metabolite fluxes in liver from whole body [mmole/min]
        # FIXME: scaling with volumes/perfusion
        rr_body.set_values({"LIVER2BODY_S_flux": rr_liver.value("LIVER2BODY_S") / f_volume})
        rr_body.set_values({"LIVER2BODY_P_flux": rr_liver.value("LIVER2BODY_P") / f_volume})

        # update time step
        t_model += dt

    df_body = pd.DataFrame(body_results)
    console.print(df_body)
    df_liver = pd.DataFrame(liver_results)

    # inject values from liver model
    df_body["[LI__S]"] = df_liver["[S]"]
    df_body["[LI__P]"] = df_liver["[P]"]
    df_body["LI__S2PT"] = df_liver["S2PT"]
    # FIXME: the closing bracket is missing, the values are new columns
    df_body["[Cli_plasma_S"] = df_liver["[S_ext]"]
    df_body["[Cli_plasma_P"] = df_liver["[P_ext]"]

    return df_body


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    rr_body, rr_liver = load_models()

    # single model simulation
    console.rule(style="white")
    s = simulate_single_model(rr_body)
    console.print(s.head())
    plot_results_body(results=s, fig_path=RESULTS_PATH / "body_single_model.svg")

    # manual coupling model simulation
    df_body = simulate_coupled_models(rr_body, rr_liver)
    console.print(df_body.head())
    df_body.to_csv(RESULTS_PATH / "body_debug.tsv", sep="\t", index=False)
    plot_results_body(results=df_body, fig_path=RESULTS_PATH / "body_coupled_model.svg")
