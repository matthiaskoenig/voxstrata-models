"""The tpm cell models are consistent with each other.

An id of two cell models means the same thing and all cell models have the same units,
so that they can be consolidated into a single model later;
`merge_cell_models` merges them into one model and proves it.
"""

import math
import re
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path

import libsbml
import pytest
from sbmlutils.factory import (
    AssignmentRule,
    Compartment,
    Event,
    InitialAssignment,
    Model,
    Parameter,
    Species,
    UnitDefinition,
    Units,
    create_model,
)
from sbmlutils.io.sbml import validate_sbml

from voxstrata_models.acetaminophen.models.apap_liver_minimal import (
    model_apap_liver_minimal,
)
from voxstrata_models.common import cell, simulation, templates
from voxstrata_models.common.merge import merge_cell_models
from voxstrata_models.fat.models.model_fat import model_droplets_liver, model_fat_liver
from voxstrata_models.gdeobdtpa.models.model_liver import (
    model_liver as model_gdeobdtpa_liver,
)
from voxstrata_models.hcc.models.hcc_lenvatinib import model_hcc_lenvatinib
from voxstrata_models.icg.models.model_liver import model_liver as model_icg_liver
from voxstrata_models.iri.models.iri_liver import model_iri_liver
from voxstrata_models.spt.models.spt_liver import model_spt_liver
from voxstrata_models.spt.models.spt_liver_tumor import model_spt_liver_tumor
from voxstrata_models.tumor_growth.models.tumor_growth_liver import model_tumor_growth

TPM = Path(__file__).parents[2] / "src" / "voxstrata_models"
INDEPENDENT: dict[str, Path] = {
    "apap": TPM / "acetaminophen/models/output/apap_liver_minimal_11.xml",
    "droplets": TPM / "fat/models/output/droplets_liver.xml",
    "fat_liver": TPM / "fat/models/output/fat_liver.xml",
    "gdeobdtpa": TPM / "gdeobdtpa/models/output/models/gdeobdtpa_liver.xml",
    "hcc": TPM / "hcc/models/output/hcc_lenvatinib.xml",
    "icg": TPM / "icg/models/output/models/icg_liver.xml",
    "iri": TPM / "iri/models/output/iri_liver.xml",
    "spt": TPM / "spt/models/output/models/spt_liver.xml",
    "spt_tumor": TPM / "spt/models/output/models/spt_liver_tumor.xml",
    "tumor_growth": TPM / "tumor_growth/models/output/tumor_growth_liver.xml",
}
CELL_MODELS: list[Model] = [
    model_apap_liver_minimal,
    model_droplets_liver,
    model_gdeobdtpa_liver,
    model_hcc_lenvatinib,
    model_icg_liver,
    model_iri_liver,
    model_spt_liver,
    model_spt_liver_tumor,
    model_tumor_growth,
]

# ids which differ on purpose, with the reason
ALLOWED = {
    "Vext": "point input, the coupling sets it",
    "Vli": "settable or calculated, see merge_cell_models",
    "Vli_fat": (
        "an input of acetaminophen, calculated in the fat models; `fat_liver` (`tg`) and "
        "`droplets_liver` (`tg + tgd`) calculate it differently, they are two variants of "
        "one model and are not merged with each other"
    ),
    "necrosis_trigger": "every model has its trigger, merge_cell_models combines them",
    "f_tg_store": (
        "1 in the droplet models, below 1 in `fat_liver`, whose only TG pool holds the "
        "store which the droplets are in the other models"
    ),
}


def definitions(path: Path) -> dict[str, tuple[object, ...]]:
    """Get the definition of every element of an SBML model by its id."""
    document = libsbml.readSBMLFromFile(str(path))
    model = document.getModel()
    rules = {
        rule.getVariable(): libsbml.formulaToL3String(rule.getMath())
        for rule in model.getListOfRules()
    }

    def units(element: libsbml.SBase) -> str:
        definition = element.getDerivedUnitDefinition()
        return libsbml.UnitDefinition.printUnits(definition, True)

    result: dict[str, tuple[object, ...]] = {}
    for c in model.getListOfCompartments():
        result[c.getId()] = ("c", c.getSize(), units(c), rules.get(c.getId()))
    for s in model.getListOfSpecies():
        value = s.getInitialConcentration() if s.isSetInitialConcentration() else None
        result[s.getId()] = ("s", s.getCompartment(), value, s.getBoundaryCondition())
    for p in model.getListOfParameters():
        value = None if p.getId() in rules else p.getValue()
        result[p.getId()] = ("p", value, units(p), rules.get(p.getId()))
    for r in model.getListOfReactions():
        law = libsbml.formulaToL3String(r.getKineticLaw().getMath())
        result[r.getId()] = ("r", law)
    return result


