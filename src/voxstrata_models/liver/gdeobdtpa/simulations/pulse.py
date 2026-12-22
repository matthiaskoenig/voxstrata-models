"""Follow a single plasma pulse of gadoxetate in a closed liver voxel."""

from collections.abc import Mapping

import pandas as pd

from voxstrata_models.common.simulation import load_model
from voxstrata_models.liver.gdeobdtpa import MODEL_PATH


def run_pulse(
    changes: Mapping[str, float] | None = None,
    end: float = 30.0,
    steps: int = 120,
) -> pd.DataFrame:
    """Follow a single plasma pulse of gadoxetate.

    Args:
        changes: Set phase volumes, activities and concentrations. The default
            initial `[ged_ext]` is 0.1 mM.
        end: Simulation duration in minutes.
        steps: Number of output intervals.

    Returns:
        Time [min], concentrations [mM] and amounts [mmol] of each phase.
    """
    model = load_model(MODEL_PATH)
    # Resizing a compartment preserves amount. Set all volumes before dosing.
    settings = dict(changes or {})
    for volume in ("Vext", "Vli", "Vbi"):
        if volume in settings:
            model.set_values({volume: settings.pop(volume)})
    model.set_values({"[ged_ext]": 0.1, **settings})
    return model.simulate(
        0,
        end,
        steps,
        ["time", "[ged_ext]", "[ged]", "[ged_bi]", "ged_ext", "ged", "ged_bi"],
    )


if __name__ == "__main__":
    print(run_pulse().to_csv(index=False, sep="\t"), end="")
