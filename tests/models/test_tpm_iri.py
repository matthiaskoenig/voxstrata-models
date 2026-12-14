"""The ischemia-reperfusion model of the liver integrates through the necrosis."""

import re
from collections.abc import Iterator
from pathlib import Path

import libsbml
import numpy as np
import pytest

from voxstrata_models.common import simulation
from voxstrata_models.fat import MODEL_BASE_PATH as FAT_MODEL_BASE_PATH
from voxstrata_models.iri import MODEL_BASE_PATH
from voxstrata_models.iri.simulations import simulate_model

IRI_LIVER = MODEL_BASE_PATH / "iri_liver.xml"
IRI_PERFUSION = MODEL_BASE_PATH / "iri_perfusion.xml"
DROPLETS_IRI_LIVER = FAT_MODEL_BASE_PATH / "droplets_iri_liver.xml"
DROPLETS_SPT_LIVER = FAT_MODEL_BASE_PATH / "droplets_spt_liver.xml"
# T above its threshold of 5 mM, S_ext in the plasma volume Vext
SPT_NECROSIS = {"Vext": 0.02, "Vli_nofat": 0.08, "[S_ext]": 50.0, "[T]": 6.0}
TOLERANCES = {
    "default": (None, None),
    # roadrunner's defaults, which the cell models ran at before the engine core
    "loose": (1e-12, 1e-6),
    "point": (
        simulation.POINT_ABSOLUTE_TOLERANCE,
        simulation.POINT_RELATIVE_TOLERANCE,
    ),
}
# the kinetic laws before the bound of the glycolysis and the ramp of the ROS
UNBOUNDED_GLC2PYR = (
    "f_temperature * (1 - necrosis) * Vli * pow(GLC2PYR_Ki_atp / atp, GLC2PYR_n_atp) "
    "* GLC2PYR_Vmax * glc / (glc + GLC2PYR_Km_glc) * adp / (adp + GLC2PYR_Km_adp)"
)
HARD_ROSP = (
    "f_temperature * (1 - necrosis) * Vli * ROSP_Vmax * nadh / (nadh + OXPHOS_Km_nadh) "
    "* piecewise(1, o2 < ros_o2_threshold, 0)"
)


def load_necrotic(
    path: Path, tolerances: str, changes: dict[str, float] | None = None
) -> simulation.CellModel:
    """Load a model at its tolerances with an ischemia which reaches necrosis."""
    r = simulation.load_model(
        path,
        absolute_tolerance=TOLERANCES[tolerances][0],
        relative_tolerance=TOLERANCES[tolerances][1],
    )
    ischemia = {"perfusion": 0.0} if path == IRI_PERFUSION else {}
    simulation.set_values(r, {**ischemia, **(changes or {})})
    return r


@pytest.mark.parametrize("tolerances", TOLERANCES)
@pytest.mark.parametrize(
    "path", [IRI_LIVER, IRI_PERFUSION, DROPLETS_IRI_LIVER, DROPLETS_SPT_LIVER]
)
def test_iri_runs_with_a_reset_in_every_step(path: Path, tolerances: str) -> None:
    """A coupling starts the integrator again in every step, also through the necrosis."""
    r = load_necrotic(
        path, tolerances, SPT_NECROSIS if path == DROPLETS_SPT_LIVER else None
    )
    dt = 0.5
    for k in range(int(240 / dt)):
        r.step(k * dt, dt)
    assert r.value("necrosis") == pytest.approx(1, abs=1e-5)


@pytest.mark.parametrize("tolerances", TOLERANCES)
def test_iri_integrates_through_the_necrosis(tolerances: str) -> None:
    """A simulation passes the necrosis and ends with all ATP consumed."""
    r = load_necrotic(IRI_PERFUSION, tolerances)
    s = r.simulate(0, 24 * 60, 2400, selections=["time", "necrosis", "[atp]"])
    assert s["necrosis"].iloc[-1] == pytest.approx(1, abs=1e-5)
    assert abs(s["[atp]"].iloc[-1]) < 1e-6


@pytest.mark.parametrize("tolerances", TOLERANCES)
@pytest.mark.parametrize("atp", [0.1, 0.1001, 0.0999, 0.095])
def test_iri_starts_at_the_atp_threshold(tolerances: str, atp: float) -> None:
    """Starting at or near the threshold of ATP needs no special treatment."""
    r = load_necrotic(IRI_LIVER, tolerances, {"[atp]": atp})
    s = r.simulate(0, 60, 600, selections=["time", "necrosis"])
    assert s["necrosis"].min() >= 0


def scan_points(tolerances: str) -> Iterator[tuple[float, float]]:
    """Yield the ischemia duration in minutes and the temperature in kelvin."""
    for duration in np.linspace(1, 7 * 60, num=31):
        for temperature in np.linspace(1, 42, num=31):
            yield duration, temperature + 273.15

    if tolerances == "point":
        # After prolonged warm ischemia, CVODE could fail during reperfusion
        # at isolated points of a finer grid. Tiny shifts moved the failures.
        durations = np.linspace(1, 7 * 60, num=61)
        temperatures = np.linspace(1, 42, num=61)
        for duration in durations[durations > 200]:
            for temperature in temperatures[temperatures > 38.5]:
                for shift in (0, -1e-13, 1e-13):
                    yield duration, (temperature + 273.15) * (1 + shift)


