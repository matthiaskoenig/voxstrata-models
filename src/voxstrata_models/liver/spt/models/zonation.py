"""Zonation patterns of the protein of the liver cell model.

The protein of every pattern lies in [0, 1]. The random pattern draws in [0, 1],
the patterns of a profile are normalized to a maximum of 1: the linear and the
sharp profiles have the maximum 1, the measured CYP2E1 profile is divided by its
perivenous value (see `data/README.md`). The constant pattern is the 0.5 of the
mean of the random draws.

The patterns 1 to 4 are generic profiles (linear and sharp, periportal and
perivenous), pattern 6 is the measured CYP2E1 profile of the mouse liver: the
Hill rise of pattern 2 with the fitted `CYP2E1_K` and `CYP2E1_N` minus its
periportal value, see `cyp2e1` and `data/README.md`.

Pattern 7 is the protein set from outside, `protein = protein_ext`, so that a
simulator can feed in the protein of every cell (e.g. the CYP2E1 amount measured on
a slide).

The patterns are defined once in `PATTERNS`, with the profile as the infix
expression of the SBML rule, and `protein_infix` assembles the rule of the
`protein` of the liver cell model.
"""

import csv
from dataclasses import dataclass

from voxstrata_models.liver.spt import DATA_PATH

CYP2E1_FILE = DATA_PATH / "mouse_cyp2e1_profile.csv"

CYP2E1_K = 0.5847
"""Hill constant of the CYP2E1 profile, in the perivenous distance `1-position`.

Fitted to the measured profile of `CYP2E1_FILE`: the Hill is half maximal at
`position = 1 - CYP2E1_K` = 0.415 and the profile reaches half of its rise at
`position` = 0.555. The sharp perivenous pattern 2 uses 0.25, almost a step at
`position` = 0.75.
"""

CYP2E1_N = 1.954
"""Hill coefficient of the CYP2E1 profile, the steepness of its rise.

Fitted to the measured profile of `CYP2E1_FILE`. The sharp patterns 2 and 4 use
10, the measured CYP2E1 gradient is far smoother.
"""


def load_cyp2e1() -> tuple[list[float], list[float]]:
    """Load the measured CYP2E1 profile of the mouse liver.

    Returns:
        The forty positions of the pattern scan and the mean profile of the
        three control mice in [0, 1] (see `data/README.md`).
    """
    positions: list[float] = []
    values: list[float] = []
    with CYP2E1_FILE.open(encoding="utf-8") as f_in:
        for row in csv.DictReader(f_in):
            positions.append(float(row["position"]))
            values.append(float(row["shape"]))
    return positions, values


def cyp2e1(position: float) -> float:
    """Protein of the measured CYP2E1 profile of the mouse liver.

    The profile is the Hill rise of the sharp perivenous pattern with the fitted
    `CYP2E1_K` and `CYP2E1_N`, minus its periportal value, so that the protein
    is 0 at the periportal pole, divided by its perivenous value `1/(1 + K^n)`,
    so that the protein is 1 at the perivenous pole.

    Normalized this way, the profile is off the measured mean of `CYP2E1_FILE`
    by 0.015 (root mean square) and by at most 0.029 on the 0 to 1 scale of the
    measurement; the fit of the readout, whose amplitude is free, is off by
    0.013 and at most 0.024 (see `data/README.md`).
    """
    hill = CYP2E1_K**CYP2E1_N
    distance = (1.0 - position) ** CYP2E1_N
    return 1.0 - (1.0 + hill) * distance / (distance + hill)


def cyp2e1_infix() -> str:
    """Build the CYP2E1 profile as an infix expression of `position`.

    Returns:
        The Hill rise of `cyp2e1` with the fitted `CYP2E1_K` and `CYP2E1_N`,
        0 at the periportal and 1 at the perivenous pole.
    """
    hill = f"power({CYP2E1_K} dimensionless, {CYP2E1_N} dimensionless)"
    distance = f"power(1 dimensionless-position, {CYP2E1_N} dimensionless)"
    return (
        f"(1 dimensionless - (1 dimensionless + {hill})"
        f" * {distance}/({distance} + {hill}))"
    )


@dataclass(frozen=True)
class Pattern:
    """A zonation pattern of the protein over the position in the lobulus."""

    sid: int
    """Value of the `pattern` parameter which selects the pattern."""
    name: str
    """Name of the pattern."""
    description: str
    """Description of the pattern for the notes of the `pattern` parameter."""
    infix: str
    """The profile as an infix expression of `position`, in [0, 1]."""


POWER10 = "power({x}, 10 dimensionless) /(power({x}, 10 dimensionless) + power(0.25 dimensionless, 10 dimensionless))"

PATTERNS: tuple[Pattern, ...] = (
    Pattern(0, "constant", "constant 0.5 over the position", "0.5 dimensionless"),
    Pattern(
        1,
        "linear_increase",
        "increase from periportal 0 to perivenous 1",
        "position",
    ),
    Pattern(
        2,
        "sharp_perivenous",
        "high perivenous 1, low otherwise 0",
        f"(1 dimensionless - {POWER10.format(x='1 dimensionless-position')})",
    ),
    Pattern(
        3,
        "linear_decrease",
        "decrease from periportal 1 to perivenous 0",
        "(1.0 dimensionless - position)",
    ),
    Pattern(
        4,
        "sharp_periportal",
        "high periportal 1, low otherwise 0",
        f"(1 dimensionless - {POWER10.format(x='position')})",
    ),
    Pattern(5, "random", "uniform draw in [0, 1] per cell", "protein_random"),
    Pattern(
        6,
        "cyp2e1_mouse",
        "measured CYP2E1 profile of the mouse liver, the Hill rise of pattern 2"
        f" with K = {CYP2E1_K} and n = {CYP2E1_N}, normalized to a maximum of 1",
        cyp2e1_infix(),
    ),
    Pattern(
        7,
        "external",
        "protein set from outside via the parameter `protein_ext` in [0, 1],"
        " e.g. the measured CYP2E1 amount per cell",
        "protein_ext",
    ),
)


def protein_notes() -> str:
    """Build the notes of the `pattern` parameter.

    Returns:
        The patterns with their names and descriptions, one per line.
    """
    lines = [f"        {p.sid}: {p.name} ({p.description})" for p in PATTERNS]
    return "\n" + "\n".join(lines) + "\n        "


def protein_infix() -> str:
    """Build the rule of the protein of the liver cell model.

    Returns:
        The profile of the selected pattern, the random pattern as the default.
    """
    branches = [
        f"{pattern.infix}, abs(pattern-{pattern.sid} dimensionless)<1E-6 dimensionless"
        for pattern in PATTERNS
    ]
    branches.append("protein_random")
    return f"piecewise({', '.join(branches)})"
