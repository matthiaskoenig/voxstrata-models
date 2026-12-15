"""One-way arterial and portal inputs from the whole-body lenvatinib SBML."""

import hashlib
import math
import re
from dataclasses import dataclass
from importlib.metadata import version
from pathlib import Path
from typing import Any

import libsbml
import numpy as np
import pandas as pd
from sbmlsim.simulation import Change, Simulation
from sbmlsim.simulator import Simulator

from voxstrata_models.studies.hcc_lenvatinib import DAY, write_json

NEGATIVE_TOLERANCE_MM = 1e-14
ROOTS = {"A_root": "Car_free_lvn", "P_root": "Cpo_free_lvn"}
TOTAL = ("[Car_lvn]", "[Cpo_lvn]")
MINUTES_PER_DAY = DAY // 60


@dataclass(frozen=True)
class DailyPK:
    """Finn2024 LVN12 point patient, with selectable body model and covariates."""

    source: Path
    dose_mg: float = 12.0
    weight_kg: float = 75.0
    cp_severity: float = 1.0
    output_every_hours: int | None = None

    def __post_init__(self) -> None:
        """Check oral dosing and the domain of the SBML cirrhosis scale."""
        if not math.isfinite(self.dose_mg) or self.dose_mg < 0:
            raise ValueError("Dose must be finite and nonnegative.")
        if not math.isfinite(self.weight_kg) or self.weight_kg <= 0:
            raise ValueError("Weight must be finite and positive.")
        if not 0 <= self.cp_severity <= 3:
            raise ValueError("CP severity must be between 0 and 3.")

        if self.output_every_hours is not None and self.output_every_hours <= 0:
            raise ValueError("PK output interval must be positive.")

    def simulate(self, days: int) -> tuple[pd.DataFrame, dict[str, Any]]:
        """Integrate each dose on the continuing state and retain one row per minute."""
        if days < 1:
            raise ValueError("Expected at least one full day.")
        raw = self.source.read_bytes()
        sbml = raw.decode("utf-8")
        document = libsbml.readSBMLFromString(sbml)
        body = document.getModel()
        sexes = {"lenvatinib_body": "male", "lenvatinib_body_female": "female"}
        if not body or body.getId() not in sexes or body.getTimeUnits() != "min":
            raise ValueError(
                "Use the flat male or female lenvatinib body model in minutes."
            )
        for sid, unit in {
            "PODOSE_lvn": "mg",
            "BW": "kg",
            **dict.fromkeys(ROOTS.values(), "mM"),
        }.items():
            parameter = body.getParameter(sid)
            if not parameter or parameter.getUnits() != unit:
                raise ValueError(f"Expected {sid} in {unit}.")
        inputs = {
            "BW": self.weight_kg,
            "CA_severity": 1.0,
            "CP_severity": self.cp_severity,
            "FED": 0.0,
        }
        end = days * MINUTES_PER_DAY
        times = list(range(0, end, MINUTES_PER_DAY))
        changes = [Change([0], {"PODOSE_lvn": self.dose_mg})]
        if days > 1:
            changes.append(
                Change(times[1:], {"PODOSE_lvn": f"PODOSE_lvn + {self.dose_mg!r}"})
            )
        simulation = Simulation(
            time_unit="min", end=end, steps=end, preinit_changes=inputs, changes=changes
        )
        simulator = Simulator(
            n_workers=1,
            relative_tolerance=1e-8,
            absolute_tolerance=1e-12,
            maximum_num_steps=100000,
        )
        model = simulator.load(sbml)
        selections = ["time", "PODOSE_lvn", *ROOTS.values(), *TOTAL]
        model.set_selections(selections)
        trace = pd.DataFrame(
            simulator.simulate(model, simulation).values, columns=selections
        )
        if not np.isfinite(trace.to_numpy()).all():
            raise ValueError("Non-finite whole-body trajectory.")
        # sbmlsim emits both sides of each interior dose. Only the oral pool
        # jumps, so the two plasma samples are a single interpolation knot.
        before = trace.loc[trace.time.duplicated(keep="last")]
        after = trace.loc[trace.time.duplicated(keep="first")]
        plasma = [*ROOTS.values(), *TOTAL]
        if not (
            trace.PODOSE_lvn.iloc[0] == self.dose_mg
            and np.array_equal(before.time, times[1:])
            and np.allclose(
                after.PODOSE_lvn.to_numpy() - before.PODOSE_lvn.to_numpy(), self.dose_mg
            )
            and np.allclose(before[plasma], after[plasma], rtol=1e-10, atol=1e-16)
        ):
            raise ValueError("Unexpected oral dose discontinuity.")
        profile = trace.drop_duplicates("time", keep="last").set_index("time")
        if (
            not np.array_equal(profile.index, np.arange(end + 1))
            or (profile[plasma] < -NEGATIVE_TOLERANCE_MM).any().any()
        ):
            raise ValueError("Expected nonnegative plasma samples every minute.")
        events = [
            {"time_s": t * 60, "pre_mg": pre, "post_mg": profile.at[t, "PODOSE_lvn"]}
            for t, pre in zip(times, [0.0, *before.PODOSE_lvn], strict=True)
        ]
        # Interpolation within the initial dissolution lag can yield negative
        # roundoff. Record any correction and reject material undershoots.
        data = profile[plasma].clip(lower=0)
        data.index = (data.index.astype(int) * 60).rename("time_s")
        data.columns = [f"{sid.strip('[]')}_mM" for sid in plasma]
        provenance = {
            "source": self.source.name,
            "sha256": hashlib.sha256(raw).hexdigest(),
            "model": body.getId(),
            "sex": sexes[body.getId()],
            "fit_ids": sorted(
                set(re.findall(r"(?:PK|PD|TUMOR)_\d{8}_\d{6}__\w{5}", sbml))
            ),
            "reference": "pkdb_models.models.lenvatinib Fig8Hcc / Finn2024 LVN12",
            "preinit_changes": inputs,
            "oral": {
                "state": "PODOSE_lvn",
                "dose_mg": self.dose_mg,
                "interval_s": DAY,
                "events": events,
            },
            "end_s": days * DAY,
            "sample_s": 60,
            "negative_tolerance_mM": NEGATIVE_TOLERANCE_MM,
            "negative_samples_zeroed": int((profile[plasma] < 0).to_numpy().sum()),
            "coupling": "one-way, piecewise-linear unbound plasma, step mean, no outlet feedback",
            "root_free_plasma_mM": ROOTS,
            "total_plasma_mM": TOTAL,
            "solver": model.request_settings(),
            "versions": {
                p: version(p)
                for p in (
                    "sbmlsim",
                    "sbmlsim-core",
                    "python-libsbml",
                    "numpy",
                    "pandas",
                )
            },
        }
        return data, provenance

    def write_study(self, directory: Path, study: dict[str, Any]) -> None:
        """Attach unbound concentrations to a fresh fixed-vascular study and archive its inputs."""
        self.prepare_study(directory, study)
        write_json(directory / "pk-daily.study.json", study)

    def prepare_study(self, directory: Path, study: dict[str, Any]) -> None:
        """Configure the snapshot schedule and both inlet profiles for a fresh study."""
        end = study["time"]["end"]
        if end % DAY or study["cells"]["split_step"] % 60:
            raise ValueError("Use full days and an event step divisible by 60 s.")
        if self.output_every_hours is not None:
            outputs = sorted(
                {
                    end,
                    3600,
                    7200,
                    14400,
                    21600,
                    *range(0, end, self.output_every_hours * 3600),
                }
            )
            if any(t % study["cells"]["split_step"] for t in outputs):
                raise ValueError("PK snapshots must align with the patch event clock.")
            study["time"]["outputs"] = outputs
        data, provenance = self.simulate(study["time"]["end"] // DAY)
        dest = directory / "pk"
        dest.mkdir()
        raw = self.source.read_bytes()
        if hashlib.sha256(raw).hexdigest() != provenance["sha256"]:
            raise ValueError("Body SBML changed during integration.")
        (dest / self.source.name).write_bytes(raw)
        data.to_csv(dest / "profile.csv")
        write_json(dest / "driver.json", provenance)
        study["fields"][0].pop("boundaries")
        study["time"]["dt"] = 60
        study["voxel"]["inflow_sampling"] = "step_mean"
        study["voxel"]["inflow"] = [
            {
                "tag": tag,
                "field": "lenvatinib",
                "points": list(data[f"{sid}_mM"].items()),
            }
            for tag, sid in ROOTS.items()
        ]
