"""Read the attributes of the elements of an SBML model as values, and add math.

The model is a `CompDocument` of sbmlsim-core (`sbmlsim_core.sbml`), which states an
attribute as its text.
"""

from sbmlsim_core import sbml

#: the spaces of a level of the SBML which is written
INDENT = 2


def flag(doc: sbml.CompDocument, sid: str, name: str) -> bool:
    """Whether a boolean attribute of an element is set and true."""
    return doc.attribute(sid, name) in ("true", "1")


def real(doc: sbml.CompDocument, sid: str, name: str) -> float | None:
    """Get a number of an element, None for an attribute which is not set."""
    value = doc.attribute(sid, name)
    return None if value is None else float(value)


def ids(doc: sbml.CompDocument, kind: str) -> list[str]:
    """Get the ids of the elements of a kind, e.g. `compartment`, in their order."""
    return [e.id for e in doc.elements() if e.kind == kind and e.id]


def add_math(
    doc: sbml.CompDocument, rules: dict[str, tuple[str, str]], initial: dict[str, str]
) -> None:
    """Add assignment rules and initial assignments to a model, in place.

    A `CompDocument` adds no rule and no initial assignment of its own
    (`add_element`), it copies them from a document: the one built here of the
    formulas, which state the units of their numbers.

    Args:
        doc: the model.
        rules: the name and the formula of the assignment rule of a variable.
        initial: the formula of the initial assignment of a symbol.
    """
    source = sbml.build(
        {
            "level3_formulas": True,
            "rules": [
                {"kind": "assignment", "variable": sid, "name": name, "math": formula}
                for sid, (name, formula) in rules.items()
            ],
            "assignments": [
                {"symbol": sid, "math": formula} for sid, formula in initial.items()
            ],
        }
    )
    for sid in rules:
        doc.copy_element(sid, source=source, by="rule")
    for sid in initial:
        doc.copy_element(sid, source=source, by="initial_assignment")
