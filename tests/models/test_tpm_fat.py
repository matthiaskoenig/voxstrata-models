"""Behaviour of the fat models of the tissue and perfusion models."""

import itertools
import math
from pathlib import Path

import libsbml
import numpy as np
import pandas as pd
import pytest

from voxstrata_models.common import simulation
from voxstrata_models.liver.fat import MODEL_BASE_PATH
from voxstrata_models.liver.fat.models.factory import create_fat_models
from voxstrata_models.liver.fat.models.model_fat import create_fat_model
from voxstrata_models.liver.iri import MODEL_BASE_PATH as IRI_MODEL_BASE_PATH
from voxstrata_models.liver.spt import MODEL_BASE_PATH as SPT_MODEL_BASE_PATH

MIN_PER_DAY = 24 * 60
# the concentrations of the state of the droplet model (the proteins are amounts)
CONCENTRATIONS = [
    "ins_ext",
    "ffa_ext",
    "vldl_ext",
    "ffa",
    "acoa",
    "dg",
    "tg",
    "tg1",
    "tg2",
    "tg3",
    "tg4",
]
READOUTS = [f"[{sid}]" for sid in CONCENTRATIONS]
# plasma of an overload: [mM]
OVERLOAD_FFA = 2.0
OVERLOAD_INSULIN = 8.3e-6
# a litre in µm^3
UM3_PER_L = 1e15
# the models which are created from the one definition
FAT_MODELS = ("fat_liver", "fat_liver_fixed")
DROPLET_MODELS = ("droplets_liver", "droplets_liver_fixed")
# a plasma volume which does not deplete in hours [l]
PERFUSED_VOLUME = 1e6
# the ids which every fat model has
KEPT_IDS = {
    "Vplasma",
    "Vbaso",
    "Vcell",
    "Vfat",
    "f_fat",
    "ins_ext",
    "ffa_ext",
    "ffa",
    "tg",
    "dg",
    "acoa",
    "vldl_ext",
    "protein_dgat2",
    "necrosis",
    "ltx",
    "f_temperature",
    "cf_dimensionless",
    "f_insulin",
    "FFAIM",
    "DNL",
    "BOX",
    "DGSYN",
    "TGSYN",
    "VLDLS",
    "TGDEG",
    "INSCL",
}
# the ids which only the models with droplet classes have
KEPT_DROPLET_IDS = {
    *(f"tg{k}" for k in range(1, 5)),
    *(f"tg{k}_f" for k in range(1, 5)),
    "tgd",
    "tgd_f",
    "protein_ldsyn",
    "TGDSYN_v1",
    "TGDSYN_v12",
    "TGDSYN_v23",
    "TGDSYN_v34",
    "TGDDEG1",
    "TGDDEG21",
    "TGDDEG32",
    "TGDDEG43",
}


def arrays(frame: pd.DataFrame) -> dict[str, np.ndarray]:
    """Get the columns of a simulation as arrays."""
    return {str(column): frame[column].to_numpy() for column in frame.columns}


def load(
    name: str,
    absolute_tolerance: float | None = None,
    relative_tolerance: float | None = None,
) -> simulation.CellModel:
    """Load a fat model from its tracked SBML.

    Args:
        name: the id of the model.
        absolute_tolerance: absolute tolerance of the integrator.
        relative_tolerance: relative tolerance of the integrator.

    Returns:
        The model.
    """
    return simulation.load_model(
        MODEL_BASE_PATH / f"{name}.xml",
        absolute_tolerance=absolute_tolerance,
        relative_tolerance=relative_tolerance,
    )


def fatty_acids(r: simulation.CellModel) -> float:
    """Get the fatty acid equivalents in the cell and the plasma [mmole]."""
    cell = (
        r.value("[ffa]")
        + 2 * r.value("[dg]")
        + 3 * (r.value("[tg]") + r.value("[tgd]"))
    )
    plasma = r.value("[ffa_ext]") + 3 * r.value("[vldl_ext]")
    return float(cell * r.value("Vcell") + plasma * r.value("Vplasma"))


def at_volumes(
    vcell: float, vplasma: float, name: str = "droplets_liver"
) -> simulation.CellModel:
    """Get a droplet model at volumes with the default concentrations.

    The integrator has the tolerances of a point, as a coupling has to use them.
    Setting a volume keeps the amounts, so the concentrations are set after it.

    Args:
        vcell: [l] the volume of the cell.
        vplasma: [l] the volume of the plasma.
        name: the id of the model.

    Returns:
        The model.
    """
    r = load(
        name,
        absolute_tolerance=simulation.POINT_ABSOLUTE_TOLERANCE,
        relative_tolerance=simulation.POINT_RELATIVE_TOLERANCE,
    )
    defaults = {key: r.value(key) for key in READOUTS}
    simulation.set_values(r, {"Vcell": vcell, "Vplasma": vplasma, **defaults})
    return r


def reaction_ids(name: str) -> set[str]:
    """Get the ids of the reactions of a model."""
    document = libsbml.readSBMLFromFile(str(MODEL_BASE_PATH / f"{name}.xml"))
    return {reaction.getId() for reaction in document.getModel().getListOfReactions()}


def species_ids(r: simulation.CellModel) -> list[str]:
    """Get the ids of the species of a model which no boundary condition fixes."""
    document = libsbml.readSBMLFromString(r.model.sbml)
    return [
        species.getId()
        for species in document.getModel().getListOfSpecies()
        if not species.getBoundaryCondition()
    ]


def kill(r: simulation.CellModel) -> None:
    """Set the lipotoxicity above its threshold and the cell dead."""
    r.set_values({"ltx": 2 * r.value("ltx_threshold")})
    r.set_values({"necrosis": 1.0})


def sbml_ids(path: Path) -> set[str]:
    """Get the ids of the compartments, species, parameters and reactions of a model."""
    document = libsbml.readSBMLFromFile(str(path))
    model = document.getModel()
    return {
        element.getId()
        for elements in (
            model.getListOfCompartments(),
            model.getListOfSpecies(),
            model.getListOfParameters(),
            model.getListOfReactions(),
        )
        for element in elements
    }


def test_fat_liver_has_no_droplets() -> None:
    """Without droplet classes there are no droplets and `Vfat` counts only `tg`."""
    ids = sbml_ids(MODEL_BASE_PATH / "fat_liver.xml")
    assert not ids & KEPT_DROPLET_IDS
    assert not {sid for sid in ids if sid.startswith(("TGLIP", "LIPOPH"))}
    r = load("fat_liver")
    r.set_values({"[tg]": 100})
    assert r.value("Vfat") == pytest.approx(r.value("tg_vbar") * 100 * r.value("Vcell"))


def test_create_fat_model_needs_known_classes() -> None:
    """Droplet classes exist only with their radii."""
    with pytest.raises(ValueError, match="droplet classes"):
        create_fat_model("x", 3)


