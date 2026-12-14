"""Templates of the fat models: the units of the cell models and the creators."""

from pkpdsim.templates import creators as creators_generic
from sbmlutils.factory import UnitDefinition

from voxstrata_models.common.templates import TemperatureU, model_units

__all__ = ["U", "creators", "model_units"]


class U(TemperatureU):
    """Unit definitions of the fat models."""

    per_min_l = UnitDefinition("per_min_l", "1/min/l")


creators = creators_generic
