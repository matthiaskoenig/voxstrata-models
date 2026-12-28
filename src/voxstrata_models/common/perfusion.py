"""The perfusion of a cell model: inflow and outflow of substances with the blood.

The perfusion model is merged with a cell model, whose plasma compartment `Vplasma` and
hepatocyte volume `Vcell` it uses.
"""

from collections.abc import Sequence
from dataclasses import dataclass

from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    Model,
    Parameter,
    Reaction,
    Species,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations, templates


@dataclass(frozen=True)
class InflowSpecies:
    """A substance which is transported with the perfusion."""

    sid: str
    name: str
    concentration: float  # [mM] in the inflow


def vinflow(U: type[templates.U]) -> Compartment:
    """Get the inflow compartment, which sets the boundary conditions."""
    return Compartment(
        "Vinflow",
        value=0.1,
        unit=U.liter,
        name="periportal",
        constant=True,
        sboTerm=SBO.PHYSICAL_COMPARTMENT,
        annotations=annotations.compartments["plasma"],
        port=True,
        notes="Inflow compartment, setting boundary conditions",
    )


def perfusion_parameter(U: type[templates.U]) -> Parameter:
    """Get the parameter of the perfusion in ml/min per ml tissue."""
    return Parameter(
        sid="perfusion",
        value=1.0,
        unit=U.per_min,
        name="perfusion in ml/min per ml tissue",
        constant=True,
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
    )


def blood_flow_rule(U: type[templates.U]) -> AssignmentRule:
    """Get the rule of the blood flow `Qli` of the liver."""
    return AssignmentRule(
        "Qli",
        value="Vcell * perfusion",
        unit=U.l_per_min,
        name="liver blood flow [l/min]",
    )


def add_perfusion(
    model: Model,
    U: type[templates.U],
    species: Sequence[InflowSpecies],
    inflow_label: str = "inflow",
) -> None:
    """Add the inflow species and the inflow and outflow of substances to a model.

    Args:
        model: the perfusion model.
        U: the units of the model.
        species: the transported substances.
        inflow_label: the label of the inflow species in their names.
    """
    for info in species:
        sid, name = info.sid, info.name
        model.species.append(
            Species(
                f"{sid}_inflow",
                initialConcentration=info.concentration,
                compartment="Vinflow",
                substanceUnit=U.mmole,
                name=f"{name} ({inflow_label})",
                hasOnlySubstanceUnits=False,
                sboTerm=SBO.SIMPLE_CHEMICAL,
                annotations=annotations.species[sid],
                boundaryCondition=True,
            )
        )
        model.reactions.extend(
            [
                Reaction(
                    sid=f"Inflow_{sid}",
                    name=f"inflow {name}",
                    formula=(f"Qli*{sid}_inflow", U.mmole_per_min),
                    equation=f"{sid}_inflow -> {sid}_ext",
                    sboTerm=SBO.TRANSPORT_REACTION,
                ),
                Reaction(
                    sid=f"Outflow_{sid}",
                    name=f"outflow {name}",
                    formula=(f"Qli*{sid}_ext", U.mmole_per_min),
                    equation=f"{sid}_ext -> ",
                    sboTerm=SBO.TRANSPORT_REACTION,
                ),
            ]
        )