def test_all_files_created(tmp_path: Path) -> None:
    """The factory creates only the standalone models."""
    create_fat_models(tmp_path)
    assert {p.stem for p in tmp_path.glob("*.xml")} == set(FAT_MODELS + DROPLET_MODELS)


@pytest.mark.parametrize("temperature", [37 + 273.15, 277.15])
@pytest.mark.parametrize("name", ["fat_liver", "droplets_liver"])
def test_f_temperature_equals_iri(name: str, temperature: float) -> None:
    """The temperature dependency is the one of iri, at 37 and at 4 degrees."""
    iri = simulation.load_model(IRI_MODEL_BASE_PATH / "iri_liver.xml")
    r = load(name)
    iri.set_values({"temperature": temperature})
    r.set_values({"temperature": temperature})
    assert r.value("f_temperature") == pytest.approx(iri.value("f_temperature"))


@pytest.mark.parametrize("name", ["fat_liver", "droplets_liver"])
def test_every_rate_depends_on_temperature(name: str) -> None:
    """Every rate law of a fat model contains `f_temperature`."""
    document = libsbml.readSBMLFromFile(str(MODEL_BASE_PATH / f"{name}.xml"))
    laws = {
        reaction.getId(): libsbml.formulaToL3String(reaction.getKineticLaw().getMath())
        for reaction in document.getModel().getListOfReactions()
    }
    assert [sid for sid, law in laws.items() if "f_temperature" not in law] == []


def test_vldl_half_life() -> None:
    """The half-life of plasma VLDL is 1 h at 37 degrees.

    The fractional turnover of VLDL-TG in ten healthy women after isocaloric feeding
    is 0.61 +/- 0.08 pools/h (Bellou 2013, PMID 23533676), a half-life of 1.1 h.
    """
    r = load("droplets_liver")
    assert r.value("f_temperature") * r.value("VLDLCL_k") == pytest.approx(
        math.log(2) / 60, rel=0.01
    )


@pytest.mark.parametrize("name", (*FAT_MODELS, *DROPLET_MODELS, "droplets_iri_liver"))
def test_kept_ids(name: str, composed_models: dict[str, Path]) -> None:
    """The kept ids are in the models, the ids of the old `fat_liver` are gone."""
    ids = sbml_ids(composed_models.get(name, MODEL_BASE_PATH / f"{name}.xml"))
    assert ids >= KEPT_IDS
    if name.startswith("droplets_"):
        assert ids >= KEPT_DROPLET_IDS
    assert not ids & {
        "fat_fraction",
        "f_metabolism",
        "cf_protein",
        "f_ins_activation",
        "Ka_ins",
        "Ki_ins",
    }


def test_fatty_acids_are_conserved() -> None:
    """Without DNL, BOX and VLDLCL the fatty acid equivalents stay constant."""
    r = load("droplets_liver", absolute_tolerance=1e-14, relative_tolerance=1e-10)
    r.set_values({"DNL_Vmax": 0})
    r.set_values({"BOX_Vmax": 0})
    r.set_values({"VLDLCL_k": 0})
    before = fatty_acids(r)
    r.simulate(0, MIN_PER_DAY, 50)
    assert fatty_acids(r) == pytest.approx(before, rel=1e-6)


def test_vldl_is_cleared() -> None:
    """The clearance is first order in plasma VLDL and needs no live cell."""
    r = load("droplets_liver")
    r.set_values({"VLDLS_Vmax": 0})
    r.set_values({"[vldl_ext]": 2.0})
    expected = r.value("f_temperature") * r.value("Vplasma") * r.value("VLDLCL_k") * 2.0
    assert r.value("VLDLCL") == pytest.approx(expected)
    kill(r)
    assert r.value("necrosis") == 1
    assert r.value("VLDLCL") == pytest.approx(expected)


def test_vldl_is_bounded() -> None:
    """The concentration of plasma VLDL stays below 10 mM in 24 h."""
    r = load("droplets_liver")
    s = arrays(r.simulate(0, MIN_PER_DAY, 50, selections=["time", "[vldl_ext]"]))
    assert s["[vldl_ext]"].max() < 10


def test_volume_balance() -> None:
    """The volume is the cell and the fat, 100 mM TG give a fat fraction of 0.089."""
    r = load("droplets_liver")
    r.set_values({"[tg]": 100})
    assert r.value("Vfat") == pytest.approx(0.000973 * 100 * 1.5)
    assert r.value("f_fat") == pytest.approx(0.089, abs=5e-4)


def test_cell_volume_is_settable() -> None:
    """At fixed TG concentration, fat volume scales with cell volume."""
    r = load("droplets_liver")
    r.set_values({"Vcell": 3.0})
    r.set_values({"[tg]": 100})
    assert r.value("Vfat") == pytest.approx(3.0 * 0.000973 * 100)


def test_small_point_volume() -> None:
    """The concentrations at the volumes of a point equal those of the organ.

    Compared at 30 min, when insulin is still present, and at 24 h.
    """
    for tend, absolute in ((30, 0.0), (MIN_PER_DAY, 1e-9)):
        organ = at_volumes(1.5, 0.15)
        point = at_volumes(1e-12, 1e-13)
        organ.simulate(0, tend, 50)
        point.simulate(0, tend, 50)
        for key in READOUTS:
            # after 24 h insulin is about 0 and only its integrator noise is left
            assert point.value(key) == pytest.approx(
                organ.value(key), rel=1e-6, abs=absolute
            ), (
                key,
                tend,
            )


def test_fixed_model_integrates_at_a_point() -> None:
    """The model with fixed plasma integrates over 5 days at the volumes of a point."""
    r = at_volumes(1e-12, 1e-13, name="droplets_liver_fixed")
    s = arrays(r.simulate(0, 5 * MIN_PER_DAY, 500, selections=["time", *READOUTS]))
    assert min(s[key].min() for key in READOUTS) >= 0


def test_point_tolerances_are_recorded() -> None:
    """The notes of the model and the README state the tolerances of a coupling."""
    document = libsbml.readSBMLFromFile(str(MODEL_BASE_PATH / "droplets_liver.xml"))
    readme = (MODEL_BASE_PATH.parents[1] / "README.md").read_text(encoding="utf-8")
    for text in (document.getModel().getNotesString(), readme):
        assert str(simulation.POINT_ABSOLUTE_TOLERANCE) in text
        assert str(simulation.POINT_RELATIVE_TOLERANCE) in text


def test_stepwise_equals_single() -> None:
    """Ten steps of `simulate` equal one simulation over the same time."""
    single = load("droplets_liver", absolute_tolerance=1e-14, relative_tolerance=1e-10)
    single.simulate(0, MIN_PER_DAY, 50)

    stepwise = load(
        "droplets_liver", absolute_tolerance=1e-14, relative_tolerance=1e-10
    )
    dt = MIN_PER_DAY / 10
    for k in range(10):
        stepwise.simulate(k * dt, (k + 1) * dt, 50)

    for key in [*READOUTS, "Vfat", "f_fat"]:
        assert stepwise.value(key) == pytest.approx(single.value(key), rel=1e-4), key


