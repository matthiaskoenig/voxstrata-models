"""Simulations of the whole-body model with the porous media coupling interface.

With `f_tpm = 1` the liver is decoupled from the blood flow of the whole-body
model: the flux into the liver (`BODY2LIVER_*`) leaves the body, the flux out of
the liver (`LIVER2BODY_*`) is set via the parameters `LIVER2BODY_*_flux`.
"""

import pandas as pd
from sbmlsim.plot.chart import Chart, ChartAxis, LineType

from voxstrata_models.common import simulation
from voxstrata_models.deprecated.spt import MODEL_SPT_PATH, RESULTS_PATH
from voxstrata_models.deprecated.spt.simulations import plots

# porous media flag of the simulations, the last one with fluxes out of the liver
F_TPMS = [0, 1, 1]


def load_model() -> simulation.CellModel:
    """Load the whole-body model and set the selections.

    Returns:
        The model on the engine core.
    """
    selections = [
        "LI__tsim",
        "[Cve_S]",
        "[Cve_P]",
        "[Cli_plasma_S]",
        "[Cli_plasma_P]",
        "Aurine_P",
        "BODY2LIVER_S",  # [mmole/min] solute flux of S in liver
        "BODY2LIVER_P",  # [mmole/min] solute flux of P in liver
        "LIVER2BODY_S",  # [mmole/min] solute flux out S in liver
        "LIVER2BODY_P",  # [mmole/min] solute flux out P in liver
        "time",
        "[LI__P]",
        "[LI__S]",
        "LI__S2PT",
    ]
    return simulation.load_model(MODEL_SPT_PATH, selections)


def simulate_tpm(rr: simulation.CellModel, dosing: str) -> list[pd.DataFrame]:
    """Simulate a dose without and with the porous media coupling interface.

    Args:
        rr: the whole-body model
        dosing: `PODOSE` or `IVDOSE`

    Returns:
        The timecourses for the flags `F_TPMS`.
    """
    results = []
    for k, f_pm in enumerate(F_TPMS):
        rr.reset()
        rr.set_values({"LI__pattern": 0})  # [dimensionless] constant pattern
        rr.set_values({"LI__position": 0.5})  # [dimensionless] position
        rr.set_values({"f_tpm": f_pm})  # [dimensionless], activate porous media changes
        rr.set_values({f"{dosing}_S": 20})  # [mg]

        if k < 2:
            rr.set_values({"LIVER2BODY_S_flux": 0.00})  # [mmole/min]
            rr.set_values({"LIVER2BODY_P_flux": 0.00})  # [mmole/min]
        else:
            # set fluxes to check boundaries
            rr.set_values({"LIVER2BODY_S_flux": 0.02})  # [mmole/min]
            rr.set_values({"LIVER2BODY_P_flux": 0.02})  # [mmole/min]

        # model time [min]
        results.append(rr.simulate(start=0, end=6 * 60, steps=200))

    return results


#: the rows of the figure: label of the y axis and the curves (selection, label,
#: color, line)
ROWS: list[tuple[str, list[tuple[str, str, str, LineType]]]] = [
    (
        "concentration [mM]",
        [
            ("[Cli_plasma_S]", "S liver plasma", "tab:blue", "solid"),
            ("[Cli_plasma_P]", "P liver plasma", "tab:orange", "solid"),
            ("[LI__S]", "S liver", "tab:red", "solid"),
            ("[LI__P]", "P liver", "tab:green", "solid"),
        ],
    ),
    ("amount [mmole]", [("Aurine_P", "P urine", "tab:orange", "solid")]),
    (
        "flux [mmole/min]",
        [
            ("BODY2LIVER_S", "S inflow", "tab:blue", "solid"),
            ("BODY2LIVER_P", "P inflow", "tab:orange", "solid"),
            ("LIVER2BODY_S", "S outflow", "tab:blue", "dashed"),
            ("LIVER2BODY_P", "P outflow", "tab:orange", "dashed"),
        ],
    ),
    (
        "concentration [mM]",
        [
            ("[Cve_S]", "S venous", "tab:red", "solid"),
            ("[Cve_P]", "P venous", "tab:green", "solid"),
        ],
    ),
    ("rate [mmole/min]", [("LI__S2PT", "S2PT", "black", "solid")]),
]


def plot_tpm(results: list[pd.DataFrame], dosing: str) -> None:
    """Plot the simulations of a dose.

    Args:
        results: timecourses for the flags `F_TPMS`
        dosing: `PODOSE` or `IVDOSE`
    """
    chart = Chart(
        15 * 72,
        20 * 72,
        title=dosing,
        rows=5,
        columns=3,
        hspace=0.45,
        fonts=plots.FONTS,
    )
    for k, f_pm in enumerate(F_TPMS):
        s = results[k]
        for row, (ylabel, curves) in enumerate(ROWS):
            ax = chart.plot(
                row,
                k,
                title=f"f_tpm = {f_pm}",
                x=ChartAxis(label="time [min]"),
                y=ChartAxis(label=ylabel),
            )
            for sid, label, color, line in curves:
                ax.curve(
                    s.time, s[sid], label=label, color=color, line=line, width=1.5
                )

    chart.save(RESULTS_PATH / f"spt_body_tpm_example_{dosing}.svg")


if __name__ == "__main__":
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)

    rr = load_model()
    for dosing in ["PODOSE", "IVDOSE"]:
        results = simulate_tpm(rr, dosing=dosing)
        plot_tpm(results, dosing=dosing)
