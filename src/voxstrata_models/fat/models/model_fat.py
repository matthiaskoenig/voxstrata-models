"""Minimal liver models of fat accumulation (Mandl & König).

One definition creates the models with and without lipid droplets. Triglycerides
(TG) are synthesized from free fatty acids (FFA) and diacylglycerol (DG); with
droplet classes they are stored in classes of lipid droplets of increasing size
(`tg1` to `tg4`), from microsteatosis to macrosteatosis. Synthesis is activated
and degradation inhibited by insulin. The fatty acid balance is closed: 3 FFA per
TG, VLDL leaves the cell as TG and is cleared from the plasma. The species of the
cell are in the fat free volume `Vli_nofat`, the TG makes up the fat volume
`Vli_fat` and `Vli` is calculated from both. The rates depend on the temperature
via `f_temperature`, the Arrhenius rule of the ischemia-reperfusion model.

Diacylglycerol and free fatty acids cause lipotoxicity (`ltx`), which kills the
cell above a threshold, smoothly and irreversibly; a dead cell has no rates.

A droplet class has a radius: lipolysis, the release of TG and fusion are
proportional to the surface per TG (`r1/r{k}`, Wallstab 2017), the large droplets
are also degraded by lipophagy.

The fluxes are calibrated by steady-state scans of `droplets_liver_fixed`
against published targets, see the notes of the parameters and the tests. The
scale of the fluxes follows the fate of the fatty acids of the human liver, the
fat of the liver reaches its steady state over days to weeks.

Plasma FFA and insulin drive the liver fat: the steatosis is a hyperinsulinemic,
FFA-loaded state. Insulin resistance (`f_ir`) is selective: lipolysis, the VLDL
secretion and the beta-oxidation lose their suppression by insulin, whereas the
DNL keeps its response to insulin.
"""

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    Model,
    Parameter,
    RateRule,
    Reaction,
    Species,
    UnitDefinition,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations, cell, simulation
from voxstrata_models.fat.models import templates


