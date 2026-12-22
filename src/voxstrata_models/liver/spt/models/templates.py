"""Templates of the SPT models: the units, the creators and the terms of use.

The SPT models are licensed under MIT and their documentation under CC BY 4.0,
the texts of the COMBINE archive (`mit.txt`, `cc-by-4.0.txt`). The terms of use
replace those of `pkpdsim.templates`, which license a model under CC BY-SA 4.0.
"""

from datetime import datetime

from pkpdsim.templates import creators as creators_generic
from sbmlutils.factory import Creator

from voxstrata_models.common.templates import U, model_units

__all__ = ["U", "creators", "license_line", "model_units", "terms_of_use"]

creators: list[Creator] = [*creators_generic]

license_line = (
    'This work is licensed under the <a rel="license" '
    'href="https://opensource.org/license/mit">MIT License</a>, its documentation '
    'under the <a rel="license" href="https://creativecommons.org/licenses/by/4.0/">'
    "Creative Commons Attribution 4.0 International License</a>."
)
"""The license line of the terms of use of the SPT models."""

terms_of_use = f"""
    The content of this model has been carefully created in a manual research effort.

    ## Terms of use
    Copyright © {datetime.now().year} <a href="{creators[0].site}" title="{creators[0].givenName} {creators[0].familyName}" target="_blank">{creators[0].givenName} {creators[0].familyName}</a>.

    {license_line}

    This model is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the
    implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
"""
"""The terms of use of an SPT model in markdown, with the copyright of the current year."""
