"""Inventory of an SBML model: its elements and the ports a composition joins.

Ports are derived, not declared: every compartment and species is a port, a
constant parameter is an input, a calculated parameter (a rule, an initial
assignment or a reaction changes it) is an output. Ports carry the annotations
of the element (its controlled vocabulary terms), so that the editor suggests a
join between ports which are the same substance.
"""

import math
from functools import cache
from typing import Any

from sbmlsim_core import sbml
from sbmlutils.notes import Notes, NotesFormat

from voxstrata_models.common.annotations import MEMBRANE_TERMS
from voxstrata_models.common.ontology import curie, title
from voxstrata_models.compose.dependencies import dependencies
from voxstrata_models.compose.library import LIBRARY, LibraryModel, instance_document
from voxstrata_models.compose.units import unit_profiles
from voxstrata_models.phases import match_phase_keys, term

#: the prefixes of the qualifiers of an annotation, as the terms state them
QUALIFIERS = {"bqbiol": "BQB", "bqmodel": "BQM"}
#: the kinds of the rules which set a variable
RULES = {"assignment": "assignment_rule", "rate": "rate_rule"}


def number(value: object) -> float | None:
    """Get a number, None for an unset value, NaN or infinity.

    `sbml.inspect` states a value which is not finite as text, e.g. `NaN`.
    """
    if isinstance(value, (int, float)) and math.isfinite(value):
        return float(value)
    return None


def _snake(name: str) -> str:
    """Get the upper snake case of a camel case qualifier, `isPartOf` as `IS_PART_OF`."""
    return "".join(f"_{c}" if c.isupper() else c.upper() for c in name)


def terms(annotation: dict[str, Any] | None) -> list[dict[str, str]]:
    """Get the controlled vocabulary terms of an annotation, one per resource.

    Args:
        annotation: the annotation of an element as `CompDocument.annotation` reads
            it, None for an element without one.
    """
    found = []
    for cv_term in (annotation or {}).get("cv_terms", []):
        prefix, _, name = cv_term["qualifier"].partition(":")
        qualifier = f"{QUALIFIERS[prefix]}_{_snake(name)}"
        for resource in cv_term["resources"]:
            item = {"qualifier": qualifier, "resource": resource, "id": curie(resource)}
            if label := title(resource):
                item["title"] = label
            found.append(item)
    return found


def annotations(doc: sbml.CompDocument, sid: str) -> list[dict[str, str]]:
    """Get the controlled vocabulary terms of an element, one per resource."""
    return terms(doc.annotation(sid))


def identities(terms: list[dict[str, str]]) -> list[str]:
    """Only fall back to a parent for a known tissue or intracellular space."""
    resources = [
        a["resource"]
        for a in terms
        if a["qualifier"] in ("BQB_IS", "BQB_IS_VERSION_OF")
    ]
    keys = {term(uri) for uri in resources}
    parents = {term(a["resource"]) for a in terms if a["qualifier"] == "BQB_IS_PART_OF"}
    if "uberon:0000479" in keys and "uberon:0002107" in parents:
        resources.append("UBERON:0002107")
    # the cytosol and the mitochondria of the hepatocytes, or of the liver: its
    # metabolism is the one of its hepatocytes
    if keys & {"go:0005622", "go:0005829", "go:0005739"} and parents & {
        "cl:0000182",
        "uberon:0002107",
    }:
        resources.append("CL:0000182")
    return resources


def _compartment_type(data: dict[str, Any]) -> None:
    """Expose unambiguous ontology matches independently of local ids and labels."""
    resources = identities(data.get("annotations", []))
    if data["spatial_dimensions"] == 2:
        keys = {term(uri) for uri in resources}
        faces = [
            side
            for side, resources_of_side in MEMBRANE_TERMS.items()
            if any(term(uri) in keys for uri in resources_of_side)
        ]
        if len(faces) == 1:
            data["membrane"] = faces[0]
    elif data["units"] == "litre" and data["spatial_dimensions"] in (None, 3):
        matches = match_phase_keys(None, resources, broader=False)
        if not matches:
            matches = match_phase_keys(None, resources)
        if len(matches) == 1:
            data["phase_key"] = next(iter(matches))


