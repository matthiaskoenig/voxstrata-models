"""Portable voxel editions of the ideal-lobule studies shipped with Voxstrata."""

import json
from math import gcd
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any


def _write(path: Path, data: dict[str, Any]) -> None:
    path.write_text(
        json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )


def _local(parent: Path, name: str, root: Path) -> Path:
    path = (parent / name).resolve()
    if not path.is_relative_to(root) or not path.is_file():
        raise ValueError(f"Missing or external study input: {name}")
    return path


def _convert(source: Path, root: Path, target: Path, edge: int) -> None:
    """Follow contracts::lobule_voxel_study for the fixed-step fixture set."""
    study = json.loads(source.read_text())
    scene = json.loads(_local(source.parent, study["scene"], root).read_text())
    if (
        study["version"] != "study/1"
        or scene["version"] != "scene/1"
        or scene["mesh"]["format"] != "lobules"
        or scene.get("maps")
        or study["time"].get("adaptive")
        or "voxel" in study
        or "bile" in study
        or "perfusion" not in study
    ):
        raise ValueError(
            f"Expected a self-contained fixed-step perfused lobule study: {source}"
        )
    inlet = scene["mesh"]["corner"]["tag"]
    for field in study["fields"]:
        boundaries = field.get("boundaries")
        if not boundaries or any(
            b["tag"] != inlet or "dirichlet" not in b for b in boundaries
        ):
            raise ValueError(
                f"{source}: {field['id']} needs portal Dirichlet boundaries."
            )
    target.mkdir(parents=True)
    study["scene"] = "scene.json"
    _write(target / "scene.json", scene)
    for key in ("k_along", "direction"):
        study["perfusion"].pop(key, None)
    cells = study.get("cells")
    if cells:
        model = _local(source.parent, cells["model"], root)
        (target / "cell.xml").write_bytes(model.read_bytes())
        cells["model"] = "cell.xml"
        # Both solvers use the same transport step. A coupling interval consists
        # of two whole transport halves, also where an output cuts it short.
        time = study["time"]
        intervals = [cells["split_step"], time["end"], *time["outputs"]]
        ticks = [round(x * 1_000_000) for x in intervals]
        step = gcd(round(2_000_000 * time["dt"]), *ticks) / 2_000_000
        if not step or step < time["dt"] / 100:
            raise ValueError(f"{source}: incompatible time grid for cell coupling.")
        time["dt"] = step
    _write(target / "comparison.study.json", study)
    for key in ("solver", "mesh", "result"):
        study.pop(key, None)
    voxel: dict[str, Any] = {"voxel_um": edge, "precision": "single"}
    if cells:
        cells.pop("outputs", None)
        cells["solver"] = "batched"
        if cells.get("rtol", 1e-6) < 1e-4:
            voxel["precision"] = "double"
    else:
        voxel["curve_dt"] = study["time"]["dt"]
    study["voxel"] = voxel
    _write(target / "study.json", study)


def export_lobules(testdata: Path, output: Path, edge: int = 10) -> int:
    """Export the two Voxstrata lobule suites without changing the source checkout."""
    if edge <= 0:
        raise ValueError("Use a positive voxel edge in µm.")
    if output.exists():
        raise ValueError(f"Choose a fresh output directory instead of {output}.")
    root = testdata.resolve()
    sources = [
        path
        for suite in ("lobules", "lobules3d")
        for path in sorted((root / "studies" / suite).glob("*.study.json"))
    ]
    if not sources:
        raise ValueError(f"No Voxstrata lobule studies under {root}/studies.")
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        entries = {}
        for source in sources:
            name = source.parent.name + "/" + source.name.removesuffix(".study.json")
            _convert(source, root, Path(tmp) / name, edge)
            entries[name] = {
                "source": source.relative_to(root).as_posix(),
                "voxel": f"{name}/study.json",
                "comparison": f"{name}/comparison.study.json",
            }
        _write(Path(tmp) / "index.json", {"voxel_um": edge, "studies": entries})
        Path(tmp).rename(output)
    return len(sources)
