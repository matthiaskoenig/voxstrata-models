"""Test the code the tpm cell models share, `voxstrata_models.common`."""

import math
from copy import deepcopy
from pathlib import Path

import numpy as np
import pytest
from pymetadata.omex import EntryFormat, Omex
from sbmlsim.licenses import License
from sbmlutils.factory import Event, Model, Parameter, create_model

from voxstrata_models import iri, spt
from voxstrata_models.common import annotations, cell, perfusion, simulation, templates
from voxstrata_models.common.factory import (
    add_sbml,
    create_sbml,
    file_result,
    license_results,
    write_omex,
)
from voxstrata_models.iri.models.iri_liver import model_iri_liver
from voxstrata_models.iri.simulations import simulate_model


def test_license_results_keys(tmp_path: Path) -> None:
    """The results of the licenses are the texts of CC BY-SA 4.0 and of MIT."""
    results = license_results(tmp_path, "2021-2026")
    assert set(results) == {"cc-by", "mit"}
    assert "2021-2026 Matthias König" in results["mit"]["path"].read_text("utf-8")


def test_license_results_documentation(tmp_path: Path) -> None:
    """The license of the documentation names the text and its entry."""
    results = license_results(tmp_path, "2021-2026", documentation=License.CC_BY_4_0)
    assert results["cc-by"]["path"].name == "cc-by-4.0.txt"
    assert results["cc-by"]["entry"].location == "./cc-by-4.0.txt"
    assert not (tmp_path / "cc-by-sa-4.0.txt").exists()


def test_add_sbml_location(tmp_path: Path) -> None:
    """An SBML file is an entry in `./models`, the master flag is passed on."""
    results: dict = {}
    add_sbml(results, "x", tmp_path / "x.xml", master=True)
    entry = results["x"]["entry"]
    assert entry.location == "./models/x.xml"
    assert entry.format == EntryFormat.SBML_L3V2
    assert entry.master is True


def test_write_omex_contains_entries(tmp_path: Path) -> None:
    """The archive holds the entries of the results."""
    path = tmp_path / "a.txt"
    path.write_text("a")
    omex_path = tmp_path / "a.omex"
    write_omex({"a": file_result(path, "./a.txt", EntryFormat.TXT)}, omex_path)
    with Omex.from_omex(omex_path) as omex:
        assert omex.get_path("./a.txt").read_text() == "a"


def test_species_annotations_one_entry() -> None:
    """The species of the cell models have one non-empty annotation each."""
    ids = [
        "ins",
        "ffa",
        "tg",
        "dg",
        "acoa",
        "vldl",
        "glc",
        "o2",
        "lac",
        "atp",
        "adp",
        "nad",
        "nadh",
        "pyr",
        "ros",
        "alt",
        "ast",
        "S",
        "P",
        "T",
        "protein",
        "apap",
        "napqi",
        "bil",
        "icg",
    ]
    for sid in ids:
        assert annotations.species[sid], sid


# minutes in a year
MIN_PER_YEAR = 365 * 24 * 60


def necrosis_model(path: Path, trigger: str) -> simulation.CellModel:
    """Get a model with the necrosis of a trigger on `x` with the threshold `thr`."""
    U = templates.U
    parameters, rules, rate_rules = cell.necrosis_elements(
        U, trigger, name="trigger", cause="test"
    )
    model = Model("necrosis_cell", units=U, model_units=templates.model_units)
    model.parameters = [
        Parameter("x", 0.0, U.mM, constant=False),
        Parameter("thr", 2.0, U.mM),
        *parameters,
    ]
    model.rules = rules
    model.rate_rules = rate_rules
    cell.declare_calculated_parameters(model)
    create_model(model=model, filepath=path, sbml_level=3, sbml_version=2)
    return simulation.load_model(path)


def test_necrosis_elements() -> None:
    """The necrosis is a parameter with a rate rule on its calculated trigger."""
    parameters, rules, rate_rules = cell.necrosis_elements(
        templates.U, "1 dimensionless", name="trigger", cause="test"
    )
    values = {parameter.sid: parameter.value for parameter in parameters}
    assert values == {"necrosis_k": 1.0, "necrosis_w": 0.05, "necrosis": 0.0}
    assert [(rule.variable, rule.value) for rule in rules] == [
        ("necrosis_cause_test", "1 dimensionless"),
        ("necrosis_trigger", "necrosis_cause_test"),
    ]
    assert [rule.variable for rule in rate_rules] == ["necrosis"]
    assert rate_rules[0].value == (
        "necrosis_k * (1 dimensionless - necrosis) * necrosis_trigger"
    )


