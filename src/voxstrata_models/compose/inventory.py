"""Inventory of an SBML model: its elements and the ports a composition joins.

Ports are derived, not declared: every compartment and species is a port, a
constant parameter is an input, a calculated parameter (a rule, an initial
assignment or a reaction changes it) is an output. Ports carry the annotations
of the element (its controlled vocabulary terms), so that the editor suggests a
join between ports which are the same substance.
"""

import math
import re
from typing import Any

import libsbml

from voxstrata_models.compose.library import LIBRARY, LibraryModel, instance_document


def _number(value: float) -> float | None:
    """Get a number, None for NaN or infinity, which an unset SBML value is."""
    return value if math.isfinite(value) else None


def _formula(math: libsbml.ASTNode | None) -> str | None:
    """Get the infix formula of a math element."""
    return libsbml.formulaToL3String(math) if math is not None else None


def _snake(name: str) -> str:
    """Get the upper snake case of a camel case qualifier, `isPartOf` as `IS_PART_OF`."""
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).upper()


def annotations(element: libsbml.SBase) -> list[dict[str, str]]:
    """Get the controlled vocabulary terms of an element, one per resource."""
    terms = []
    for k in range(element.getNumCVTerms()):
        term = element.getCVTerm(k)
        if term.getQualifierType() == libsbml.BIOLOGICAL_QUALIFIER:
            name = libsbml.BiolQualifierType_toString(term.getBiologicalQualifierType())
            qualifier = f"BQB_{_snake(name)}"
        else:
            name = libsbml.ModelQualifierType_toString(term.getModelQualifierType())
            qualifier = f"BQM_{_snake(name)}"
        terms.extend(
            {"qualifier": qualifier, "resource": term.getResourceURI(r)}
            for r in range(term.getNumResources())
        )
    return terms


def _common(element: libsbml.SBase) -> dict[str, Any]:
    """Get the fields every element of the inventory has."""
    data: dict[str, Any] = {"id": element.getId()}
    if element.isSetName():
        data["name"] = element.getName()
    if element.isSetSBOTerm():
        data["sbo"] = element.getSBOTermID()
    terms = annotations(element)
    if terms:
        data["annotations"] = terms
    return data


def _changed(model: libsbml.Model) -> dict[str, str]:
    """Get the symbols a rule, an initial assignment or a reaction changes."""
    changed: dict[str, str] = {}
    for assignment in model.getListOfInitialAssignments():
        changed[assignment.getSymbol()] = "initial_assignment"
    for rule in model.getListOfRules():
        if rule.isAssignment():
            changed[rule.getVariable()] = "assignment_rule"
        elif rule.isRate():
            changed[rule.getVariable()] = "rate_rule"
    return changed


def model_inventory(model: libsbml.Model) -> dict[str, Any]:
    """Get the inventory of an SBML model: its elements, rules and ports."""
    changed = _changed(model)
    compartments = []
    for c in model.getListOfCompartments():
        data = _common(c)
        data.update(
            size=_number(c.getSize()) if c.isSetSize() else None,
            units=c.getUnits() or None,
            constant=c.getConstant(),
            spatial_dimensions=(
                c.getSpatialDimensionsAsDouble() if c.isSetSpatialDimensions() else None
            ),
        )
        if c.getId() in changed:
            data["calculated"] = changed[c.getId()]
        compartments.append(data)

    species = []
    for s in model.getListOfSpecies():
        data = _common(s)
        data.update(
            compartment=s.getCompartment(),
            units=s.getSubstanceUnits() or None,
            only_substance=s.getHasOnlySubstanceUnits(),
            boundary=s.getBoundaryCondition(),
        )
        if s.isSetInitialConcentration():
            data["initial_concentration"] = _number(s.getInitialConcentration())
        elif s.isSetInitialAmount():
            data["initial_amount"] = _number(s.getInitialAmount())
        if s.getId() in changed:
            data["calculated"] = changed[s.getId()]
        species.append(data)

    parameters = []
    for p in model.getListOfParameters():
        data = _common(p)
        data.update(
            value=_number(p.getValue()) if p.isSetValue() else None,
            units=p.getUnits() or None,
            constant=p.getConstant(),
            role="output" if p.getId() in changed or not p.getConstant() else "input",
        )
        if p.getId() in changed:
            data["calculated"] = changed[p.getId()]
        parameters.append(data)

    reactions = []
    for r in model.getListOfReactions():
        data = _common(r)
        data.update(
            compartment=r.getCompartment() or None,
            reactants=[x.getSpecies() for x in r.getListOfReactants()],
            products=[x.getSpecies() for x in r.getListOfProducts()],
            modifiers=[x.getSpecies() for x in r.getListOfModifiers()],
            formula=_formula(r.getKineticLaw().getMath())
            if r.isSetKineticLaw()
            else None,
        )
        reactions.append(data)

    rules = [
        {
            "variable": rule.getVariable(),
            "kind": "rate" if rule.isRate() else "assignment",
            "formula": _formula(rule.getMath()),
        }
        for rule in model.getListOfRules()
        if rule.isAssignment() or rule.isRate()
    ]
    rules.extend(
        {
            "variable": a.getSymbol(),
            "kind": "initial",
            "formula": _formula(a.getMath()),
        }
        for a in model.getListOfInitialAssignments()
    )

    ports = [
        {"id": c["id"], "kind": "compartment", "units": c["units"]}
        | ({"annotations": c["annotations"]} if "annotations" in c else {})
        for c in compartments
    ]
    ports.extend(
        {
            "id": s["id"],
            "kind": "species",
            "compartment": s["compartment"],
            "units": s["units"],
        }
        | ({"annotations": s["annotations"]} if "annotations" in s else {})
        for s in species
    )
    ports.extend(
        {"id": p["id"], "kind": p["role"], "units": p["units"]}
        | ({"annotations": p["annotations"]} if "annotations" in p else {})
        for p in parameters
    )
    return {
        "id": model.getId(),
        "name": model.getName() or None,
        "compartments": compartments,
        "species": species,
        "parameters": parameters,
        "reactions": reactions,
        "rules": rules,
        "ports": ports,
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
    data = model_inventory(instance_document(entry, args).getModel())
    data["model"] = entry.id
    data["kind"] = str(entry.kind)
    return data
