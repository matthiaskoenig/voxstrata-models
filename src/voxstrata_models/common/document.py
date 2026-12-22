"""Read the attributes of the elements of an SBML model as values.

The model is a `CompDocument` of sbmlsim-core (`sbmlsim_core.sbml`), which states an
attribute as its text.
"""

from sbmlsim_core import sbml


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
