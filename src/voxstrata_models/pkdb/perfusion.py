"""Conservative, idealized paths between PBPK inflows and terminal tissue."""

import re
from typing import Any

from sbmlsim_core import sbml

from voxstrata_models.common.document import add_math, flag
from voxstrata_models.pkdb import body

# Parallel paths, transit cells per path. A common final cell contains the
# original exchange, metabolism and venous return. No extra blood volume.
PATHS = {"sinusoid": (1, 7), "lobulus": (6, 3), "capillary": (1, 7)}


def distribute(
    doc: sbml.CompDocument, ports: list[dict[str, Any]], geometry: str
) -> None:
    """Divide each inflow pool into equal-volume stages and split flow equally.

    Preserve the original arterial and portal kinetic laws, including shunt,
    blood partition and hematocrit factors. A transit flux uses the upstream
    concentration with the same flow coefficients. Each flux occurs once as
    loss and once as gain. The terminal pool keeps the original species ID.
    """
    paths, steps = PATHS[geometry]
    stages = steps + 1
    model = sbml.inspect(doc.to_xml())
    formulas = {r["id"]: r["math"] for r in model["reactions"]}
    initial = {a["symbol"]: a["math"] for a in model["assignments"]}
    feeds: dict[str, list[dict[str, Any]]] = {}
    for port in ports:
        if port["tree"] in ("A", "P"):
            feeds.setdefault(port["target"], []).append(port)

    volumes: dict[str, str] = {}
    starts: dict[str, str] = {}
    species: list[dict[str, Any]] = []
    reactions: list[dict[str, Any]] = []
    for target, inputs in feeds.items():
        volume = doc.attribute(target, "compartment")
        if (
            not volume
            or flag(doc, target, "hasOnlySubstanceUnits")
            or doc.attribute(target, "initialAmount")
        ):
            raise ValueError(f"{target} needs an initial concentration for {geometry}.")
        terminal = f"{volume}_terminal"
        transit = f"{volume}_transit"
        volumes[terminal] = f"{volume} / {stages} dimensionless"
        volumes[transit] = f"{volume} / {stages * paths} dimensionless"
        units = doc.attribute(volume, "units") or "litre"
        for compartment in (terminal, transit):
            if doc.element(compartment) is None:
                doc.add_element(
                    "compartment",
                    compartment,
                    attributes={"constant": "true", "units": units},
                )
        doc.set_attribute(target, "compartment", terminal)
        for port in inputs:
            sid = port["reaction"]
            if port["source"] not in port["inputs"]:
                raise ValueError(f"No direct source concentration in {sid}.")
            doc.remove_element(sid)
            port["branches"] = []

        for path in range(paths):
            cells = [f"{target}_path{path + 1}_{i + 1}" for i in range(steps)]
            for i, cell in enumerate(cells):
                species.append(
                    {
                        "id": cell,
                        "compartment": transit,
                        "initial_concentration": float(
                            doc.attribute(target, "initialConcentration") or 0
                        ),
                        "substance_units": doc.attribute(target, "substanceUnits")
                        or doc.model_attribute("substanceUnits"),
                    }
                )
                if target in initial:
                    starts[cell] = initial[target]
                terms = []
                for port in inputs:
                    sid, donor = port["reaction"], port["source"]
                    law = formulas[sid]
                    if not i:
                        branch = sid if path == 0 else f"{sid}_path{path + 1}"
                        reactions.append(
                            {
                                "id": branch,
                                "equation": f"{donor} -> {cell}",
                                "math": f"({law}) / {paths} dimensionless",
                                "reversible": False,
                            }
                        )
                        port["branches"].append({"reaction": branch, "target": cell})
                    terms.append("(" + re.sub(rf"\b{donor}\b", cell, law) + ")")
                receiver = cells[i + 1] if i + 1 < steps else target
                reactions.append(
                    {
                        "id": f"J_{cell}",
                        "equation": f"{cell} -> {receiver}",
                        "math": f"({' + '.join(terms)}) / {paths} dimensionless",
                        "reversible": False,
                    }
                )
    # Build just the new reactions and states. Existing annotations, assignment
    # rules and tissue equations remain on their original elements.
    fragment = sbml.build(
        {"level3_formulas": True, "species": species, "reactions": reactions}
    )
    for item in [*species, *reactions]:
        doc.copy_element(item["id"], source=fragment)
    add_math(doc, {}, {**volumes, **starts})


def boundary_driver(
    doc: sbml.CompDocument,
    shared: set[str],
    foreign: set[str],
    ports: list[dict[str, Any]],
    values: dict[str, float],
) -> list[dict[str, str]]:
    """Replace organ equations with the body side of an external tissue interface.

    Inlet reactions withdraw the original amount from the circulation. Returned
    rates, including urine and bile, are inputs from the external tissue solver.
    """
    index = body._Body(doc)
    reactions: list[dict[str, Any]] = []
    returns = []
    by_id = {p["reaction"]: p for p in ports}
    for r in sbml.inspect(doc.to_xml())["reactions"]:
        sid = r["id"]
        left, right = [
            [p for p in r[side] if p["species"] in foreign]
            for side in ("reactants", "products")
        ]
        if not left and not right:
            continue
        if len(left + right) != 1 or (left + right)[0]["stoichiometry"] != 1:
            raise ValueError(f"Unsupported boundary stoichiometry in {sid}.")
        endpoint = (left + right)[0]["species"]
        port = by_id.get(sid)
        if port and port["tree"] in ("A", "P"):
            if not left or not set(port["inputs"]) <= foreign:
                raise ValueError(f"Unsupported inlet law in {sid}.")
            law = r["math"]
        else:
            law = f"flux_{sid}"
            returns.append(
                {
                    "id": law,
                    "reaction": sid,
                    "species": endpoint,
                    "direction": "loss" if left else "gain",
                }
            )
            if port:
                port["flux"] = law
                returns[-1]["tree"] = port["tree"]
        reactions.append(
            {
                "id": sid,
                "equation": f"{endpoint} ->" if left else f"-> {endpoint}",
                "math": law,
                "reversible": False,
            }
        )

    for sid, kind in index.kinds.items():
        for rule in index.rules.get(sid, []):
            doc.remove_element(sid, by=body.BY[rule])
        if sid not in shared:
            doc.remove_element(sid)
        elif sid not in foreign:
            boundary_value(doc, sid, kind, values)
    for entry in returns:
        doc.add_element(
            "parameter", entry["id"], attributes={"constant": "true", "value": "0"}
        )
    fragment = sbml.build({"level3_formulas": True, "reactions": reactions})
    for reaction in reactions:
        doc.copy_element(reaction["id"], source=fragment)
    return returns


def boundary_value(
    doc: sbml.CompDocument, sid: str, kind: str, values: dict[str, float]
) -> None:
    """Initialize an external symbol without integrating it a second time."""
    if kind == "species":
        doc.set_attribute(sid, "boundaryCondition", "true")
        doc.set_attribute(sid, "initialAmount", None)
        attribute = "initialConcentration"
    else:
        attribute = "size" if kind == "compartment" else "value"
        doc.set_attribute(sid, "constant", "true")
    doc.set_attribute(sid, attribute, body._value(values, sid, "interface"))