def test_droplets_iri_is_on_the_cell_volume(composed_models: dict[str, Path]) -> None:
    """The merged model has the species of iri on `Vcell` and simulates."""
    document = libsbml.readSBMLFromFile(str(composed_models["droplets_iri_liver"]))
    assert document.getModel().getSpecies("atp").getCompartment() == "Vcell"
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    s = arrays(r.simulate(0, 60, 50, selections=["time", "Vcell", "[atp]"]))
    assert s["Vcell"][-1] > 0


def test_insulin_half_life() -> None:
    """Insulin without the plasma exchange has a half-life of 3 to 7 min.

    The initial mono-exponential half-life of endogenous insulin in normal men is
    3.9 +/- 0.3 min (Matthews 1985, PMID 2863015).
    """
    r = load("droplets_liver", absolute_tolerance=1e-14, relative_tolerance=1e-10)
    start = r.value("ins_ext")
    s = arrays(r.simulate(0, 60, 6000, selections=["time", "ins_ext"]))
    below = s["time"][s["ins_ext"] <= start / 2]
    assert 3 <= below[0] <= 7


def test_insulin_factors_bounded() -> None:
    """The factors of insulin are in [0, 1] for any insulin."""
    r = load("droplets_liver")
    half = r.value("TGSYN_Ka_ins")
    for insulin in (0.0, half, 1.0):
        r.set_values({"[ins_ext]": insulin})
        assert 0 <= r.value("f_insulin") <= 1
        assert 0 <= r.value("f_ins_inhibition") <= 1
    r.set_values({"[ins_ext]": 0.0})
    assert r.value("f_insulin") == 0
    assert r.value("f_ins_inhibition") == 1
    r.set_values({"[ins_ext]": half})
    assert r.value("f_insulin") == pytest.approx(0.5)


def test_no_insulin_no_ffa_finite() -> None:
    """Without insulin and plasma FFA the model integrates to finite values."""
    r = load("droplets_liver")
    r.set_values({"[ins_ext]": 0.0})
    r.set_values({"[ffa_ext]": 0.0})
    s = arrays(r.simulate(0, MIN_PER_DAY, 50, selections=["time", *READOUTS]))
    assert all(np.isfinite(column).all() for column in s.values())


def test_insulin_resistance_keeps_lipolysis() -> None:
    """With full insulin resistance insulin no longer inhibits the degradation."""
    r = load("droplets_liver")
    r.set_values({"[ins_ext]": 1e-3})
    assert r.value("f_ins_inhibition") == pytest.approx(1 - r.value("f_insulin"))
    assert r.value("f_ir") == 0
    activation = r.value("f_insulin")
    r.set_values({"f_ir": 1})
    assert r.value("f_ins_inhibition") == 1
    assert r.value("f_insulin") == activation


def test_dnl_rises_with_insulin() -> None:
    """De novo lipogenesis is active and activated via insulin."""
    r = load("droplets_liver")
    assert r.value("DNL_Vmax") > 0
    r.set_values({"[ins_ext]": 0.0})
    assert r.value("DNL") == 0
    rates = []
    half = r.value("TGSYN_Ka_ins")
    for insulin in (0.1 * half, half, 10 * half):
        r.set_values({"[ins_ext]": insulin})
        rates.append(r.value("DNL"))
    assert 0 < rates[0] < rates[1] < rates[2]


def test_box_falls_with_insulin() -> None:
    """Beta-oxidation is active and inhibited via insulin, not fully."""
    r = load("droplets_liver")
    assert r.value("BOX_Vmax") > 0
    r.set_values({"[ins_ext]": 0.0})
    without = r.value("BOX")
    assert without > 0
    rates = []
    half = r.value("TGSYN_Ka_ins")
    for insulin in (0.1 * half, half, 1000 * half):
        r.set_values({"[ins_ext]": insulin})
        rates.append(r.value("BOX"))
    assert without > rates[0] > rates[1] > rates[2] > 0
    assert rates[2] == pytest.approx(without * (1 - r.value("BOX_ki")), rel=0.05)


def test_box_saturates_with_ffa() -> None:
    """Beta-oxidation is saturable in the FFA and scaled by the oxygen factor."""
    r = load("droplets_liver")
    r.set_values({"[ins_ext]": 0.0})
    rates = []
    for ffa in (0.1, 1.0, 10.0, 100.0, 1000.0):
        r.set_values({"[ffa]": ffa})
        rates.append(r.value("BOX"))
    assert all(a < b for a, b in itertools.pairwise(rates))
    maximum = (
        r.value("f_temperature")
        * r.value("Vcell")
        * r.value("BOX_Vmax")
        * r.value("f_o2")
    )
    assert rates[-1] < maximum
    assert rates[-1] == pytest.approx(maximum, rel=0.01)
    r.set_values({"[ffa]": r.value("BOX_Km")})
    assert r.value("BOX") == pytest.approx(maximum / 2)
    r.set_values({"f_o2": 0.5})
    assert r.value("BOX") == pytest.approx(maximum / 4)


def test_small_droplets_lipolyse_faster() -> None:
    """The same TG lipolyses faster in small droplets, by their surface per TG."""
    r = load("droplets_liver")
    r.set_values({"[ins_ext]": 0.0})
    r.set_values({"[tg1]": 10.0})
    r.set_values({"[tg4]": 10.0})
    assert r.value("TGLIP1") > r.value("TGLIP4") > 0
    assert r.value("TGLIP1") / r.value("TGLIP4") == pytest.approx(
        r.value("r4") / r.value("r1")
    )


def test_radii_of_the_classes() -> None:
    """The droplet classes go from micro to macro steatosis."""
    r = load("droplets_liver")
    assert [r.value(f"r{k}") for k in range(1, 5)] == [0.5, 2, 5, 12.5]


def test_lipolysis_is_inhibited_via_insulin() -> None:
    """Lipolysis and lipophagy follow the factor of the inhibition via insulin."""
    r = load("droplets_liver")
    r.set_values({"[tg1]": 10.0})
    r.set_values({"[tg4]": 10.0})
    r.set_values({"[ins_ext]": 0.0})
    lipolysis, lipophagy = r.value("TGLIP1"), r.value("LIPOPH4")
    r.set_values({"[ins_ext]": r.value("TGSYN_Ka_ins")})
    assert r.value("f_ins_inhibition") == pytest.approx(0.5)
    assert r.value("TGLIP1") == pytest.approx(lipolysis / 2)
    assert r.value("LIPOPH4") == pytest.approx(lipophagy / 2)


