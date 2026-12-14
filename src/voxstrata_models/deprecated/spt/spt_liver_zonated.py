"""Minimal zonated model of the liver consisting of a single sinusoid.

The sinusoid is a chain of sinusoidal compartments, each with a space of Disse
and a hepatocyte (a liver submodel), between the periportal and the perivenous
compartment. The substrate S and the product P are transported by convection and
diffusion.

FIXME/TODO:
sinusoidal model (zonated S->P model)
- [ ] simulation zonated sinusoid
- [ ] simulation whole-body + zonated liver model
- [x] transport model (no liver)
- [ ] version of model with liver metabolism (model coupling)
- [ ] version of model with whole-body coupling
- [no] version with fluxes due to fenestraetion
"""

from dataclasses import dataclass

from pkpdsim.templates import creators, terms_of_use
from sbmlutils.factory import (
    PORT_SUFFIX,
    AssignmentRule,
    Compartment,
    ExternalModelDefinition,
    FactoryResult,
    Model,
    Parameter,
    Reaction,
    ReplacedElement,
    Species,
    Submodel,
    UnitDefinition,
    create_model,
)
from sbmlutils.metadata import SBO

from voxstrata_models.common import annotations

from voxstrata_models.spt.models import templates


@dataclass
class ZonationSettings:
    """Settings of the zonated model."""

    n_cells: int  # Number of cells along sinusoid
    fenestraetion: bool  # fenestraetion based diffusion and fluxes

    @property
    def sid(self) -> str:
        """Id of the zonated model."""
        return f"spt_liver_zonated__{self.n_cells}"


class U(templates.U):
    """UnitDefinitions."""

    ml = UnitDefinition("ml", "ml")
    mumole = UnitDefinition("mumole", "µmole")
    s = UnitDefinition("s", "s")
    kg = UnitDefinition("kg", "kg")
    m = UnitDefinition("m", "m")
    m2 = UnitDefinition("m2", "m^2")
    m3 = UnitDefinition("m3", "m^3")
    per_s = UnitDefinition("per_s", "1/s")
    mole_per_s = UnitDefinition("mole_per_s", "mole/s")
    mole_per_s_per_mM = UnitDefinition("mole_per_s_per_mM", "mole/s/mmole/l")
    mole_per_s_per_mM2 = UnitDefinition("mole_per_s_per_mM2", "mole/s/(mmole/l)^2")
    m_per_s = UnitDefinition("m_per_s", "m/s")
    m2_per_s = UnitDefinition("m2_per_s", "m^2/s")
    m3_per_s = UnitDefinition("m3_per_s", "m^3/s")
    mM = UnitDefinition("mM", "mmole/l")
    mM_s = UnitDefinition("mM_s", "mmole/l*s")
    per_mM = UnitDefinition("per_mM", "1/(mmole/l)")
    per_m2 = UnitDefinition("per_m2", "1/m^2")
    per_m3 = UnitDefinition("per_m3", "1/m^3")
    kg_per_m3 = UnitDefinition("kg_per_m3", "kg/m^3")
    m3_per_skg = UnitDefinition("m3_per_skg", "m^3/s/kg")
    Pa = UnitDefinition("Pa", "kg/m/s^2")
    Pa_s = UnitDefinition("Pa_s", "kg/m/s^2*s")
    Pa_s_per_m4 = UnitDefinition("Pa_s_per_m4", "kg/m/s^2 *s/m^4")
    Pa_s_per_m3 = UnitDefinition("Pa_s_per_m3", "kg/m/s^2 *s/m^3")
    Pa_s_per_m2 = UnitDefinition("Pa_s_per_m2", "kg/m/s^2 *s/m^2")
    m6_per_Pa2_s2 = UnitDefinition("m6_per_Pa2_s2", "m^6/(kg/m/s^2)^2/s^2")
    s_l_per_min_m3 = UnitDefinition("s_l_per_min_m3", "s*l/min/m^3")
    l_per_m3 = UnitDefinition("l_per_m3", "l/m^3")


