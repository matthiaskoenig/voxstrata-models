"""Locate transport on the two faces of a pkpdsim cell without changing its law."""

import re

from sbmlsim_core import sbml

from voxstrata_models.common.annotations import MEMBRANE_TERMS, MEMBRANES
from voxstrata_models.common.document import ids, real

CELL = re.compile(r"(?P<organ>\w+__)(?P<part>Vcell|Vmu)(?P<zone>_\w+)?$")


def _face(inside: str, outside: str) -> tuple[str, str] | None:
    """Identify the cell side from the two transported pools, in either direction."""
    match = CELL.fullmatch(inside)
    if not match:
        return None
    organ, part, suffix = match.groups()
    zone = suffix or ""
    if part == "Vcell" and outside == f"{organ}Vinterstitial{zone}":
        face = "Vbaso"
    elif (
        (organ == "LI__" and outside == "Vbile")
        or (
            organ == "KI__" and (outside == "Vurine" or outside.startswith("KI__Vtub_"))
        )
        or (organ in {"GU__", "SI__"} and outside in {f"{organ}Vlumen{zone}", "Vlumen"})
    ):
        face = "Vapical"
    else:
        return None
    return f"{organ}{face}{zone}", face


def _area(doc: sbml.CompDocument, sid: str, face: str, cell: str) -> None:
    """Reuse a source membrane or supply a fixed, annotated reference area."""
    side = MEMBRANES[face]
    name = f"{side} plasma membrane"
    element = doc.element(sid)
    if element is not None:
        if element.kind != "compartment" or real(doc, sid, "spatialDimensions") != 2:
            raise ValueError(f"{sid} must be a two-dimensional membrane.")
        doc.set_attribute(sid, "name", name)
        if doc.annotation(sid):
            return
        if not element.meta_id:
            doc.set_attribute(sid, "metaid", f"meta_{sid}")
    else:
        if doc.element("m2", by="unit") is None:
            doc.copy_unit_definitions(
                source=sbml.build(
                    {
                        "id": "area",
                        "version": 2,
                        "units": [{"id": "m2", "expression": "m^2"}],
                    }
                )
            )
        doc.add_element(
            "compartment",
            sid,
            attributes={
                "name": name,
                "metaid": f"meta_{sid}",
                "size": "1",
                "constant": "true",
                "spatialDimensions": "2",
                "units": "m2",
                "sboTerm": "SBO:0000290",
            },
        )
        doc.set_notes(
            "Reference area only. Transport rates do not scale with this area.", sid
        )
    parent = doc.annotation(cell) or {}
    doc.set_annotation(
        {
            "cv_terms": [
                {
                    "qualifier": "bqbiol:is",
                    "resources": [
                        "https://bioregistry.io/PBPKO:00446",
                        *(
                            f"https://identifiers.org/{uri}"
                            for uri in MEMBRANE_TERMS[side]
                        ),
                    ],
                },
                *[
                    term
                    for term in parent.get("cv_terms", [])
                    if term["qualifier"] == "bqbiol:isPartOf"
                ],
            ]
        },
        sid,
    )


def localize(doc: sbml.CompDocument, *, prefix: str = "") -> None:
    """Place transport reactions of the flat model on their organ's membrane.

    Only transmembrane pairs of the PBPK library qualify. Ignore modifiers,
    blood flows, shunts, filtration, the biliary drain and chemical conversions.
    """
    areas: set[str] = set()
    for reaction in ids(doc, "reaction"):
        if (
            not reaction.startswith(prefix)
            or doc.attribute(reaction, "sboTerm") != "SBO:0000655"
        ):
            continue
        pools = [
            doc.attribute(p.species, "compartment") or ""
            for p in doc.participants(reaction)
            if p.role in {"reactant", "product"}
        ]
        if len(pools) != 2:
            continue
        a, b = pools
        for inside, outside in ((a, b), (b, a)):
            match = _face(inside, outside)
            if match:
                sid, face = match
                if sid not in areas:
                    _area(doc, sid, face, inside)
                    areas.add(sid)
                doc.set_attribute(reaction, "compartment", sid)
                break