def test_lipophagy_of_the_large_droplets() -> None:
    """Only the classes 3 and 4 are degraded by lipophagy, first order in their TG."""
    r = load("droplets_liver")
    ids = reaction_ids("droplets_liver")
    assert {sid for sid in ids if sid.startswith("LIPOPH")} == {"LIPOPH3", "LIPOPH4"}
    r.set_values({"[ins_ext]": 0.0})
    r.set_values({"[tg3]": 4.0})
    r.set_values({"[tg4]": 8.0})
    assert r.value("LIPOPH3") > 0
    assert r.value("LIPOPH4") == pytest.approx(2 * r.value("LIPOPH3"))


def test_fusion_follows_the_surface() -> None:
    """The same TG fuses faster in small droplets, by their surface per TG."""
    r = load("droplets_liver")
    for k in (1, 2, 3):
        r.set_values({f"[tg{k}]": 10.0})
    ratio = r.value("TGDSYN_v12") / r.value("TGDSYN_v34")
    assert ratio == pytest.approx(
        r.value("f12") / r.value("f34") * r.value("r3") / r.value("r1")
    )


def test_droplet_number_positive() -> None:
    """The number of droplets of a class is its TG volume per droplet volume."""
    r = load("droplets_liver")
    r.set_values({"Vcell": 2.0})
    for k in range(1, 5):
        r.set_values({f"[tg{k}]": 10.0})
    tg_volume = r.value("tg_vbar") * 10.0 * 2.0 * UM3_PER_L  # [µm^3]
    for k in range(1, 5):
        droplet_volume = 4 / 3 * np.pi * r.value(f"r{k}") ** 3  # [µm^3]
        assert r.value(f"n{k}") > 0
        assert r.value(f"n{k}") == pytest.approx(
            tg_volume / droplet_volume, rel=1e-9
        ), k
    # the same TG in larger droplets are fewer droplets
    assert r.value("n1") / r.value("n4") == pytest.approx(
        (r.value("r4") / r.value("r1")) ** 3
    )
    # a droplet of the smallest class holds about 5e-16 l of TG
    assert 1e13 < r.value("n1") < 1e15


def test_large_droplets_shrink_slower() -> None:
    """The same TG leaves a larger class more slowly, by the surface per TG."""
    r = load("droplets_liver")
    r.set_values({"[ins_ext]": 0.0})
    for k in range(1, 5):
        r.set_values({f"[tg{k}]": 10.0})
    releases = [
        r.value("TGDDEG1"),
        r.value("TGDDEG21"),
        r.value("TGDDEG32"),
        r.value("TGDDEG43"),
    ]
    assert all(a > b > 0 for a, b in itertools.pairwise(releases))
    # the rate of class 1 is the one without a size
    assert releases[0] == pytest.approx(
        r.value("f_temperature")
        * r.value("Vcell")
        * r.value("TGDDEG_Vmax")
        * 10
        / (10 + r.value("TGDDEG_Km"))
    )
    for k, release in enumerate(releases, start=1):
        assert release == pytest.approx(
            releases[0] * r.value("r1") / r.value(f"r{k}")
        ), k


def set_overload(r: simulation.CellModel) -> None:
    """Set plasma FFA and insulin of an overload of the model with fixed plasma."""
    r.set_values({"[ffa_ext]": OVERLOAD_FFA})
    r.set_values({"[ins_ext]": OVERLOAD_INSULIN})


def test_overload_fills_large_classes() -> None:
    """Under an overload the droplet classes fill in the order of their size."""
    r = load("droplets_liver_fixed")
    set_overload(r)
    s = arrays(
        r.simulate(
            0,
            30 * MIN_PER_DAY,
            3000,
            selections=["time", *[f"[tg{k}]" for k in range(1, 5)]],
        )
    )
    onsets = [s["time"][s[f"[tg{k}]"] > 1.0][0] for k in range(1, 5)]
    assert all(a < b for a, b in itertools.pairwise(onsets))


@pytest.mark.parametrize(
    "volumes", [(1.5, 0.15), (1e-12, 1e-13)], ids=["organ", "point"]
)
def test_overload_stays_in_capacity(volumes: tuple[float, float]) -> None:
    """In 30 days of overload the pools stay positive and in the capacity."""
    r = at_volumes(*volumes, name="droplets_liver_fixed")
    set_overload(r)
    s = arrays(
        r.simulate(0, 30 * MIN_PER_DAY, 3000, selections=["time", *READOUTS, "[tgd]"])
    )
    # the plasma VLDL of a dead cell decays to the noise of the absolute tolerance
    noise = simulation.POINT_ABSOLUTE_TOLERANCE / min(volumes)
    assert min(s[key].min() for key in READOUTS) >= -noise
    assert s["[tgd]"].max() <= r.value("tg_max")
    assert s["[tgd]"].max() > 0


def perfused(r: simulation.CellModel) -> None:
    """Set a plasma which does not deplete in hours, as with perfusion."""
    plasma = {
        f"[{sid}]": r.value(f"[{sid}]")
        for sid in species_ids(r)
        if sid.endswith("_ext")
    }
    simulation.set_values(r, {"Vplasma": PERFUSED_VOLUME, **plasma})


def test_ischemia_stops_box(composed_models: dict[str, Path]) -> None:
    """Without oxygen there is no beta-oxidation, half of it at the Km of oxygen."""
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    assert r.value("f_o2") == pytest.approx(
        r.value("[o2]") / (r.value("[o2]") + r.value("BOX_Km_o2"))
    )
    assert r.value("BOX") > 0
    r.set_values({"[o2]": r.value("BOX_Km_o2")})
    assert r.value("f_o2") == pytest.approx(0.5)
    r.set_values({"[o2]": 0})
    assert r.value("f_o2") == 0
    assert r.value("BOX") == pytest.approx(0, abs=1e-12)


def test_box_feeds_atp(composed_models: dict[str, Path]) -> None:
    """One palmitate gives 106 ATP and takes 23 O2, scaled by `BOXATP_f`.

    The factor is the phenomenological scale of the ATP of the ischemia-reperfusion
    model, which the physiological flux of the BOX exceeds.
    """
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    assert 0 < r.value("BOXATP_f") < 1
    box = r.value("BOXATP_f") * r.value("BOX")
    assert r.value("BOXATP") == pytest.approx(box)
    assert r.value("BOX") > 0
    rates = {sid: r.value(f"{sid}'") for sid in ("atp", "adp", "o2")}
    r.set_values({"BOX_Vmax": 0})
    assert r.value("BOXATP") == 0
    assert rates["atp"] - r.value("atp'") == pytest.approx(106 * box)
    assert rates["adp"] - r.value("adp'") == pytest.approx(-106 * box)
    assert rates["o2"] - r.value("o2'") == pytest.approx(-23 * box)


