"""Generate whole-tree vascular transport inputs for a fine-grid tumor region."""

import argparse
from dataclasses import replace
from pathlib import Path

from voxstrata_models.studies.hcc_lenvatinib import write_json
from voxstrata_models.studies.hcc_pk import DailyPK
from voxstrata_models.studies.hcc_vascular import VascularStudy, write_bundle


def generate(directory: Path, vessels: Path, pk: DailyPK, days: int = 28) -> None:
    """Save whole-tree drug concentrations at the start, midpoint and end of each hour."""
    settings = VascularStudy(voxel_um=500, days=days)
    write_bundle(directory, vessels, settings)
    response = settings.study(0)
    if pk.output_every_hours is None:
        pk = replace(pk, output_every_hours=6)
    pk.prepare_study(directory, response)
    # Pharmacodynamics do not feed back to the vascular bed. Keep both
    # profiles, the scene and all transport parameters identical.
    study = response.copy()
    study["voxel"] = response["voxel"].copy()
    study["time"] = response["time"].copy()
    del study["cells"], study["voxel"]["exclusive"]
    half_step = settings.step_s // 2
    study["voxel"]["curve_dt"] = half_step
    study["time"]["outputs"] = list(range(0, study["time"]["end"] + 1, half_step))
    write_json(directory / "global.study.json", study)
    write_json(directory / "response.study.json", response)
    bounds = [
        [
            c + sign * (a + 1000)
            for c, a in zip(settings.center_um, settings.semiaxes_um, strict=True)
        ]
        for sign in (-1, 1)
    ]
    write_json(
        directory / "roi.json",
        {
            "version": "roi/1",
            "study": "response.study.json",
            "bounds_um": bounds,
            "voxel_um": 50,
            "field": "lenvatinib",
        },
    )


def main() -> None:
    """Build the whole-tree and tumor region inputs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--vessels", type=Path, required=True)
    parser.add_argument("--pk-driver", type=Path, required=True)
    parser.add_argument("--days", type=int, default=28)
    parser.add_argument("--dose-mg", type=float, default=12)
    parser.add_argument("--weight-kg", type=float, default=75)
    parser.add_argument("--cp-severity", type=float, default=1)
    args = parser.parse_args()
    pk = DailyPK(args.pk_driver, args.dose_mg, args.weight_kg, args.cp_severity)
    generate(args.directory, args.vessels, pk, args.days)


if __name__ == "__main__":
    main()
