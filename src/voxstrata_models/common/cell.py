"""The scaffold of the tpm cell models: compartments, simulation time and necrosis.

An element has the same id and definition in every cell model; the keyword arguments
override what a model states differently (e.g. the name or the notes).
"""

import re
from typing import Any

from sbmlutils.factory import AssignmentRule, Compartment, Model, Parameter, RateRule
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations, templates


def _merged(defaults: dict[str, Any], kwargs: dict[str, object]) -> dict[str, Any]:
    """Get the keyword arguments of an element, `kwargs` override the defaults."""
    return defaults | kwargs


def vext(U: type[templates.U], value: float, **kwargs: object) -> Compartment:
    """Get the compartment `Vext`, the plasma or fluid phase [l]."""
    defaults: dict[str, Any] = {
        "unit": U.liter,
        "name": "plasma",
        "constant": True,
        "sboTerm": SBO.PHYSICAL_COMPARTMENT,
        "annotations": annotations.compartments["plasma"],
        "port": True,
    }
    return Compartment("Vext", value=value, **_merged(defaults, kwargs))


def vli(U: type[templates.U], value: float, **kwargs: object) -> Compartment:
    """Get the compartment `Vli`, the liver or solid phase [l]."""
    defaults: dict[str, Any] = {
        "unit": U.liter,
        "name": "liver",
        "constant": True,
        "sboTerm": SBO.PHYSICAL_COMPARTMENT,
        "annotations": annotations.compartments["li"],
        "port": True,
    }
    return Compartment("Vli", value=value, **_merged(defaults, kwargs))


def vmem(U: type[templates.U], value: float = 1.0, **kwargs: object) -> Compartment:
    """Get the compartment `Vmem`, the plasma membrane [m2]."""
    defaults: dict[str, Any] = {
        "unit": U.m2,
        "name": "plasma membrane",
        "constant": True,
        "sboTerm": SBO.PHYSICAL_COMPARTMENT,
        "annotations": annotations.compartments["plasma membrane"],
        "spatialDimensions": 2,
    }
    return Compartment("Vmem", value=value, **_merged(defaults, kwargs))


def tsim_parameter(U: type[templates.U], **kwargs: object) -> Parameter:
    """Get the parameter `tsim`, which tracks the time in the model coupling [min]."""
    defaults: dict[str, Any] = {
        "value": 0.0,
        "unit": U.min,
        "name": "simulation time",
        "constant": False,
        "sboTerm": SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        "notes": "debug parameter to track time in model coupling",
    }
    return Parameter("tsim", **_merged(defaults, kwargs))


def tsim_rate_rule(U: type[templates.U], **kwargs: object) -> RateRule:
    """Get the rate rule of the simulation time."""
    defaults: dict[str, Any] = {
        "name": "tsim rate rule",
        "notes": "debug rule to track time in model coupling",
    }
    return RateRule("tsim", "1.0 dimensionless", U.per_min, **_merged(defaults, kwargs))


def _ramp(s: str, zero: str, one: str) -> str:
    """Get the C1 ramp `s^2 * (3 - 2*s)` of `s`, the conditions are its two ends."""
    return (
        f"piecewise(0 dimensionless, {zero}, 1 dimensionless, {one}, "
        f"power({s}, 2 dimensionless) * (3 dimensionless - 2 dimensionless * {s}))"
    )


def above(x: str, threshold: str, width: str = "necrosis_w") -> str:
    """Get the switch from 0 at `threshold` to 1 at `threshold * (1 + width)`.

    The switch is exactly 0 at the threshold and below it, also for a value of `x`
    of integrator noise, and continuous in its value and slope.

    Args:
        x: id of the quantity.
        threshold: id of the threshold.
        width: id of the relative width of the ramp.

    Returns:
        The formula.
    """
    return _ramp(
        f"(({x} - {threshold})/({width} * {threshold}))",
        f"{x} <= {threshold}",
        f"{x} >= {threshold} * (1 dimensionless + {width})",
    )


def below(x: str, threshold: str, width: str = "necrosis_w") -> str:
    """Get the switch from 0 at `threshold` to 1 at `threshold * (1 - width)`.

    The switch is exactly 0 at the threshold and above it, and continuous in its
    value and slope.

    Args:
        x: id of the quantity.
        threshold: id of the threshold.
        width: id of the relative width of the ramp.

    Returns:
        The formula.
    """
    return _ramp(
        f"(({threshold} - {x})/({width} * {threshold}))",
        f"{x} >= {threshold}",
        f"{x} <= {threshold} * (1 dimensionless - {width})",
    )


