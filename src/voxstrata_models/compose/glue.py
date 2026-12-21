"""Glue models which the package shares.

A glue model holds coupling rules a join cannot express. Its copies of elements of
the other models are placeholders: an automatic join never takes their definition.
"""

from sbmlutils.factory import AssignmentRule, Model, Parameter
from sbmlutils.metadata import SBO

from voxstrata_models.common import templates
from voxstrata_models.common.templates import U


def necrosis_combine(causes: list[str]) -> Model:
    """Get the glue model which combines the necrosis causes of composed models.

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