def test_box_needs_adp(composed_models: dict[str, Path]) -> None:
    """Without ADP there is no beta-oxidation, half of it at the Km of ADP."""
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    assert r.value("f_adp") == pytest.approx(
        r.value("[adp]") / (r.value("[adp]") + r.value("BOX_Km_adp"))
    )
    assert r.value("BOX_Km_adp") == 0.05
    r.set_values({"[adp]": r.value("BOX_Km_adp")})
    assert r.value("f_adp") == pytest.approx(0.5)
    r.set_values({"[adp]": 0})
    assert r.value("f_adp") == 0
    assert r.value("BOX") == pytest.approx(0, abs=1e-12)
    assert r.value("BOXATP") == pytest.approx(0, abs=1e-12)


def test_fat_models_have_no_adp_gate() -> None:
    """Without the energy metabolism the factor of ADP is 1."""
    r = load("droplets_liver")
    assert r.value("f_adp") == 1
    box = r.value("BOX")
    r.set_values({"f_adp": 0.5})
    assert r.value("BOX") == pytest.approx(box / 2)


def test_adp_stays_positive_at_high_box(composed_models: dict[str, Path]) -> None:
    """At a high flux of the beta-oxidation ADP stays positive, OXPHOS forward."""
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    perfused(r)
    # the ATP flux of a BOX_Vmax of 0.03 without the scale of the ATP of iri
    r.set_values({"BOXATP_f": 0.03 / r.value("BOX_Vmax")})
    s = arrays(
        r.simulate(0, 240, 240, selections=["time", "[adp]", "OXPHOS", "necrosis"])
    )
    assert s["necrosis"].max() == 0
    assert (s["[adp]"] > 0).all()
    assert (s["OXPHOS"] >= 0).all()


@pytest.mark.parametrize("insulin", [60e-9, 500e-9], ids=["60pM", "500pM"])
def test_iri_baseline_atp_within_10_percent(
    insulin: float, composed_models: dict[str, Path]
) -> None:
    """With perfusion the ATP of the coupled model is the one of iri within 10%."""
    iri = simulation.load_model(IRI_MODEL_BASE_PATH / "iri_liver.xml")
    coupled = simulation.load_model(composed_models["droplets_iri_liver"])
    coupled.set_values({"[ins_ext]": insulin})
    for r in (iri, coupled):
        perfused(r)
        s = arrays(r.simulate(0, 240, 240, selections=["time", "[adp]", "necrosis"]))
        assert s["necrosis"].max() == 0
        assert (s["[adp]"] > 0).all()
    assert coupled.value("[atp]") == pytest.approx(iri.value("[atp]"), rel=0.1)


@pytest.mark.parametrize("name", ["fat_liver_fixed", "droplets_liver_fixed"])
def test_overload_causes_necrosis(name: str) -> None:
    """A fatty acid overload raises the lipotoxicity above its threshold."""
    r = load(name)
    set_overload(r)
    s = arrays(
        r.simulate(0, 30 * MIN_PER_DAY, 3000, selections=["time", "ltx", "necrosis"])
    )
    assert s["ltx"][-1] > r.value("ltx_threshold")
    assert s["necrosis"][-1] == pytest.approx(1, abs=1e-9)


def test_lipotoxicity_rate() -> None:
    """The rate of `ltx` is saturable in DG and FFA, with a first order loss."""
    r = load("droplets_liver")
    r.set_values({"[dg]": r.value("LTX_Km")})
    r.set_values({"[ffa]": 3 * r.value("LTX_Km")})
    r.set_values({"ltx": 0.5 * r.value("ltx_threshold")})
    assert r.value("ltx_threshold") == 1
    expected = r.value("f_temperature") * (
        r.value("LTX_k") * 0.5 + r.value("LTX_k") * 0.75 - r.value("LTX_kr") * 0.5
    )
    assert r.value("ltx'") == pytest.approx(expected)


def test_lipotoxicity_slows_in_the_cold() -> None:
    """The damage at 4 degrees slows down by `f_temperature` as all other rates."""
    r = load("droplets_liver")
    warm, warm_factor = r.value("ltx'"), r.value("f_temperature")
    r.set_values({"temperature": 277.15})
    assert r.value("f_temperature") < warm_factor
    assert r.value("ltx'") == pytest.approx(
        warm * r.value("f_temperature") / warm_factor
    )


@pytest.mark.parametrize("name", ["fat_liver_fixed", "droplets_liver_fixed"])
def test_necrosis_is_latched(name: str) -> None:
    """A dead cell stays dead without the fatty acids, all its rates are 0."""
    r = load(name)
    set_overload(r)
    r.simulate(0, 30 * MIN_PER_DAY, 50)
    assert r.value("necrosis") == pytest.approx(1, abs=1e-9)
    r.set_values({"[ffa_ext]": 0.0})
    r.set_values({"[ffa]": 0.0})
    r.set_values({"[dg]": 0.0})
    s = arrays(
        r.simulate(
            30 * MIN_PER_DAY,
            60 * MIN_PER_DAY,
            100,
            selections=["time", "ltx", "necrosis"],
        )
    )
    assert s["necrosis"] == pytest.approx(np.ones(101), abs=1e-9)
    assert s["ltx"][-1] == pytest.approx(s["ltx"][0])
    cell_reactions = reaction_ids(name) - {"VLDLCL"}
    assert cell_reactions
    assert {
        sid: r.value(sid) for sid in cell_reactions if abs(r.value(sid)) > 1e-12
    } == {}


def test_droplets_iri_necrosis_has_both_triggers(
    composed_models: dict[str, Path],
) -> None:
    """The cell of the coupled model dies from ATP depletion or from lipotoxicity."""
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    assert r.value("necrosis_trigger") == 0
    r.set_values({"[atp]": 0.5 * r.value("necrosis_atp_threshold")})
    assert r.value("necrosis_trigger") == 1
    r = simulation.load_model(composed_models["droplets_iri_liver"])
    r.set_values({"ltx": 2 * r.value("ltx_threshold")})
    assert r.value("necrosis_trigger") == 1


# plasma insulin of the calibrated state [mM]: the default of the SBML, 500 pM
CALIBRATED_INSULIN = 500e-9
# fasting plasma FFA [mM]: 0.3 to 0.6 mM overnight fasted, median 0.47 mM in 1720
# healthy adults (Karpe 2011, PMID 21948998)
FASTING_FFA = 0.5
# plasma of the steatosis scenario: hyperinsulinemia, FFA of 1 mM [mM]
STEATOSIS_FFA = 1.0
STEATOSIS_INSULIN = 1000e-9
STEATOSIS_F_IR = 0.8
# the time which reaches a steady state of the liver fat [min]
STEADY_STATE_TIME = 3000 * MIN_PER_DAY
# the models of the scenarios: with droplets and with one TG pool
SCENARIO_MODELS = ["droplets_liver_fixed", "fat_liver_fixed"]


