r"""The equations of an SBML model, typeset in LaTeX as the reports of sbml4humans.

`OdeSystem` of sbmlsim-core reads the model and typesets its equations: the initial
values, the assignments, the rates of the reactions, the ODEs, the algebraic rules,
the events and the function definitions. Every symbol of a compartment, species,
parameter or reaction is wrapped in `\htmlData{pk=<id>}{...}` with its id, so that
the editor links a symbol of an equation to its element.
"""

from typing import Any

import libsbml
from sbmlsim_core import OdeSystem

from voxstrata_models.compose.inventory import number

#: the sections of the equations, in the order of a report
SECTIONS = (
    "initial",
    "assignments",
    "reactions",
    "odes",
    "algebraic",
    "events",
    "functions",
)


def _symbol(element: libsbml.SBase, kind: str) -> dict[str, Any]:
    """Get the symbol of an element: its id, name, kind, units, value and constant."""
    units: str | None = None
    value: float | None = None
    constant = False
    if isinstance(element, libsbml.Compartment):
        units = element.getUnits() or None
        value = number(element.getSize()) if element.isSetSize() else None
        constant = element.getConstant()
    elif isinstance(element, libsbml.Species):
        units = element.getSubstanceUnits() or None
        if element.isSetInitialConcentration():
            value = number(element.getInitialConcentration())
        elif element.isSetInitialAmount():
            value = number(element.getInitialAmount())
        constant = element.getConstant()
    elif isinstance(element, libsbml.Parameter):
        units = element.getUnits() or None
        value = number(element.getValue()) if element.isSetValue() else None
        constant = element.getConstant()
    return {
        "id": element.getId(),
        "name": element.getName() or None,
        "kind": kind,
        "units": units,
        "value": value,
        "constant": constant,
    }


def symbols(model: libsbml.Model) -> dict[str, dict[str, Any]]:
    """Get the compartments, species, parameters and reactions of a model by id."""
    lists = (
        ("compartment", model.getListOfCompartments()),
        ("species", model.getListOfSpecies()),
        ("parameter", model.getListOfParameters()),
        ("reaction", model.getListOfReactions()),
    )
    return {
        element.getId(): _symbol(element, kind)
        for kind, elements in lists
        for element in elements
    }


def equations(document: libsbml.SBMLDocument) -> dict[str, Any]:
    """Get the equations of the model of a document, typeset in LaTeX.

    Returns:
        `sections`: the equations by section (`SECTIONS`), each with its `lhs`, its
        `lines`, its `origin` and the id of its `variable`; `unsupported`: the
        elements which the ODEs leave out; `warnings`: the warnings of the export;
        `symbols`: the elements by their ids.
    """
    model = document.getModel()
    table = symbols(model)
    system = OdeSystem.from_sbml(libsbml.writeSBMLToString(document).encode("utf-8"))
    typeset = system.typeset({"symbols": {sid: sid for sid in table}})
    return {
        "sections": {section: typeset.get(section, []) for section in SECTIONS},
        "unsupported": typeset.get("unsupported", []),
        "warnings": typeset.get("exportWarnings", []),
        "symbols": table,
    }


def markdown(document: libsbml.SBMLDocument) -> str:
    """Get the ODE system of the model of a document as markdown."""
    sbml = libsbml.writeSBMLToString(document).encode("utf-8")
    return OdeSystem.from_sbml(sbml).render("markdown")
