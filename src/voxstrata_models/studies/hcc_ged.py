"""Generate the combined gadoxetate and lenvatinib HCC study on vessel trees.

One run transports gadoxetate and lenvatinib through the same trees. The
gadoxetate images the tissue in the hepatobiliary phase while the lenvatinib
drives the exclusive HCC patch model. Viable tumor scales its gadoxetate
uptake by `--tumor-uptake`: above one the lesion is bright, below one it is
dark, as human HCC usually is.
"""

import argparse
import math
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from voxstrata_models.hcc import HCCParameters
from voxstrata_models.hcc_ged import COMPOSITION_PATH, MODEL_PATH
from voxstrata_models.hcc_ged.models.adaptor_identity_transport import (
    GED_TUMOR_EXCRETION,
    GED_TUMOR_UPTAKE,
)
from voxstrata_models.studies.hcc_lenvatinib import MM_TO_NM, write_json

EXTENT = (100_000, 100_000, 20_000)
TREES = "Rectangle_quad_100"
#: Blood porosity outside resolved lumen, the value of the gadoxetate runs.
POROSITY = 0.15
#: Arterial and portal gadoxetate, mM. The shipped hepatobiliary studies hold
#: 0.5 mM at the roots for the whole run, which over half an hour drives the
#: hepatocytes past 4 mM, where the T1-weighted signal saturates and no lesion
#: can be told apart. A twentieth of that keeps the hepatocytes near the
#: clinical hepatobiliary range, where the signal still follows the agent.
GED_INLET_MM = 0.025


@dataclass(frozen=True)
class GedStudy:
    """A hepatobiliary acquisition over a tumor under continuous lenvatinib."""

    voxel_um: float = 400
    end_s: float = 1800
    every_s: float = 60
    dt_s: float = 0.25
    step_s: float = 5.0
    seed: int = 42
    lvn_nM: float = 4.0
    ged_inlet_mM: float = GED_INLET_MM
    tumor_uptake: float = GED_TUMOR_UPTAKE
    tumor_excretion: float = GED_TUMOR_EXCRETION
    center_um: tuple[float, float, float] = (50000, 50000, 10000)
    semiaxes_um: tuple[float, float, float] = (10000, 8000, 6000)
    parameters: HCCParameters = field(
        default_factory=lambda: HCCParameters(f_tumor_initial=1.0)
    )
    k_resistance_tumor: float = 0.0

    def __post_init__(self) -> None:
        """Validate the grid, clocks, seed, exposure and tumor placement."""
        for name in ("voxel_um", "end_s", "every_s", "dt_s", "step_s"):
            value = getattr(self, name)
            if not math.isfinite(value) or value <= 0:
                raise ValueError(f"{name} must be finite and positive.")
        if self.end_s % self.every_s or self.every_s % self.step_s:
            raise ValueError("Outputs must divide the end and the event step them.")
        if (self.step_s / 2) % self.dt_s:
            raise ValueError("Transport steps must divide the event half-step.")
        if not 0 <= self.seed < 2**32:
            raise ValueError("Expected an unsigned 32-bit seed.")
        for name in ("lvn_nM", "ged_inlet_mM", "tumor_uptake", "tumor_excretion"):
            value = getattr(self, name)
            if not math.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative.")
        for x, a, length in zip(self.center_um, self.semiaxes_um, EXTENT, strict=True):
            if not (0 < a <= x <= length - a):
                raise ValueError("The tumor ellipsoid must fit inside the domain.")

    def name(self) -> str:
        """Name the study after what tells its runs apart: the grid and the uptake factor."""
        grid = f"{self.voxel_um:g}um"
        return f"ged{self.tumor_uptake:g}x-lvn{self.lvn_nM:g}nM-{grid}"

    def scene(self) -> dict[str, Any]:
        """Configure the arterial, portal, venous and biliary trees."""
        return {
            "version": "scene/1",
            "dimension": 3,
            "units": {"length": "um"},
            "mesh": {
                "format": "voxels",
                "path": TREES,
                "bounds_um": [[0, 0, 0], list(EXTENT)],
                "voxel_um": self.voxel_um,
                "terminals": "trees",
                "terminal_ball_um": 4000,
            },
        }

    def study(self) -> dict[str, Any]:
        """Transport both agents through one tree set over one acquisition."""
        p = asdict(self.parameters)
        exclusive = {
            "version": "exclusive/1",
            "coupling": "fixed_vascular",
            "seed": self.seed,
            "step_s": self.step_s,
            "tumor_fraction": p.pop("f_tumor_initial"),
            "resistant_fraction": p.pop("f_res_tumor"),
            "center_um": list(self.center_um),
            "semiaxes_um": list(self.semiaxes_um),
            "rotation_deg": [0, 0, 0],
        }
        p["k_resistance_tumor"] = self.k_resistance_tumor
        # The gadoxetate runs' porosity holds for every field of the blood.
        p["phi_ext"] = POROSITY
        p["ged_tumor_uptake"] = self.tumor_uptake
        p["ged_tumor_excretion"] = self.tumor_excretion
        outputs = [
            round(i * self.every_s, 6)
            for i in range(int(self.end_s / self.every_s) + 1)
        ]
        return {
            "version": "study/1",
            "scene": "scene.json",
            "fields": [
                {
                    "id": "ged",
                    "diffusion": 300.0,
                    "decay": 0.0,
                    "source": 0.0,
                    "porosity": POROSITY,
                    "advection": True,
                    "initial": 0.0,
                    "boundaries": [
                        {"tag": tag, "dirichlet": self.ged_inlet_mM}
                        for tag in ("A_root", "P_root")
                    ],
                },
                {
                    "id": "lenvatinib",
                    "diffusion": 100.0,
                    "decay": 0.0,
                    "source": 0.0,
                    "porosity": POROSITY,
                    "advection": True,
                    "initial": 0.0,
                    "boundaries": [
                        {"tag": tag, "dirichlet": self.lvn_nM / MM_TO_NM}
                        for tag in ("A_root", "P_root")
                    ],
                },
            ],
            "perfusion": {
                "viscosity": 0.0024,
                "k_across": 2000.0,
                "boundaries": [{"tag": "V_root", "pressure": 540.4}],
                "terminal_conductance_total_um3_per_s_pa": {
                    "A": 77710000.0,
                    "P": 4467000000.0,
                    "V": 12750000000.0,
                },
            },
            "cells": {
                "model": MODEL_PATH.name,
                "solver": "batched",
                "time_unit_s": 60,
                "species": [
                    {"species": "ged_ext", "field": "ged"},
                    {"species": "lvn_ext", "field": "lenvatinib"},
                ],
                "volumes": {
                    "blood": "Vblood",
                    "cells": "Vli",
                    "voxel": "Vvoxel",
                },
                "parameters": [{"id": k, "value": v} for k, v in p.items()],
                "split_step": self.step_s,
                "rtol": 1e-4,
                "atol": 1e-9,
            },
            "voxel": {
                "exclusive": exclusive,
                "precision": "single",
                "curve_dt": self.step_s,
                "mri": {
                    "level": 2,
                    "field_t": 3.0,
                    "agents": [
                        {"field": "ged", "cell_species": "ged"},
                    ],
                },
                "images": [
                    {"images": ["ged", "cells.ged", "lenvatinib"], "level": 0},
                    {"images": ["mri"], "level": 2},
                ],
            },
            "time": {
                "end": self.end_s,
                "dt": self.dt_s,
                "adaptive": False,
                "outputs": outputs,
            },
        }


