"""Independent continuous-time reference for isolated patches at constant dose."""

import numpy as np
import pandas as pd

from voxstrata_models.liver.hcc_exclusive import HAZARDS


def isolated_patches(trace: pd.DataFrame, *, count: int, seed: int) -> pd.DataFrame:
    """Sample exact waiting times using constant hazards from the point SBML run.

    Each realization starts sensitive. No adjacent targets are available.
    The paths are S to D or S to R to D, then D to V, with no return.
    """
    rates = trace[list(HAZARDS)].to_numpy()
    if count < 1 or not np.isfinite(rates).all() or (rates < 0).any():
        raise ValueError("Require positive sample size and finite nonnegative rates.")
    if not np.all(rates == rates[0]) or trace["time"].iloc[0] != 0:
        raise ValueError("This reference requires constant hazards from time zero.")
    rng = np.random.default_rng(seed)

    def wait(hazard: str) -> np.ndarray:
        rate = trace[hazard].iloc[0]
        if rate == 0:
            return np.full(count, np.inf)
        return rng.exponential(scale=1 / rate, size=count)

    death = wait("hazard_sensitive_death")
    switch = wait("hazard_sensitive_resistance")
    switched = switch < death
    death[switched] = (switch + wait("hazard_resistant_death"))[switched]
    cleared = death + wait("hazard_clear_dead")
    rows = []
    for t in trace["time"]:
        s = np.count_nonzero((switch > t) & (death > t))
        r = np.count_nonzero((switch <= t) & (death > t))
        d = np.count_nonzero((death <= t) & (cleared > t))
        v = np.count_nonzero(cleared <= t)
        rows.append((t, s, r, d, v))
    return pd.DataFrame(
        rows, columns=["time_min", "sensitive", "resistant", "dead", "vacant"]
    )