@pytest.mark.parametrize("tolerances", TOLERANCES)
def test_iri_temperature_scan_integrates(tolerances: str) -> None:
    """The full temperature and duration scan integrates through reperfusion."""
    r = simulate_model.load_model()
    atol, rtol = TOLERANCES[tolerances]
    if atol is not None and rtol is not None:
        r.set_integrator_settings(absolute_tolerance=atol, relative_tolerance=rtol)
    for duration, temperature in scan_points(tolerances):
        data = simulate_model.TimecourseData(
            title="",
            changes={"temperature": temperature},
            t_ischemia=float(duration),
            t_perfusion_post=10,
        )
        simulate_model.simulate_ischemia(r, data)


def test_failed_simulation_names_its_point() -> None:
    """The error of a failed simulation of a scan names the point of the scan."""
    r = simulate_model.load_model()
    r.set_integrator_settings(maximum_num_steps=1)
    data = simulate_model.TimecourseData(
        title="",
        changes={"temperature": 300.0},
        t_ischemia=120.0,
        t_perfusion_post=10,
    )
    with pytest.raises(RuntimeError, match=r"t_ischemia=120.0.*temperature.*300.0"):
        simulate_model.simulate_ischemia(r, data)


def test_only_the_detoxification_reads_the_ros() -> None:
    """The ramp of the ROS production changes the ROS only.

    No other rate and no rule depends on the ROS, so that the difference at the onset
    of the ramp (`test_iri_before_necrosis_unchanged`) reaches no other species.
    """
    document = libsbml.readSBMLFromFile(str(IRI_PERFUSION))
    model = document.getModel()
    readers = {
        reaction.getId()
        for reaction in model.getListOfReactions()
        if re.search(
            r"\bros\b", libsbml.formulaToL3String(reaction.getKineticLaw().getMath())
        )
    }
    readers |= {
        rule.getVariable()
        for rule in model.getListOfRules()
        if re.search(r"\bros\b", libsbml.formulaToL3String(rule.getMath()))
    }
    assert readers == {"ROSD"}


def unchanged_model() -> simulation.CellModel:
    """Get the perfusion model with the kinetic laws as they were before."""
    document = libsbml.readSBMLFromFile(str(IRI_PERFUSION))
    model = document.getModel()
    for sid, law in (("GLC2PYR", UNBOUNDED_GLC2PYR), ("ROSP", HARD_ROSP)):
        math = libsbml.parseL3Formula(law)
        assert math is not None, libsbml.getLastParseL3Error()
        model.getReaction(sid).getKineticLaw().setMath(math)
    return simulation.load_sbml(libsbml.writeSBMLToString(document))


@pytest.mark.parametrize("temperature", [37.0, 4.0], ids=["warm", "cold"])
def test_iri_before_necrosis_unchanged(temperature: float) -> None:
    """Up to the necrosis the course of every species is the one before the changes.

    The ROS (which has no effect on the other species) starts at the threshold of
    oxygen and agrees in relation to its peak.
    """
    new = load_necrotic(IRI_PERFUSION, "default")
    old = unchanged_model()
    old.set_values({"perfusion": 0.0})
    for r in (new, old):
        r.set_values({"temperature": temperature + 273.15})
        r.set_integrator_settings(absolute_tolerance=1e-16, relative_tolerance=1e-10)
    document = libsbml.readSBMLFromFile(str(IRI_PERFUSION))
    ids = [
        s.getId()
        for s in document.getModel().getListOfSpecies()
        if not s.getBoundaryCondition()
    ]
    selections = ["time", "necrosis", *[f"[{sid}]" for sid in ids]]
    tend = 106.0 if temperature == 37.0 else 445.0
    a = new.simulate(0, tend, 1000, selections=selections)
    b = old.simulate(0, tend, 1000, selections=selections)
    assert a["necrosis"].max() == 0
    assert b["necrosis"].max() == 0
    for sid in ids:
        peak = max(float(np.abs(b[f"[{sid}]"]).max()), 1e-12)
        # below 1e-5 mM a depleted substrate is compared in absolute numbers
        reference = peak if sid == "ros" else np.maximum(np.abs(b[f"[{sid}]"]), 1e-5)
        assert (np.abs(a[f"[{sid}]"] - b[f"[{sid}]"]) <= 1e-3 * reference).all(), sid


def test_transient_trigger_leaves_a_dead_fraction() -> None:
    """An ischemia of 107 min and reperfusion leave a stable fraction of dead cells."""
    r = simulation.load_model(IRI_PERFUSION)
    simulation.set_values(r, {"temperature": 37.0 + 273.15})
    r.set_values({"perfusion": 0.0})
    r.simulate(0, 107, 107)
    r.set_values({"perfusion": 1.0})
    s = r.simulate(107, 107 + 240, 240, selections=["time", "necrosis"])
    assert 0.1 < s["necrosis"].iloc[-1] < 0.9
    assert s["necrosis"].iloc[-1] == pytest.approx(s["necrosis"].iloc[-61], abs=1e-4)
