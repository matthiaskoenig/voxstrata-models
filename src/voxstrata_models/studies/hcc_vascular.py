"""Generate constant or oral PK-driven HCC studies on vessel trees."""

import argparse
import math
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from voxstrata_models.liver.hcc import HCCParameters
from voxstrata_models.liver.hcc_vascular import COMPOSITION_PATH, MODEL_PATH
from voxstrata_models.studies.hcc_lenvatinib import DAY, MM_TO_NM, write_json
from voxstrata_models.studies.hcc_pk import DailyPK

EXTENT = (100_000, 100_000, 20_000)


@dataclass(frozen=True)
class VascularStudy:
    """A fixed porous bed with one dense ellipsoid and a resistant core."""

    voxel_um: float = 1000
    days: int = 28
    step_s: int = 3600
    seed: int = 42
    center_um: tuple[float, float, float] = (50000, 50000, 10000)
    semiaxes_um: tuple[float, float, float] = (10000, 8000, 6000)
    parameters: HCCParameters = field(
        default_factory=lambda: HCCParameters(f_tumor_initial=1.0)
    )
    k_resistance_tumor: float = 0.0

    def __post_init__(self) -> None:
        """Validate the event clock, seed extent and parameters."""
        if not math.isfinite(self.voxel_um) or self.voxel_um <= 0:
            raise ValueError("Voxel width must be finite and positive.")
        if self.days < 1 or self.step_s < 1 or (DAY // 4) % self.step_s:
            raise ValueError("Use positive days and an event step dividing six hours.")
        if not 0 <= self.seed < 2**32:
            raise ValueError("Expected an unsigned 32-bit seed.")
        if not math.isfinite(self.k_resistance_tumor) or self.k_resistance_tumor < 0:
            raise ValueError("Use a finite nonnegative switching rate.")
        for x, a, length in zip(self.center_um, self.semiaxes_um, EXTENT, strict=True):
            if not (0 < a <= x <= length - a):
                raise ValueError("The tumor ellipsoid must fit inside the domain.")

    def scene(self, trees: str) -> dict[str, Any]:
        """Configure the arterial, portal and venous trees in micrometres."""
        return {
            "version": "scene/1",
            "dimension": 3,
            "units": {"length": "um"},
            "mesh": {
                "format": "voxels",
                "path": trees,
                "bounds_um": [[0, 0, 0], list(EXTENT)],
                "voxel_um": self.voxel_um,
                "terminals": "trees",
                "terminal_ball_um": 4000,
            },
        }

    def study(self, inlet_nM: float) -> dict[str, Any]:
        """Apply the same constant free concentration to both inflows."""
        if not math.isfinite(inlet_nM) or inlet_nM < 0:
            raise ValueError("Use a finite nonnegative inlet concentration.")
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
        return {
            "version": "study/1",
            "scene": "scene.json",
            "fields": [
                {
                    "id": "lenvatinib",
                    "diffusion": 100.0,
                    "source": 0.0,
                    "decay": 0.0,
                    "porosity": self.parameters.phi_ext,
                    "initial": 0.0,
                    "advection": True,
                    "boundaries": [
                        {"tag": tag, "dirichlet": inlet_nM / MM_TO_NM}
                        for tag in ("A_root", "P_root")
                    ],
                }
            ],
            "perfusion": {
                "viscosity": 0.0024,
                "k_across": 2000.0,
                "boundaries": [{"tag": "V_root", "pressure": 540.4}],
                "terminal_conductance_total_um3_per_s_pa": {
                    "A": 77710000,
                    "P": 4467000000,
                    "V": 12750000000,
                },
            },
            "cells": {
                "model": MODEL_PATH.name,
                "time_unit_s": 60,
                "species": [{"species": "lvn_ext", "field": "lenvatinib"}],
                "volumes": {"blood": "Vblood", "cells": "Vli", "voxel": "Vvoxel"},
                "parameters": [{"id": k, "value": v} for k, v in p.items()],
                "split_step": self.step_s,
                "rtol": 1e-8,
                "atol": 1e-12,
                "outputs": [],
            },
            "voxel": {
                "exclusive": exclusive,
                "precision": "double",
                "curve_dt": self.step_s,
            },
            "time": {
                "end": self.days * DAY,
                "dt": self.step_s / 2,
                "adaptive": False,
                "outputs": sorted(
                    {0, self.step_s, DAY // 4, *range(DAY, (self.days + 1) * DAY, DAY)}
                ),
            },
        }

    def loading_study(self) -> dict[str, Any]:
        """Resolve the first five minutes of a fresh 4 nM step exposure."""
        study = self.study(4)
        step_s = 0.5
        study["cells"]["split_step"] = step_s
        study["voxel"]["exclusive"]["step_s"] = step_s
        study["voxel"]["curve_dt"] = step_s
        study["time"].update(
            end=300,
            dt=step_s / 2,
            outputs=[0, 0.5, 1, 2, 5, 10, 30, 60, 120, 300],
        )
        return study


def write_bundle(directory: Path, vessels: Path, settings: VascularStudy) -> None:
    """Copy the shared geometry, tumor model and composition to a new directory."""
    graphs = vessels / "graphs"
    if not all((graphs / f"{tree}.arrow").is_file() for tree in "APV"):
        raise ValueError(f"Missing A, P or V vessel graph under {graphs}.")
    directory.mkdir(parents=True, exist_ok=False)
    trees = vessels.resolve().name
    shutil.copytree(graphs, directory / trees / "graphs")
    for source in (MODEL_PATH, COMPOSITION_PATH):
        shutil.copyfile(source, directory / source.name)
    write_json(directory / "scene.json", settings.scene(trees))


def generate(
    directory: Path, vessels: Path, settings: VascularStudy, pk: DailyPK | None = None
) -> None:
    """Bundle all studies with their shared model, geometry and composition."""
    write_bundle(directory, vessels, settings)
    for dose in (0, 4):
        write_json(directory / f"{dose}nM.study.json", settings.study(dose))
    write_json(directory / "4nM-loading.study.json", settings.loading_study())
    if pk is not None:
        pk.write_study(directory, settings.study(0))


def main() -> None:
    """Generate constant inlet controls and an optional oral PK study."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument(
        "--vessels",
        type=Path,
        required=True,
        help="Vessel set directory containing graphs/A.arrow, P.arrow and V.arrow",
    )
    defaults = VascularStudy()
    for name in ("days", "step_s", "seed"):
        parser.add_argument(
            "--" + name.replace("_", "-"), type=int, default=getattr(defaults, name)
        )
    parser.add_argument("--voxel-um", type=float, default=defaults.voxel_um)
    parser.add_argument("--center-um", type=float, nargs=3, default=defaults.center_um)
    parser.add_argument(
        "--semiaxes-um", type=float, nargs=3, default=defaults.semiaxes_um
    )
    parser.add_argument(
        "--pk-driver",
        type=Path,
        help="Flat male or female lenvatinib body SBML for a daily oral study",
    )
    parser.add_argument("--dose-mg", type=float)
    parser.add_argument("--weight-kg", type=float)
    parser.add_argument("--cp-severity", type=float)
    parser.add_argument(
        "--output-every-hours",
        type=int,
        help="PK snapshots every N hours plus 1, 2, 4 and 6 hours",
    )
    args = vars(parser.parse_args())
    source = args.pop("pk_driver")
    options = {
        k: v
        for k in ("dose_mg", "weight_kg", "cp_severity", "output_every_hours")
        if (v := args.pop(k)) is not None
    }
    if options and source is None:
        parser.error("PK output and dosing settings require --pk-driver.")
    pk = DailyPK(source, **options) if source else None
    generate(args.pop("directory"), args.pop("vessels"), VascularStudy(**args), pk)


if __name__ == "__main__":
    main()