def create_zonated_model(settings: ZonationSettings) -> Model:
    """Create the zonated model of a sinusoid with liver submodels.

    Args:
        settings: number of cells and the transport across the fenestrae

    Returns:
        The comp model with the liver model `spt_liver.xml` as external model,
        which has to be in the directory of the created model.
    """
    version = 1
    n_cells = settings.n_cells

    _m = Model(
        sid=settings.sid,
        name="Model for zonated hepatic S -> P + T metabolism in the liver",
        notes=f"""
        Model for hepatic metabolism of substrate (S) to product (P) and toxic byproduct (T)
        encoded in <a href="http://sbml.org">SBML</a> format.

        The model consists of of a single liver compartment with single metabolic conversion
        reaction which converts the substrate S to the product P and a toxic byproduct T `S -> P + T`.
        The product P can be exported from the liver with the toxic side product T being confined to
        the liver.

        If the hepatic concentration of the toxic substance T reaches a critical threshold necrosis is
        initiated.

        **version:** {version}

        ## Changelog

        **version 1**

        - initial model version
        """
        + terms_of_use,
        creators=creators,
        units=U,
        model_units=templates.model_units,
    )

    liver_id = "spt_liver"

    # metabolic submodels
    _m.external_model_definitions = [
        ExternalModelDefinition(
            sid="liver",
            name="liver model definition",
            source=f"{liver_id}.xml",
            modelRef=liver_id,
        )
    ]

    # submodels for cells
    for k in range(n_cells):
        _m.submodels.append(
            Submodel(sid=f"H{k:02}_submodel", modelRef="liver", name="liver submodel"),
        )

    ##########################################################################
    # Parameters
    ##########################################################################
    _m.parameters.extend(
        [
            Parameter(
                "Nc",
                n_cells,
                U.dimensionless,
                name="number of cells in sinusoidal unit",
            ),
            Parameter(
                "Nf",
                n_cells,
                U.dimensionless,
                name="external compartments per cell",
            ),
            Parameter("L", 500e-6, U.meter, name="length sinusoid"),
            Parameter("y_sin", 4.4e-6, U.meter, name="sinusoidal radius"),
            Parameter("y_end", 0.165e-6, U.meter, name="endothelial cell thickness"),
            Parameter("y_dis", 2.3e-6, U.meter, name="diameter space of disse"),
            Parameter("y_cell", 9.4e-6, U.meter, name="cell diameter"),
            Parameter("N_fen", 10e12, U.per_m2, name="fenestrae density"),
            Parameter("r_fen", 53.5e-9, U.meter, name="radius fenestrae"),
            Parameter("rho_liver", 1.25e3, U.kg_per_m3, name="density of liver"),
            Parameter(
                "f_tissue", 0.8, U.dimensionless, name="parenchymal fraction of liver"
            ),
            Parameter("D_S", 0.440e-9, U.m2_per_s, name="diffusion constant S"),
            Parameter("D_P", 0.360e-9, U.m2_per_s, name="diffusion constant P"),
            Parameter(
                "conversion_transport",
                60 / 1000,
                U.s_l_per_min_m3,
                name="conversion_factor [m^3/s] -> [l/min]",
            ),
            Parameter(
                "conversion_volume",
                1 / 1000,
                U.l_per_m3,
                name="conversion_factor [m^3] -> [l]",
            ),
        ]
    )
    if not settings.fenestraetion:
        # constant flow as input
        _m.parameters.extend(
            [
                Parameter("v_sin", 180e-6, U.m_per_s, name="flow velocity"),
            ]
        )
    else:
        # flow distribution along sinusoid calculated from equations based on
        # pressure gradient
        _m.parameters.extend(
            [
                Parameter("Pa", 1333.22, U.Pa, name="portal pressure"),
                Parameter("Pb", 266.64, U.Pa, name="perivenous pressure"),
                Parameter("r_S", 0.36e-9, U.m, name="diameter S"),
                Parameter("r_P", 0.20e-9, U.m, name="diameter P"),
                Parameter(
                    "nu_f",
                    10,
                    U.dimensionless,
                    name="viscosity factor for sinusoidal resistance",
                ),
                Parameter("nu_plasma", 0.0018, U.Pa_s, name="plasma viscosity"),
            ]
        )

    _m.parameters.append(
        Parameter(
            sid="f_metabolism",
            value=1.0,
            unit=U.dimensionless,
            sboTerm=SBO.QUANTITATIVE_SYSTEMS_DESCRIPTION_PARAMETER,
            name="global flag to alter metabolism",
        ),
    )
    for k in range(n_cells):
        _m.replaced_elements.extend(
            [
                ReplacedElement(
                    metaId=f"f_metabolism_{k:02}_RE",
                    elementRef="f_metabolism",
                    submodelRef=f"H{k:02}_submodel",
                    portRef=f"f_metabolism{PORT_SUFFIX}",
                ),
            ]
        )

    # ##########################################################################
    # # AssignmentRules
    # ##########################################################################
    _m.rules.extend(
        [
            AssignmentRule("x_cell", "L/Nc", U.m, name="length cell compartment"),
            AssignmentRule(
                "x_sin", "x_cell/Nf", U.m, name="length sinusoidal compartment"
            ),
            AssignmentRule("A_sin", "pi*y_sin^2", U.m2, name="cross section sinusoid"),
            AssignmentRule(
                "A_dis",
                "pi*(y_sin+y_end+y_dis)^2 - pi*(y_sin+y_end)^2",
                U.m2,
                name="cross section space of Disse",
            ),
            AssignmentRule(
                "A_sindis",
                "2 dimensionless *pi*y_sin*x_sin",
                U.m2,
                name="exchange area between sinusoid and Disse",
            ),
            AssignmentRule(
                "A_sinunit",
                "pi*(y_sin+y_end+y_dis+y_cell)^2",
                U.m2,
                name="cross section sinusoidal unit",
            ),
            AssignmentRule(
                "Vol_sin", "A_sin*x_sin", U.m3, name="volume sinusoidal compartment"
            ),
            AssignmentRule(
                "Vol_dis", "A_dis*x_sin", U.m3, name="volume Disse compartment"
            ),
            AssignmentRule(
                "Vol_cell",
                "pi*x_cell*( (y_sin+y_end+y_dis+y_cell)^2-(y_sin+y_end+y_dis)^2 )",
                U.m3,
                name="volume cell compartment",
            ),
            AssignmentRule("Vol_pp", "Vol_sin", U.m3, name="volume periportal"),
            AssignmentRule("Vol_pv", "Vol_sin", U.m3, name="volume perivenious"),
            AssignmentRule(
                "Vol_sinunit",
                "L*pi*(y_sin+y_end+y_dis+y_cell)^2",
                U.m3,
                name="total volume sinusoidal unit",
            ),
            AssignmentRule(
                "f_sin",
                "Vol_sin/(A_sinunit*x_sin)",
                U.dimensionless,
                name="sinusoidal fraction of volume",
            ),
            AssignmentRule(
                "f_dis",
                "Vol_dis/(A_sinunit*x_sin)",
                U.dimensionless,
                name="Disse fraction of volume",
            ),
            AssignmentRule(
                "f_cell",
                "Vol_cell/(A_sinunit*x_sin)",
                U.dimensionless,
                name="cell fraction of volume",
            ),
        ]
    )

    # diffusion constants
    for sid in ["S", "P"]:
        _m.rules.extend(
            [
                AssignmentRule(f"Dx_sin_{sid}", f"D_{sid}/x_sin * A_sin", U.m3_per_s),
                AssignmentRule(f"Dx_dis_{sid}", f"D_{sid}/x_sin * A_dis", U.m3_per_s),
            ]
        )

    if not settings.fenestraetion:
        for sid in ["S", "P"]:
            _m.rules.extend(
                [
                    AssignmentRule(
                        f"Dy_sindis_{sid}", f"D_{sid}/y_dis * A_sindis", U.m3_per_s
                    ),
                ]
            )
        _m.rules.extend(
            [
                AssignmentRule("Q", "v_sin * A_sin", U.m3_per_s),
            ]
        )
    else:
        for sid in ["S", "P"]:
            _m.rules.extend(
                [
                    AssignmentRule(
                        f"Dy_sindis_{sid}",
                        f"D_{sid}/y_dis * f_fen * A_sindis * (1 dimensionless - r_{sid}/r_fen)^2"
                        f"* (1 dimensionless - 2.104 dimensionless * r_{sid}/r_fen + 2.09 dimensionless * (r_{sid}/r_fen)^3 - 0.95 dimensionless * (r_{sid}/r_fen)^5)",
                        U.m3_per_s,
                    ),
                ]
            )
        # FIXME: Q dependent on position
        _m.rules.extend(
            [
                AssignmentRule(
                    "f_fen",
                    "N_fen*pi*(r_fen)^2",
                    U.dimensionless,
                    name="fenestration porosity",
                ),
                AssignmentRule(
                    "P0",
                    "0.5 dimensionless * (Pa+Pb)",
                    U.Pa,
                    name="resulting oncotic pressure P0 = Poc-Pot",
                ),
                AssignmentRule(
                    "nu", "nu_f * nu_plasma", U.Pa_s, name="hepatic viscocity"
                ),
                AssignmentRule(
                    "W",
                    "8 dimensionless * nu/(pi*y_sin^4)",
                    U.Pa_s_per_m4,
                    name="specific hydraulic resistance capillary",
                ),
                AssignmentRule(
                    "w",
                    "4 dimensionless *nu*y_end/(pi^2* r_fen^4*y_sin*N_fen)",
                    U.Pa_s_per_m2,
                    name="specific hydraulic resistance of all pores",
                ),
                AssignmentRule("lambda", "sqrt(w/W)", U.m),
                AssignmentRule("PP_x", "0 m", U.m),
                AssignmentRule(
                    "PP_Q",
                    "-1 dimensionless / sqrt(W*w) * ((-(Pb-P0)+(Pa-P0)*exp(-L/lambda))/(exp(-L/lambda) - exp(L/lambda)) * exp(PP_x/lambda)"
                    "-(Pb-P0-(Pa-P0)*exp(L/lambda))/(exp(-L/lambda) - exp(L/lambda)) * exp(-PP_x/lambda))",
                    U.m3_per_s,
                ),
            ]
        )

    _m.compartments = [
        Compartment(
            "PP",
            value=1.0,
            unit=U.liter,
            name="periportal",
            constant=False,
            sboTerm=SBO.PHYSICAL_COMPARTMENT,
            port=True,
        ),
        Compartment(
            "PV",
            value=1.0,
            unit=U.liter,
            name="perivenous",
            constant=False,
            sboTerm=SBO.PHYSICAL_COMPARTMENT,
            port=True,
        ),
    ]

    # the compartments of Disse and the hepatocytes replace compartments of the
    # liver submodels which have a metaid, so they need one as well
    for k in range(n_cells):
        _m.compartments.extend(
            [
                Compartment(
                    f"S{k:02}",
                    value=1.0,
                    unit=U.liter,
                    name=f"sinusoid S{k:02}",
                    constant=False,
                    sboTerm=SBO.PHYSICAL_COMPARTMENT,
                ),
                Compartment(
                    f"D{k:02}",
                    metaId=f"meta_D{k:02}",
                    value=0.1,
                    unit=U.liter,
                    name=f"disse D{k:02}",
                    constant=False,
                    sboTerm=SBO.PHYSICAL_COMPARTMENT,
                ),
                Compartment(
                    f"H{k:02}",
                    metaId=f"meta_H{k:02}",
                    value=0.1,
                    unit=U.liter,
                    name=f"hepatocyte H{k:02}",
                    constant=False,
                    sboTerm=SBO.PHYSICAL_COMPARTMENT,
                ),
            ]
        )

    for k in range(n_cells):
        # replace volumes of hepatocyte/liver model
        _m.replaced_elements.extend(
            [
                # space of disse to extern
                ReplacedElement(
                    metaId=f"D{k:02}_RE",
                    elementRef=f"D{k:02}",
                    submodelRef=f"H{k:02}_submodel",
                    portRef=f"Vext{PORT_SUFFIX}",
                ),
                # hepatocyte to liver
                ReplacedElement(
                    metaId=f"H{k:02}_RE",
                    elementRef=f"H{k:02}",
                    submodelRef=f"H{k:02}_submodel",
                    portRef=f"Vli{PORT_SUFFIX}",
                ),
            ]
        )

    for cid in ["PP", "PV"]:
        _m.species.extend(
            [
                Species(
                    f"S_{cid}",
                    initialConcentration=0,
                    compartment=cid,
                    substanceUnit=U.mmole,
                    name=f"substrate S ({cid})",
                    hasOnlySubstanceUnits=False,
                    # portal species as boundary condition
                    boundaryCondition=(cid == "PP"),
                    sboTerm=SBO.SIMPLE_CHEMICAL,
                    annotations=annotations.species["S"],
                    port=True,
                ),
                Species(
                    f"P_{cid}",
                    initialConcentration=0,
                    compartment=cid,
                    substanceUnit=U.mmole,
                    name=f"product P ({cid})",
                    hasOnlySubstanceUnits=False,
                    # portal species as boundary condition
                    boundaryCondition=(cid == "PP"),
                    sboTerm=SBO.SIMPLE_CHEMICAL,
                    annotations=annotations.species["P"],
                    port=True,
                ),
            ]
        )

    for k in range(n_cells):
        for cid in ["S", "D"]:
            _m.species.extend(
                [
                    Species(
                        f"S_{cid}{k:02}",
                        initialConcentration=0,
                        compartment=f"{cid}{k:02}",
                        substanceUnit=U.mmole,
                        name=f"S ({cid}{k:02})",
                        hasOnlySubstanceUnits=False,
                        sboTerm=SBO.SIMPLE_CHEMICAL,
                        annotations=annotations.species["S"],
                        port=True,
                    ),
                    Species(
                        f"P_{cid}{k:02}",
                        initialConcentration=0,
                        compartment=f"{cid}{k:02}",
                        substanceUnit=U.mmole,
                        name=f"P ({'disse' if cid == 'D' else 'sinusoid'} {cid}{k:02})",
                        hasOnlySubstanceUnits=False,
                        sboTerm=SBO.SIMPLE_CHEMICAL,
                        annotations=annotations.species["P"],
                        port=True,
                    ),
                ]
            )

    for sid in ["S", "P"]:
        for k in range(n_cells):
            _m.replaced_elements.append(
                # species in plasma/fluid
                ReplacedElement(
                    metaId=f"{sid}_D{k:02}_RE",
                    elementRef=f"{sid}_D{k:02}",
                    submodelRef=f"H{k:02}_submodel",
                    portRef=f"{sid}_ext{PORT_SUFFIX}",
                )
            )

    # -------------------------------------------------------------------------------------
    # Compartment volumes
    # -------------------------------------------------------------------------------------
    _m.rules.extend(
        [
            AssignmentRule("PP", "Vol_sin * conversion_volume", unit=U.liter),
            AssignmentRule("PV", "Vol_sin * conversion_volume", unit=U.liter),
        ]
    )
    for k in range(n_cells):
        _m.rules.extend(
            [
                AssignmentRule(f"S{k:02}", "Vol_sin * conversion_volume", unit=U.liter),
                AssignmentRule(f"D{k:02}", "Vol_dis * conversion_volume", unit=U.liter),
                AssignmentRule(
                    f"H{k:02}", "Vol_cell * conversion_volume", unit=U.liter
                ),
            ]
        )

    # -------------------------------------------------------------------------------------
    # Reactions
    # -------------------------------------------------------------------------------------
    cids = ["PP"] + [f"S{k:02}" for k in range(n_cells)] + ["PV"]
    flow = "PP_Q" if settings.fenestraetion else "Q"

    for k in range(len(cids) - 1):
        cid_from = cids[k]
        cid_to = cids[k + 1]
        for sid in ["S", "P"]:
            # FIXME: with fenestraetion: flow dependent on position, flow S -> D
            # due to filtration
            _m.reactions.append(
                Reaction(
                    sid=f"F_{cid_from}{cid_to}_{sid}",
                    name=f"convection {sid} [{cid_from} -> {cid_to}]",
                    equation=f"{sid}_{cid_from} -> {sid}_{cid_to}",
                    compartment=cid_from,
                    formula=(
                        # m^3/s -> l_per_min * mmole/l
                        f"{flow} * conversion_transport * {sid}_{cid_from}",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.TRANSPORT_REACTION,
                    notes="""
                    Flow in sinusoid.
                    """,
                )
            )

            if cid_from != "PP" and cid_to != "PV":
                _m.reactions.append(
                    Reaction(
                        sid=f"D_{cid_from}{cid_to}_{sid}",
                        name=f"diffusion {sid} [{cid_from} <-> {cid_to}]",
                        equation=f"{sid}_{cid_from} <-> {sid}_{cid_to}",
                        compartment=cid_from,
                        formula=(
                            f"Dx_sin_{sid} * conversion_transport * ({sid}_{cid_from} - {sid}_{cid_to})",
                            U.mmole_per_min,
                        ),
                        sboTerm=SBO.TRANSPORT_REACTION,
                        notes="""
                        Diffusion in sinusoid.
                        """,
                    )
                )

    # convection from pv compartment
    for sid in ["S", "P"]:
        cid_from = "PV"
        _m.reactions.append(
            Reaction(
                sid=f"F_{cid_from}_{sid}",
                name=f"convection {sid} [{cid_from} ->]",
                equation=f"{sid}_{cid_from} -> ",
                compartment=cid_from,
                formula=(
                    f"{flow} * conversion_transport * {sid}_{cid_from}",
                    U.mmole_per_min,
                ),
                sboTerm=SBO.TRANSPORT_REACTION,
                notes="""
                Flow in sinusoid.
                """,
            )
        )

    cids = [f"D{k:02}" for k in range(n_cells)]
    for k in range(len(cids) - 1):
        cid_from = cids[k]
        cid_to = cids[k + 1]
        for sid in ["S", "P"]:
            _m.reactions.append(
                Reaction(
                    sid=f"D_{cid_from}{cid_to}_{sid}",
                    name=f"diffusion {sid} [{cid_from} -> {cid_to}]",
                    equation=f"{sid}_{cid_from} <-> {sid}_{cid_to}",
                    compartment=f"{cid_from}",
                    formula=(
                        f"Dx_dis_{sid} * conversion_transport * ({sid}_{cid_from} - {sid}_{cid_to})",
                        U.mmole_per_min,
                    ),
                    sboTerm=SBO.TRANSPORT_REACTION,
                    notes="""
                    Diffusion in space of Disse.
                    """,
                ),
            )

    for k in range(n_cells):
        cid_s = f"S{k:02}"
        cid_d = f"D{k:02}"
        for sid in ["S", "P"]:
            _m.reactions.extend(
                [
                    Reaction(
                        sid=f"D_{cid_s}{cid_d}_{sid}",
                        name=f"diffusion {sid} [{cid_s} -> {cid_d}]",
                        equation=f"{sid}_{cid_s} <-> {sid}_{cid_d}",
                        compartment=cid_s,
                        formula=(
                            f"Dy_sindis_{sid} * conversion_transport * ({sid}_{cid_s} - {sid}_{cid_d})",
                            U.mmole_per_min,
                        ),
                        sboTerm=SBO.TRANSPORT_REACTION,
                        notes="""
                        Diffusion sinusoid to space of Disse.
                        """,
                    ),
                ]
            )

    return _m


if __name__ == "__main__":
    from sbmlutils.comp import flatten_sbml

    from voxstrata_models.deprecated.spt import MODEL_BASE_PATH

    # the liver model spt_liver.xml of MODEL_BASE_PATH is the submodel of the cells
    model = create_zonated_model(ZonationSettings(n_cells=50, fenestraetion=False))
    results: FactoryResult = create_model(
        model=model,
        filepath=MODEL_BASE_PATH / f"{model.sid}.xml",
        sbml_level=3,
        sbml_version=2,
    )

    # flatten model; no ODEs of the zonated model, which is large: its ODEs are those
    # of the cell model repeated for every cell
    sbml_path_flat = MODEL_BASE_PATH / f"{model.sid}_flat.xml"
    flatten_sbml(results.sbml_path, sbml_flat_path=sbml_path_flat)
