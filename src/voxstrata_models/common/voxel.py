"""Express the liver models at a specified reference voxel volume.

The reference is applied once to a written model, after its compartment definitions
are chosen: to the SBML of a single model, of merged models and of the flat model
of a composition (`voxstrata_models.compose`) alike. The model is a `CompDocument`
of sbmlsim-core (`sbmlsim_core.sbml`).
"""

from sbmlsim_core import sbml
from sbmlutils.metadata import SBO

from voxstrata_models.common.document import flag, ids, real
from voxstrata_models.common.templates import U

#: the id of the compartment of the reference voxel
VOXEL = "Vvoxel"
#: the units of a volume and of a share of the voxel
LITRE = "litre"
DIMENSIONLESS = "dimensionless"
#: the units of the extensive rates which scale with the voxel
EXTENSIVE_RATE_UNITS = frozenset({U.mmole_per_min.sid, U.l_per_min.sid})
#: the volumes with a share of the voxel, with the label of the share
SHARES = (("Vext", "ext"), ("Vli", "tissue"), ("Vbi", "bile"))
#: the notes of the reference voxel
VOXEL_NOTES = (
    '<body xmlns="http://www.w3.org/1999/xhtml">'
    "<p>Reference plasma, cell and optional bile volume. Growing lipid\n"
    "adds volume beyond this reference. Inflow and collection compartments\n"
    "scale with the model but do not contribute to the tissue budget.</p>"
    "</body>"
)
#: the annotation of the reference voxel: a part of the liver
VOXEL_ANNOTATION = {
    "cv_terms": [
        {
            "qualifier": "bqbiol:isPartOf",
            "resources": ["https://identifiers.org/UBERON:0002107"],
        }
    ],
    "key_value_pairs": [],
}


def number(value: float) -> str:
    """Get a number as an attribute states it: with 15 significant digits."""
    return f"{value:.15g}"


def _literal(value: float) -> str:
    """Get a number as a formula states it: a real, also for a whole number."""
    text = number(value)
    return text if any(c in text for c in ".en") else f"{text}.0"


def _sbo(term: SBO) -> str:
    """Get an SBO term as an attribute states it, `SBO:0000290`."""
    return term.name.replace("_", ":")


def _size(doc: sbml.CompDocument, sid: str) -> float:
    """Get the size of a compartment, which must be set."""
    size = real(doc, sid, "size")
    if size is None:
        raise ValueError(f"Missing reference volume for {sid}")
    return size


def _add_math(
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


def add_voxel_reference(doc: sbml.CompDocument, reference: float | None = None) -> None:
    """Scale a model to the reference voxel volume `Vvoxel`, in place.

    Voxel size is an initialization input. Existing volume and rate ids remain
    absolute quantities that the host can override after initialization. Growing
    lipid is added to the reference geometry, without renormalizing it. A model which
    has `Vvoxel` already defines its own voxel and is not changed.

    Args:
        doc: the SBML model, changed in place.
        reference: the volume of the reference voxel in litre, by default the sum
            of the leaf volumes of the model. A model whose volumes are fractions
            of a voxel which it does not fill, since phases of the voxel have no
            compartment, states the voxel.

    Raises:
        ValueError: if a leaf volume of the reference has no size, or the model has
            no leaf volume.
    """
    volumes = ids(doc, "compartment")
    if VOXEL in volumes:
        return

    # Count the cell once. Fat models calculate Vli from the cytosol and
    # growing lipid, whereas APAP has a separately specified lipid volume.
    leaves = ["Vext", "Vcell" if "Vcell" in volumes else "Vli"]
    if "Vfat" in volumes and flag(doc, "Vfat", "constant"):
        leaves.append("Vfat")
    if "Vbi" in volumes:
        leaves.append("Vbi")
    # a model without a plasma or a cell volume has the reference of what it has
    leaves = [sid for sid in leaves if sid in volumes]
    if not leaves:
        raise ValueError("No volume of the voxel reference: Vext, Vli or Vcell.")
    if reference is None:
        reference = sum(_size(doc, sid) for sid in leaves)
    scale = f"({VOXEL} / ({_literal(reference)} {LITRE}))"

    rules: dict[str, tuple[str, str]] = {}
    initial: dict[str, str] = {}
    # Includes auxiliary reservoirs but excludes membrane area and compartments
    # such as Vfat whose assignment rules already scale.
    for sid in volumes:
        if flag(doc, sid, "constant") and doc.attribute(sid, "units") == LITRE:
            initial[sid] = f"{_literal(_size(doc, sid))} {LITRE} * {scale}"
    rates = [
        sid
        for sid in ids(doc, "parameter")
        if flag(doc, sid, "constant")
        and doc.attribute(sid, "units") in EXTENSIVE_RATE_UNITS
    ]

    doc.add_element(
        "compartment",
        VOXEL,
        attributes={
            "metaid": f"meta_{VOXEL}",
            "sboTerm": _sbo(SBO.PHYSICAL_COMPARTMENT),
            "name": "reference liver voxel volume",
            "size": number(reference),
            "units": LITRE,
            "constant": "true",
        },
    )
    doc.set_notes(VOXEL_NOTES, VOXEL)
    doc.set_annotation(VOXEL_ANNOTATION, VOXEL)
    for sid, label in SHARES:
        if sid in volumes:
            name = f"{sid} relative to reference voxel volume"
            doc.add_element(
                "parameter",
                f"f_voxel_{label}",
                attributes={
                    "sboTerm": _sbo(SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER),
                    "name": name,
                    "units": DIMENSIONLESS,
                    "constant": "false",
                },
            )
            rules[f"f_voxel_{label}"] = (name, f"{sid} / {VOXEL}")
    for sid in rates:
        attributes = {
            name: value
            for name in ("sboTerm", "name", "value", "units")
            if (value := doc.attribute(sid, name)) is not None
        }
        attributes["name"] = f"{attributes.get('name') or sid} at reference voxel size"
        attributes["constant"] = "true"
        doc.add_element("parameter", f"{sid}_ref", attributes=attributes)
        initial[sid] = f"{sid}_ref * {scale}"
    _add_math(doc, rules, initial)
