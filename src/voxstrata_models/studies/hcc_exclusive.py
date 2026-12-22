"""Generate an exclusive/1 HCC channel for the spatial event scheduler."""

import argparse
import math
import shutil
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from voxstrata_models.liver.hcc import HCCParameters
from voxstrata_models.liver.hcc_exclusive import (
    COMPOSITION_PATH,
    MODEL_PATH,
    STATES,
    VOXEL_PHASES,
)
from voxstrata_models.studies.hcc_lenvatinib import DAY, MM_TO_NM, write_json

OUTPUTS = (*VOXEL_PHASES, *(f"is_{state}" for state in STATES), "phi_mobile", "I_lvn")


@dataclass(frozen=True)
class ExclusiveChannel:
    """A cubic grid, one identity per site and a six-face division stencil."""

    n: int = 20
    length_um: float = 3000.0
    days: int = 28
    step_s: int = 3600
    seed: int = 42
    center_um: tuple[float, float, float] = (1500, 1500, 1500)
    semiaxes_um: tuple[float, float, float] = (600, 400, 500)
    rotation_deg: tuple[float, float, float] = (0, 0, 30)
    parameters: HCCParameters = field(default_factory=HCCParameters)
    k_resistance_tumor: float = 0.0
    pressure_drop_pa: float = 60.0
    permeability_um2: float = 0.001
    viscosity_pa_s: float = 0.001
    diffusivity: float = 100.0

    def scene(self) -> dict[str, Any]:
        """Build the avascular channel geometry in µm."""
        if (
            not 1 <= self.n <= 60
            or not math.isfinite(self.length_um)
            or self.length_um <= 0
        ):
            raise ValueError(
                "Require 1 to 60 sites per edge and a positive finite length."
            )
        return {
            "version": "scene/1",
            "dimension": 3,
            "units": {"length": "um"},
            "mesh": {
                "format": "avascular",
                "bounds_um": [[0, 0, 0], [self.length_um] * 3],
                "voxel_um": self.length_um / self.n,
            },
        }

    def study(self, bath_nM: float) -> dict[str, Any]:
        """Prescribe the inlet in nM and record initial, six-hour and daily outputs."""
        if self.days < 1 or self.step_s < 1 or (DAY // 4) % self.step_s:
            raise ValueError("Use positive days and an event step dividing six hours.")
        if not 0 <= self.seed < 2**32:
            raise ValueError("Expected an unsigned 32-bit seed.")
        for values in (self.center_um, self.semiaxes_um, self.rotation_deg):
            if len(values) != 3 or not all(map(math.isfinite, values)):
                raise ValueError("The seed requires three finite values per vector.")
        if min(self.semiaxes_um) <= 0 or any(
            not 0 <= x <= self.length_um for x in self.center_um
        ):
            raise ValueError(
                "Use positive seed axes and center the seed within the domain."
            )
        if any(
            not math.isfinite(x) or x < 0
            for x in (bath_nM, self.k_resistance_tumor, self.pressure_drop_pa)
        ):
            raise ValueError(
                "Use finite nonnegative concentration, switch rate and pressure drop."
            )
        if any(
            not math.isfinite(x) or x <= 0
            for x in (self.diffusivity, self.permeability_um2, self.viscosity_pa_s)
        ):
            raise ValueError("Use positive finite transport coefficients.")
        p = asdict(self.parameters)
        exclusive = {
            "version": "exclusive/1",
            "seed": self.seed,
            "step_s": self.step_s,
            "tumor_fraction": p.pop("f_tumor_initial"),
            "resistant_fraction": p.pop("f_res_tumor"),
            "center_um": list(self.center_um),
            "semiaxes_um": list(self.semiaxes_um),
            "rotation_deg": list(self.rotation_deg),
        }
        p["k_resistance_tumor"] = self.k_resistance_tumor
        return {
            "version": "study/1",
            "scene": "scene.json",
            "fields": [
                {
                    "id": "lenvatinib",
                    "diffusion": self.diffusivity,
                    "porosity": self.parameters.phi_ext,
                    "initial": 0.0,
                    "advection": True,
                    "boundaries": [
                        {"tag": "x_min", "dirichlet": bath_nM / MM_TO_NM},
                        {"tag": "x_max", "dirichlet": 0.0},
                    ],
                }
            ],
            "cells": {
                "model": MODEL_PATH.name,
                "time_unit_s": 60,
                "species": [{"species": "lvn_ext", "field": "lenvatinib"}],
                "volumes": {"blood": "Vext", "cells": "Vli", "voxel": "Vvoxel"},
                "parameters": [{"id": k, "value": v} for k, v in p.items()],
                "split_step": self.step_s,
                "rtol": 1e-8,
                "atol": 1e-12,
                "outputs": [],
            },
            "voxel": {
                "cell_outputs": list(OUTPUTS),
                "fluxes": ["lenvatinib"],
                "exclusive": exclusive,
            },
            "time": {
                "end": self.days * DAY,
                "dt": self.step_s / 2,
                "adaptive": False,
                "outputs": [0, DAY // 4, *range(DAY, (self.days + 1) * DAY, DAY)],
            },
            "perfusion": {
                "viscosity": self.viscosity_pa_s,
                "k_across": self.permeability_um2,
                "boundaries": [
                    {"tag": "x_min", "pressure": self.pressure_drop_pa},
                    {"tag": "x_max", "pressure": 0.0},
                ],
            },
        }


def generate(directory: Path, settings: ExclusiveChannel, bath_nM: float = 4.0) -> Path:
    """Write a self-contained study without replacing existing runs."""
    scene, study = settings.scene(), settings.study(bath_nM)
    directory.mkdir(parents=True, exist_ok=False)
    path = directory / f"{bath_nM:g}nM.study.json"
    write_json(directory / "scene.json", scene)
    write_json(path, study)
    for source in (MODEL_PATH, COMPOSITION_PATH):
        shutil.copyfile(source, directory / source.name)
    return path


def main() -> None:
    """Create exclusive HCC inputs for a pressure channel or diffusion control."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    defaults = ExclusiveChannel()
    parser.add_argument("--bath-nm", type=float, default=4.0)
    for name in ("n", "days", "step_s", "seed"):
        parser.add_argument(
            "--" + name.replace("_", "-"), type=int, default=getattr(defaults, name)
        )
    for name in (
        "length_um",
        "pressure_drop_pa",
        "permeability_um2",
        "viscosity_pa_s",
        "diffusivity",
        "k_resistance_tumor",
    ):
        parser.add_argument(
            "--" + name.replace("_", "-"), type=float, default=getattr(defaults, name)
        )
    for name in ("center_um", "semiaxes_um", "rotation_deg"):
        parser.add_argument(
            "--" + name.replace("_", "-"),
            nargs=3,
            type=float,
            default=getattr(defaults, name),
        )
    parser.add_argument("--parameter", action="append", default=[], metavar="ID=VALUE")
    args = vars(parser.parse_args())
    changes = {}
    directory = args.pop("directory")
    bath = args.pop("bath_nm")
    try:
        for entry in args.pop("parameter"):
            key, separator, value = entry.partition("=")
            if (
                not separator
                or key not in asdict(defaults.parameters)
                or key in changes
            ):
                parser.error(
                    f"Expected a unique HCC parameter ID=VALUE, got {entry!r}."
                )
            changes[key] = float(value)
        generate(
            directory,
            ExclusiveChannel(parameters=HCCParameters(**changes), **args),
            bath,
        )
    except (ValueError, FileExistsError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