@pytest.mark.parametrize(
    ("trigger", "sign"),
    [(cell.above("x", "thr"), 1.0), (cell.below("x", "thr"), -1.0)],
    ids=["above", "below"],
)
def test_trigger_is_a_c1_ramp(tmp_path: Path, trigger: str, sign: float) -> None:
    """The trigger is 0 on the side of the threshold, 1 past it and C1 in between."""
    r = necrosis_model(tmp_path / "ramp.xml", trigger)
    thr, w = r.value("thr"), r.value("necrosis_w")

    def value(s: float) -> float:
        r.set_values({"x": thr + sign * s * w * thr})
        return r.value("necrosis_trigger")

    assert [value(s) for s in (-40.0, -1e-9, 0.0)] == [0.0, 0.0, 0.0]
    assert value(1.0) == pytest.approx(1.0, rel=1e-12)
    assert [value(s) for s in (1.0 + 1e-9, 40.0)] == [1.0, 1.0]
    assert value(0.5) == pytest.approx(0.5)
    assert value(0.25) == pytest.approx(0.25**2 * (3 - 2 * 0.25))
    # the slope at the ends of the ramp is 0: the trigger is flat to first order
    assert value(1e-4) == pytest.approx(3e-8, rel=1e-3)
    assert value(1 - 1e-4) == pytest.approx(1 - 3e-8, rel=1e-10)


def test_necrosis_is_smooth_and_irreversible(tmp_path: Path) -> None:
    """After the trigger the necrosis approaches 1 and stays after the trigger left."""
    r = necrosis_model(tmp_path / "necrosis.xml", cell.above("x", "thr"))
    r.set_values({"x": 2 * r.value("thr")})
    r.simulate(0, 0.1, 1)
    assert r.value("necrosis") == pytest.approx(1 - math.exp(-0.1), rel=1e-3)
    r.simulate(0.1, 1.0, 1)
    reached = r.value("necrosis")
    assert reached == pytest.approx(1 - math.exp(-1.0), rel=1e-3)

    r.set_values({"x": 0.0})
    assert r.value("necrosis_trigger") == 0
    r.simulate(1.0, 11.0, 1)
    assert r.value("necrosis") == pytest.approx(reached)

    r.set_values({"x": 2 * r.value("thr")})
    r.simulate(11.0, 30.0, 1)
    # 1 up to the tolerance of the integrator
    assert r.value("necrosis") == pytest.approx(1, abs=1e-5)


@pytest.mark.parametrize(
    ("trigger", "factor"),
    [(cell.above("x", "thr"), 0.999), (cell.below("x", "thr"), 1.001)],
    ids=["above", "below"],
)
def test_no_necrosis_leak_in_a_year(
    tmp_path: Path, trigger: str, factor: float
) -> None:
    """Just before the threshold a cell accumulates no necrosis at all in a year."""
    r = necrosis_model(tmp_path / "leak.xml", trigger)
    r.set_values({"x": factor * r.value("thr")})
    r.simulate(0, MIN_PER_YEAR, 10)
    assert r.value("necrosis") == 0


def test_tsim_ids() -> None:
    """The simulation time is a parameter which counts the minutes."""
    assert cell.tsim_parameter(templates.U).sid == "tsim"
    rule = cell.tsim_rate_rule(templates.U)
    assert rule.variable == "tsim"
    assert rule.value == "1.0 dimensionless"


def test_compartments_defaults() -> None:
    """The compartments of a cell model have their ids, kwargs override the defaults."""
    assert cell.vext(templates.U, 0.1).sid == "Vext"
    assert cell.vli(templates.U, 1.5).sid == "Vli"
    assert cell.vli(templates.U, 1.5, constant=False).constant is False
    assert cell.vmem(templates.U).spatialDimensions == 2