def steady_state(
    ffa: float,
    f_ir: float = 0.0,
    insulin: float = CALIBRATED_INSULIN,
    name: str = "droplets_liver_fixed",
) -> simulation.CellModel:
    """Get a model with fixed plasma in the steady state of a scenario.

    Args:
        ffa: [mM] plasma FFA.
        f_ir: the insulin resistance.
        insulin: [mM] plasma insulin.
        name: the id of the model.

    Returns:
        The model in its steady state, the last two points of the simulation agree.
    """
    r = load(name)
    r.set_values({"[ffa_ext]": ffa})
    r.set_values({"[ins_ext]": insulin})
    r.set_values({"f_ir": f_ir})
    s = arrays(r.simulate(0, STEADY_STATE_TIME, 2000, selections=["time", "f_fat"]))
    assert s["f_fat"][-1] == pytest.approx(s["f_fat"][-2], rel=1e-5)
    return r


def steatosis(name: str = "droplets_liver_fixed") -> simulation.CellModel:
    """Get a model in the steady state of the steatosis scenario.

    Args:
        name: the id of the model.

    Returns:
        The model at 1000 pM insulin, 1 mM FFA and `f_ir` 0.8.
    """
    return steady_state(STEATOSIS_FFA, STEATOSIS_F_IR, STEATOSIS_INSULIN, name)


@pytest.mark.parametrize("name", SCENARIO_MODELS)
def test_steatosis_resolves_without_the_load(name: str) -> None:
    """Back at the healthy plasma the fat returns to the healthy steady state."""
    r = steatosis(name)
    assert r.value("f_fat") >= 0.0556
    r.set_values({"[ffa_ext]": FASTING_FFA})
    r.set_values({"[ins_ext]": CALIBRATED_INSULIN})
    r.set_values({"f_ir": 0.0})
    r.simulate(0, STEADY_STATE_TIME, 1)
    # no necrosis: its trigger is exactly 0 (at every row of the run), yet the
    # engine core leaks rounding of its linear algebra into the state of the
    # necrosis of fat_liver_fixed (between -1.0e-20 and 3.7e-24, roadrunner gave
    # exactly 0; droplets_liver_fixed stays exactly 0); a record difference which
    # the owner accepted, the equations of the model are not changed for it
    assert r.value("necrosis_trigger") == 0
    assert r.value("necrosis") == pytest.approx(0, abs=1e-15)
    healthy = steady_state(FASTING_FFA, name=name)
    assert r.value("f_fat") == pytest.approx(healthy.value("f_fat"), rel=1e-3)


@pytest.mark.parametrize("name", SCENARIO_MODELS)
def test_healthy_steady_state(name: str) -> None:
    """A fasting healthy liver stores 1 to 5% of its volume as fat.

    The upper limit of normal is the 95th percentile of the liver triglyceride of
    the 345 subjects without risk factors of the Dallas Heart Study, 5.56% (55.6
    mg/g, Szczepaniak 2005, PMID 15339742). 1 mM TG is about 0.1% v/v.
    """
    r = steady_state(FASTING_FFA, name=name)
    assert 0.01 <= r.value("f_fat") <= 0.05


@pytest.mark.parametrize("name", SCENARIO_MODELS)
def test_steatosis_scenario(name: str) -> None:
    """Hyperinsulinemia and high plasma FFA fill the liver up to steatosis.

    The cut-off of steatosis is 5.56% (Szczepaniak 2005, PMID 15339742) by weight;
    `f_fat` is a volume fraction, the calibrated value is far from this boundary.
    """
    healthy = steady_state(FASTING_FFA, name=name)
    r = steatosis(name)
    assert 0.0556 <= r.value("f_fat") <= 0.40
    assert r.value("f_fat") > healthy.value("f_fat")
    # no necrosis: its trigger is exactly 0 (at every row of the run), yet the
    # engine core leaks rounding of its linear algebra into the state of the
    # necrosis of fat_liver_fixed (between -1.0e-20 and 3.7e-24, roadrunner gave
    # exactly 0; droplets_liver_fixed stays exactly 0); a record difference which
    # the owner accepted, the equations of the model are not changed for it
    assert r.value("necrosis_trigger") == 0
    assert r.value("necrosis") == pytest.approx(0, abs=1e-15)


def test_liver_fat_rises_gradually_with_plasma_ffa() -> None:
    """Over the fasting plasma FFA the fat rises monotonically, without a switch."""
    fats = [steady_state(ffa).value("f_fat") for ffa in (0.3, 0.4, 0.5, 0.6, 0.7)]
    assert all(a < b for a, b in itertools.pairwise(fats))
    assert fats[-1] / fats[0] <= 5


def test_liver_fat_is_graded_in_insulin() -> None:
    """Over 375 to 750 pM insulin the fat rises monotonically, without a switch."""
    fats = [
        steady_state(FASTING_FFA, insulin=insulin * 1e-9).value("f_fat")
        for insulin in (375, 500, 625, 750)
    ]
    assert all(a < b for a, b in itertools.pairwise(fats))
    assert fats[-1] / fats[0] <= 5


def test_vldl_secretion_saturates_with_the_liver_fat() -> None:
    """The secretion of VLDL rises with the liver fat and saturates above 10%.

    VLDL-TG secretion rose with the intrahepatic TG and reached a plateau at about
    10% (Fabbrini 2008, PMID 18242210); it was 11.4 +/- 1.1 µmol/min with normal
    liver fat and 24.3 +/- 3.1 µmol/min in NAFLD (22.7% liver fat). The saturation of
    the model is softer than the plateau: a lower Km steepens the response of the fat
    to insulin, see the README.
    """
    points = sorted(
        (r.value("f_fat"), r.value("VLDLS"))
        for r in (steady_state(ffa) for ffa in (0.3, 0.7, 1.0, 1.5))
    )
    assert points[0][0] < 0.10 < points[-1][0]
    (low_fat, low_v), (mid_fat, mid_v), (high_fat, high_v) = (
        points[0],
        points[2],
        points[-1],
    )
    slope_below = (mid_v - low_v) / (mid_fat - low_fat)
    slope_above = (high_v - mid_v) / (high_fat - mid_fat)
    assert slope_below > 0
    assert 0 < slope_above < 0.5 * slope_below


def dnl_share(r: simulation.CellModel) -> float:
    """Get the share of the DNL of the sources of the fatty acids of the cell."""
    return r.value("DNL") / (r.value("DNL") + r.value("FFAIM"))


