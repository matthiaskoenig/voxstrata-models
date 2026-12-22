"""Point tests of the shipped HCC SBML and its parameter domain."""

from dataclasses import replace
from math import exp, inf, nan

import libsbml
import numpy as np
import pytest

from voxstrata_models.liver.hcc import MODEL_PATH, HCCParameters, run_timecourse
from voxstrata_models.liver.hcc.parameters import TRANSFERS

P = HCCParameters()
PHASES = ["f_sensitive", "f_resistant", "f_dead", "f_liver"]


def test_transport_interface_and_units() -> None:
    document = libsbml.readSBMLFromFile(str(MODEL_PATH))
    model = document.getModel()
    assert model.getId() == "hcc_lenvatinib"
    assert not document.isPackageEnabled("comp")
    assert not document.isPackageEnabled("distrib")
    assert model.getTimeUnits() == "min"
    assert model.getSubstanceUnits() == "mmole"
    assert model.getVolumeUnits() == "litre"
    assert model.getNumSpecies() == 1
    drug = model.getSpecies("lvn_ext")
    assert drug.getCompartment() == "Vext"
    assert not drug.getBoundaryCondition() and not drug.getConstant()
    assert model.getParameter("IC50_lvn").getUnits() == "mM"
    assert model.getParameter("IC50_lvn").getValue() == pytest.approx(4e-6)
    for name in PHASES:
        assert model.getParameter(name).getUnits() == "dimensionless"
    for name in ("kg_tumor", "kd_tumor", "k_clear_tumor"):
        assert model.getParameter(name).getUnits() == "per_min"
        assert model.getParameter(name).getValue() == pytest.approx(getattr(P, name))


@pytest.mark.parametrize("multiple", [0, 0.1, 1, 10, 100])
def test_constant_exposure_and_phase_budget(multiple: float) -> None:
    dose = multiple * P.IC50_lvn
    frame = run_timecourse(dose)
    np.testing.assert_allclose(frame["[lvn_ext]"], dose)
    np.testing.assert_allclose(frame.I_lvn, multiple / (1 + multiple))
    assert frame.time.iloc[-1] == 168 * 1440
    assert frame.day.iloc[-1] == 168
    phases = frame[PHASES].to_numpy()
    assert np.all((phases >= -1e-12) & (phases <= 1 + 1e-12))
    np.testing.assert_allclose(phases.sum(axis=1), 1.0, atol=1e-14, rtol=0)
    np.testing.assert_allclose(frame.f_viable, frame.f_sensitive + frame.f_resistant)
    np.testing.assert_allclose(frame.f_tumor, frame.f_viable + frame.f_dead)


@pytest.mark.parametrize("seed", [0.0, 0.2, 1.0])
def test_untreated_logistic_solution(seed: float) -> None:
    frame = run_timecourse(0, replace(P, f_tumor_initial=seed, f_res_tumor=0.25))
    expected = seed / (seed + (1 - seed) * np.exp(-P.kg_tumor * frame.time))
    np.testing.assert_allclose(frame.f_sensitive, 0.75 * expected, rtol=1e-8)
    np.testing.assert_allclose(frame.f_resistant, 0.25 * expected, rtol=1e-8)
    assert (frame.f_dead == 0).all()


def test_exposed_background_stays_healthy() -> None:
    frame = run_timecourse(100 * P.IC50_lvn, replace(P, f_tumor_initial=0))
    assert (frame.f_liver == 1).all()
    assert (frame.f_tumor == 0).all()


def test_sensitive_kill_transient_and_clearance() -> None:
    frame = run_timecourse(10 * P.IC50_lvn)
    assert frame.f_viable.iloc[-1] < frame.f_viable.iloc[0] / 2
    assert frame.f_dead.iloc[0] == 0
    assert 0 < frame.f_dead.idxmax() < 168
    assert 0 < frame.f_dead.iloc[-1] < frame.f_dead.max() / 10
    assert frame.f_liver.iloc[-1] > frame.f_liver.iloc[0]


def test_resistant_regression_at_full_occupancy() -> None:
    p = replace(P, f_tumor_initial=1, f_res_tumor=1)
    frame = run_timecourse(p.IC50_lvn, p)
    expected = exp(p.kg_tumor * (1 - p.Emax_growth_tumor / 2) * 168 * 1440)
    assert frame.f_resistant.iloc[-1] == pytest.approx(expected, rel=1e-8)
    assert frame.f_liver.iloc[-1] > 0
    assert (frame.f_dead == 0).all()


def test_disabled_drug_effects() -> None:
    p = replace(P, kd_tumor=0, Emax_growth_tumor=0)
    baseline = run_timecourse(0, p)
    treated = run_timecourse(100 * p.IC50_lvn, p)
    np.testing.assert_allclose(treated[PHASES], baseline[PHASES], atol=1e-12)


def test_no_clearance_preserves_killed_volume() -> None:
    p = replace(P, kg_tumor=0, k_clear_tumor=0)
    frame = run_timecourse(p.IC50_lvn, p)
    np.testing.assert_allclose(frame.f_tumor, p.f_tumor_initial)
    expected = (
        p.f_tumor_initial
        * (1 - p.f_res_tumor)
        * (1 - np.exp(-p.kd_tumor * frame.time / 2))
    )
    np.testing.assert_allclose(frame.f_dead, expected, atol=1e-9)


