"""Dimensional checks for SBML comp replacements, in the units of each source."""

import math
from collections import Counter
from functools import cache
from typing import Any, cast

import pint

from voxstrata_models.compose.format import Message, error, valid_factor, warning


@cache
def _registry() -> pint.UnitRegistry:
    return pint.UnitRegistry()


@cache
def _base(kind: str) -> tuple[float, dict[str, float]] | None:
    """Reduce SBML base kinds only. Custom SIds must use their own definition."""
    if kind in {"dimensionless", "radian", "steradian"}:
        return 1, {}
    if kind == "item":
        return 1, {"[item]": 1}
    if kind == "avogadro":
        return 6.02214076e23, {"[item]": 1, "[substance]": -1}
    if kind not in {
        "ampere",
        "becquerel",
        "candela",
        "coulomb",
        "farad",
        "gram",
        "gray",
        "henry",
        "hertz",
        "joule",
        "katal",
        "kelvin",
        "kilogram",
        "litre",
        "lumen",
        "lux",
        "metre",
        "mole",
        "newton",
        "ohm",
        "pascal",
        "second",
        "siemens",
        "sievert",
        "tesla",
        "volt",
        "watt",
        "weber",
    }:
        return None
    quantity = _registry().Quantity(1, kind).to_base_units()
    return float(quantity.magnitude), {
        k: float(cast(float, v)) for k, v in quantity.dimensionality.items()
    }


def unit_profiles(model: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Canonical dimensions and scale of each numerical symbol as read in math."""
    definitions = {d["id"]: d["factors"] for d in model["units"]}
    profiles: dict[str, dict[str, Any]] = {}

    def add(
        sid: str, numerator: str | None, divisor: str | None = "dimensionless"
    ) -> None:
        if not numerator or not divisor:
            return
        scale = 1.0
        dimensions: Counter[str] = Counter()
        for uid, sign in ((numerator, 1), (divisor, -1)):
            for factor in definitions.get(uid, [{"kind": uid}]):
                base = _base(factor["kind"])
                if base is None:
                    return
                exponent = factor.get("exponent", 1) * sign
                multiplier = factor.get("multiplier", 1)
                if multiplier <= 0:
                    return
                try:
                    scale *= (
                        base[0] * multiplier * 10.0 ** factor.get("scale", 0)
                    ) ** exponent
                except OverflowError, ZeroDivisionError:
                    return
                for dim, power in base[1].items():
                    dimensions[dim] += power * exponent
        if not math.isfinite(scale) or scale <= 0:
            return
        profiles[sid] = {
            "label": numerator
            if divisor == "dimensionless"
            else f"{numerator}/{divisor}",
            "dimension": " ".join(
                f"{dim}^{power:.12g}"
                for dim, power in sorted(dimensions.items())
                if abs(power) > 1e-12
            )
            or "dimensionless",
            "scale": scale,
        }

    volumes = {}
    for c in model["compartments"]:
        default = {1: "length_units", 2: "area_units", 3: "volume_units"}.get(
            c.get("spatial_dimensions")
        )
        unit = c.get("units") or (model.get(default) if default else None)
        volumes[c["id"]] = unit
        add(c["id"], unit)
    for s in model["species"]:
        add(
            s["id"],
            s.get("substance_units") or model.get("substance_units"),
            "dimensionless"
            if s.get("has_only_substance_units")
            else volumes.get(s.get("compartment")),
        )
    for p in model["parameters"]:
        add(p["id"], p.get("units"))
    for r in model["reactions"]:
        add(r["id"], model.get("extent_units"), model.get("time_units"))
    return profiles


def check_units(
    name: str,
    members: dict[str, str],
    keep: str,
    profiles: dict[str, dict[str, dict[str, Any]]],
    factors: dict[str, float],
    function: bool,
) -> list[Message]:
    """A local value multiplied by its factor must give a value in top units."""
    issues = []
    top = profiles[keep].get(members[keep])
    for key, value in factors.items():
        if function or key == keep or key not in members or not valid_factor(value):
            issues.append(
                error(
                    "conversion-factor",
                    f"{name} needs a positive factor on a replaced numeric member. Check '{key}'.",
                    name,
                )
            )
    if function:
        return issues
    for instance, sid in members.items():
        if instance == keep:
            continue
        local = profiles[instance].get(sid)
        pair = f"{instance}.{sid} and {keep}.{members[keep]}"
        if not top or not local:
            issues.append(
                warning("units-unknown", f"Cannot verify units for {pair}.", name)
            )
            continue
        labels = f"{local['label']} and {top['label']}"
        if local["dimension"] != top["dimension"]:
            issues.append(
                error(
                    "unit-mismatch", f"{pair} have incompatible units ({labels}).", name
                )
            )
            continue
        expected = local["scale"] / top["scale"]
        value = factors.get(instance, 1.0)
        if valid_factor(value) and not math.isclose(value, expected, rel_tol=1e-10):
            issues.append(
                error(
                    "conversion-factor",
                    f"{name} needs a conversion factor of {expected:.12g} on {instance}.{sid} ({local['label']} to {top['label']}).",
                    name,
                )
            )
    return issues
