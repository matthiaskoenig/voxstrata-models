"""Hill type regulation by insulin.

The activation and inhibition of a process by insulin as Hill function, with the
parameters of König et al. 2012. The fat models have `f_insulin` and
`f_ins_inhibition` of `model_fat` with their own parameters.
"""

import numpy as np
from sbmlsim.plot.chart import Chart, ChartAxis

from voxstrata_models.liver.fat import RESULTS_PATH

n_ins = 1  # [-] Hill coefficient of the fat models
Ka_ins = 650e-9  # [mM] 650 pM, `TGSYN_Ka_ins` of the fat models


if __name__ == "__main__":
    ins = np.linspace(0, 3000e-9, num=100)  # [mM]
    activation = ins**n_ins / (ins**n_ins + Ka_ins**n_ins)

    chart = Chart(title="Insulin regulation", rows=2)
    insulin = ChartAxis(label="Insulin [pM]")
    for row, (label, values, color) in enumerate(
        [
            ("activation", activation, "tab:green"),
            ("inhibition", 1 - activation, "tab:red"),
        ]
    ):
        ax = chart.plot(row, 0, x=insulin, y=ChartAxis(label=label), legend=False)
        ax.curve(ins * 1e9, values, color=color, width=1.5)

    RESULTS_PATH.mkdir(parents=True, exist_ok=True)
    chart.save(RESULTS_PATH / "insulin_regulation.svg")
