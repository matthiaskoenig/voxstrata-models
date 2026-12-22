"""Illustrative benchmark using the lenvatinib thyroid tumor fit, not HCC data."""

from dataclasses import asdict, dataclass
from math import isfinite

DEFAULT_VOXEL_LITERS = 1e-9  # Cube with an edge of 100 µm.
TISSUE_PHASES = ("sensitive", "resistant", "dead", "liver")
TRANSFERS = (
    "growth_sensitive",
    "growth_resistant",
    "regression_resistant",
    "kill_sensitive",
    "clear_dead",
)


@dataclass(frozen=True)
class HCCParameters:
    """Point parameters by SBML id. Rates are per minute, free IC50 in mM.

    The initial tissue occupancy is a benchmark choice. The five tumor
    parameters are from TUMOR_20261212_054625__c7ce7 run 0, already in
    minute units. IC50 is the source model's VEGFR2 assay value (4 nM).
    """

    f_tumor_initial: float = 0.2
    kg_tumor: float = 1.995818057244304e-06
    kd_tumor: float = 0.00028651090647357444
    k_clear_tumor: float = 2.2643450649531113e-05
    f_res_tumor: float = 0.35323324459385824
    Emax_growth_tumor: float = 3.3401954212488336
    IC50_lvn: float = 4e-6
    phi_ext: float = 0.2

    def __post_init__(self) -> None:
        """Check the parameter domain required for bounded fractions."""
        for key, value in asdict(self).items():
            if not isfinite(value) or value < 0:
                raise ValueError(f"{key} must be finite and nonnegative.")
            if key in {"f_tumor_initial", "f_res_tumor"} and value > 1:
                raise ValueError(f"{key} cannot exceed one.")
        if not 0 < self.phi_ext < 1:
            raise ValueError("phi_ext must be strictly between zero and one.")
        if self.IC50_lvn == 0:
            raise ValueError("IC50_lvn must be positive.")


DEFAULT_PARAMETERS = HCCParameters()
