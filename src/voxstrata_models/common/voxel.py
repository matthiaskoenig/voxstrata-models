"""Express the liver models at a specified reference voxel volume.

The reference is applied once to a written model, after its compartment definitions
are chosen: to the SBML of a single model, of merged models and of the flat model
of a composition (`voxstrata_models.compose`) alike. The model is a `CompDocument`
of sbmlsim-core (`sbmlsim_core.sbml`).
"""

from sbmlsim_core import sbml
from sbmlutils.metadata import SBO

from voxstrata_models.common.document import add_math, flag, ids, real
from voxstrata_models.common.templates import U

#: the id of the compartment of the reference voxel
VOXEL = "Vvoxel"
#: the units of a volume and of a share of the voxel
LITRE = "litre"
DIMENSIONLESS = "dimensionless"
#: the units of the extensive rates which scale with the voxel
EXTENSIVE_RATE_UNITS = frozenset({U.mmole_per_min.sid, U.l_per_min.sid})
#: the volumes of a liver of the PBPK library of pkpdsim, as `voxstrata_models.pkdb`
#: imports it: plasma, erythrocytes, interstitium, cells, merged tissue, flow limited
#: organ and bile
LIBRARY_VOLUMES = ("Vpl", "Vbc", "Vis", "Vic", "Vti", "Vor", "Vbile")
#: the volumes with a share of the voxel, with the label of the share
SHARES = {
    "ext": ("Vext", "Vpl"),
    "tissue": ("Vli", "Vic", "Vti"),
    "bile": ("Vbi", "Vbile"),
}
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


def _is_input(doc: sbml.CompDocument, sid: str) -> bool:
    """Whether a quantity is constant and no initial assignment calculates it."""
    return (
        flag(doc, sid, "constant") and doc.element(sid, by="initial_assignment") is None
    )


def add_voxel_reference(doc: sbml.CompDocument, reference: float | None = None) -> bool:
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

    Returns:
        Whether the model is changed.

    Raises:
        ValueError: if a leaf volume of the reference has no size, or the model has
            no leaf volume.
    """
    volumes = ids(doc, "compartment")
    if VOXEL in volumes:
        return False

    # Count the cell once. Fat models calculate Vli from the cytosol and
    # growing lipid. Count separately specified lipid volumes only once.
    leaves = ["Vext", "Vcell" if "Vcell" in volumes else "Vli"]
    if "Vfat" in volumes and flag(doc, "Vfat", "constant"):
        leaves.append("Vfat")
    if "Vbi" in volumes:
        leaves.append("Vbi")
    # a model without a plasma or a cell volume has the reference of what it has
    leaves = [sid for sid in leaves if sid in volumes]
    # a liver of the PBPK library: its volumes which nothing calculates
    leaves += [sid for sid in LIBRARY_VOLUMES if sid in volumes and _is_input(doc, sid)]
    if not leaves:
        raise ValueError(
            "No volume of the voxel reference: Vext, Vli or Vcell, or a volume of "
            f"the PBPK library ({', '.join(LIBRARY_VOLUMES)})."
        )
    if reference is None:
        reference = sum(_size(doc, sid) for sid in leaves)
    scale = f"({VOXEL} / ({_literal(reference)} {LITRE}))"

    rules: dict[str, tuple[str, str]] = {}
    initial: dict[str, str] = {}
    # Includes auxiliary reservoirs but excludes membrane area and what follows
    # another volume: compartments such as Vfat whose assignment rules already
    # scale, and the volumes and rates an initial assignment calculates.
    for sid in volumes:
        if _is_input(doc, sid) and doc.attribute(sid, "units") == LITRE:
            initial[sid] = f"{_literal(_size(doc, sid))} {LITRE} * {scale}"
    parameters = [sid for sid in ids(doc, "parameter") if _is_input(doc, sid)]
    # a volume which is a parameter, e.g. a reference volume of a PBPK model
    for sid in parameters:
        value = real(doc, sid, "value")
        if doc.attribute(sid, "units") == LITRE and value is not None:
            initial[sid] = f"{_literal(value)} {LITRE} * {scale}"
    rates = [
        sid for sid in parameters if doc.attribute(sid, "units") in EXTENSIVE_RATE_UNITS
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
    for label, candidates in SHARES.items():
        # PBPK models can have both Vic and the aggregate Vti. Report only
        # the hepatocyte fraction when interstitium has its own volume.
        sid = next((key for key in candidates if key in volumes), None)
        if sid is not None:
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
    add_math(doc, rules, initial)
    return True
