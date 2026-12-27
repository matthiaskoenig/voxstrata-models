"""Tissue generators and Julia vessel sets. Preview coordinates never enter a study."""

import csv
import json
import os
from functools import cache
from importlib import import_module
from importlib.util import find_spec
from pathlib import Path
from typing import Any

import numpy as np

CHANNEL = "Pressure_channel_8"
LOBULUS = "Voxel_lobulus"
CUBE = "Cube_quad_10"
TREES = ("A", "P", "V", "B")
LABELS = ("parenchyma", *TREES)
SETS = {
    f"{prefix}_{size}": (shape, size)
    for prefix, shape, sizes in (
        ("Cube_quad", "cube", (10, 100, 1000, 10000, 100000)),
        ("Liver", "liver", (10, 100, 1000, 10000)),
    )
    for size in sizes
}


# Only vessel sets have tree roots for PBPK organs.
GEOMETRY_LABELS = {
    **dict.fromkeys(SETS, LABELS),
    CHANNEL: ("parenchyma",),
    LOBULUS: ("parenchyma",),
}


def canonical_library(identifier: str) -> str:
    """Upgrade the retired rectangle preset before validating a saved board."""
    return CUBE if identifier == "Rectangle_quad_10" else identifier


@cache
def _bundled() -> dict[str, Any]:
    """Load fixture data only when the editor asks for previews."""
    return json.loads((Path(__file__).parent / "data/domain_previews.json").read_text())


def _directory(identifier: str) -> Path | None:
    root = os.getenv("VOXSTRATA_DOMAIN_ROOT")
    if not root or identifier in _bundled():
        return None
    path = Path(root) / identifier / "julia"
    if all(
        (path / f"{tag}{suffix}").is_file()
        for tag in TREES
        for suffix in (".lg", "_nodes.csv")
    ):
        return path
    if find_spec("pyarrow") is not None:
        for folder in (path.parent / "graphs", path.parent):
            if all((folder / f"{tag}.arrow").is_file() for tag in TREES):
                return folder
    return None


def domain_library() -> list[dict[str, Any]]:
    """List tissue generators and vessel sets."""
    presets = [
        {
            "id": identifier,
            "name": f"{shape.title()} {size}",
            "shape": shape,
            "size": size,
            "trees": list(TREES),
            "edges": dict.fromkeys(TREES, 2 * size + (3 if shape == "liver" else 1)),
            "labels": list(LABELS),
            "preview": identifier in _bundled() or _directory(identifier) is not None,
        }
        for identifier, (shape, size) in SETS.items()
    ]
    presets.insert(
        0,
        {
            "id": CHANNEL,
            "name": "1D sinusoid",
            "shape": "channel",
            "size": 8,
            "trees": [],
            "edges": {},
            "labels": list(GEOMETRY_LABELS[CHANNEL]),
            "preview": True,
        },
    )
    presets.insert(
        0,
        {
            "id": LOBULUS,
            "name": "Voxel lobulus",
            "shape": "lobulus",
            "size": 1,
            "trees": [],
            "edges": {},
            "labels": list(GEOMETRY_LABELS[LOBULUS]),
            "preview": True,
        },
    )
    return presets


def arrow_segments(path: Path) -> np.ndarray:
    """Read the physical branches of an Arrow tree, excluding the virtual root and self-loops."""
    # Only the optional Arrow data source requires pyarrow.
    pa = import_module("pyarrow")
    with pa.memory_map(str(path), "r") as source:
        table = pa.ipc.open_file(source).read_all()
        ids = table["nodes_ids"].drop_null().to_numpy()
        coords = (
            table["nodes_coordinates"]
            .drop_null()
            .combine_chunks()
            .flatten()
            .to_numpy()
            .reshape(-1, 3)
        )
        ends = (
            table["all_edges"]
            .drop_null()
            .combine_chunks()
            .flatten()
            .to_numpy()
            .reshape(-1, 2)
        )
        edges = ends[(ends[:, 0] != ends[:, 1]) & (ends != 0).all(axis=1)]
        order = np.argsort(ids)
        indices = order[np.searchsorted(ids, edges, sorter=order)]
        if len(coords) != len(ids) or not np.array_equal(ids[indices], edges):
            raise ValueError("Invalid tree endpoints.")
        return coords[indices].reshape(-1, 6)


