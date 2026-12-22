"""Contracts for the avascular HCC study and native result reduction."""

import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from numpy.typing import NDArray

from voxstrata_models.liver.hcc import COMPOSITION_PATH, MODEL_PATH, HCCParameters
from voxstrata_models.studies.hcc_lenvatinib import (
    DAY,
    DEFAULT_BATHS,
    SCENE,
    STATES,
    VOXEL_PHASES,
    Benchmark,
    generate,
    main,
    read_case,
    run,
    seed_mask,
)


def test_native_study_inputs(tmp_path: Path) -> None:
    paths = generate(tmp_path, Benchmark(), DEFAULT_BATHS)
    assert (tmp_path / MODEL_PATH.name).read_bytes() == MODEL_PATH.read_bytes()
    assert (
        tmp_path / COMPOSITION_PATH.name
    ).read_bytes() == COMPOSITION_PATH.read_bytes()
    assert json.loads((tmp_path / "scene.json").read_text()) == SCENE
    for path, bath in zip(paths, DEFAULT_BATHS, strict=True):
        doc = json.loads(path.read_text())
        assert "perfusion" not in doc
        (drug,) = doc["fields"]
        assert not drug["advection"] and drug["initial"] == 0
        assert drug["boundaries"] == [
            {"tag": "bath", "dirichlet": pytest.approx(bath * 1e-6)}
        ]
        assert doc["cells"]["time_unit_s"] == 60
        assert doc["time"]["outputs"][:97] == list(range(0, DAY // 4 + 1, 225))
        assert doc["time"]["outputs"][96:169] == list(range(DAY // 4, DAY + 1, 900))
        assert doc["time"]["outputs"][169] == 2 * DAY
        assert doc["time"]["outputs"][-1] == 168 * DAY
        assert doc["time"]["dt"] * 2 == doc["cells"]["split_step"]
        assert doc["cells"]["volumes"] == {
            "blood": "Vext",
            "cells": "Vli",
            "voxel": "Vvoxel",
        }
        assert doc["voxel"]["cell_outputs"] == list(VOXEL_PHASES)
        assert doc["voxel"]["fluxes"] == ["lenvatinib"]
        assert drug["porosity"] == HCCParameters().phi_ext


def test_rotated_seed() -> None:
    def mask(settings: Benchmark) -> NDArray[np.bool_]:
        profiles = settings.study(4)["voxel"]["initial_states"]
        for profile in profiles[1:]:
            np.testing.assert_array_equal(seed_mask(profile), seed_mask(profiles[0]))
        return seed_mask(profiles[0])

    sphere = mask(Benchmark())
    assert sphere.sum() == 552
    np.testing.assert_array_equal(sphere, mask(Benchmark(semiaxes_um=(500, 500, 500))))
    axes = (1000, 500, 250)
    assert np.prod(axes) == 500**3
    aligned = mask(Benchmark(semiaxes_um=axes))
    rotated = mask(Benchmark(semiaxes_um=axes, rotation_deg=(0, 0, 90)))
    assert aligned[15, 15, 22] and not aligned[15, 22, 15]
    np.testing.assert_array_equal(rotated, aligned.swapaxes(1, 2))
    assert not any(np.take(rotated, [0, -1], axis=i).any() for i in range(3))


def test_seed_and_parameter_override() -> None:
    settings = Benchmark(
        parameters=HCCParameters(f_tumor_initial=0.6, f_res_tumor=0.25, kd_tumor=0)
    )
    doc = settings.study(0)
    states = doc["voxel"]["initial_states"]
    assert tuple(s["id"] for s in states) == STATES
    assert all(s["outside"] == 0 for s in states)
    np.testing.assert_allclose([s["inside"] for s in states], [0.45, 0.15, 0])
    assert {"id": "kd_tumor", "value": 0} in doc["cells"]["parameters"]


def test_reject_inconsistent_composition_before_native_run(tmp_path: Path) -> None:
    """The HCC reducer must not contradict a recorded semantic interpretation."""
    (path,) = generate(tmp_path / "inputs", Benchmark(days=1), (0.0,))
    sidecar = json.loads(COMPOSITION_PATH.read_text())
    sidecar["pools"][4]["fraction_symbol"] = "missing_sensitivity"
    (path.parent / COMPOSITION_PATH.name).write_text(json.dumps(sidecar))
    # A missing executable would fail if preflight validation did not run first.
    with pytest.raises(ValueError, match="HCC readout contract"):
        run(path, str(tmp_path / "no-executable"), 2)
    assert not (tmp_path / "runs").exists()
    with pytest.raises(ValueError, match="HCC readout contract"):
        read_case(path.parent / "result.zarr")


@pytest.mark.parametrize(
    "config",
    [
        Benchmark(days=0),
        Benchmark(split_s=999),
        Benchmark(radius_um=0),
        Benchmark(radius_um=500, semiaxes_um=(400, 500, 600)),
        Benchmark(rotation_deg=(5, 0, 0)),
        Benchmark(semiaxes_um=(1, 1, 1)),
        Benchmark(semiaxes_um=(500, 0, 250)),
        Benchmark(semiaxes_um=(500, 400, 250), rotation_deg=(0, np.inf, 0)),
        Benchmark(radius_um=1500),
        Benchmark(diffusivity=0),
    ],
)
def test_invalid_study(config: Benchmark) -> None:
    with pytest.raises(ValueError):
        config.study(4)


@pytest.mark.parametrize(
    "args", [("--porosity", "0.35"), ("--parameter", "phi_ext=0.35")]
)
def test_one_porosity_for_transport_and_sbml(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, args: tuple[str, str]
) -> None:
    monkeypatch.setattr(
        sys, "argv", ["hcc", "generate", str(tmp_path), "--baths", "4", *args]
    )
    main()
    doc = json.loads((tmp_path / "inputs/4nM.study.json").read_text())
    params = {p["id"]: p["value"] for p in doc["cells"]["parameters"]}
    assert params["phi_ext"] == doc["fields"][0]["porosity"] == 0.35


def test_reject_ambiguous_porosity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "hcc",
            "generate",
            str(tmp_path),
            "--porosity",
            "0.3",
            "--parameter",
            "phi_ext=0.4",
        ],
    )
    with pytest.raises(SystemExit) as exc_info:
        main()
    assert exc_info.value.code == 2
    assert not (tmp_path / "inputs").exists()


@pytest.mark.skipif(
    "VOXSTRATA_BIN" not in os.environ, reason="set VOXSTRATA_BIN for a native run"
)
def test_native_untreated(tmp_path: Path) -> None:
    pytest.importorskip("zarr")
    (path,) = generate(
        tmp_path / "inputs",
        Benchmark(days=1, parameters=HCCParameters(phi_ext=0.4)),
        (0.0,),
    )
    store = run(path, os.environ["VOXSTRATA_BIN"], 2)
    assert (
        store.parent / COMPOSITION_PATH.name
    ).read_bytes() == COMPOSITION_PATH.read_bytes()
    frame, _, _ = read_case(store)
    assert (frame.seed_voxels == 552).all()
    assert frame.tumor_mm3.iloc[0] == pytest.approx(0.06624)
    np.testing.assert_allclose(frame.f_voxel_ext, 0.4)
    np.testing.assert_allclose(frame.f_voxel_sensitive, 0.6 * frame.f_sensitive)
    np.testing.assert_allclose(frame[list(VOXEL_PHASES)].sum(axis=1), 1)
    assert frame.tumor_mm3.iloc[-1] > frame.tumor_mm3.iloc[0]
    assert (frame.dead_mm3 == 0).all()
    np.testing.assert_allclose(frame.liver_mm3 + frame.tumor_mm3, 16.2)


@pytest.mark.skipif(
    "VOXSTRATA_BIN" not in os.environ, reason="set VOXSTRATA_BIN for a native run"
)
def test_native_rotated_ellipsoid(tmp_path: Path) -> None:
    pytest.importorskip("zarr")
    settings = Benchmark(
        days=1, semiaxes_um=(1000, 500, 250), rotation_deg=(15, -20, 30)
    )
    (path,) = generate(tmp_path / "inputs", settings, (4.0,))
    study = json.loads(path.read_text())
    study["time"].update(dt=112.5, end=225, outputs=[0, 225])
    study["cells"]["split_step"] = 225
    path.write_text(json.dumps(study))
    store = run(path, os.environ["VOXSTRATA_BIN"], 2)
    frame, _, _ = read_case(store)
    assert (
        frame.seed_voxels == seed_mask(study["voxel"]["initial_states"][0]).sum()
    ).all()


def test_published_inputs_reproduce_benchmark(tmp_path: Path) -> None:
    report = Path(__file__).parents[1] / "docs/studies/hcc-lenvatinib"
    generate(tmp_path, Benchmark(), DEFAULT_BATHS)
    for path in tmp_path.iterdir():
        assert path.read_bytes() == (report / "inputs" / path.name).read_bytes()
    records = json.loads((report / "provenance.json").read_text())
    assert [case["bath_nM"] for case in records] == list(DEFAULT_BATHS)
    for case in records:
        for key in ("study", "scene", "cell_model"):
            item = case["simulation"][key]
            data = (tmp_path / item["name"]).read_bytes()
            assert hashlib.sha256(data).hexdigest() == item["sha256"]


def test_published_timecourses() -> None:
    path = Path(__file__).parents[1] / "docs/studies/hcc-lenvatinib/timecourses.csv"
    frame = pd.read_csv(path)
    assert np.isfinite(frame.to_numpy()).all()
    np.testing.assert_allclose(frame.voxel_liters, 1e-9)
    np.testing.assert_allclose(frame.ext_mm3, 5.4)
    center = frame[[f"center_{name}" for name in VOXEL_PHASES]]
    np.testing.assert_allclose(center.sum(axis=1), 1.0, atol=1e-7)
    np.testing.assert_allclose(frame.center_f_voxel_ext, 0.2)
    np.testing.assert_allclose(frame.center_f_voxel_liver[frame.day == 0], 0.64)
    treated = frame[(frame.bath_nM == 4) & np.isclose(frame.day, 900 / DAY)]
    assert treated.center_f_voxel_dead.item() < treated.f_voxel_dead.item()
    np.testing.assert_allclose(frame.f_voxel_ext, 0.2)
    np.testing.assert_allclose(frame[list(VOXEL_PHASES)].sum(axis=1), 1, atol=1e-7)
    np.testing.assert_allclose(frame.liver_mm3 + frame.tumor_mm3 + frame.ext_mm3, 27)
    for phase in ("sensitive", "resistant", "dead", "liver"):
        np.testing.assert_allclose(
            frame[f"f_voxel_{phase}"], 0.8 * frame[f"f_{phase}"], rtol=1e-6
        )
    for phase in ("sensitive", "resistant", "dead"):
        seed_mm3 = frame.seed_voxels * frame.voxel_liters * 1e6
        np.testing.assert_allclose(
            frame[f"{phase}_mm3"], seed_mm3 * frame[f"f_voxel_{phase}"], rtol=1e-6
        )
    assert (frame.seed_voxels == 552).all()
    phases = frame[[*STATES, "f_liver"]]
    assert (phases >= -1e-10).all().all()
    np.testing.assert_allclose(phases.sum(axis=1), 1)
    np.testing.assert_allclose(
        frame.viable_mm3, frame.sensitive_mm3 + frame.resistant_mm3
    )
    np.testing.assert_allclose(frame.tumor_mm3, frame.viable_mm3 + frame.dead_mm3)
    np.testing.assert_allclose(frame.tumor_mm3 + frame.liver_mm3, 21.6)
    for bath in DEFAULT_BATHS:
        case = frame[frame.bath_nM == bath]
        np.testing.assert_allclose(
            case.day, np.array(Benchmark().study(bath)["time"]["outputs"]) / DAY
        )
        assert case.viable_mm3.iloc[0] == pytest.approx(0.08832)
        assert case.center_nM.iloc[0] == 0
        assert case.center_nM.iloc[-1] == pytest.approx(bath)
        if bath:
            assert 0 < case.center_nM.iloc[1] < case.seed_nM.iloc[1] < bath
            assert case.loc[case.day == 0.25, "center_nM"].item() > 0.99 * bath
            assert case.dead_mm3.max() > case.dead_mm3.iloc[-1]
        else:
            # At zero exposure tissue competition has an exact logistic solution.
            rate = HCCParameters().kg_tumor
            expected = 0.4416 / (1 + 4 * np.exp(-rate * case.day * 1440))
            np.testing.assert_allclose(case.tumor_mm3, expected, rtol=1e-6)
    assert (np.diff(frame.loc[frame.day == 168, "viable_mm3"]) < 0).all()


def test_center_diffusion_against_continuous_cube() -> None:
    """Compare every nonzero bath with separation of variables on the cube."""
    path = Path(__file__).parents[1] / "docs/studies/hcc-lenvatinib/timecourses.csv"
    frame = pd.read_csv(path)
    samples = frame[(frame.bath_nM > 0) & (frame.day > 0)]
    seconds = samples.day.to_numpy()[:, None] * DAY
    # The normalized concentration deficit separates into three equal
    # one-dimensional factors at (1550, 1550, 1550) µm. For t >= 225 s
    # the first omitted mode (n = 41) is attenuated by less than 1e-17.
    n = np.arange(1, 41, 2)
    k = n * np.pi / 3000
    decay = np.exp(-100 * seconds * k**2)
    deficit = decay @ (4 * np.sin(k * 1550) / (n * np.pi))
    expected = 1 - deficit**3
    measured = (samples.center_nM / samples.bath_nM).to_numpy()
    np.testing.assert_allclose(measured, expected, atol=0.015, rtol=0)


def test_published_early_flux_is_inward_without_fluid_flow() -> None:
    path = Path(__file__).parents[1] / "docs/studies/hcc-lenvatinib/transport.csv"
    profiles = pd.read_csv(path)
    assert np.isfinite(profiles.to_numpy()).all()
    assert (profiles.time_s == 900).all()
    assert (profiles.filter(regex="^velocity_") == 0).all().all()
    for bath in DEFAULT_BATHS:
        case = profiles[profiles.bath_nM == bath]
        x = case.x_um.to_numpy()
        np.testing.assert_array_equal(x, np.arange(50, 3000, 100))
        concentration = case.concentration_nM.to_numpy()
        flux = case.flux_x_nM_um_s.to_numpy()
        if not bath:
            assert (case.filter(regex="^flux_") == 0).all().all()
            continue
        assert np.all(flux[:15] > 0) and np.all(flux[15:] < 0)
        np.testing.assert_allclose(flux, -flux[::-1], atol=1e-7 * bath)
        # Reconstruct the two face fluxes from concentrations alone. The
        # Dirichlet bath lies half a voxel from the first and last centers.
        distances = np.diff(np.r_[0, x, 3000])
        face_flux = -0.2 * 100 * np.diff(np.r_[bath, concentration, bath]) / distances
        expected = 0.5 * (face_flux[:-1] + face_flux[1:])
        np.testing.assert_allclose(flux, expected, rtol=1e-5, atol=1e-7 * bath)