@pytest.mark.parametrize("multiple", [0.1, 10])
def test_dilute_limit_matches_source_kinetics(multiple: float) -> None:
    p = replace(P, f_tumor_initial=1e-9)
    row = run_timecourse(multiple * p.IC50_lvn, p, days=1, steps=1).iloc[0]
    inhibition = multiple / (1 + multiple)
    sensitive = (row.growth_sensitive - row.kill_sensitive) / row.f_sensitive
    resistant = (row.growth_resistant - row.regression_resistant) / row.f_resistant
    assert sensitive == pytest.approx(p.kg_tumor - p.kd_tumor * inhibition, rel=2e-9)
    assert resistant == pytest.approx(
        p.kg_tumor * (1 - p.Emax_growth_tumor * inhibition), rel=2e-9
    )
    assert row.kill_sensitive / row.f_sensitive == pytest.approx(
        p.kd_tumor * inhibition
    )


@pytest.mark.parametrize(
    "key,value",
    [
        ("kg_tumor", -1),
        ("kd_tumor", nan),
        ("k_clear_tumor", inf),
        ("Emax_growth_tumor", -1),
        ("IC50_lvn", 0),
        ("f_res_tumor", 1.01),
        ("f_tumor_initial", -0.1),
        ("f_tumor_initial", 1.1),
    ],
)
def test_invalid_parameters(key: str, value: float) -> None:
    with pytest.raises(ValueError, match=key):
        replace(P, **{key: value})


@pytest.mark.parametrize("dose", [-1, nan, inf])
def test_invalid_exposure(dose: float) -> None:
    with pytest.raises(ValueError, match="concentration"):
        run_timecourse(dose)


def test_voxel_compartments_and_transfer_units() -> None:
    document = libsbml.readSBMLFromFile(str(MODEL_PATH))
    model = document.getModel()
    for key in ("Vvoxel", "Vext", "Vli"):
        volume = model.getCompartment(key)
        assert volume.getUnits() == "litre"
        assert volume.getConstant()
    assert model.getCompartment("Vvoxel").getSize() == 1e-9
    for key in ("Vext", "Vli"):
        assert model.getInitialAssignmentBySymbol(key) is not None
    for phase in ("sensitive", "resistant", "dead", "liver"):
        assert model.getParameter(f"V_{phase}").getUnits() == "litre"
    for transfer in TRANSFERS:
        assert model.getParameter(f"J_{transfer}").getUnits() == "l_per_min"


@pytest.mark.parametrize("phi_ext", [0.05, 0.2, 0.4])
def test_whole_voxel_phase_budget(phi_ext: float) -> None:
    p = replace(P, phi_ext=phi_ext)
    volume = 5e-9
    case = run_timecourse(p.IC50_lvn, p, voxel_liters=volume)
    np.testing.assert_allclose(case.Vvoxel, volume)
    np.testing.assert_allclose(case.Vext, phi_ext * volume)
    np.testing.assert_allclose(case.Vli, (1 - phi_ext) * volume)
    np.testing.assert_allclose(case.f_voxel_ext, phi_ext)
    np.testing.assert_allclose(case.I_lvn, 0.5)
    np.testing.assert_allclose(case[PHASES].sum(axis=1), 1.0, atol=1e-14, rtol=0)
    total = case.Vext
    fractions = case.f_voxel_ext
    for phase in ("sensitive", "resistant", "dead", "liver"):
        physical = case[f"V_{phase}"]
        fraction = case[f"f_voxel_{phase}"]
        np.testing.assert_allclose(physical, case.Vli * case[f"f_{phase}"])
        np.testing.assert_allclose(fraction, physical / volume)
        total = total + physical
        fractions = fractions + fraction
    np.testing.assert_allclose(total, volume, rtol=1e-14)
    np.testing.assert_allclose(fractions, 1.0, atol=1e-14, rtol=0)
    for transfer in TRANSFERS:
        np.testing.assert_allclose(case[f"J_{transfer}"], case.Vli * case[transfer])


@pytest.mark.parametrize("multiple", [0.1, 10.0])
def test_voxel_volume_scales_extensive_outputs_only(multiple: float) -> None:
    # Exercise both positive resistant growth and regression.
    small = run_timecourse(multiple * P.IC50_lvn, voxel_liters=1e-9)
    large = run_timecourse(multiple * P.IC50_lvn, voxel_liters=2e-9)
    for key in small:
        factor = 2 if key.startswith(("V", "J_")) else 1
        np.testing.assert_allclose(
            large[key], factor * small[key], rtol=1e-9, err_msg=key
        )


@pytest.mark.parametrize("value", [0.0, 1.0, 1.1, -0.2, nan])
def test_invalid_porosity(value: float) -> None:
    with pytest.raises(ValueError, match="phi_ext"):
        replace(P, phi_ext=value)


@pytest.mark.parametrize("value", [0.0, -1.0, inf, nan])
def test_invalid_voxel_volume(value: float) -> None:
    with pytest.raises(ValueError, match="voxel_liters"):
        run_timecourse(0.0, voxel_liters=value)
