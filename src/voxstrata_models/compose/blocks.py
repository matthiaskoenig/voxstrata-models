"""Building blocks: generic models which a composition reuses.

A block is parametrized by the ids it joins. Its compartments and species are
placeholders, named by the arguments of an instance, so that they join the elements
of the same id of the other models; an automatic join never takes their definition.
The parameters of a block carry the id of its reaction as prefix, so that two
instances of a block with different reaction ids do not collide. The units are those
of the cell models: mmole, litre and min.
"""

import re
from collections.abc import Iterable
from textwrap import dedent

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    Model,
    Parameter,
    RateRule,
    Reaction,
    Species,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import templates
from voxstrata_models.common.templates import U
from voxstrata_models.compose.format import ID_PATTERN

_ID = re.compile(ID_PATTERN)


def _check_ids(**ids: str) -> None:
    """Check that the ids of the arguments are distinct SBML ids.

    Raises:
        ValueError: for an argument which is no SBML id, or a repeated id.
    """
    for name, sid in ids.items():
        if not isinstance(sid, str) or not _ID.fullmatch(sid):
            raise ValueError(f"The argument '{name}' is no SBML id: {sid!r}.")
    values = list(ids.values())
    if len(set(values)) != len(values):
        raise ValueError(f"The ids of the arguments must be distinct, not {ids}.")


def _block(sid: str, name: str, notes: str) -> Model:
    """Get the model of a block with its units, creators and notes."""
    return Model(
        sid,
        name=name,
        notes=dedent(notes) + dedent(terms_of_use),
        creators=creators,
        units=U,
        model_units=templates.model_units,
    )


def _compartments(sids: Iterable[str]) -> list[Compartment]:
    """Get the placeholders of compartments, volumes in litre."""
    return [
        Compartment(
            sid,
            1.0,
            U.liter,
            name=f"{sid}, placeholder",
            sboTerm=SBO.PHYSICAL_COMPARTMENT,
        )
        for sid in dict.fromkeys(sids)
    ]


def _species(pairs: Iterable[tuple[str, str]]) -> list[Species]:
    """Get the placeholders of species and their compartments, concentrations in mM."""
    return [
        Species(
            sid,
            initialConcentration=0.0,
            compartment=compartment,
            substanceUnit=U.mmole,
            hasOnlySubstanceUnits=False,
            name=f"{sid}, placeholder",
            sboTerm=SBO.SIMPLE_CHEMICAL,
        )
        for sid, compartment in pairs
    ]


def tumor_state(initial: float = 0.25) -> Model:
    """Track a viable tumor fraction exposed to the cell's necrosis hazard."""
    if type(initial) not in (int, float) or not 0 <= initial <= 1:
        raise ValueError("Initial tumor fraction must be a number in [0, 1].")
    model = _block(
        "tumor_state",
        "Viable tumor fraction",
        """The tumor and healthy fractions share the same death rate.
        Healthy fraction equals one minus necrosis minus tumor. No growth.""",
    )
    model.parameters = [
        Parameter("necrosis_k", 1.0, U.per_min, name="necrosis rate, placeholder"),
        Parameter(
            "necrosis_trigger",
            0.0,
            U.dimensionless,
            constant=False,
            name="necrosis trigger, placeholder",
        ),
        Parameter(
            "tumor",
            initial,
            U.dimensionless,
            constant=False,
            name="viable tumor fraction of the cell phase",
        ),
    ]
    model.rate_rules = [
        RateRule(
            "tumor",
            "-necrosis_k * necrosis_trigger * tumor",
            U.per_min,
            name="loss of viable tumor cells to necrosis",
        )
    ]
    return model


def necrosis_combine(causes: list[str]) -> Model:
    """Get the block which combines the necrosis causes of composed models.

    The cell dies from any of the causes: `necrosis_trigger = 1 - prod(1 - cause)`.
    Join `necrosis_trigger` of the composed models onto this model's
    (`"keep": "<this instance>"`); the causes `necrosis_cause_<cause>` join the
    causes of the models by their ids.

    Args:
        causes: the causes, at least two.

    Raises:
        ValueError: for fewer than two causes or a repeated one.
    """
    if len(causes) < 2 or len(set(causes)) != len(causes):
        raise ValueError(f"Combine two or more distinct causes, not {causes}.")
    ids = [f"necrosis_cause_{cause}" for cause in causes]
    model = Model(
        "necrosis_combine",
        name="combination of necrosis causes",
        units=U,
        model_units=templates.model_units,
    )
    model.parameters = [
        Parameter(
            sid,
            0.0,
            U.dimensionless,
            constant=False,
            name=f"necrosis cause {cause}, placeholder",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        )
        for sid, cause in zip(ids, causes, strict=True)
    ]
    survival = " * ".join(f"(1 dimensionless - {sid})" for sid in ids)
    model.rules = [
        AssignmentRule(
            "necrosis_trigger",
            f"1 dimensionless - {survival}",
            U.dimensionless,
            name="trigger of the necrosis of the cell",
        )
    ]
    return model


