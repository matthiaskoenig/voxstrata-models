"""Templates for icg model."""

from pkpdsim.templates import creators as pkpdsim_creators
from pkpdsim.templates import terms_of_use
from sbmlutils.factory import (
    Creator,
)

__all__ = ["creators", "terms_of_use"]

creators = [
    Creator(
        familyName="Köller",
        givenName="Adrian",
        email="adriankl39@googlemail.com",
        organization="Humboldt-University Berlin, Institute for Theoretical Biology",
        orcid="",
    ),
    Creator(
        familyName="Myshkina",
        givenName="Mariia",
        email="myshkina.mariia@gmail.com",
        organization="Humboldt-University Berlin, Institute for Theoretical Biology",
    ),
    *pkpdsim_creators,
]