def _segments(directory: Path, tag: str) -> np.ndarray:
    if (directory / f"{tag}.arrow").is_file():
        return arrow_segments(directory / f"{tag}.arrow")
    with (directory / f"{tag}_nodes.csv").open(newline="") as stream:
        rows = csv.reader(stream)
        next(rows, None)
        nodes = {index: [float(x), float(y), float(z)] for index, x, y, z in rows}
    with (directory / f"{tag}.lg").open(newline="") as stream:
        rows = csv.reader(stream)
        next(rows, None)
        return np.asarray([nodes[a] + nodes[b] for a, b in rows])


def _main_branches(lines: np.ndarray, limit: int = 512) -> np.ndarray:
    """Keep connected trunks by ranking each branch by its downstream edge count."""
    if len(lines) <= limit:
        return lines
    _, nodes = np.unique(lines.reshape(-1, 3), axis=0, return_inverse=True)
    start, end = nodes.reshape(-1, 2).T
    # Drainage graphs may point toward their root instead of away from it.
    if np.bincount(end).max() > 1:
        start, end = end, start
    if np.bincount(end).max() > 1:
        raise ValueError("Expected a directed tree for the domain preview.")
    incoming = np.full(nodes.max() + 1, -1, dtype=int)
    incoming[end] = np.arange(len(lines))
    parent = incoming[start]
    pending = np.bincount(parent[parent >= 0], minlength=len(lines))
    leaves = np.flatnonzero(pending == 0)
    sizes = np.ones(len(lines), dtype=int)
    while leaves.size:
        parents = parent[leaves]
        valid = parents >= 0
        np.add.at(sizes, parents[valid], sizes[leaves[valid]])
        np.subtract.at(pending, parents[valid], 1)
        candidates = np.unique(parents[valid])
        leaves = candidates[pending[candidates] == 0]
    if pending.any():
        raise ValueError("Cycle in domain preview tree.")
    # Every parent outranks its children. The retained set includes all
    # intervening segments, even when a short branch connects two long ones.
    return lines[sizes.argsort(kind="stable")[-limit:]]


def domain_preview(identifier: str) -> dict[str, Any]:
    """Center all trees at one scale, retaining connected branches for large sets."""
    identifier = canonical_library(identifier)
    if not isinstance(identifier, str) or identifier not in GEOMETRY_LABELS:
        raise ValueError("Unknown domain library ID.")
    if identifier in (CHANNEL, LOBULUS):
        return {"id": identifier, "segments": {}}
    raw = _bundled().get(identifier)
    if raw is None:
        directory = _directory(identifier)
        if directory is None:
            return {"id": identifier, "segments": {}}
        try:
            raw = {tag: _segments(directory, tag) for tag in TREES}
        except (OSError, KeyError, IndexError, ValueError, csv.Error) as err:
            raise ValueError(f"Cannot read the trees of {identifier}.") from err
    trees = {tag: np.asarray(edges).reshape(-1, 2, 3) for tag, edges in raw.items()}
    if not all(lines.size and np.isfinite(lines).all() for lines in trees.values()):
        raise ValueError(f"Invalid tree coordinates in {identifier}.")
    low = np.min([tree.min(axis=(0, 1)) for tree in trees.values()], axis=0)
    high = np.max([tree.max(axis=(0, 1)) for tree in trees.values()], axis=0)
    center = (high + low) / 2
    scale = (high - low).max() or 1
    segments = {}
    for tag, lines in trees.items():
        lines = _main_branches(lines)
        segments[tag] = (
            ((lines - center) / scale + 0.5).reshape(-1, 6).round(5).tolist()
        )
    return {"id": identifier, "segments": segments}