def test_add_perfusion_ids() -> None:
    """A perfused substance has an inflow species, an inflow and an outflow."""
    model = Model("perfusion", units=templates.U, model_units=templates.model_units)
    perfusion.add_perfusion(
        model, templates.U, [perfusion.InflowSpecies("glc", "glucose", 5.0)]
    )
    assert [species.sid for species in model.species] == ["glc_inflow"]
    assert model.species[0].initialConcentration == 5.0
    assert [reaction.sid for reaction in model.reactions] == [
        "Inflow_glc",
        "Outflow_glc",
    ]
    law = model.reactions[0].formula
    assert law is not None
    assert law.math == "Qli*glc_inflow"


IRI_LIVER = Path(iri.__file__).parent / "models" / "output" / "iri_liver.xml"


def test_load_model_selects_everything() -> None:
    """Without selections all concentrations, rates and parameters are selected."""
    r = simulation.load_model(IRI_LIVER)
    assert {"time", "[glc]", "GLCIM", "tsim"} <= set(r.selections)


def test_load_model_tolerances() -> None:
    """The tolerances of the integrator are set, other than the defaults."""
    assert (
        simulation.DEFAULT_ABSOLUTE_TOLERANCE,
        simulation.DEFAULT_RELATIVE_TOLERANCE,
    ) != (1e-14, 1e-9)
    r = simulation.load_model(
        IRI_LIVER,
        selections=["time"],
        absolute_tolerance=1e-14,
        relative_tolerance=1e-9,
    )
    assert r.selections == ["time"]
    assert r.settings["relative_tolerance"] == 1e-9
    # the tolerance of every state as sbmlsim computes it: the given one of a state
    # which is no species (`tsim`), scaled by the volume for a concentration
    per_state = r.settings["absolute_tolerance"]["per_state"]
    assert 1e-14 in per_state
    assert max(per_state) < 1e-13


def test_simulate_continues_from_the_state() -> None:
    """A simulation starts in the state in which the one before ended."""
    r = simulation.load_model(IRI_LIVER, selections=["time", "tsim", "[glc]", "glc'"])
    first = r.simulate(0, 10, 10)
    second = r.simulate(0, 10, 10)
    assert second["time"].iloc[0] == 0
    assert second["tsim"].iloc[0] == pytest.approx(10.0, rel=1e-12)
    assert second["[glc]"].iloc[0] == first["[glc]"].iloc[-1]
    assert second["glc'"].iloc[0] == first["glc'"].iloc[-1]
    # one continuous simulation over both
    r.reset()
    both = r.simulate(0, 20, 20)
    assert both["[glc]"].iloc[-1] == pytest.approx(second["[glc]"].iloc[-1], rel=1e-6)


def test_the_rates_are_those_of_the_state() -> None:
    """The rate of change of a row is the one of the state of the row."""
    r = simulation.load_model(IRI_LIVER, selections=["time", "glc_ext", "glc_ext'"])
    s = r.simulate(0, 1, 1000)
    slope = np.gradient(s["glc_ext"].to_numpy(), s["time"].to_numpy())
    assert slope[500] == pytest.approx(s["glc_ext'"].iloc[500], rel=1e-4)


def test_a_cell_model_with_events_is_refused(tmp_path: Path) -> None:
    """A cell model holds no state of events, so a model with events is refused."""
    model = Model("events", units=templates.U, model_units=templates.model_units)
    model.parameters = [Parameter("x", 0.0, templates.U.mM, constant=False)]
    model.events = [
        Event("e", trigger="time > 1 dimensionless", assignments={"x": "1 mM"})
    ]
    path = tmp_path / "events.xml"
    create_model(model=model, filepath=path, sbml_level=3, sbml_version=2)
    with pytest.raises(NotImplementedError, match="events"):
        simulation.load_model(path)


def test_the_draws_of_distrib_are_drawn_when_reset() -> None:
    """The random pattern of spt is drawn in [0, 1) by the generator of its seed."""
    path = Path(spt.MODEL_BASE_PATH) / "spt_liver.xml"
    draws = []
    for _ in range(2):
        r = simulation.load_model(path, ["protein_random"], seed=7)
        assert r.seed == 7
        values = []
        for _ in range(3):
            r.reset()
            values.append(float(r.values()[0]))
        draws.append(values)
    assert draws[0] == draws[1]
    assert len(set(draws[0])) == 3
    assert all(0 <= x < 1 for x in draws[0])