def generate(directory: Path, vessels: Path, settings: GedStudy) -> None:
    """Bundle the study with its model, composition and vessel geometry."""
    graphs = vessels / "graphs"
    if not all((graphs / f"{tree}.arrow").is_file() for tree in "APV"):
        raise ValueError(f"Missing an A, P or V vessel graph under {graphs}.")
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / TREES / "graphs"
    if not target.is_dir():
        shutil.copytree(graphs, target)
    for source in (MODEL_PATH, COMPOSITION_PATH):
        shutil.copyfile(source, directory / source.name)
    write_json(directory / "scene.json", settings.scene())
    write_json(directory / f"{settings.name()}.study.json", settings.study())


def main() -> None:
    """Write the combined study into a self-contained directory."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--vessels", type=Path, required=True, help=f"{TREES} directory"
    )
    defaults = GedStudy()
    parser.add_argument("--seed", type=int, default=defaults.seed)
    for name in (
        "voxel_um",
        "end_s",
        "every_s",
        "dt_s",
        "step_s",
        "lvn_nM",
        "ged_inlet_mM",
    ):
        parser.add_argument(
            "--" + name.replace("_", "-").lower(),
            type=float,
            default=getattr(defaults, name),
            dest=name,
        )
    parser.add_argument(
        "--tumor-uptake",
        type=float,
        default=defaults.tumor_uptake,
        help="gadoxetate uptake of viable tumor relative to liver",
    )
    parser.add_argument(
        "--tumor-excretion",
        type=float,
        default=defaults.tumor_excretion,
        help="biliary gadoxetate excretion of viable tumor relative to liver",
    )
    parser.add_argument(
        "--tumor-fraction",
        type=float,
        default=defaults.parameters.f_tumor_initial,
        help=(
            "share of the ellipsoid's tissue seeded as tumor; below 1 where the"
            " vessels cut islands off the seed at a fine grid"
        ),
    )
    parser.add_argument("--center-um", type=float, nargs=3, default=defaults.center_um)
    parser.add_argument(
        "--semiaxes-um", type=float, nargs=3, default=defaults.semiaxes_um
    )
    args = vars(parser.parse_args())
    args["center_um"] = tuple(args.pop("center_um"))
    args["semiaxes_um"] = tuple(args.pop("semiaxes_um"))
    args["parameters"] = HCCParameters(f_tumor_initial=args.pop("tumor_fraction"))
    generate(args.pop("directory"), args.pop("vessels"), GedStudy(**args))


if __name__ == "__main__":
    main()
