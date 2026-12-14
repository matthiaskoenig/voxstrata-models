"""Droplet model of the liver coupled with the ischemia-reperfusion model.

The lipid droplet model of the liver (`model_droplets_liver`) and the
ischemia-reperfusion injury model of the liver (`voxstrata_models.iri`) are
merged into a single model. Elements which both models define are taken from
the droplet model: the compartments, the necrosis state, the simulation time
the conversion factor and the temperature dependency `f_temperature`, which is
the same in both models.

The merged model couples the beta-oxidation to the energy metabolism: `f_o2` and
`f_adp` are calculated from the oxygen and the ADP of iri, and `BOXATP` makes the
ATP of a palmitate and consumes its oxygen (106 ATP, 23 O2). Its rate is `BOX`
scaled by `BOXATP_f`, the phenomenological ATP scale of iri. Without ADP the whole
flux stops, as OXPHOS does.
"""

from sbmlutils.factory import Model, Parameter, Reaction
from sbmlutils.metadata import SBO

from voxstrata_models.common.merge import merge_cell_models
from voxstrata_models.fat.models.model_fat import U, model_droplets_liver
from voxstrata_models.iri.models.iri_liver import model_iri_liver


def _couple_beta_oxidation(model: Model) -> None:
    """Couple the beta-oxidation of the merged model to oxygen and ATP.

    Args:
        model: the merged droplet and ischemia-reperfusion model, changed in place.
    """
    model.parameters = [
        parameter
        for parameter in model.parameters
        if parameter.sid not in {"f_o2", "f_adp"}
    ]
    model.parameters.extend(
        [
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
    )
    model.reactions.append(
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
        )
    )


model_droplets_iri_liver = merge_cell_models(
    [model_droplets_liver, model_iri_liver], "droplets_iri_liver"
)
_couple_beta_oxidation(model_droplets_iri_liver)


if __name__ == "__main__":
    from sbmlsim_core import OdeSystem
    from sbmlutils.factory import create_model

    from voxstrata_models.fat import MODEL_PATH_DROPLETS_IRI_LIVER

    results = create_model(
        model=model_droplets_iri_liver,
        filepath=MODEL_PATH_DROPLETS_IRI_LIVER,
        sbml_level=3,
        sbml_version=2,
    )

    # ODE equations
    ode_system = OdeSystem.from_sbml(results.sbml_path)
    ode_system.write(results.sbml_path.with_suffix(".md"))
