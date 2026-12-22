"""Temperature dependency of the reaction rates (Arrhenius equation).

The factor by which the temperature scales the rates of the IRI liver model,
relative to the rates at 37°C. The figure is written to `RESULTS_PATH`.
"""

import numpy as np
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.liver.iri import RESULTS_PATH


def temperature_dependency() -> None:
    """Plot the temperature dependency of the reaction rates."""
    t_celsius = np.linspace(start=4, stop=37, num=41)  # [C]
    t_kelvin = t_celsius + 273.15
    t_ref = 37 + 273.15  # [K]
    R = 8.314  # [J/mol/K]
    # In almost all practical cases, E_a ≫ R*T the factor increases rapidly with T.
    f_eA = 12.0
    Ea = f_eA * R * t_ref  # [J/mol]

    t_factor = np.exp(-Ea / (R * t_kelvin)) / np.exp(-Ea / (R * t_ref))

    chart = Chart(fonts={"label_weight": "bold"})
    ax = chart.plot(
        x=ChartAxis(label="Temperature T [°C]"),
        y=ChartAxis(label="Temperature factor f_T(T) [-]", min=0, max=1),
    )
    for low, high, color, label in [
        (3, 5, "tab:blue", "cold ischemia"),
        (36, 38, "tab:red", "warm ischemia"),
    ]:
        ax.area([low, high], [0, 0], [1, 1], color=color, fill_opacity=0.5, label=label)

    ax.curve(t_celsius, t_factor, color="black", width=2.0)
    RESULTS_PATH.mkdir(parents=True, exist_ok=True)
    chart.save(RESULTS_PATH / "iri_temperature_dependency.svg")


if __name__ == "__main__":
    temperature_dependency()