def test_shared_ids_have_one_definition() -> None:
    """An id of two independent cell models has the same type, value, unit and math."""
    found: dict[str, dict[str, tuple[object, ...]]] = {}
    for name, path in INDEPENDENT.items():
        for sid, definition in definitions(path).items():
            found.setdefault(sid, {})[name] = definition
    conflicts = {
        sid: by_model
        for sid, by_model in found.items()
        if len({str(v) for v in by_model.values()}) > 1 and sid not in ALLOWED
    }
    assert conflicts == {}


def test_consistency_includes_fat_liver() -> None:
    """The fat model is compared and has the temperature dependency of iri."""
    fat = definitions(INDEPENDENT["fat_liver"])
    assert fat["f_temperature"] == definitions(INDEPENDENT["iri"])["f_temperature"]


@pytest.mark.parametrize("name", INDEPENDENT)
def test_all_cell_models_use_min_mmole_litre(name: str) -> None:
    """The time is in minutes, the substance in mmole and the volume in litre."""
    model = libsbml.readSBMLFromFile(str(INDEPENDENT[name])).getModel()
    assert model.getTimeUnits() == "min"
    assert model.getSubstanceUnits() == "mmole"
    assert model.getExtentUnits() == "mmole"
    assert model.getVolumeUnits() == "litre"


def test_cell_models_merge(tmp_path: Path) -> None:
    """All cell models merge into one valid model which simulates."""
    merged = merge_cell_models(CELL_MODELS, "merged_liver")
    path = tmp_path / "merged_liver.xml"
    create_model(model=merged, filepath=path, sbml_level=3, sbml_version=2)
    assert validate_sbml(path).error_count == 0
    s = simulation.load_model(path).simulate(0, 10, 10)
    assert len(s) == 11


def test_fat_liver_merges_with_the_other_cell_models(tmp_path: Path) -> None:
    """The fat liver merges with the cell models without droplets and simulates."""
    models = [
        model_apap_liver_minimal,
        model_fat_liver,
        model_gdeobdtpa_liver,
        model_hcc_lenvatinib,
        model_icg_liver,
        model_iri_liver,
        model_spt_liver,
        model_spt_liver_tumor,
        model_tumor_growth,
    ]
    merged = merge_cell_models(models, "merged_fat_liver")
    path = tmp_path / "merged_fat_liver.xml"
    create_model(model=merged, filepath=path, sbml_level=3, sbml_version=2)
    assert validate_sbml(path).error_count == 0
    s = simulation.load_model(path).simulate(0, 10, 10)
    assert len(s) == 11


def part(sid: str, species: Species) -> Model:
    """Get a model with the plasma, the liver and a species."""
    model = Model(sid, units=templates.U, model_units=templates.model_units)
    model.compartments = [
        cell.vext(templates.U, 0.1),
        cell.vli(templates.U, 1.5),
        Compartment("Vother", value=1.0, unit=templates.U.liter),
    ]
    model.species = [species]
    return model


def test_merge_raises_on_conflict() -> None:
    """Two species `x` in different compartments cannot be merged."""
    first = part(
        "a",
        Species("x", compartment="Vext", initialConcentration=0, substanceUnit="mmole"),
    )
    second = part(
        "b",
        Species("x", compartment="Vli", initialConcentration=0, substanceUnit="mmole"),
    )
    with pytest.raises(ValueError, match="'x'"):
        merge_cell_models([first, second], "merged")


