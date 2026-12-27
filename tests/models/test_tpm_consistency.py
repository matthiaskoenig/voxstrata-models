"""The tpm cell models are consistent with each other.

Shared ids and units are checked across all profiles, so that the models compose
(`voxstrata_models.compose`, tested in `tests/compose`).
"""

import re
from dataclasses import dataclass
from pathlib import Path

import libsbml
import pytest

from voxstrata_models.common import simulation

TPM = Path(__file__).parents[2] / "src" / "voxstrata_models" / "liver"
INDEPENDENT: dict[str, Path] = {
    "droplets": TPM / "fat/models/output/droplets_liver.xml",
    "fat_liver": TPM / "fat/models/output/fat_liver.xml",
    "iri": TPM / "iri/models/output/iri_liver.xml",
    "spt": TPM / "spt/models/output/models/spt_liver.xml",
}

# ids which differ on purpose, with the reason
ALLOWED = {
    "Vvoxel": "initialization input preserving the original volumes",
    "Vplasma": "point input, the coupling sets it",
    "Vfat": (
        "`fat_liver` (`tg`) and "
        "`droplets_liver` (`tg + tgd`) calculate it differently, they are two variants of "
        "one model and are not merged with each other"
    ),
    "necrosis_trigger": "every model has its trigger, the block `blocks.necrosis_combine` combines them",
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
def test_cell_compartments(name: str) -> None:
    """The models expose the same settable volumes and no aggregate liver volume."""
    document = libsbml.readSBMLFromFile(str(INDEPENDENT[name]))
    model = document.getModel()
    for sid, label in (("Vcell", "hepatocytes"), ("Vplasma", "plasma")):
        compartment = model.getCompartment(sid)
        assert compartment.getName() == label
        assert compartment.getConstant()
    for obsolete in ("Vli", "Vext", "Vpl"):
        assert model.getElementBySId(obsolete) is None


@pytest.mark.parametrize("name", INDEPENDENT)
def test_all_cell_models_use_min_mmole_litre(name: str) -> None:
    """The time is in minutes, the substance in mmole and the volume in litre."""
    model = libsbml.readSBMLFromFile(str(INDEPENDENT[name])).getModel()
    assert model.getTimeUnits() == "min"
    assert model.getSubstanceUnits() == "mmole"
    assert model.getExtentUnits() == "mmole"
    assert model.getVolumeUnits() == "litre"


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
    "spt": NecrosisScenario(
        INDEPENDENT["spt"],
        {"Vplasma": 0.02, "Vcell": 0.08, "[S_ext]": 50.0},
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


def test_conventions_are_recorded() -> None:
    """The README of the package records the conventions for new cell models."""
    text = (TPM.parent / "README.md").read_text(encoding="utf-8")
    for token in ("Vcell", "necrosis", "_Vmax", "mmole"):
        assert re.search(re.escape(token), text), token