def test_dnl_share_follows_the_liver_fat() -> None:
    """The share of the DNL rises from about 10% to the steatosis.

    In the VLDL-TG palmitate of humans the share of the DNL is 10.1 +/- 6.7% with low
    and 23.2 +/- 7.9% with high liver fat (Lambert 2014, PMID 24316260). The model has
    no dietary source: the 26.1% and 59.0% of Donnelly 2005 (PMID 15864352) are a share
    of 30.6% of the two sources of the model, the bound of the steatosis includes both.
    """
    healthy = steady_state(FASTING_FFA)
    assert 0.05 <= dnl_share(healthy) <= 0.15
    assert 0.23 <= dnl_share(steatosis()) <= 0.36
    assert dnl_share(steatosis()) > dnl_share(healthy)


@pytest.mark.parametrize("f_ir", [0.0, STEATOSIS_F_IR], ids=["sensitive", "resistant"])
def test_ffa_import_is_positive_in_the_calibrated_range(f_ir: float) -> None:
    """Plasma FFA enters the cell over the calibrated plasma FFA and insulin.

    At a higher insulin the DNL exceeds the demand of the cell and FFA leaves it,
    the net FFA import reverses (0.3 mM FFA from 1269 pM, 0.5 mM from 1649 pM).
    """
    fluxes = {
        (ffa, insulin): steady_state(ffa, f_ir, insulin * 1e-9).value("FFAIM")
        for ffa in (0.3, 0.5, 0.7, 1.0)
        for insulin in (375, 500, 750, 1000)
    }
    assert {key: flux for key, flux in fluxes.items() if flux <= 0} == {}


def test_dnl_flux_rises_with_the_liver_fat() -> None:
    """The DNL follows the liver fat in absolute flux, not only in its share."""
    assert steatosis().value("DNL") > 2 * steady_state(FASTING_FFA).value("DNL")


def test_source_ratio() -> None:
    """Plasma FFA and DNL feed the TG of the steatosis in the published ratio.

    Of the TG of the liver of patients with NAFLD 59.0% came from plasma NEFA and
    26.1% from de novo lipogenesis, a ratio of 2.26 (Donnelly 2005, PMID 15864352).
    """
    r = steatosis()
    assert r.value("FFAIM") / r.value("DNL") == pytest.approx(59.0 / 26.1, rel=0.2)


def test_beta_oxidation_share_is_physiological() -> None:
    """A large part of the fatty acids which the liver takes up is oxidized.

    After an 18 h fast about twice as many fatty acids are converted to ketone bodies
    as to VLDL-TG and twice as many to VLDL-TG as to CO2 (Hodson 2019, PMID 30457067),
    i.e. about 70% are oxidized; insulin shifts the fate to the esterification. The
    share is the one of the fate of the fatty acids which enter the cell at the
    steady state, with the 3 fatty acids of a TG.
    """
    r = steady_state(FASTING_FFA)
    share = r.value("BOX") / (r.value("BOX") + 3 * r.value("VLDLS"))
    assert 0.4 <= share <= 0.85


def test_f_ir_releases_the_insulin_suppressions() -> None:
    """Insulin resistance frees the lipolysis, the VLDL secretion and the BOX.

    The DNL keeps its response to insulin: selective hepatic insulin resistance.
    """
    r = load("droplets_liver")
    r.set_values({"[ins_ext]": 1000e-9})
    r.set_values({"[tg]": 10.0})
    r.set_values({"[tg1]": 10.0})
    r.set_values({"[ffa]": 0.3})
    dnl = r.value("DNL")
    rates = {sid: r.value(sid) for sid in ("BOX", "VLDLS", "TGDEG", "TGLIP1")}
    r.set_values({"f_ir": 0.8})
    for sid, rate in rates.items():
        assert r.value(sid) > rate, sid
    assert r.value("DNL") == dnl


def test_vldl_secretion_is_suppressed_by_insulin() -> None:
    """Insulin suppresses the VLDL secretion.

    Acute hyperinsulinemia lowered the VLDL-TG production by 66% in lean subjects
    (Lewis 1993, PMID 8495807), partly independent of the plasma FFA (Lewis 1995,
    PMID 7814610).
    """
    r = load("droplets_liver")
    r.set_values({"[tg]": 10.0})
    r.set_values({"[ins_ext]": 0.0})
    without = r.value("VLDLS")
    r.set_values({"[ins_ext]": r.value("TGSYN_Ka_ins")})
    half = r.value("VLDLS")
    r.set_values({"[ins_ext]": 1e-3})
    full = r.value("VLDLS")
    assert without > half > full > 0
    assert full == pytest.approx(without * (1 - r.value("VLDLS_ki")), rel=0.02)


def test_dnl_has_its_own_insulin_sensitivity() -> None:
    """The DNL is half maximal at `DNL_Ka_ins` with the Hill exponent `DNL_n_ins`."""
    r = load("droplets_liver")
    assert r.value("DNL_Ka_ins") != r.value("TGSYN_Ka_ins")
    r.set_values({"[ins_ext]": r.value("DNL_Ka_ins")})
    maximum = r.value("f_temperature") * r.value("Vcell") * r.value("DNL_Vmax")
    assert r.value("DNL") == pytest.approx(maximum / 2)
    r.set_values({"[ins_ext]": 2 * r.value("DNL_Ka_ins")})
    n = r.value("DNL_n_ins")
    assert r.value("DNL") == pytest.approx(maximum * 2**n / (2**n + 1))


def test_box_is_physiological() -> None:
    """The BOX is not limited by the scale of the ATP of the coupling."""
    r = load("droplets_liver")
    assert r.value("BOX_Vmax") > 0.005


def test_fat_liver_has_a_tg_store_factor() -> None:
    """Only the model without droplets scales the access to its TG pool."""
    assert load("droplets_liver").value("f_tg_store") == 1
    assert load("fat_liver").value("f_tg_store") < 1


def test_f_tg_store_scales_the_access_to_the_pool() -> None:
    """The factor scales the VLDL secretion and the degradation via the pool."""
    r = load("fat_liver")
    r.set_values({"[ins_ext]": 0.0})
    r.set_values({"[tg]": 100.0})
    deg = r.value("TGDEG")
    secretion = r.value("VLDLS")
    pool = r.value("f_tg_store") * r.value("[tg]")
    r.set_values({"f_tg_store": 2 * r.value("f_tg_store")})
    assert r.value("TGDEG") == pytest.approx(2 * deg)
    km = r.value("VLDLS_Km")
    assert r.value("VLDLS") == pytest.approx(
        secretion * (2 * pool / (2 * pool + km)) / (pool / (pool + km))
    )