def test_merged_necrosis_combines_triggers() -> None:
    """The trigger of the merged model holds the triggers of iri and spt."""
    merged = merge_cell_models([model_iri_liver, model_spt_liver], "merged")
    rules = [rule for rule in merged.rules if rule.variable == "necrosis_trigger"]
    assert len(rules) == 1
    assert cell.below("atp", "necrosis_atp_threshold") in str(rules[0].value)
    assert cell.above("T", "T_threshold") in str(rules[0].value)
    assert [rule.variable for rule in merged.rules].count("necrosis") == 0
    assert [rule.variable for rule in merged.rate_rules].count("necrosis") == 1
    for sid in ("necrosis", "necrosis_k", "necrosis_w"):
        assert [parameter.sid for parameter in merged.parameters].count(sid) == 1


def necrosis_part(sid: str, threshold: str) -> Model:
    """Get a model with a necrosis which a parameter `x` above `threshold` triggers."""
    U = templates.U
    model = Model(sid, units=U, model_units=templates.model_units)
    model.compartments = [cell.vli(U, 1.5)]
    parameters, rules, rate_rules = cell.necrosis_elements(
        U, cell.above("x", threshold), name="trigger"
    )
    model.parameters = [
        Parameter("x", 0.0, U.mM, constant=False),
        Parameter(threshold, 1.0, U.mM),
        *parameters,
    ]
    model.rules = rules
    model.rate_rules = rate_rules
    return model


def test_merged_trigger_combines_three_models(tmp_path: Path) -> None:
    """A trigger of any of three models triggers the necrosis of the merged model."""
    merged = merge_cell_models(
        [necrosis_part(f"m{k}", f"thr{k}") for k in (1, 2, 3)], "merged"
    )
    rules = [rule for rule in merged.rules if rule.variable == "necrosis_trigger"]
    assert len(rules) == 1
    path = tmp_path / "merged.xml"
    create_model(model=merged, filepath=path, sbml_level=3, sbml_version=2)
    assert validate_sbml(path).error_count == 0
    r = simulation.load_model(path)
    assert r.value("necrosis_trigger") == 0
    for k in (1, 2, 3):
        r.reset({f"thr{other}": 1e6 for other in (1, 2, 3)})
        r.set_values({f"thr{k}": 1.0, "x": 2.0})
        assert r.value("necrosis_trigger") == 1


def test_merge_does_not_depend_on_declared_triggers() -> None:
    """A model which `create_sbml` declared before the merge merges to the same."""
    plain = merge_cell_models(
        [necrosis_part("m1", "thr1"), necrosis_part("m2", "thr2")], "merged"
    )
    first, second = necrosis_part("m1", "thr1"), necrosis_part("m2", "thr2")
    cell.declare_calculated_parameters(first)
    declared = merge_cell_models([first, second], "merged")
    assert [parameter.sid for parameter in declared.parameters] == [
        parameter.sid for parameter in plain.parameters
    ]


def test_merge_takes_a_repeated_trigger_once() -> None:
    """Models with the same trigger keep it as it is."""
    merged = merge_cell_models(
        [necrosis_part("m1", "thr"), necrosis_part("m2", "thr")], "merged"
    )
    rules = [rule for rule in merged.rules if rule.variable == "necrosis_trigger"]
    assert [str(rule.value) for rule in rules] == [cell.above("x", "thr")]


@dataclass(frozen=True)
class NecrosisScenario:
    """A scenario which reaches the threshold of the necrosis of a model."""

    path: Path
    changes: dict[str, float]
    trigger: str
    threshold: str
    tend: float  # [min]
    steps: int  # the intervals of the output
    below: bool = False
    # the allowed delay as a fraction of the time of the necrosis
    fraction: float = 0.02


NECROSIS_SCENARIOS = {
    "apap": NecrosisScenario(
        INDEPENDENT["apap"],
        {"[apap_ext]": 200.0},
        "[napqi]",
        "necrosis_threshold",
        60,
        6000,
    ),
    "spt": NecrosisScenario(
        INDEPENDENT["spt"],
        {"Vext": 0.02, "Vli": 0.08, "[S_ext]": 50.0},
        "[T]",
        "T_threshold",
        600,
        6000,
        # T rises at the saturated rate of S2PT and takes minutes through the ramp of
        # the trigger, while the dying cell slows it: 2.2% of the time of the necrosis
        fraction=0.025,
    ),
    "iri": NecrosisScenario(
        TPM / "iri/models/output/iri_perfusion.xml",
        {"perfusion": 0.0},
        "[atp]",
        "necrosis_atp_threshold",
        300,
        3000,
        below=True,
    ),
    "fat": NecrosisScenario(
        TPM / "fat/models/output/droplets_liver_fixed.xml",
        {"[ffa_ext]": 2.0, "[ins_ext]": 8.3e-6},
        "ltx",
        "ltx_threshold",
        30 * 24 * 60,
        30000,
    ),
}


