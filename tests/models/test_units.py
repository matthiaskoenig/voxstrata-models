"""Check every unit definition with an id recognized by Pint."""

import math
from pathlib import Path

import libsbml
import pint
import pytest
from sbmlutils.factory import Unit, UnitDefinition

TPM = Path(__file__).parents[2] / "src" / "voxstrata_models" / "liver"
SBML_PATHS = sorted(TPM.glob("*/models/output/**/*.xml"))

#: the SBML unit kinds which pint names otherwise
PINT_KINDS: dict[str, str] = {"item": "count", "avogadro": "avogadro_number"}
#: the relative difference of the factors of two units which are the same
RTOL = 1e-12

UREG = pint.UnitRegistry()


def sbml_quantity(unit_definition: libsbml.UnitDefinition) -> pint.Quantity:
    """Get the quantity of one of a unit definition of SBML with pint."""
    quantity = UREG.Quantity(1.0)
    for unit in unit_definition.getListOfUnits():
        kind = libsbml.UnitKind_toString(unit.getKind())
        factor = unit.getMultiplier() * 10.0 ** unit.getScale()
        quantity = quantity * (factor * UREG.Unit(PINT_KINDS.get(kind, kind))) ** (
            unit.getExponent()
        )
    return quantity


def difference(unit_definition: libsbml.UnitDefinition) -> str | None:
    """Get how a unit definition differs from pint's unit of its id.

    Returns:
        `None` for an id pint does not know or a definition which is pint's.
    """
    sid = unit_definition.getId()
    if sid not in UREG:
        return None
    pint_quantity = UREG.Quantity(1.0, sid)
    if not pint_quantity._is_multiplicative:
        return f"pint's {sid} is an offset unit, which SBML cannot define"
    quantity = sbml_quantity(unit_definition)
    if quantity.dimensionality != pint_quantity.dimensionality:
        return (
            f"{quantity.to_base_units():~} is not of the dimension of pint's "
            f"{pint_quantity.to_base_units():~}"
        )
    ratio = float((quantity / pint_quantity).to("dimensionless").magnitude)
    if not math.isclose(ratio, 1.0, rel_tol=RTOL):
        return (
            f"{quantity.to_base_units():~} is not pint's "
            f"{pint_quantity.to_base_units():~} (ratio {ratio!r})"
        )
    return None


@pytest.mark.parametrize("path", SBML_PATHS, ids=lambda path: path.stem)
def test_a_unit_pint_knows_is_pints(path: Path) -> None:
    """Every unit definition whose id Pint knows matches its definition."""
    document = libsbml.readSBMLFromFile(str(path))
    for unit in document.getModel().getListOfUnitDefinitions():
        error = difference(unit)
        assert error is None, f"{unit.getId()}: {error}"


@pytest.mark.parametrize(
    ("sid", "definition"),
    [
        ("mmHg", "133.322387415 pascal"),
        ("mmHg", "133.322387415 N/m^2"),
        ("degree", [Unit("radian", multiplier=math.pi / 180)]),
        ("degree", "0.017453292519943295 dimensionless"),
        ("delta_degC", "kelvin"),
        ("not_a_pint_unit", "kelvin"),
    ],
)
def test_pints_definition_is_accepted(sid: str, definition: str | list[Unit]) -> None:
    """The definition of pint's unit, or an id pint does not know, passes."""
    assert difference_of(sid, definition) is None


@pytest.mark.parametrize(
    ("sid", "definition"),
    [
        ("mmHg", "133.32239 N/m^2"),
        ("degree", "dimensionless"),
        ("degC", "kelvin"),
        ("mM", "mole/liter"),
        ("mM", "mmole"),
    ],
)
def test_another_definition_is_refused(sid: str, definition: str) -> None:
    """A unit of an id pint knows with another factor, dimension or offset fails."""
    assert difference_of(sid, definition) is not None


def difference_of(sid: str, definition: str | list[Unit]) -> str | None:
    """Get how the unit definition of sbmlutils of an id differs from pint's."""
    document = libsbml.SBMLDocument(3, 1)
    sbml_model = document.createModel()
    if isinstance(definition, str):
        UnitDefinition(sid, definition).create_sbml(sbml_model)
    else:
        UnitDefinition(sid, units=definition).create_sbml(sbml_model)
    # the unit definition belongs to the document, which has to live until here
    return difference(sbml_model.getUnitDefinition(sid))