def _common(doc: sbml.CompDocument, element: dict[str, Any]) -> dict[str, Any]:
    """Get the fields every element of the inventory has."""
    data: dict[str, Any] = {"id": element["id"]}
    if element.get("name") is not None:
        data["name"] = element["name"]
    if element.get("sbo_term") is not None:
        data["sbo"] = element["sbo_term"]
        if label := title(element["sbo_term"]):
            data["sbo_title"] = label
    found = annotations(doc, element["id"])
    if found:
        data["annotations"] = found
    return data


def _changed(model: dict[str, Any]) -> dict[str, str]:
    """Get the symbols a rule, an initial assignment or a reaction changes."""
    changed: dict[str, str] = {}
    for assignment in model["assignments"]:
        changed[assignment["symbol"]] = "initial_assignment"
    for rule in model["rules"]:
        if rule["kind"] in RULES:
            changed[rule["variable"]] = RULES[rule["kind"]]
    return changed


@cache
def library_phase_keys(model_id: str) -> tuple[str, ...]:
    """List unambiguous volume phases without inspecting species and reactions."""
    entry = LIBRARY[model_id]
    if entry.kind.couples:
        return ()
    doc = instance_document(entry)
    phases: set[str] = set()
    for compartment in sbml.inspect(doc.to_xml())["compartments"]:
        compartment["annotations"] = annotations(doc, compartment["id"])
        _compartment_type(compartment)
        if key := compartment.get("phase_key"):
            phases.add(str(key))
    return tuple(sorted(phases))


def model_inventory(doc: sbml.CompDocument) -> dict[str, Any]:
    """Get the inventory of an SBML model: its elements, rules and ports."""
    xml = doc.to_xml()
    model = sbml.inspect(xml)
    changed = _changed(model)
    compartments = []
    for c in model["compartments"]:
        data = _common(doc, c)
        data.update(
            size=number(c.get("size")),
            units=c.get("units"),
            constant=c.get("constant"),
            spatial_dimensions=c.get("spatial_dimensions"),
        )
        if c["id"] in changed:
            data["calculated"] = changed[c["id"]]
        _compartment_type(data)
        compartments.append(data)

    species = []
    for s in model["species"]:
        data = _common(doc, s)
        data.update(
            compartment=s.get("compartment"),
            units=s.get("substance_units"),
            only_substance=s.get("has_only_substance_units"),
            boundary=s.get("boundary_condition"),
        )
        if s.get("initial_concentration") is not None:
            data["initial_concentration"] = number(s.get("initial_concentration"))
        elif s.get("initial_amount") is not None:
            data["initial_amount"] = number(s.get("initial_amount"))
        if s["id"] in changed:
            data["calculated"] = changed[s["id"]]
        species.append(data)

    parameters = []
    for p in model["parameters"]:
        data = _common(doc, p)
        data.update(
            value=number(p.get("value")),
            units=p.get("units"),
            constant=p.get("constant"),
            role="output" if p["id"] in changed or not p.get("constant") else "input",
        )
        if p["id"] in changed:
            data["calculated"] = changed[p["id"]]
        parameters.append(data)

    reactions = []
    for r in model["reactions"]:
        data = _common(doc, r)
        data.update(
            compartment=r.get("compartment"),
            reactants=[x["species"] for x in r["reactants"]],
            products=[x["species"] for x in r["products"]],
            modifiers=[x["species"] for x in r["modifiers"]],
            formula=r.get("math"),
        )
        reactions.append(data)

    # Transport endpoints follow the flattened species, including replacements.
    pools = {s["id"]: s["compartment"] for s in species}
    for surface in compartments:
        if "membrane" in surface:
            surface["adjacent"] = sorted(
                {
                    pools[sid]
                    for r in reactions
                    if r["compartment"] == surface["id"]
                    for sid in r["reactants"] + r["products"]
                    if pools.get(sid) and pools[sid] != surface["id"]
                }
            )

    rules = [
        {
            "variable": rule["variable"],
            "kind": rule["kind"],
            "formula": rule.get("math"),
        }
        for rule in model["rules"]
        if rule["kind"] in RULES
    ]
    rules.extend(
        {"variable": a["symbol"], "kind": "initial", "formula": a.get("math")}
        for a in model["assignments"]
    )

    ports = [
        {"id": c["id"], "kind": "compartment", "units": c.get("units")}
        | {k: c[k] for k in ("name", "annotations") if k in c}
        for c in compartments
    ]
    ports.extend(
        {
            "id": s["id"],
            "kind": "species",
            "compartment": s.get("compartment"),
            "units": s.get("units"),
        }
        | {k: s[k] for k in ("name", "annotations") if k in s}
        for s in species
    )
    ports.extend(
        {"id": p["id"], "kind": p["role"], "units": p.get("units")}
        | {k: p[k] for k in ("name", "annotations") if k in p}
        for p in parameters
    )
    return {
        "id": model["id"],
        "name": model.get("name"),
        "compartments": compartments,
        "species": species,
        "parameters": parameters,
        "reactions": reactions,
        "rules": rules,
        "ports": ports,
        "unit_profiles": unit_profiles(model),
        "comp_ports": {p.id: p.id_ref for p in doc.ports() if p.id_ref is not None},
        "functions": [f["id"] for f in model["functions"]],
        "dependencies": dependencies(xml),
    }