@pytest.mark.parametrize("name", NECROSIS_SCENARIOS)
def test_time_of_necrosis_is_at_the_threshold(name: str) -> None:
    """The cell dies when the trigger passes the threshold, 2 min or 2% after it.

    The model with a slower trigger states its own fraction, see the scenario.
    """
    scenario = NECROSIS_SCENARIOS[name]
    r = simulation.load_model(
        scenario.path,
        selections=["time", scenario.trigger, "necrosis"],
    )
    simulation.set_values(r, scenario.changes)
    s = r.simulate(0, scenario.tend, scenario.steps)
    threshold = r.value(scenario.threshold)
    passed = (
        s[scenario.trigger] < threshold
        if scenario.below
        else s[scenario.trigger] > threshold
    )
    assert passed.any()
    dead = s["necrosis"] >= 0.5
    assert dead.any()
    t_passed = s["time"][passed].iloc[0]
    t_dead = s["time"][dead].iloc[0]
    assert abs(t_dead - t_passed) <= max(2.0, scenario.fraction * t_dead)


def test_on_cytosol_replaces_token() -> None:
    """The species of `Vli` and the token `Vli` move, `Vli_x` stays."""
    model = part(
        "a",
        Species("x", compartment="Vli", initialConcentration=0, substanceUnit="mmole"),
    )
    model.rules = [AssignmentRule("y", "Vli_x + Vli", templates.U.liter)]
    cell.on_cytosol(model)
    assert model.species[0].compartment == "Vli_nofat"
    assert str(model.rules[0].value) == "Vli_x + Vli_nofat"


def test_tumor_growth_same_course() -> None:
    """The growth is logistic with the rate and capacity of the model in nM and s."""
    r = simulation.load_model(
        INDEPENDENT["tumor_growth"], absolute_tolerance=1e-18, relative_tolerance=1e-10
    )
    t_s = 5.0
    r.simulate(0, t_s / 60, 1)
    capacity, c0, rate = 0.98, 0.01, 1.0  # [nM], [nM], [1/s]
    expected = capacity / (1 + (capacity / c0 - 1) * math.exp(-rate * t_s))
    assert r.value("[cft]") * 1e6 == pytest.approx(expected, rel=1e-6)


def test_conventions_are_recorded() -> None:
    """The README of the package records the conventions for new cell models."""
    text = (TPM / "README.md").read_text(encoding="utf-8")
    for token in ("Vli_nofat", "tsim", "necrosis", "_Vmax", "mmole"):
        assert re.search(re.escape(token), text), token


def mmole_species(sid: str, compartment: str, **kwargs: object) -> Species:
    """Get a species in mmole."""
    return Species(
        sid,
        compartment=compartment,
        initialConcentration=0,
        substanceUnit="mmole",
        **kwargs,  # ty: ignore[invalid-argument-type]
    )


def test_merge_raises_on_different_substances() -> None:
    """Two species `x` with the names of different substances cannot be merged."""
    first = part("a", mmole_species("x", "Vli", name="glucose"))
    second = part("b", mmole_species("x", "Vli", name="lactate"))
    with pytest.raises(ValueError, match="'x'"):
        merge_cell_models([first, second], "merged")


@pytest.mark.parametrize("model", CELL_MODELS, ids=lambda m: m.sid)
def test_merge_takes_equal_reactions_once(model: Model) -> None:
    """A model merged with its copy has each reaction once."""
    merged = merge_cell_models([model, deepcopy(model)], "merged")
    assert len(merged.reactions) == len(model.reactions)


def test_merge_raises_on_constant_against_rule() -> None:
    """A constant of one model is not replaced by the rule of another model."""
    first = part("a", mmole_species("x", "Vli"))
    first.parameters = [Parameter("p", 5.0, templates.U.dimensionless)]
    second = part("b", mmole_species("y", "Vli"))
    second.rules = [AssignmentRule("p", "2 dimensionless", templates.U.dimensionless)]
    with pytest.raises(ValueError, match="'p'"):
        merge_cell_models([first, second], "merged")


