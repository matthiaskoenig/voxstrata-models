"""Adaptor of the droplet model and the ischemia-reperfusion model: beta-oxidation ATP.

The adaptor couples the beta-oxidation of `droplets_liver` to the energy metabolism of
`iri_liver`: `f_o2` and `f_adp` are calculated from the oxygen and the ADP of iri,
and `BOXATP` makes the ATP of a palmitate and consumes its oxygen (106 ATP, 23 O2).
Its rate is `BOX` scaled by `BOXATP_f`, the phenomenological ATP scale of iri. Without
ADP the whole flux stops, as OXPHOS does.

The compartments, the species and the reaction `BOX` are placeholders, which the
composition `droplets_iri_liver` joins with the elements of the droplet and the
ischemia-reperfusion models; `f_o2` and `f_adp` replace the constants of the droplets.
"""

from sbmlutils.factory import (
    Compartment,
    Model,
    Parameter,
    Reaction,
    Species,
)
from sbmlutils.metadata import SBO

from voxstrata_models.fat.models import templates
from voxstrata_models.fat.models.model_fat import U

_PLACEHOLDER = "placeholder, joined with the element of the composed models"

model_beta_oxidation_atp = Model(
    sid="beta_oxidation_atp",
    name="ATP and oxygen of the beta-oxidation",
    units=U,
    model_units=templates.model_units,
)
model_beta_oxidation_atp.compartments = [
    Compartment("Vext", 1.0, U.liter, name=_PLACEHOLDER),
    Compartment("Vli_nofat", 1.0, U.liter, name=_PLACEHOLDER),
]
model_beta_oxidation_atp.species = [
    Species(
        sid,
        initialConcentration=0.0,
        compartment=compartment,
        substanceUnit=U.mmole,
        hasOnlySubstanceUnits=False,
        name=_PLACEHOLDER,
    )
    for sid, compartment in (
        ("o2", "Vli_nofat"),
        ("adp", "Vli_nofat"),
        ("atp", "Vli_nofat"),
        ("ffa", "Vli_nofat"),
        ("ins_ext", "Vext"),
    )
]
model_beta_oxidation_atp.parameters = [
    Parameter(
        "BOX_Km_o2",
        0.05,
        U.mM,
        name="Km oxygen of BOX",
        sboTerm=SBO.MICHAELIS_CONSTANT,
        notes="""The oxygen of the respiratory chain, the value of
        OXPHOS_Km_o2.""",
    ),
    Parameter(
        "f_o2",
        "o2/(o2 + BOX_Km_o2)",
        U.dimensionless,
        name="oxygen factor of the beta-oxidation",
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        notes="""Factor of the beta-oxidation in [0, 1], 1 with enough oxygen,
        0 in ischemia.""",
        constant=False,
    ),
    Parameter(
        "BOX_Km_adp",
        0.05,
        U.mM,
        name="Km ADP of BOX",
        sboTerm=SBO.MICHAELIS_CONSTANT,
        notes="""The ADP of the respiratory chain, the value of
        OXPHOS_Km_adp.""",
    ),
    Parameter(
        "f_adp",
        "adp/(adp + BOX_Km_adp)",
        U.dimensionless,
        name="ADP factor of the beta-oxidation",
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        notes="""Factor of the beta-oxidation in [0, 1], 1 with enough ADP, 0
        without ADP. It gates the whole flux, gating only BOXATP would burn
        FFA without ATP.""",
        constant=False,
    ),
    Parameter(
        "BOXATP_f",
        0.001,
        U.dimensionless,
        name="factor of the ATP of the beta-oxidation",
        sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        notes="""BOX yields only this fraction, 0.1%, of its 106 ATP and 23 O2:
        a constant which fits the phenomenological ATP scale of the
        ischemia-reperfusion model. Unscaled, the ATP of BOX at 0.5 mM FFA
        and 500 pM insulin is 28 times the ATP of OXPHOS (85 times the
        flux of OXPHOS). The ATP of the coupling over iri is 1.04 at 60 pM
        and 1.03 at 500 pM insulin; the test of 10% passes up to 0.0026 and
        does not determine the value.""",
    ),
]
model_beta_oxidation_atp.reactions = [
    Reaction(
        sid="BOX",
        name=_PLACEHOLDER,
        equation="ffa ->",
        compartment="Vli_nofat",
        formula=("0 mmole_per_min", U.mmole_per_min),
    ),
    Reaction(
        sid="BOXATP",
        name="ATP of the beta-oxidation (BOXATP)",
        equation="23 o2 + 106 adp -> 106 atp [ffa, ins_ext]",
        compartment="Vli_nofat",
        formula=("BOXATP_f * BOX", U.mmole_per_min),
        sboTerm=SBO.BIOCHEMICAL_REACTION,
        notes="""One turnover of BOXATP is one palmitate at the scale BOXATP_f
        (BOXATP = BOXATP_f * BOX), oxidized by the respiratory chain to 106 ATP with 23 O2; f_temperature, f_o2, f_adp, FFA,
        insulin and the necrosis enter by the rate of BOX.
        """,
    ),
]
