"""Connect hepatic biliary export to the body bile pool and intestinal lumen."""

import math
from typing import Any

from sbmlsim_core import sbml

from voxstrata_models.common.document import add_math, real
from voxstrata_models.pkdb.body import BILE

# Scenario values, not fitted parameters. The original fasted kinetics are
# unchanged. FED is a model input unless a biliary challenge is requested.
DEFAULT: dict[str, Any] = {
    "mode": "source",
    "factor": 2.0,
    "times": [0.0],
    "duration": 60.0,
}


def settings(value: object) -> dict[str, Any]:
    """Validate a biliary stimulus. Overlapping meals share a single fed state."""
    if not isinstance(value, dict) or value.keys() - DEFAULT.keys():
        raise ValueError("Invalid bile settings.")
    spec = DEFAULT | value
    if spec["mode"] not in ("source", "fasted", "fed", "meals"):
        raise ValueError("Choose source, fasted, fed or meals for bile emptying.")

    def number(x: object) -> bool:
        return (
            isinstance(x, (int, float))
            and not isinstance(x, bool)
            and -1e308 < x < 1e308
        )

    if not number(spec["factor"]) or spec["factor"] < 1:
        raise ValueError("Fed bile emptying factor must be at least one.")
    if not number(spec["duration"]) or spec["duration"] <= 0:
        raise ValueError("Meal duration must be positive in minutes.")
    starts = spec["times"]
    if (
        not isinstance(starts, list)
        or not 1 <= len(starts) <= 64
        or not all(
            number(x) and x >= 0 and math.isfinite(x + spec["duration"]) for x in starts
        )
    ):
        raise ValueError("Supply 1 to 64 nonnegative meal times in minutes.")
    if len(set(starts)) != len(starts):
        raise ValueError("Meal times must be distinct.")
    return {**spec, "times": sorted(starts)}


def _signal(doc: sbml.CompDocument, spec: dict[str, Any]) -> str:
    mode = spec["mode"]
    if mode == "source" and doc.element("FED") is not None:
        return "piecewise(0 dimensionless, FED < 0 dimensionless, 1 dimensionless, FED > 1 dimensionless, FED)"
    if mode == "meals":
        if doc.model_attribute("timeUnits") != "min":
            raise ValueError("Timed meals require a PBPK time unit of min.")
        windows = [
            f"(time >= {t} min && time < {t + spec['duration']} min)"
            for t in spec["times"]
        ]
        return f"piecewise(1 dimensionless, {' || '.join(windows)}, 0 dimensionless)"
    return "1 dimensionless" if mode == "fed" else "0 dimensionless"


def connect(doc: sbml.CompDocument, spec: dict[str, Any]) -> dict[str, Any] | None:
    """Retain the source bile store and drain each solute into its original gut segment."""
    if doc.element(BILE) is None:
        return None
    pools = {
        e.id
        for e in doc.elements()
        if e.kind == "species" and e.id and doc.attribute(e.id, "compartment") == BILE
    }
    if not pools:
        return None
    drains = {}
    for element in doc.elements():
        sid = element.id
        if element.kind != "reaction" or not sid:
            continue
        endpoints = {p.role: p.species for p in doc.participants(sid)}
        pool = endpoints.get("reactant")
        if pool not in pools:
            continue
        if (
            not pool
            or pool in drains
            or "product" not in endpoints
            or set(doc.formula_ids(sid)) != {pool, BILE, "k_bile"}
        ):
            raise ValueError(f"Unsupported bile drainage reaction {sid}.")
        drains[pool] = {
            "reaction": sid,
            "target": endpoints["product"],
            "law": f"Q_bile * {pool}",
        }
    if drains.keys() != pools:
        raise ValueError("Each bile pool needs a single intestinal drain.")

    # Effective clearance of the source reservoir. A meal changes emptying,
    # never the transporter law or the amount entering via the B root.
    doc.add_element(
        "parameter",
        "bile_fed_factor",
        attributes={
            "constant": "true",
            "units": "dimensionless",
            "value": str(spec["factor"]),
        },
    )
    doc.add_element(
        "parameter",
        "bile_food",
        attributes={"constant": "false", "units": "dimensionless"},
    )
    doc.add_element(
        "parameter", "Q_bile", attributes={"constant": "false", "units": "l_per_min"}
    )
    signal = _signal(doc, spec)
    law = "k_bile * Vbile * (1 dimensionless + (bile_fed_factor - 1 dimensionless) * bile_food)"
    add_math(
        doc,
        {
            "bile_food": ("Biliary food stimulus", signal),
            "Q_bile": ("Effective gallbladder emptying [l/min]", law),
        },
        {},
    )
    for drain in drains.values():
        doc.set_math(drain["reaction"], sbml.formula_mathml(drain["law"]))
    return {
        "settings": spec,
        "pool": BILE,
        "signal": signal,
        "law": law,
        "drains": drains,
        "k_bile": real(doc, "k_bile", "value"),
        "fed": real(doc, "FED", "value") if doc.element("FED") else None,
    }


def outlets(
    doc: sbml.CompDocument, info: dict[str, Any], formulas: dict[str, str]
) -> list[dict[str, Any]]:
    """Only transport reactions actually secreting into bile create a B outlet."""
    ports = []
    for sid, law in formulas.items():
        if not sid.startswith("LI__"):
            continue
        endpoints = {p.role: p.species for p in doc.participants(sid)}
        pool = endpoints.get("product")
        if pool not in info["drains"]:
            continue
        ports.append(
            {
                "organ": "liver",
                "tree": "B",
                "flow": "B outlet",
                "reaction": sid,
                "source": endpoints["reactant"],
                "target": pool,
                "law": law,
                "inputs": sorted(doc.formula_ids(sid)),
            }
        )
    return ports