def test_f_ir_alone_does_not_cause_steatosis() -> None:
    """At the same plasma FFA and insulin `f_ir` lowers the fat.

    Checked in the healthy state and at the hyperinsulinemia and plasma FFA of the
    steatosis. The selective insulin resistance frees lipolysis, VLDL secretion and
    oxidation, all of which reduce the fat of the liver. Mice with the insulin
    receptor knocked out in the liver do not develop steatosis (hepatic triglyceride
    content unchanged, Biddinger 2008, PMID 18249172; Haas 2009, PMID 19421055); the
    lowering itself is a result of the model. The steatosis of the model needs the
    hyperinsulinemia and the plasma FFA.
    """
    assert steady_state(FASTING_FFA, STEATOSIS_F_IR).value("f_fat") < steady_state(
        FASTING_FFA
    ).value("f_fat")
    sensitive = steady_state(STEATOSIS_FFA, 0.0, STEATOSIS_INSULIN)
    resistant = steatosis()
    assert resistant.value("f_fat") < sensitive.value("f_fat")


@pytest.mark.parametrize(
    ("ffa", "f_ir", "insulin"),
    [
        (FASTING_FFA, 0.0, CALIBRATED_INSULIN),
        (STEATOSIS_FFA, STEATOSIS_F_IR, STEATOSIS_INSULIN),
    ],
    ids=["healthy", "steatosis"],
)
def test_no_necrosis_when_healthy(ffa: float, f_ir: float, insulin: float) -> None:
    """Neither the healthy state nor the steatosis is lipotoxic enough to kill."""
    r = steady_state(ffa, f_ir=f_ir, insulin=insulin)
    assert r.value("ltx") < r.value("ltx_threshold")
    assert r.value("necrosis") == 0


def test_liver_fat_turnover_takes_days() -> None:
    """The fat of the liver reaches its steady state over days, not minutes."""
    r = load("droplets_liver_fixed")
    r.set_values({"[ffa_ext]": STEATOSIS_FFA})
    r.set_values({"[ins_ext]": STEATOSIS_INSULIN})
    r.set_values({"f_ir": STEATOSIS_F_IR})
    s = arrays(r.simulate(0, STEADY_STATE_TIME, 30000, selections=["time", "f_fat"]))
    half = s["time"][s["f_fat"] >= 0.5 * s["f_fat"][-1]][0] / MIN_PER_DAY
    assert 1 <= half <= 60


def test_default_insulin_is_the_calibrated_state() -> None:
    """At the 500 pM insulin of the SBML and 0.5 mM FFA the liver fat is healthy."""
    r = load("droplets_liver_fixed")
    r.set_values({"[ffa_ext]": 0.5})
    assert r.value("[ins_ext]") == pytest.approx(500e-9)
    r.simulate(0, 365 * MIN_PER_DAY, 1)
    assert 0.01 < r.value("f_fat") < 0.05
    assert r.value("necrosis") == 0


def test_droplets_spt_merges_and_simulates(composed_models: dict[str, Path]) -> None:
    """The merged model has the species of spt on `Vcell` and simulates."""
    document = libsbml.readSBMLFromFile(str(composed_models["droplets_spt_liver"]))
    model = document.getModel()
    for sid in ("S", "P", "T", "protein"):
        assert model.getSpecies(sid).getCompartment() == "Vcell", sid
    r = simulation.load_model(composed_models["droplets_spt_liver"])
    for pattern in range(7):
        r.reset()
        r.set_values({"pattern": pattern})
        r.set_values({"position": 0.5})
        r.set_values({"[S]": 1.0})
        s = arrays(
            r.simulate(0, 60, 50, selections=["time", "Vcell", "[S]", "[P]", "[T]"])
        )
        assert s["Vcell"][-1] > 0, pattern
        assert all(np.isfinite(s[key]).all() for key in s if key != "time"), pattern
        assert s["[S]"][-1] < s["[S]"][0], pattern
        assert s["[P]"][-1] > s["[P]"][0], pattern


def test_spt_species_on_the_cell_volume(composed_models: dict[str, Path]) -> None:
    """The concentrations of S, P and T do not depend on the liver fat.

    The volume of the cell of spt is `Vcell`, the fat changes `Vfat` only.
    """
    selections = ["time", "[S]", "[P]", "[T]"]
    runs = []
    for fat in (0.0, 0.5):
        r = simulation.load_model(
            composed_models["droplets_spt_liver"],
            absolute_tolerance=simulation.POINT_ABSOLUTE_TOLERANCE,
            relative_tolerance=simulation.POINT_RELATIVE_TOLERANCE,
        )
        r.set_values({"pattern": 0})
        r.set_values({"position": 0.5})
        r.set_values({"[S_ext]": 1.0})
        if fat:
            r.set_values({"[tg]": 50 * r.value("[tg]") + 1.0})
        runs.append(arrays(r.simulate(0, 120, 24, selections=selections)))
    lean = simulation.load_model(composed_models["droplets_spt_liver"])
    fatty = simulation.load_model(composed_models["droplets_spt_liver"])
    fatty.set_values({"[tg]": 50 * fatty.value("[tg]") + 1.0})
    assert fatty.value("Vfat") > lean.value("Vfat") + 0.02 * lean.value("Vcell")
    assert fatty.value("Vcell") == pytest.approx(lean.value("Vcell"))
    for key in ("[S]", "[P]", "[T]"):
        assert runs[1][key] == pytest.approx(runs[0][key], rel=1e-6, abs=1e-12), key
    assert runs[0]["[S]"][-1] != runs[0]["[S]"][0]


def test_necrosis_triggers_of_spt_and_fat_combine(
    composed_models: dict[str, Path],
) -> None:
    """The cell of the coupled model dies from T or from lipotoxicity."""
    r = simulation.load_model(composed_models["droplets_spt_liver"])
    assert r.value("necrosis_trigger") == 0
    r.set_values({"[T]": 2 * r.value("T_threshold")})
    assert r.value("necrosis_trigger") == 1
    r = simulation.load_model(composed_models["droplets_spt_liver"])
    r.set_values({"ltx": 2 * r.value("ltx_threshold")})
    assert r.value("necrosis_trigger") == 1


def test_droplets_spt_vplasma_is_the_point_input(
    composed_models: dict[str, Path],
) -> None:
    """`Vplasma` of the merged model is the 0.1 l of the droplets, a point input.

    With `Vplasma` of the standalone `spt_liver`, 1.5 l, the course of `S_ext` is the
    one of `spt_liver` (before necrosis; the fat reactions do not touch S or P).
    """
    merged = simulation.load_model(composed_models["droplets_spt_liver"])
    assert merged.value("Vplasma") == pytest.approx(0.1)
    alone = simulation.load_model(SPT_MODEL_BASE_PATH / "spt_liver.xml")
    assert alone.value("Vplasma") == pytest.approx(1.5)
    runs = []
    for r in (merged, alone):
        r.set_values({"Vplasma": 1.5})
        r.set_values({"pattern": 0})
        r.set_values({"position": 0.5})
        r.set_values({"[S_ext]": 1.0})
        runs.append(arrays(r.simulate(0, 120, 24, selections=["time", "[S_ext]"])))
    assert runs[0]["[S_ext]"] == pytest.approx(runs[1]["[S_ext]"], rel=1e-3)
