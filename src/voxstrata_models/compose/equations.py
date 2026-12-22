r"""The equations of an SBML model, typeset in LaTeX as the reports of sbml4humans.

`OdeSystem` of sbmlsim-core reads the model and typesets its equations: the initial
values, the assignments, the rates of the reactions, the ODEs, the algebraic rules,
the events and the function definitions. Every symbol of a compartment, species,
parameter or reaction is wrapped in `\htmlData{pk=<id>}{...}` with its id, so that
the editor links a symbol of an equation to its element.
"""

from typing import Any

from sbmlsim_core import OdeSystem, sbml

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


#: the lists of the elements with a symbol in what `sbml.inspect` reads of a model
SYMBOLS = (
    ("compartment", "compartments"),
    ("species", "species"),
    ("parameter", "parameters"),
    ("reaction", "reactions"),
)


def _symbol(element: dict[str, Any], kind: str) -> dict[str, Any]:
    """Get the symbol of an element: its id, name, kind, units, value and constant."""
    units: str | None = None
    value: float | None = None
    if kind == "compartment":
        units = element.get("units")
        value = number(element.get("size"))
    elif kind == "species":
        units = element.get("substance_units")
        if element.get("initial_concentration") is not None:
            value = number(element.get("initial_concentration"))
        else:
            value = number(element.get("initial_amount"))
    elif kind == "parameter":
        units = element.get("units")
        value = number(element.get("value"))
    return {
        "id": element["id"],
        "name": element.get("name"),
        "kind": kind,
        "units": units,
        "value": value,
        "constant": kind != "reaction" and bool(element.get("constant")),
    }


def symbols(document: sbml.CompDocument) -> dict[str, dict[str, Any]]:
    """Get the compartments, species, parameters and reactions of a model by id."""
    model = sbml.inspect(document.to_xml())
    return {
        element["id"]: _symbol(element, kind)
        for kind, key in SYMBOLS
        for element in model[key]
    }


def equations(document: sbml.CompDocument) -> dict[str, Any]:
    """Get the equations of the model of a document, typeset in LaTeX.

    Returns:
        `sections`: the equations by section (`SECTIONS`), each with its `lhs`, its
        `lines`, its `origin` and the id of its `variable`; `unsupported`: the
        elements which the ODEs leave out; `warnings`: the warnings of the export;
        `symbols`: the elements by their ids.
    """
    table = symbols(document)
    system = OdeSystem.from_sbml(document.to_xml().encode("utf-8"))
    typeset = system.typeset({"symbols": {sid: sid for sid in table}})
    return {
        "sections": {section: typeset.get(section, []) for section in SECTIONS},
        "unsupported": typeset.get("unsupported", []),
        "warnings": typeset.get("exportWarnings", []),
        "symbols": table,
    }


def markdown(document: sbml.CompDocument) -> str:
    """Get the ODE system of the model of a document as markdown."""
    return OdeSystem.from_sbml(document.to_xml().encode("utf-8")).render("markdown")
