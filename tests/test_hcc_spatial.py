"""Contracts for the avascular HCC study and native result reduction."""

import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from voxstrata_models.hcc import MODEL_PATH, HCCParameters
from voxstrata_models.studies.hcc_lenvatinib import (
    DAY,
    DEFAULT_BATHS,
    SCENE,
    STATES,
    Benchmark,
    generate,
    read_case,
    run,
)


def test_native_study_inputs(tmp_path: Path) -> None:
    paths = generate(tmp_path, Benchmark(), DEFAULT_BATHS)
    assert (tmp_path / MODEL_PATH.name).read_bytes() == MODEL_PATH.read_bytes()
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
        assert doc["cells"]["volumes"] == {"blood": "Vext", "cells": "Vli"}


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


@pytest.mark.parametrize(
    "config",
    [
        Benchmark(days=0),
        Benchmark(split_s=999),
        Benchmark(porosity=1),
        Benchmark(radius_um=1500),
        Benchmark(diffusivity=0),
    ],
)
def test_invalid_study(config: Benchmark) -> None:
    with pytest.raises(ValueError):
        config.study(4)


@pytest.mark.skipif(
    "VOXSTRATA_BIN" not in os.environ, reason="set VOXSTRATA_BIN for a native run"
)
def test_native_untreated(tmp_path: Path) -> None:
    pytest.importorskip("zarr")
    (path,) = generate(tmp_path / "inputs", Benchmark(days=1), (0.0,))
    frame, _, _ = read_case(run(path, os.environ["VOXSTRATA_BIN"], 2))
    assert (frame.seed_voxels == 552).all()
    assert frame.tumor_mm3.iloc[0] == pytest.approx(0.08832)
    assert frame.tumor_mm3.iloc[-1] > frame.tumor_mm3.iloc[0]
    assert (frame.dead_mm3 == 0).all()
    np.testing.assert_allclose(frame.liver_mm3 + frame.tumor_mm3, 21.6)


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