def transport(
    outer: str = "S_ext",
    inner: str = "S",
    outer_compartment: str = "Vplasma",
    inner_compartment: str = "Vcell",
    reaction: str = "TRANSPORT",
) -> Model:
    """Get the block of the passive exchange of a substance between two compartments.

    `J = k * (outer - inner)` in mmole/min, with the volume flow `<reaction>_k` in
    l/min and the concentrations of the outer and the inner species.

    Args:
        outer: the species of the outer compartment.
        inner: the species of the inner compartment.
        outer_compartment: the compartment of the outer species.
        inner_compartment: the compartment of the inner species.
        reaction: the id of the reaction, the prefix of its parameter.

    Raises:
        ValueError: for an argument which is no SBML id, or a repeated id.
    """
    _check_ids(
        outer=outer,
        inner=inner,
        outer_compartment=outer_compartment,
        inner_compartment=inner_compartment,
        reaction=reaction,
    )
    k = f"{reaction}_k"
    model = _block(
        "transport",
        "Passive transport between two compartments",
        f"""
        Passive exchange of a substance between two compartments: the flux
        `{reaction} = {k} * ({outer} - {inner})` follows the difference of the
        concentrations, with the volume flow `{k}`. The compartments and species are
        placeholders, joined with the elements of the composed models.
        """,
    )
    model.compartments = _compartments([outer_compartment, inner_compartment])
    model.species = _species([(outer, outer_compartment), (inner, inner_compartment)])
    model.parameters = [
        Parameter(
            k,
            0.1,
            U.l_per_min,
            name=f"volume flow of {reaction}",
            sboTerm=SBO.KINETIC_CONSTANT,
        )
    ]
    model.reactions = [
        Reaction(
            sid=reaction,
            name=f"passive transport of {outer} and {inner} ({reaction})",
            equation=f"{outer} <-> {inner}",
            compartment=inner_compartment,
            formula=(f"{k} * ({outer} - {inner})", U.mmole_per_min),
            sboTerm=SBO.TRANSPORT_REACTION,
        )
    ]
    return model


def conversion(
    substrate: str = "S",
    product: str = "P",
    compartment: str = "Vcell",
    reaction: str = "CONVERSION",
) -> Model:
    """Get the block of the Michaelis-Menten conversion of a substrate into a product.

    `v = Vmax * V * S / (Km + S)` in mmole/min, with `<reaction>_Vmax` in
    mmole/min/l, `<reaction>_Km` in mM and the volume `V` of the compartment.

    Args:
        substrate: the species which is converted.
        product: the species which is formed.
        compartment: the compartment of the substrate, the product and the reaction.
        reaction: the id of the reaction, the prefix of its parameters.

    Raises:
        ValueError: for an argument which is no SBML id, or a repeated id.
    """
    _check_ids(
        substrate=substrate, product=product, compartment=compartment, reaction=reaction
    )
    vmax, km = f"{reaction}_Vmax", f"{reaction}_Km"
    model = _block(
        "conversion",
        "Michaelis-Menten conversion",
        f"""
        Conversion of the substrate `{substrate}` into the product `{product}` in
        `{compartment}`: `{reaction} = {vmax} * {compartment} * {substrate} /
        ({km} + {substrate})`. The compartment and the species are placeholders,
        joined with the elements of the composed models.
        """,
    )
    model.compartments = _compartments([compartment])
    model.species = _species([(substrate, compartment), (product, compartment)])
    model.parameters = [
        Parameter(
            vmax,
            1.0,
            U.mmole_per_min_l,
            name=f"Vmax of {reaction}",
            sboTerm=SBO.MAXIMAL_VELOCITY,
        ),
        Parameter(
            km,
            0.1,
            U.mM,
            name=f"Km {substrate} of {reaction}",
            sboTerm=SBO.MICHAELIS_CONSTANT,
        ),
    ]
    model.reactions = [
        Reaction(
            sid=reaction,
            name=f"conversion of {substrate} into {product} ({reaction})",
            equation=f"{substrate} -> {product}",
            compartment=compartment,
            formula=(
                f"{vmax} * {compartment} * {substrate} / ({km} + {substrate})",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
        )
    ]
    return model


def decay(
    species: str = "T", compartment: str = "Vcell", reaction: str = "DECAY"
) -> Model:
    """Get the block of the first-order loss of a species in its compartment.

    `v = k * V * S` in mmole/min, with the rate constant `<reaction>_k` in 1/min and
    the volume `V` of the compartment.

    Args:
        species: the species which decays.
        compartment: the compartment of the species and the reaction.
        reaction: the id of the reaction, the prefix of its parameter.

    Raises:
        ValueError: for an argument which is no SBML id, or a repeated id.
    """
    _check_ids(species=species, compartment=compartment, reaction=reaction)
    k = f"{reaction}_k"
    model = _block(
        "decay",
        "First-order decay",
        f"""
        Loss of `{species}` in `{compartment}` with the rate constant `{k}`:
        `{reaction} = {k} * {compartment} * {species}`. The compartment and the
        species are placeholders, joined with the elements of the composed models.
        """,
    )
    model.compartments = _compartments([compartment])
    model.species = _species([(species, compartment)])
    model.parameters = [
        Parameter(
            k,
            0.01,
            U.per_min,
            name=f"rate constant of {reaction}",
            sboTerm=SBO.FORWARD_UNIMOLECULAR_RATE_CONSTANT,
        )
    ]
    model.reactions = [
        Reaction(
            sid=reaction,
            name=f"decay of {species} ({reaction})",
            equation=f"{species} ->",
            compartment=compartment,
            formula=(f"{k} * {compartment} * {species}", U.mmole_per_min),
            sboTerm=SBO.DEGRADATION,
        )
    ]
    return model
