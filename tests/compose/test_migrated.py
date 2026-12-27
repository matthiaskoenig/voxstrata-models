"""The composed models simulate like the hand-built models they replaced.

`tests/data/compose` holds trajectories of the hand-built `droplets_iri_liver` and
`droplets_spt_liver`, recorded before they became compositions, and
the scenarios they were recorded with.
"""

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from voxstrata_models.common.simulation import load_model

ROOT = Path(__file__).parents[2]
DATA = ROOT / "tests" / "data" / "compose"
SCENARIOS: dict[str, dict] = json.loads((DATA / "scenarios.json").read_text())
CASES = [
    (model, scenario)
    for model, spec in SCENARIOS.items()
    for scenario in spec["scenarios"]
]


@pytest.mark.parametrize(("model", "scenario"), CASES)
def test_composed_model_reproduces_hand_built(
    model: str, scenario: str, composed_models: dict[str, Path]
) -> None:
    """The rebuilt composition reproduces the recorded trajectories."""
    spec = SCENARIOS[model]
    case = spec["scenarios"][scenario]
    expected = pd.read_csv(DATA / f"{model}__{scenario}.tsv", sep="\t")
    cell = load_model(composed_models[model])
    cell.reset(case.get("reset") or None)
    # The historical recordings reported total liver volume. Recover that
    # observable from the two physical compartments without changing the model.
    selections = ["Vcell" if sid == "Vli" else sid for sid in spec["selections"]]
    actual = cell.simulate(0, case["end"], case["steps"], selections=selections)
    actual["Vli"] = actual["Vcell"] + actual["Vfat"]
    # The trajectories were recorded at the absolute tolerance of the integrator,
    # 1e-12. A state near zero (depleted glucose, oxygen or ATP) is integrator noise
    # of a few times that tolerance, which moves with the states of the model: the
    # removal of the state of the simulation time moved it by up to 8e-11, the order
    # of the states with the elements of the top model first by up to 4e-10.
    for column in spec["selections"]:
        np.testing.assert_allclose(
            actual[column].to_numpy(),
            expected[column].to_numpy(),
            rtol=1e-6,
            atol=1e-9,
            err_msg=f"{model} {scenario}: {column}",
        )