class U(templates.U):
    """Unit definitions of the fat models."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")
    l_per_mmole_min = UnitDefinition("l_per_mmole_min", "l/mmole/min")
    l_per_mmole = UnitDefinition("l_per_mmole", "l/mmole")
    um = UnitDefinition("um", "µm")
    um3_per_l = UnitDefinition("um3_per_l", "µm^3/l")


version = 1
# radii of the droplet classes, from micro to macro steatosis [µm]
DROPLET_RADII = {1: 0.5, 2: 2, 3: 5, 4: 12.5}
# the classes of the large droplets, which are degraded by lipophagy
LIPOPHAGY_CLASSES = (3, 4)
# the factors of the droplet fusion into the next class, calibrated with the
# steady states: large droplets are rare in the healthy state
FUSION_FACTORS = {1: 0.05, 2: 0.2, 3: 0.5}
# the fraction of the single TG pool of `fat_liver` which the secretion and the
# degradation access, the store is the rest
FAT_LIVER_TG_STORE = 0.1


def _notes() -> str:
    """Get the notes of a fat model."""
    return (
        f"""
    Phenomenological model for hepatic fat accumulation
    <a href="http://sbml.org">SBML</a> format.

    **version:** {version}

    ## Coupling
    At the volumes of a point of a tissue simulation (about 1e-12 l) the default
    tolerances of an integrator give wrong concentrations without an error. A
    coupling has to integrate with an absolute tolerance of
    {simulation.POINT_ABSOLUTE_TOLERANCE} and a relative tolerance of
    {simulation.POINT_RELATIVE_TOLERANCE}.

    ## Changelog
    **version 1**
    - initial model version

    """
        + terms_of_use
    )


def _compartments() -> list[Compartment]:
    """Get the compartments of a fat model."""
    return [
        cell.vext(U, 0.1),
        cell.vli(U, 1.5, constant=False),
        Compartment(
            "Vli_nofat",
            value=1.5,
            unit=U.liter,
            name="liver volume no fat",
            constant=True,
            sboTerm=SBO.PHYSICAL_COMPARTMENT,
            annotations=annotations.compartments["li"],
            port=True,
            notes="""The cell without its fat, the settable volume of the model. All
            species of the cell are in this volume, the fat does not dilute them.
            """,
        ),
        Compartment(
            "Vli_fat",
            value=None,
            unit=U.liter,
            name="liver fat volume",
            constant=False,
            sboTerm=SBO.PHYSICAL_COMPARTMENT,
            annotations=annotations.compartments["li"],
            port=True,
        ),
        cell.vmem(U),
    ]


def _species() -> list[Species]:
    """Get the species which every fat model has."""
    return [
        Species(
            "ins_ext",
            name="insulin",
            initialConcentration=500e-9,  # 500 [pM]
            compartment="Vext",
            substanceUnit=U.mmole,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["ins"],
            boundaryCondition=False,
            notes="""insulin""",
            port=True,
        ),
        Species(
            "ffa_ext",
            name="FFA (plasma)",
            initialConcentration=1.0,  # 0.5 - 2 [mM]
            compartment="Vext",
            substanceUnit=U.mmole,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["ffa"],
            boundaryCondition=False,
            notes="""free fatty acids""",
        ),
        Species(
            "ffa",
            name="FFA",
            initialConcentration=1.0,  # 0.5 - 2 [mM]
            compartment="Vli_nofat",
            substanceUnit=U.mmole,
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["ffa"],
            notes="handled as palmitic acid (C16)",
        ),
        Species(
            "acoa",
            name="acetyl-CoA",
            initialConcentration=0.1,
            compartment="Vli_nofat",
            substanceUnit=U.mmole,
            hasOnlySubstanceUnits=False,
            boundaryCondition=True,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["acoa"],
        ),
        Species(
            "vldl_ext",
            name="VLDL (plasma)",
            initialConcentration=0,
            compartment="Vext",
            substanceUnit=U.mmole,
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["vldl"],
        ),
        Species(
            "dg",
            initialConcentration=0.8,
            compartment="Vli_nofat",
            substanceUnit=U.mmole,
            name="DG",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["dg"],
        ),
        Species(
            "tg",
            initialConcentration=0.8,
            compartment="Vli_nofat",
            substanceUnit=U.mmole,
            name="TG",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["tg"],
        ),
        Species(
            sid="protein_dgat2",
            name="protein DGAT2",
            compartment="Vli_nofat",
            initialAmount=1.0,
            substanceUnit=U.dimensionless,
            sboTerm=SBO.MACROMOLECULE,
            conversionFactor="cf_dimensionless",
            hasOnlySubstanceUnits=True,
            annotations=annotations.species["protein"],
            notes="""
        Enzyme that catalyzes the reactions of S -> P + T (e.g. cytochrome P450).
        """,
        ),
    ]


def _parameters(f_tg_store: float) -> list[Parameter]:
    """Get the parameters which every fat model has.

    Args:
        f_tg_store: the access to the TG pool, see the parameter `f_tg_store`.

    Returns:
        The parameters.
    """
    return [
        Parameter(
            "ltx",
            0,
            U.dimensionless,
            name="lipotoxicity",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Damage of the cell by DG and FFA, in units of the threshold of
            the necrosis.""",
            constant=False,
        ),
        Parameter(
            "ltx_threshold",
            1,
            U.dimensionless,
            name="lipotoxicity threshold of the necrosis",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        Parameter(
            "LTX_k",
            4e-4,
            U.per_min,
            name="rate of the lipotoxicity by DG and by FFA",
            sboTerm=SBO.FORWARD_RATE_CONSTANT,
            notes="""With `LTX_kr` the steady state of `ltx` is below the threshold
            in the healthy state and the steatosis. Plasma FFA above about 1.8 mM
            kills the cell at any insulin, also at 60 pM; `ltx` is 0.87 at 1.5 mM
            and 60 pM.""",
        ),
        Parameter(
            "LTX_Km",
            10,
            U.mM,
            name="Km of DG and FFA of the lipotoxicity",
            sboTerm=SBO.MICHAELIS_CONSTANT,
            notes="""Above the concentrations of DG and FFA, so that the damage
            follows them almost linearly.""",
        ),
        Parameter(
            "LTX_kr",
            5e-5,
            U.per_min,
            name="rate of the repair of the lipotoxicity",
            sboTerm=SBO.FORWARD_RATE_CONSTANT,
            notes="""The damage is repaired over days to weeks.""",
        ),
        Parameter(
            sid="cf_dimensionless",
            value=1.0,
            unit=U.per_mmole,
            name="conversion factor for dimensionless species",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
        cell.tsim_parameter(U),
        Parameter(
            "TGSYN_Ka_ins",
            name="TGSYN_Ka_ins",
            value=650e-9,  # [mM] 650 pM
            unit=U.mM,
            sboTerm=SBO.ACTIVATION_CONSTANT,
            notes="""Activation of storage via insulin, set so that the default
            insulin of 500 pM is the calibrated state (`f_insulin` 0.43).""",
        ),
        Parameter(
            "n_ins",
            name="n_ins",
            value=1,
            unit=U.dimensionless,
            sboTerm=SBO.HILL_COEFFICIENT,
            notes="""Hill coefficient of the regulation via insulin, 1 keeps the
            liver fat graded in insulin.""",
        ),
        Parameter(
            "f_insulin",
            name="f_insulin",
            value="ins_ext^n_ins/(ins_ext^n_ins + TGSYN_Ka_ins^n_ins)",
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Activation via insulin, a Hill function in [0, 1] (0.5 at
            TGSYN_Ka_ins). The esterification and the droplet storage are activated;
            the rates inhibited by insulin use f_ins_inhibition; the DNL has its own
            `f_dnl_insulin`.
            """,
            constant=False,
        ),
        Parameter(
            "DNL_Ka_ins",
            name="DNL_Ka_ins",
            value=1350e-9,  # [mM] 1350 pM
            unit=U.mM,
            sboTerm=SBO.ACTIVATION_CONSTANT,
            notes="""Activation of the DNL via insulin, its own response.""",
        ),
        Parameter(
            "DNL_n_ins",
            name="DNL_n_ins",
            value=3,
            unit=U.dimensionless,
            sboTerm=SBO.HILL_COEFFICIENT,
            notes="""Hill coefficient of the activation of the DNL via insulin.""",
        ),
        Parameter(
            "f_dnl_insulin",
            name="f_dnl_insulin",
            value="ins_ext^DNL_n_ins/(ins_ext^DNL_n_ins + DNL_Ka_ins^DNL_n_ins)",
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Activation of the DNL via insulin, a Hill function in [0, 1],
            steeper than `f_insulin`, so that the share of the DNL rises with the
            hyperinsulinemia of a fatty liver. Calibrated for plasma FFA of 0.3 to
            1 mM and insulin of 375 to 1000 pM: at a higher insulin the DNL exceeds
            the demand of the cell, the net FFA import reverses and FFA leaves the
            cell (at 0.3 mM FFA from 1269 pM, at 0.5 mM from 1649 pM).""",
            constant=False,
        ),
        Parameter(
            "f_tg_store",
            f_tg_store,
            U.dimensionless,
            name="fraction of the TG pool which secretion and degradation access",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""1 with droplet classes, where the droplets are the store and
            `tg` the pool which the secretion and degradation act on. Below 1 in the
            model without droplets, whose only TG pool contains the store. The value
            is tuned to the healthy and the steatosis scenario; away from them
            `fat_liver` dies where the droplet model survives, see fat_liver.md.""",
        ),
        Parameter(
            "f_o2",
            1,
            U.dimensionless,
            name="oxygen factor of the beta-oxidation",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Factor of the beta-oxidation in [0, 1], 1 with enough oxygen.""",
            constant=True,
        ),
        Parameter(
            "f_adp",
            1,
            U.dimensionless,
            name="ADP factor of the beta-oxidation",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Factor of the beta-oxidation in [0, 1], 1 with enough ADP.""",
            constant=True,
        ),
        Parameter(
            "f_ir",
            0,
            U.dimensionless,
            name="insulin resistance [0 (sensitive), 1 (resistant)]",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Selective hepatic insulin resistance: the fraction of the
            suppression by insulin which is lost by the lipolysis, the VLDL secretion
            and the beta-oxidation; the activation via insulin (DNL, esterification,
            droplet storage) is not changed. Alone it lowers the liver fat, a result
            of the model; mice with the insulin receptor knocked out in the liver
            develop no steatosis (Haas 2009, PMID 19421055). The steatosis of the
            model is driven by the hyperinsulinemia and the plasma FFA.""",
            constant=True,
        ),
        Parameter(
            "f_ins_inhibition",
            name="f_ins_inhibition",
            value="1 dimensionless - (1 dimensionless - f_ir) * f_insulin",
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""Factor of the rates inhibited by insulin, in [0, 1]: 1 without
            insulin or with full insulin resistance.
            """,
            constant=False,
        ),
        Parameter(
            "tg_vbar",
            0.000973,
            U.l_per_mmole,
            name="molar volume of TG",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            notes="""885.4 g/mol at a density of 0.91 g/ml""",
        ),
    ]


def _reactions() -> list[Reaction]:
    """Get the reactions which every fat model has."""
    return [
        Reaction(
            sid="INSCL",
            name="INSCL",
            equation="ins_ext ->",
            compartment="Vmem",
            pars=[
                Parameter(
                    "INSCL_k",
                    0.0059,
                    U.per_min,
                    name="rate insulin clearance",
                    sboTerm=SBO.FORWARD_RATE_CONSTANT,
                    notes="""With `f_temperature` of 2 at 37 degrees and the default
                    volumes the half-life of insulin is 3.9 min, the initial
                    mono-exponential half-life of endogenous insulin in normal men
                    (3.9 +/- 0.3 min, Matthews 1985, PMID 2863015).""",
                ),
            ],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * INSCL_k * ins_ext",
                U.mmole_per_min,
            ),
            sboTerm=SBO.TRANSPORT_REACTION,
            notes="""insulin clearance by the liver, normally around 50%.
        """,
        ),
        Reaction(
            sid="FFAIM",
            name="FFA import (FFAIM)",
            equation="ffa_ext <-> ffa",
            compartment="Vmem",
            pars=[
                Parameter(
                    "FFAIM_Vmax",
                    0.46,
                    U.mmole_per_min_l,
                    name="Vmax FFA import",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    notes="""FFA import is the source of most fatty acids; the value is
                    set with the scans of the steady states.""",
                ),
                Parameter(
                    "FFAIM_Km_ffa",
                    0.300,
                    U.mM,
                    name="Km FFA import",
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * "
                "FFAIM_Vmax/FFAIM_Km_ffa * (ffa_ext-ffa)/"
                "(1 dimensionless + ffa_ext/FFAIM_Km_ffa + ffa/FFAIM_Km_ffa)",
                U.mmole_per_min,
            ),
            sboTerm=SBO.TRANSPORT_REACTION,
            notes="""reversible FFA import;
            catalyzed via CD36 and FAT
            """,
        ),
        Reaction(
            sid="DNL",
            name="De novo liponeogenesis (DNL)",
            equation="8 acoa -> ffa [ins_ext]",
            compartment="Vmem",
            pars=[
                Parameter(
                    "DNL_Vmax",
                    0.074,
                    U.mmole_per_min_l,
                    name="Vmax DNL",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    notes="""In the steatosis scenario the FFA import is 2.2 times the
                    DNL: of the TG of the liver in NAFLD 59.0 +/- 9.9% came from
                    plasma NEFA and 26.1 +/- 6.7% from DNL (Donnelly 2005, PMID
                    15864352). The share of the DNL rises with the insulin from 9%
                    to 31%, the DNL flux from 11 to 64 µmol/min at 1.5 l; the share
                    in the VLDL-TG palmitate of humans is 10.1% with low and 23.2%
                    with high liver fat, 0.78 and 2.57 µmol/min of VLDL-TG made from
                    the DNL (Lambert 2014, PMID 24316260), see the TODO.""",
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * f_dnl_insulin * Vli_nofat * DNL_Vmax",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
            notes="""DNL from acetyl-Coa and malonyl-CoA (glucose);
            activated via insulin;
            catalyzed via ACC1 and FAS
            """,
        ),
        Reaction(
            sid="BOX",
            name="Beta oxidation FFA (BOX)",
            equation="ffa -> 8 * acoa [ins_ext]",
            compartment="Vmem",
            pars=[
                Parameter(
                    "BOX_Vmax",
                    0.05,
                    U.mmole_per_min_l,
                    name="Vmax BOX",
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    notes="""A fate of the fatty acids of the liver at the steady state:
                    62% of the disposal (BOX and 3 VLDLS) in the healthy state, 50% in
                    the steatosis scenario; after an 18 h fast about 70% are oxidized
                    (Hodson 2019, PMID 30457067). Its ATP is scaled by BOXATP_f in
                    the coupled model.""",
                ),
                Parameter(
                    "BOX_Km",
                    0.3,
                    U.mM,
                    name="Km FFA of BOX",
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                ),
                Parameter(
                    "BOX_ki",
                    0.4,
                    U.dimensionless,
                    name="maximal inhibition of BOX via insulin",
                    sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                    notes="""Fraction of BOX which full insulin inhibits, lost with
                    `f_ir`; insulin shifts the fate of the fatty acids from the oxidation
                    to the esterification (Hodson 2019, PMID 30457067). Whether the
                    hepatic oxidation is raised in NAFLD is disputed, see the README.""",
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * BOX_Vmax * "
                "ffa/(ffa + BOX_Km) * (1 dimensionless - BOX_ki * (1 dimensionless - f_ins_inhibition)) "
                "* f_o2 * f_adp",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
            notes="""Beta oxidation, saturable in the FFA, inhibited via insulin
            (at most by BOX_ki, lost with `f_ir`) and scaled by the factors of oxygen
            and ADP; catalyzed via AOX
        """,
        ),
        Reaction(
            sid="DGSYN",
            name="DG synthesis (DGSYN)",
            equation="2 ffa -> dg [ins_ext]",
            compartment="Vli_nofat",
            pars=[
                Parameter(
                    "DGSYN_Vmax",
                    0.03,
                    U.per_min,
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    name="Vmax DG synthesis",
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * DGSYN_Vmax * "
                "ffa * f_insulin",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
            notes="""De novo DG synthesis.
            activated via insulin.
            """,
        ),
        Reaction(
            sid="TGSYN",
            name="TG synthesis (TGSYN)",
            equation="dg + ffa -> tg [ins_ext, protein_dgat2]",
            compartment="Vli_nofat",
            pars=[
                Parameter(
                    "TGSYN_Vmax",
                    0.15,
                    U.l_per_mmole_min,
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    name="Vmax TG synthesis",
                ),
                Parameter(
                    "TGSYN_tg_max",
                    500,
                    U.mM,
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    name="TG capacity of TG synthesis",
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * protein_dgat2 * "
                "TGSYN_Vmax * ffa * dg * (1 dimensionless - tg/TGSYN_tg_max)",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
            notes="""De novo TG synthesis.""",
        ),
        Reaction(
            sid="VLDLS",
            name="VLDL secretion (VLDLS)",
            equation="tg -> vldl_ext",
            compartment="Vli_nofat",
            pars=[
                Parameter(
                    "VLDLS_Vmax",
                    0.0165,
                    U.mmole_per_min_l,
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    name="Vmax VLDL secretion",
                    notes="""The secretion rises with the liver fat, 15 µmol/min in the
                    healthy state and 34 µmol/min in the steatosis scenario at the
                    1.5 l of the model, as secretion of 11.4 and 24.3 µmol/min with
                    normal and high liver fat (Fabbrini 2008, PMID 18242210).""",
                ),
                Parameter(
                    "VLDLS_Km",
                    6.0,
                    U.mM,
                    sboTerm=SBO.MICHAELIS_CONSTANT,
                    name="Km TG of the VLDL secretion",
                    notes="""Saturates above 10% liver fat, softer than the plateau of
                    Fabbrini 2008 (PMID 18242210): a lower Km with a recalibrated Vmax
                    steepens the response of the fat to insulin, see the README.""",
                ),
                Parameter(
                    "VLDLS_ki",
                    0.3,
                    U.dimensionless,
                    sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                    name="maximal inhibition of the VLDL secretion via insulin",
                    notes="""Fraction of the secretion which full insulin inhibits, lost
                    with `f_ir`. Acute hyperinsulinemia lowered the VLDL-TG production
                    by 66% in lean subjects (Lewis 1993, PMID 8495807), partly independent
                    of the plasma FFA (Lewis 1995, PMID 7814610).""",
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * VLDLS_Vmax * "
                "f_tg_store * tg/(f_tg_store * tg + VLDLS_Km) * "
                "(1 dimensionless - VLDLS_ki * (1 dimensionless - f_ins_inhibition))",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
            notes="""VLDL synthesis and secretion, saturable in the TG of the pool
            and suppressed by insulin (at most by VLDLS_ki).""",
        ),
        Reaction(
            sid="VLDLCL",
            name="VLDL clearance (VLDLCL)",
            equation="vldl_ext ->",
            compartment="Vext",
            pars=[
                Parameter(
                    "VLDLCL_k",
                    0.0058,
                    U.per_min,
                    name="rate of the VLDL clearance",
                    sboTerm=SBO.FORWARD_RATE_CONSTANT,
                    notes="""VLDL-TG half-life of about 1 h with `f_temperature` of 2
                    at 37 degrees: the fractional turnover of VLDL-TG in ten healthy
                    women after isocaloric feeding is 0.61 +/- 0.08 pools/h, a
                    half-life of ln(2)/0.61 = 1.1 h (Bellou 2013, PMID 23533676).""",
                ),
            ],
            rules=[],
            formula=("f_temperature * Vext * VLDLCL_k * vldl_ext", U.mmole_per_min),
            sboTerm=SBO.TRANSPORT_REACTION,
            notes="""Clearance of VLDL from the plasma by extrahepatic tissues, which
            needs no live cell of the liver.""",
        ),
        Reaction(
            sid="TGDEG",
            name="TG degradation (TGDEG)",
            equation="tg -> 3 ffa [ins_ext]",
            compartment="Vli_nofat",
            pars=[
                Parameter(
                    "TGDEG_Vmax",
                    8e-5,
                    U.per_min,
                    sboTerm=SBO.MAXIMAL_VELOCITY,
                    name="rate of the TG degradation",
                ),
            ],
            rules=[],
            formula=(
                "f_temperature * (1 dimensionless - necrosis) * Vli_nofat * "
                "TGDEG_Vmax * f_ins_inhibition * f_tg_store * tg",
                U.mmole_per_min,
            ),
            sboTerm=SBO.BIOCHEMICAL_REACTION,
            notes="""TG degradation.
            inhibited via insulin
            """,
        ),
    ]


def _lipotoxicity_rate_rule() -> RateRule:
    """Get the rate of the lipotoxicity, which freezes when the cell is dead."""
    return RateRule(
        "ltx",
        "f_temperature * (1 dimensionless - necrosis) * (LTX_k * dg/(dg + LTX_Km) + "
        "LTX_k * ffa/(ffa + LTX_Km) - LTX_kr * ltx)",
        U.per_min,
        name="rate of the lipotoxicity",
        notes="""Saturable input from DG and FFA and a first order repair. The rate is 0
        after the necrosis, so that the cell stays dead.""",
    )


def _volume_rules(tg_total: str) -> list[AssignmentRule]:
    """Get the rules of the volumes of a fat model.

    Args:
        tg_total: the term of the TG which makes up the fat volume.

    Returns:
        The rules.
    """
    return [
        AssignmentRule(
            "Vli_fat",
            f"tg_vbar * {tg_total} * Vli_nofat",
            U.liter,
            name="liver fat volume",
        ),
        AssignmentRule(
            "Vli",
            "Vli_nofat + Vli_fat",
            U.liter,
            name="liver volume based on liver and fat phase",
        ),
        AssignmentRule(
            "f_fat",
            "Vli_fat/(Vli_fat + Vli_nofat)",
            U.dimensionless,
            name="fat fraction of volume",
        ),
    ]


def _droplet_rules(classes: list[int]) -> list[AssignmentRule]:
    """Get the rules of the TG in the droplet classes.

    Args:
        classes: the droplet classes.

    Returns:
        The rules.
    """
    rules = []
    for k in classes:
        others = "+".join(f"tg{j}" for j in classes if j != k)
        rules.append(
            AssignmentRule(
                f"tg{k}_max",
                f"tg_max - ({others})",
                U.mM,
                name=f"free capacity of droplet class {k}",
            )
        )
    rules.append(
        AssignmentRule(
            "tgd",
            " + ".join(f"tg{k}" for k in classes),
            name="TG in all droplet fractions",
            unit=U.mM,
        )
    )
    for k in classes:
        rules.append(
            AssignmentRule(
                f"tg{k}_f",
                f"tg{k}/tg_max",
                U.dimensionless,
                name=f"TG fraction in droplet class {k}",
            )
        )
    rules.append(
        AssignmentRule(
            "tgd_f",
            "tgd/tg_max",
            U.dimensionless,
            name="TG fraction in all droplet classes",
        )
    )
    return rules


def _add_droplets(model: Model, classes: list[int]) -> None:
    """Add the droplet classes to a fat model.

    Args:
        model: the model, changed in place.
        classes: the droplet classes.
    """
    model.species.append(
        Species(
            sid="protein_ldsyn",
            name="protein LD synthesis",
            compartment="Vli_nofat",
            initialAmount=1.0,
            substanceUnit=U.dimensionless,
            sboTerm=SBO.MACROMOLECULE,
            conversionFactor="cf_dimensionless",
            hasOnlySubstanceUnits=True,
            annotations=annotations.species["protein"],
            notes="""
            Enzyme catalyzing fat synthesis on LD
            """,
        ),
    )
    for k_droplet in classes:
        model.species.append(
            Species(
                f"tg{k_droplet}",
                initialConcentration=0.0,
                compartment="Vli_nofat",
                substanceUnit=U.mmole,
                name=f"TG in droplet class {k_droplet}",
                hasOnlySubstanceUnits=False,
                sboTerm=SBO.SIMPLE_CHEMICAL,
                annotations=annotations.species["tg"],
            )
        )
    model.species.append(
        Species(
            "tgd",
            initialConcentration=0.0,
            compartment="Vli_nofat",
            substanceUnit=U.mmole,
            name="TG in all droplet classes",
            hasOnlySubstanceUnits=False,
            sboTerm=SBO.SIMPLE_CHEMICAL,
            annotations=annotations.species["tg"],
        )
    )

    model.parameters.extend(
        [
            Parameter(
                "TGDSYN_Vmax",
                7.5e-4,
                U.per_min,
                sboTerm=SBO.MAXIMAL_VELOCITY,
                name="rate of the TG transfer into droplets",
            ),
            Parameter(
                "TGDDEG_Vmax",
                0.0103,
                U.mmole_per_min_l,
                sboTerm=SBO.MAXIMAL_VELOCITY,
                name="Vmax of the TG release from droplets",
            ),
            Parameter(
                "TGDDEG_Km",
                95,
                U.mM,
                sboTerm=SBO.MICHAELIS_CONSTANT,
                name="Km of the TG release from droplets",
                notes="""Above the TG of the droplets: a release closer to zero order
                steepens the response of the fat to plasma FFA, see the README.""",
            ),
            Parameter(
                "TGLIP_Vmax",
                1.3e-5,
                U.per_min,
                sboTerm=SBO.MAXIMAL_VELOCITY,
                name="rate of the lipolysis of the smallest droplets",
                notes="""First order in the TG of a class, scaled by the surface per
                TG of the class.""",
            ),
            Parameter(
                "LIPOPH_k",
                2.1e-5,
                U.per_min,
                sboTerm=SBO.FORWARD_RATE_CONSTANT,
                name="rate of the lipophagy of the large droplets",
            ),
            Parameter(
                "tg_max",
                500,
                U.mM,
                name="capacity of TG in all droplets",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
        ]
    )
    model.rules.extend(_droplet_rules(classes))

    model.parameters.append(
        Parameter(
            "cf_um3_per_l",
            1e15,
            U.um3_per_l,
            name="conversion factor of a volume in l to µm^3",
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
        ),
    )
    for k_droplet, radius in DROPLET_RADII.items():
        model.parameters.append(
            Parameter(
                f"r{k_droplet}",
                radius,
                U.um,
                name=f"radius of droplet class {k_droplet}",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
        )
        model.rules.append(
            AssignmentRule(
                f"n{k_droplet}",
                f"3 dimensionless * tg_vbar * tg{k_droplet} * Vli_nofat * cf_um3_per_l/"
                f"(4 dimensionless * pi * r{k_droplet}^3)",
                U.dimensionless,
                name=f"number of droplets of class {k_droplet}",
                notes="""The volume of the TG of the class divided by the volume of one
                droplet with the radius of the class.""",
            ),
        )

    for k_droplet in classes:
        model.parameters.append(
            Parameter(
                f"f{k_droplet}",
                1,
                U.dimensionless,
                name=f"factor of the TG transfer into droplet class {k_droplet}",
                sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            ),
        )
        if k_droplet < classes[-1]:
            model.parameters.append(
                Parameter(
                    f"f{k_droplet}{k_droplet + 1}",
                    FUSION_FACTORS[k_droplet],
                    U.dimensionless,
                    name=f"factor of the droplet fusion {k_droplet} to {k_droplet + 1}",
                    sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
                ),
            )

    for k_droplet in classes:
        # synthesis and degradation of droplets only in the smallest class
        if k_droplet == 1:
            model.reactions.append(
                Reaction(
                    sid=f"TGDSYN_v{k_droplet}",
                    name=f"TG v{k_droplet}",
                    equation=f"tg -> tg{k_droplet} [ins_ext, protein_ldsyn]",
                    compartment="Vli_nofat",
                    formula=(
                        f"f_temperature * (1 dimensionless - necrosis) * f_insulin * "
                        f"protein_ldsyn * Vli_nofat * f{k_droplet} * TGDSYN_Vmax * tg * "
                        f"(1 dimensionless - tg{k_droplet}/tg{k_droplet}_max)",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.TRANSPORT_REACTION,
                    notes="""de novo synthesis.""",
                )
            )
            model.reactions.append(
                Reaction(
                    sid=f"TGDDEG{k_droplet}",
                    name=f"TG degradation {k_droplet} (TGDEG{k_droplet})",
                    equation=f"tg{k_droplet} -> tg [ins_ext]",
                    compartment="Vli_nofat",
                    formula=(
                        f"f_temperature * (1 dimensionless - necrosis) * Vli_nofat * "
                        f"TGDDEG_Vmax * f_ins_inhibition * tg{k_droplet}/(tg{k_droplet} + TGDDEG_Km)",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.TRANSPORT_REACTION,
                    notes="""TG degradation.
                    inhibited via insulin
                    """,
                )
            )

        # fusion into the next larger class and degradation into the next smaller class
        if k_droplet < classes[-1]:
            model.reactions.append(
                Reaction(
                    sid=f"TGDSYN_v{k_droplet}{k_droplet + 1}",
                    name=f"TG v{k_droplet}{k_droplet + 1}",
                    equation=(
                        f"tg{k_droplet} -> tg{k_droplet + 1} [ins_ext, protein_ldsyn]"
                    ),
                    compartment="Vli_nofat",
                    formula=(
                        # without the capacity of the larger class:
                        # * (1 dimensionless - tg{k+1}/tg{k+1}_max)
                        f"f_temperature * (1 dimensionless - necrosis) * f_insulin * "
                        f"protein_ldsyn * Vli_nofat * f{k_droplet}{k_droplet + 1} * "
                        f"TGDSYN_Vmax * tg{k_droplet} * r1/r{k_droplet}",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.TRANSPORT_REACTION,
                    notes="""droplet fusion, proportional to the surface per TG.""",
                )
            )
            model.reactions.append(
                Reaction(
                    sid=f"TGDDEG{k_droplet + 1}{k_droplet}",
                    name=f"TG v{k_droplet + 1}{k_droplet}",
                    equation=f"tg{k_droplet + 1} -> tg{k_droplet} [ins_ext]",
                    compartment="Vli_nofat",
                    formula=(
                        f"f_temperature * (1 dimensionless - necrosis) * Vli_nofat * "
                        f"TGDDEG_Vmax * f_ins_inhibition * "
                        f"tg{k_droplet + 1}/(tg{k_droplet + 1} + TGDDEG_Km) * "
                        f"r1/r{k_droplet + 1}",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.TRANSPORT_REACTION,
                    notes="""TG degradation, proportional to the surface per TG of
                    the class which loses the TG;
                    inhibited via insulin
                    """,
                )
            )

        # lipolysis on the droplet surface
        model.reactions.append(
            Reaction(
                sid=f"TGLIP{k_droplet}",
                name=f"Lipolysis of droplet class {k_droplet} (TGLIP{k_droplet})",
                equation=f"tg{k_droplet} -> 3 ffa [ins_ext]",
                compartment="Vli_nofat",
                formula=(
                    f"f_temperature * (1 dimensionless - necrosis) * Vli_nofat * "
                    f"TGLIP_Vmax * f_ins_inhibition * tg{k_droplet} * r1/r{k_droplet}",
                    U.mmole_per_min,
                ),
                sboTerm=SBO.BIOCHEMICAL_REACTION,
                notes="""Lipolysis of the TG of the droplets on their surface, so
                proportional to the surface per TG (Wallstab 2017); inhibited via
                insulin.
                """,
            )
        )
        # lipophagy of the large droplets
        if k_droplet in LIPOPHAGY_CLASSES:
            model.reactions.append(
                Reaction(
                    sid=f"LIPOPH{k_droplet}",
                    name=f"Lipophagy of droplet class {k_droplet} (LIPOPH{k_droplet})",
                    equation=f"tg{k_droplet} -> 3 ffa [ins_ext]",
                    compartment="Vli_nofat",
                    formula=(
                        f"f_temperature * (1 dimensionless - necrosis) * Vli_nofat * "
                        f"LIPOPH_k * f_ins_inhibition * tg{k_droplet}",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.BIOCHEMICAL_REACTION,
                    notes="""Lipophagy of the large droplets, inhibited via insulin.""",
                )
            )


def create_fat_model(sid: str, droplet_classes: int) -> Model:
    """Create a fat model.

    All variants share one definition of their common elements. Without droplet
    classes `Vli_fat` counts only `tg` and the reactions on droplets do not exist.

    Args:
        sid: the id of the model.
        droplet_classes: the number of droplet classes, 0 or the four of
            `DROPLET_RADII`.

    Returns:
        The model.

    Raises:
        ValueError: for another number of droplet classes.
    """
    if droplet_classes not in (0, len(DROPLET_RADII)):
        raise ValueError(f"Unsupported number of droplet classes: {droplet_classes}")

    name = "Model for hepatic fat accumulation"
    if droplet_classes:
        name += " in lipid droplets"
    model = Model(
        sid=sid,
        name=name,
        notes=_notes(),
        creators=creators,
        units=U,
        model_units=templates.model_units,
    )
    temperature_parameters, temperature_rules = cell.temperature_scaling(U)
    necrosis_parameters, necrosis_rules, necrosis_rate_rules = cell.necrosis_elements(
        U,
        cell.above("ltx", "ltx_threshold"),
        name="condition for necrosis by lipotoxicity",
        cause="fat",
    )
    model.compartments = _compartments()
    model.species = _species()
    model.parameters = [
        *_parameters(1.0 if droplet_classes else FAT_LIVER_TG_STORE),
        *temperature_parameters,
        *necrosis_parameters,
    ]
    model.reactions = _reactions()
    model.rate_rules = [
        cell.tsim_rate_rule(U),
        _lipotoxicity_rate_rule(),
        *necrosis_rate_rules,
    ]
    model.rules = [
        *temperature_rules,
        *_volume_rules("(tg + tgd)" if droplet_classes else "tg"),
        *necrosis_rules,
    ]
    if droplet_classes:
        _add_droplets(model, list(range(1, droplet_classes + 1)))
    return model


model_fat_liver = create_fat_model("fat_liver", 0)
model_droplets_liver = create_fat_model("droplets_liver", 4)
