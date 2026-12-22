"""Simulate local tissue occupancy at a fixed free concentration."""

from dataclasses import asdict
from math import isfinite

import pandas as pd
from sbmlsim.simulation import Simulation
from sbmlsim.simulator import Simulator

from voxstrata_models.liver.hcc.parameters import (
    DEFAULT_PARAMETERS,
    DEFAULT_VOXEL_LITERS,
    TISSUE_PHASES,
    TRANSFERS,
    HCCParameters,
)

MINUTES_PER_DAY = 1440
SELECTIONS = (
    "time",
    "[lvn_ext]",
    "I_lvn",
    "f_sensitive",
    "f_resistant",
    "f_dead",
    "f_liver",
    "f_viable",
    "f_tumor",
    *TRANSFERS,
    "Vvoxel",
    "Vext",
    "Vli",
    "phi_ext",
    "f_voxel_ext",
    *(f"V_{phase}" for phase in TISSUE_PHASES),
    *(f"f_voxel_{phase}" for phase in TISSUE_PHASES),
    *(f"J_{transfer}" for transfer in TRANSFERS),
)


def run_timecourse(
    concentration_mM: float,
    parameters: HCCParameters = DEFAULT_PARAMETERS,
    *,
    voxel_liters: float = DEFAULT_VOXEL_LITERS,
    days: float = 168,
    steps: int = 168,
) -> pd.DataFrame:
    """Simulate a single point with free extracellular lenvatinib in mM.

    Returns the initial state and one row per interval, with time in minutes,
    day in days, volumes in litres, tissue and whole-voxel fractions,
    fractional rates per minute and volume transfer rates in litres per minute.
    """
    from voxstrata_models.liver.hcc import MODEL_PATH

    if not isfinite(concentration_mM) or concentration_mM < 0:
        raise ValueError("Free concentration must be finite and nonnegative.")
    if not isfinite(voxel_liters) or voxel_liters <= 0:
        raise ValueError("voxel_liters must be finite and positive.")
    if not isfinite(days) or days <= 0 or steps < 1:
        raise ValueError("Duration and number of intervals must be positive.")
    simulator = Simulator(
        n_workers=1, absolute_tolerance=1e-14, relative_tolerance=1e-10
    )
    model = simulator.load(MODEL_PATH)
    model.set_selections(list(SELECTIONS))
    # Seed and resistance must be set before the SBML initial assignments.
    result = simulator.simulate(
        model,
        Simulation(
            end=days * MINUTES_PER_DAY,
            steps=steps,
            preinit_changes={
                **asdict(parameters),
                "Vvoxel": voxel_liters,
                "[lvn_ext]": concentration_mM,
            },
        ),
    )
    frame = pd.DataFrame(result.values, columns=list(SELECTIONS))
    frame.insert(1, "day", frame["time"] / MINUTES_PER_DAY)
    return frame