def test_two_runs_of_one_seed_are_identical() -> None:
    """A run of the random pattern of spt is reproduced by its seed, the default one too."""
    path = Path(spt.MODEL_BASE_PATH) / "spt_liver.xml"
    runs = []
    for _ in range(2):
        r = simulation.load_model(path, ["time", "protein", "[S]", "[T]"])
        assert r.seed == simulation.DRAW_SEED
        r.reset({"pattern": 5, "[S_ext]": 2.0})
        runs.append(r.simulate(0, 60, 10))
    assert runs[0].equals(runs[1])


def test_copies_draw_by_their_order_of_creation() -> None:
    """A copy draws its own stream, the same whichever copy is reset first."""
    path = Path(spt.MODEL_BASE_PATH) / "spt_liver.xml"

    def draws(order: tuple[int, int]) -> list[float]:
        r = simulation.load_model(path, ["protein_random"], seed=11)
        copies = simulation.load_instances(r, 2)
        values = [0.0, 0.0]
        for k in order:
            copies[k].reset()
            values[k] = float(copies[k].values()[0])
        return values

    first, second = draws((0, 1)), draws((1, 0))
    assert first == second
    assert first[0] != first[1]


def test_a_copy_has_its_own_settings() -> None:
    """A copy changes the settings of its integrator for itself alone."""
    r = simulation.load_model(IRI_LIVER, selections=["time", "[glc]"])
    (copied,) = simulation.load_instances(r, 1)
    copied.set_integrator_settings(relative_tolerance=1e-6)
    assert copied.settings["relative_tolerance"] == 1e-6
    assert r.settings["relative_tolerance"] == simulation.DEFAULT_RELATIVE_TOLERANCE
    a = r.simulate(0, 10, 2)
    b = copied.simulate(0, 10, 2)
    assert a["[glc]"].iloc[-1] == pytest.approx(b["[glc]"].iloc[-1], rel=1e-4)


def test_set_values() -> None:
    """The model is reset to its origin before the values are set."""
    r = simulation.load_model(IRI_LIVER, selections=["time", "[glc]"])
    r.simulate(0, 10, 2)
    simulation.set_values(r, {"[glc_ext]": 7.0})
    assert r.value("[glc_ext]") == pytest.approx(7.0)
    assert r.value("tsim") == 0


def test_load_instances_same_state() -> None:
    """The instances have the state of the model."""
    r = simulation.load_model(IRI_LIVER, selections=["time", "[glc]"])
    simulation.set_values(r, {"[glc_ext]": 7.0})
    instances = simulation.load_instances(r, 2)
    assert len(instances) == 2
    assert instances[1].value("[glc_ext]") == pytest.approx(7.0)


def test_point_volumes() -> None:
    """The fluid phase of a point is `Vext`, the solid phase `Vli`."""
    assert simulation.point_volumes(0.1, 0.2) == {
        "Vext": pytest.approx(0.02),
        "Vli": pytest.approx(0.08),
    }


def test_simulate_steps_equals_simulate() -> None:
    """Integrating step by step ends where one simulation ends."""
    selections = ["time", "[glc]", "tsim"]
    r = simulation.load_model(IRI_LIVER, selections=selections)
    df = simulation.simulate_steps(r, tend=10.0, steps=100, selections=selections)
    assert len(df) == 101
    assert df["tsim"].iloc[-1] == pytest.approx(10.0)

    r.reset()
    s = r.simulate(0, 10.0, 2)
    assert df["[glc]"].iloc[-1] == pytest.approx(s["[glc]"].iloc[-1], rel=1e-6)


def test_iri_script_selections_are_unique() -> None:
    """The example of the perfusion gets one column per selection."""
    selections = list(simulate_model.load_model().selections)
    assert len(selections) == len(set(selections))


def test_create_sbml_keeps_the_shared_definition(tmp_path: Path) -> None:
    """Creating a model leaves its definition, which other models merge, as it is.

    A declared parameter would move `f_temperature` in `droplets_iri_liver`, the file
    would depend on the factories which ran before in the process.
    """
    model = deepcopy(model_iri_liver)
    model.parameters = [p for p in model.parameters if p.sid != "f_temperature"]
    create_sbml(model, tmp_path)
    assert "f_temperature" not in [parameter.sid for parameter in model.parameters]