def inventory(
    model: str | LibraryModel, args: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Get the inventory of a library model, before voxel scaling.

    Args:
        model: the id of a library model, or its entry.
        args: the arguments of a parametrized model.

    Raises:
        KeyError: for a model id which is not in the library.
    """
    entry = LIBRARY[model] if isinstance(model, str) else model
    data = model_inventory(instance_document(entry, args))
    data["model"] = entry.id
    data["kind"] = str(entry.kind)
    return data


def _notes(doc: sbml.CompDocument) -> str | None:
    """Get the XHTML body of the notes of a model."""
    notes = doc.notes()
    return None if notes is None else str(Notes(notes, NotesFormat.HTML))


def _history(doc: sbml.CompDocument) -> dict[str, Any]:
    """Get the creators, the creation and the modification dates of a model."""
    history = doc.history()
    if history is None:
        return {"creators": [], "created": None, "modified": []}
    return {
        "creators": [
            {
                "given": c.get("given_name") or None,
                "family": c.get("family_name") or None,
                "organization": c.get("organization") or None,
            }
            for c in history.get("creators", [])
        ],
        "created": history.get("created"),
        "modified": history.get("modified", []),
    }


def info(
    model: str | LibraryModel, args: dict[str, Any] | None = None
) -> dict[str, Any]:
    """Get the information of a library model: its entry, metadata, counts and units.

    The metadata, counts and units are those of the SBML of the model before voxel
    scaling.

    Args:
        model: the id of a library model, or its entry.
        args: the arguments of a parametrized model.

    Raises:
        KeyError: for a model id which is not in the library.
    """
    entry = LIBRARY[model] if isinstance(model, str) else model
    document = instance_document(entry, args)
    text = document.to_xml()
    counts = sbml.summary(text)
    return {
        "id": entry.id,
        "package": entry.package,
        "kind": str(entry.kind),
        "kind_description": entry.kind.description,
        "name": entry.name,
        "description": entry.description,
        "parameters": entry.parameters,
        "sbml": {
            "id": counts.get("id"),
            "name": counts.get("name"),
            "level": counts["level"],
            "version": counts["version"],
            "sbo": document.model_attribute("sboTerm"),
            "notes": _notes(document),
        }
        | _history(document),
        "counts": {
            "compartments": counts["compartments"],
            "species": counts["species"],
            "parameters": counts["parameters"],
            "reactions": counts["reactions"],
            "rules": counts["rules"],
            "initial_assignments": counts["assignments"],
            "events": counts["events"],
            "functions": counts["functions"],
        },
        "units": {
            "time": document.model_attribute("timeUnits"),
            "substance": document.model_attribute("substanceUnits"),
            "extent": document.model_attribute("extentUnits"),
            "volume": document.model_attribute("volumeUnits"),
        },
    }