def necrosis_elements(
    U: type[templates.U], trigger: str, name: str, cause: str
) -> tuple[list[Parameter], list[AssignmentRule], list[RateRule]]:
    """Get the necrosis of a cell: smooth and irreversible, a state of the cell.

    `necrosis` is the dead fraction of the cells at a point, in [0, 1]. It rises within
    minutes while the trigger is on and keeps its value when the trigger is gone: a
    trigger which lasts reaches 1, a transient trigger leaves a stable value between
    0 and 1. The rates carry `(1 - necrosis)`.

    Args:
        U: the units of the model.
        trigger: the formula of the trigger in [0, 1] (`above`, `below`).
        name: name of the assignment rule of the cause.
        cause: the id of the cause, the cause of the model is
            `necrosis_cause_<cause>`.

    Returns:
        The parameters, the assignment rules of the cause `necrosis_cause_<cause>`
        and of `necrosis_trigger`, and the rate rule of `necrosis`. The model's own
        cause is the trigger of its necrosis; a composition of models joins
        `necrosis_trigger` onto the combination of their causes
        (`voxstrata_models.compose.glue.necrosis_combine`).
    """
    parameters = [
        Parameter(
            "necrosis_k",
            1.0,
            U.per_min,
            name="rate of the necrosis",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            "necrosis_w",
            0.05,
            U.dimensionless,
            name="relative width of the ramp of the necrosis trigger",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            "necrosis",
            0.0,
            U.dimensionless,
            name="necrosis, dead fraction of the cells [0, 1]",
            constant=False,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Dead fraction of the cells at a point, irreversible: 1 for a trigger
            which lasts, a stable value between 0 and 1 after a transient one. The
            trigger is 0 below its threshold, so that a living cell accumulates no
            necrosis.""",
        ),
    ]
    rules = [
        AssignmentRule(f"necrosis_cause_{cause}", trigger, U.dimensionless, name=name),
        AssignmentRule(
            "necrosis_trigger",
            f"necrosis_cause_{cause}",
            U.dimensionless,
            name="trigger of the necrosis of the cell",
        ),
    ]
    rate_rules = [
        RateRule(
            "necrosis",
            "necrosis_k * (1 dimensionless - necrosis) * necrosis_trigger",
            U.per_min,
            name="rate of the necrosis",
        )
    ]
    return parameters, rules, rate_rules


def temperature_scaling(
    U: type[templates.TemperatureU],
) -> tuple[list[Parameter], list[AssignmentRule]]:
    """Get the temperature dependency of the rates (Arrhenius), `f_temperature`.

    The model multiplies its rates with `f_temperature`.

    Args:
        U: the units of the model.

    Returns:
        The parameters of the scaling and the rule of `f_temperature`.
    """
    parameters = [
        Parameter(
            sid="temperature",
            value=37 + 273.15,
            unit=U.K,
            name="temperature [K]",
            constant=True,
            notes="""
        Used for temperature dependence of reaction rates via
        the Arrhenius equation
        """,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            sid="temperature_ref",
            value=37 + 273.15,
            unit=U.K,
            name="reference temperature (37°C) [K]",
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            sid="R",
            value=8.314,
            unit=U.joule_per_mole_kelvin,
            name="gas constant [J/mol/K]",
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            sid="f_Ea",
            value=12.0,
            unit=U.dimensionless,
            name="factor activation energy Ea",
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            sid="f_scale",
            value=2.0,
            unit=U.dimensionless,
            name="factor for speedup/slowdown of system",
            constant=True,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
    ]
    rules = [
        AssignmentRule(
            "f_temperature",
            "f_scale *"
            "exp(-(f_Ea*R*temperature_ref)/(R*temperature)) /"
            "exp(-(f_Ea*R*temperature_ref)/(R*temperature_ref))",
            U.dimensionless,
            name="temperature dependence of reaction rates",
        )
    ]
    return parameters, rules


def declare_calculated_parameters(model: Model) -> None:
    """Declare the parameters which the assignment rules of a model calculate.

    An assignment rule creates its variable implicitly if the variable is not an
    element of the model, without a term; the declared parameters have one.

    Args:
        model: the model, changed in place.
    """
    declared = {
        element.sid
        for elements in (model.compartments, model.species, model.parameters)
        for element in elements
    }
    for rule in model.rules:
        if rule.variable not in declared:
            model.parameters.append(
                Parameter(
                    rule.variable,
                    value=None,
                    unit=rule.unit,
                    constant=False,
                    name=rule.name or rule.variable,
                    sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                )
            )


def on_cytosol(model: Model, volume: str = "Vli_nofat") -> None:
    """Move a cell model from the compartment `Vli` onto another volume.

    The species of `Vli` move to the volume and the volume replaces the token `Vli`
    in the formulas; a fat model grows in `Vli`, the cell stays in `Vli_nofat`.

    Args:
        model: the model, changed in place.
        volume: id of the volume.

    Raises:
        ValueError: if the model has events, whose math is not moved.
    """
    token = re.compile(r"\bVli\b")

    def move(text: str) -> str:
        return token.sub(volume, text)

    for species in model.species:
        if species.compartment == "Vli":
            species.compartment = volume
    if model.events:
        raise ValueError(f"The events of '{model.sid}' cannot be moved.")
    for rule in [*model.rules, *model.rate_rules, *model.assignments]:
        rule.value = move(str(rule.value))
    for parameter in model.parameters:
        if isinstance(parameter.value, str):
            parameter.value = move(parameter.value)
    for reaction in model.reactions:
        if reaction.compartment == "Vli":
            reaction.compartment = volume
        if reaction.formula is not None and reaction.formula.math is not None:
            reaction.formula.math = move(reaction.formula.math)
        for rule in reaction.rules or []:
            rule.value = move(str(rule.value))
        for parameter in reaction.pars or []:
            if isinstance(parameter.value, str):
                parameter.value = move(parameter.value)
