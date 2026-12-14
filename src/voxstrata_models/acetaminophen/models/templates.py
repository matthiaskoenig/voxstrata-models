"""Templates of the acetaminophen liver model: the units of the cell models and the creators."""

from pkpdsim.templates import creators as creators_generic
from sbmlutils.factory import Creator

from voxstrata_models.common.templates import U, model_units

__all__ = ["U", "creators", "model_units"]

creators = [
    Creator(
        familyName="Küttner",
        givenName="Jonas",
        email="jonas.kuettner98@gmail.com",
        organization="Humboldt-University Berlin, Institute for Theoretical Biology",
    ),
    *creators_generic,
]
