"""Small, linkable run records. No field arrays or WebGPU needed to read them."""

import json
from html import escape
from math import prod
from pathlib import Path
from string import Template
from typing import Any
from urllib.parse import urlencode

from voxstrata_models.compose.runner import Simulator


def _facts(title: str, rows: list[tuple[str, str]]) -> str:
    values = "".join(
        f"<dt>{escape(label)}</dt><dd>{escape(value)}</dd>" for label, value in rows
    )
    return f"<section><h2>{escape(title)}</h2><dl>{values}</dl></section>"


def _name(info: dict[str, Any]) -> str:
    lobulus = info.get("lobulus")
    if info["high_quality"] and lobulus:
        shape = "stack" if lobulus["layers"] else "slab"
        shift = "Randomized" if lobulus["jitter"] else "Regular"
        return f"{shift} lobulus {shape}"
    return str(info["composition"])


def _studio(info: dict[str, Any], *, flow: bool) -> str:
    query = {
        "store": f"runs/{info['id']}/result.zarr",
        "p1.var": "S",
        "time": str(info["duration_s"]),
    }
    if flow:
        query.update(info["flow_view"])
    return "/studio/?" + escape(urlencode(query))


def _links(info: dict[str, Any]) -> str:
    links = ""
    if info["grid"]["dims"][2] > 1:
        links += f'<a class="primary" href="{_studio(info, flow=True)}">3D flow</a>'
    return links + f'<a href="{_studio(info, flow=False)}">2D slice</a>'


def _entry(info: dict[str, Any]) -> str:
    grid = info["grid"]
    name = escape(_name(info))
    stamp = escape(info["created"][:19].replace("T", " "))
    return f"""<article><div><h2><a href="{info["id"]}/">{name}</a></h2>
    <p>{grid["voxel_um"]:g} µm · {prod(grid["dims"]):,} voxels · {info["duration_s"]:g} s · {info["frames"]} frames</p>
    <small>{stamp} UTC · {escape(info["host"])} · {escape(info["device"].upper())}</small></div>
    <nav>{_links(info)}<a href="{info["id"]}/">Run info</a></nav></article>"""


def _record(info: dict[str, Any], summary: dict[str, Any]) -> str:
    grid = info["grid"]
    dims = " × ".join(str(n) for n in grid["dims"])
    geometry = [
        ("Grid", dims),
        ("Voxels", f"{prod(grid['dims']):,}"),
        ("Edge", f"{grid['voxel_um']:g} µm"),
    ]
    spec = info["lobulus"]
    if spec:
        geometry.extend(
            [("Radius", f"{spec['radius_um']} µm"), ("Rings", str(spec["rings"]))]
        )
        if spec.get("layers"):
            geometry.append(("Layers", str(spec["layers"])))
        elif spec.get("height_um"):
            geometry.append(("Height", f"{spec['height_um']} µm"))
        if spec.get("jitter"):
            geometry.extend(
                [("Random shift", f"{spec['jitter']:.0%}"), ("Seed", str(spec["seed"]))]
            )
    schedule = [
        ("Simulated", f"{info['duration_s']:g} s"),
        ("Output frames", str(info["frames"])),
        ("Transport step", f"{info['dt_s']:g} s"),
        ("Cell step", f"{info['split_step_s']:g} s"),
        ("Cell steps", f"{summary['cells']['split_steps']:,}"),
    ]
    compute = [
        ("Host", info["host"]),
        ("Device", info["device"].upper()),
        ("CPU threads", str(info["threads"])),
        ("Precision", info["precision"]),
        ("Solver runtime", f"{info['runtime_s']:.2f} s"),
    ]
    perfusion = summary["perfusion"]
    balance = [
        (
            "Max transport residual",
            f"{max(abs(t['residual']) for t in summary['transport']):.3g}",
        )
    ]
    if perfusion:
        for boundary in perfusion.get("held", []):
            balance.append(
                (
                    boundary["tag"],
                    f"{boundary['pressure_pa']:g} Pa · {boundary['flow_um3_per_s'] / 1e6:+.3f} nL/s",
                )
            )
        if perfusion.get("imbalance") is not None:
            balance.append(("Flow imbalance", f"{perfusion['imbalance']:.3g}"))
    cards = (
        _facts("Geometry", geometry)
        + _facts("Time course", schedule)
        + _facts("Execution", compute)
        + _facts("Balance", balance)
    )
    return f"""<p>{escape(info["composition"])} · {escape(info["created"][:19].replace("T", " "))} UTC</p>
    <nav>{_links(info)}<a href="study.json">Study JSON</a><a href="summary.json">Solver summary</a></nav>
    <div class="cards">{cards}</div><p>Run ID <code>{escape(info["id"])}</code></p>"""


def run_page(sim: Simulator, run_id: str | None) -> bytes:
    """Render the saved runs or one published record on the builder origin."""
    if run_id is None:
        runs = sim.history()
        title = "Saved simulations"
        body = ""
        for quality, label in (
            (True, "High-resolution volumes"),
            (False, "Other runs"),
        ):
            entries = "".join(
                _entry(run) for run in runs if run["high_quality"] == quality
            )
            if entries:
                body += f"<h3>{label}</h3>{entries}"
        body = body or "<p>No completed runs yet.</p>"
    else:
        info = sim.details(run_id)
        summary = json.loads((sim.store(run_id).parent / "summary.json").read_text())
        title = _name(info)
        body = _record(info, summary)
    template = Template(Path(__file__).with_name("runs.html").read_text())
    return template.substitute(title=escape(title), body=body).encode()
