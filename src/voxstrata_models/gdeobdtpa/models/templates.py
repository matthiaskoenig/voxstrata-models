"""Creators of the source Gd-EOB-DTPA model and its terms of use."""

from pkpdsim.templates import creators as pkpdsim_creators
from pkpdsim.templates import terms_of_use
from sbmlutils.factory import Creator

__all__ = ["creators", "terms_of_use"]


creators = [
    Creator(
        familyName="Sojimade",
        givenName="Nurudeen",
        email="n.sojimade@outlook.com",
        organization="Humboldt-University Berlin, Institute for Theoretical Biology",
    ),
    Creator(
        familyName="Myshkina",
        givenName="Mariia",
        email="mariia.myshkina@hu-berlin.de",
        organization="Humboldt-Universität zu Berlin, Institute for Theoretical Biology",
    ),
    *pkpdsim_creators,
]