def test_merge_takes_compartment_with_rule() -> None:
    """A compartment calculated in one model is taken from that model."""
    first = part("a", mmole_species("x", "Vli"))
    first.compartments.append(Compartment("Vfat", value=0.0, unit=templates.U.liter))
    second = part("b", mmole_species("y", "Vli"))
    second.compartments.append(
        Compartment("Vfat", value=None, unit=templates.U.liter, constant=False)
    )
    second.rules = [AssignmentRule("Vfat", "2 dimensionless", templates.U.liter)]
    merged = merge_cell_models([first, second], "merged")
    fat = [c for c in merged.compartments if c.sid == "Vfat"]
    assert len(fat) == 1
    assert fat[0].constant is False


def test_merge_raises_on_kind_conflict() -> None:
    """A species and a parameter cannot have one id."""
    first = part("a", mmole_species("x", "Vli"))
    second = part("b", mmole_species("y", "Vli"))
    second.parameters = [Parameter("x", 5.0, templates.U.dimensionless)]
    with pytest.raises(ValueError, match="'x'"):
        merge_cell_models([first, second], "merged")


def test_merge_raises_on_conflicting_assignments() -> None:
    """Two initial assignments of one symbol have to be equal."""
    first = part("a", mmole_species("x", "Vli"))
    first.assignments = [InitialAssignment("x", "1 mM", templates.U.mM)]
    second = part("b", mmole_species("y", "Vli"))
    second.assignments = [InitialAssignment("x", "2 mM", templates.U.mM)]
    with pytest.raises(ValueError, match="'x'"):
        merge_cell_models([first, second], "merged")


def test_merge_raises_on_conflicting_units() -> None:
    """A unit of one id has to have one definition."""

    class Other(Units):
        """Units with another definition of `mM`."""

        mM = UnitDefinition("mM", "mole/liter")

    first = part("a", mmole_species("x", "Vli"))
    second = part("b", mmole_species("y", "Vli"))
    second.units = Model("other", units=Other).units
    with pytest.raises(ValueError, match="'mM'"):
        merge_cell_models([first, second], "merged")


def test_on_cytosol_moves_initial_assignments() -> None:
    """An initial assignment reads the cell volume after the move."""
    model = part("a", mmole_species("x", "Vli"))
    model.assignments = [InitialAssignment("x", "Vli * 1 mM", templates.U.mM)]
    cell.on_cytosol(model)
    assert "Vli_nofat" in str(model.assignments[0].value)


def test_on_cytosol_raises_on_events() -> None:
    """A model with events cannot be moved silently."""
    model = part("a", mmole_species("x", "Vli"))
    model.events = [Event("e", trigger="time > 1 min", assignments={"x": "1 mM"})]
    with pytest.raises(ValueError, match="events"):
        cell.on_cytosol(model)


def test_acetaminophen_tangent_is_the_derivative_of_the_import() -> None:
    """The manual tangent of the import equals its numerical derivative."""
    r = simulation.load_model(INDEPENDENT["apap"])
    r.set_values({"[apap_ext]": 1.0, "[apap]": 0.2})
    tangent = r.value("d_vapap_ext__d_apap_ext")
    delta = 1e-6
    r.set_values({"[apap_ext]": 1.0 + delta})
    upper = r.value("APAPIM")
    r.set_values({"[apap_ext]": 1.0 - delta})
    lower = r.value("APAPIM")
    assert tangent == pytest.approx((upper - lower) / (2 * delta), rel=1e-6)


def test_tumor_growth_rate_does_not_depend_on_the_volume() -> None:
    """The concentration grows at the same rate in a small fluid volume."""

    def concentration(volume: float) -> float:
        r = simulation.load_model(
            INDEPENDENT["tumor_growth"],
            absolute_tolerance=1e-30,
            relative_tolerance=1e-10,
        )
        r.set_values({"Vext": volume, "[cft]": 1e-8})
        r.simulate(0, 5 / 60, 1)
        return r.value("[cft]")

    assert concentration(1e-12) == pytest.approx(concentration(0.1), rel=1e-5)
