"""Matched HCC delivery, analytic channel limits and native flow contracts."""

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from voxstrata_models.liver.hcc import COMPOSITION_PATH, HCCParameters
from voxstrata_models.studies.hcc_convection import (
    Channel,
    _settings,
    discrete_steady,
    generate,
    main,
    read_channel,
    run,
    steady_profile,
    transient_profile,
    validate_pair,
)
from voxstrata_models.studies.hcc_lenvatinib import DAY, Benchmark
from voxstrata_models.studies.native import run_native, sha256


def test_matched_reservoirs_and_darcy_units(tmp_path: Path) -> None:
    settings = Channel()
    paths = generate(tmp_path / "example", settings)
    assert len(paths) == 8
    assert settings.darcy_velocity == pytest.approx(0.02)
    assert settings.darcy_velocity / settings.porosity == pytest.approx(0.1)
    assert settings.peclet == pytest.approx(3)
    control, flow = [json.loads(path.read_text()) for path in (paths[1], paths[5])]
    assert control["fields"] == flow["fields"]
    validate_pair(control, flow)
    assert flow["fields"][0]["boundaries"] == [
        {"tag": "x_min", "dirichlet": pytest.approx(4e-7)},
        {"tag": "x_max", "dirichlet": 0},
    ]
    control["perfusion"]["boundaries"][0]["pressure"] = 60
    assert control == flow
    with pytest.raises(ValueError):
        validate_pair(control, flow)
    assert Benchmark().study(4)["fields"][0]["boundaries"] == [
        {"tag": "bath", "dirichlet": 4e-6}
    ]
    assert replace(
        settings, parameters=HCCParameters(phi_ext=0.4)
    ).peclet == pytest.approx(1.5)


def test_rotated_channel_roundtrip() -> None:
    channel = Channel(semiaxes_um=(1000, 500, 250), rotation_deg=(15, -20, 30))
    study = json.loads(json.dumps(channel.study(4)))
    assert _settings(study) == channel
    assert all("radius_um" not in p for p in study["voxel"]["initial_states"])


def test_independent_continuum_and_discrete_limits() -> None:
    centers = (np.arange(30) + 0.5) * 100
    control, flow = Channel(pressure_drop_pa=0), Channel()
    np.testing.assert_allclose(discrete_steady(control), 1 - centers / 3000, atol=1e-14)
    np.testing.assert_allclose(steady_profile([0, 1500, 3000], control), [1, 0.5, 0])
    assert steady_profile([1500], flow)[0] == pytest.approx(1 / (1 + np.exp(-1.5)))
    errors = []
    for n in (15, 30, 60):
        x = (np.arange(n) + 0.5) * 3000 / n
        errors.append(
            np.max(np.abs(discrete_steady(flow, n) - steady_profile(x, flow)))
        )
    assert errors[0] / errors[1] > 1.8 and errors[1] / errors[2] > 1.8
    assert errors[1] < 0.014
    for settings in (control, flow):
        np.testing.assert_array_equal(transient_profile(centers, 0, settings), 0)
        values = [
            transient_profile(centers, t, settings) for t in (225, 900, 21600, 7 * DAY)
        ]
        assert np.min(values) > -1e-12 and np.max(values) < 1
        assert np.min(np.diff(values, axis=0)) > -1e-12
        np.testing.assert_allclose(
            values[-1], steady_profile(centers, settings), atol=1e-12
        )


@pytest.mark.parametrize(
    "override",
    [
        {"pressure_drop_pa": -1},
        {"pressure_drop_pa": np.nan},
        {"permeability_um2": 0},
        {"viscosity_pa_s": 0},
        {"viscosity_pa_s": np.inf},
    ],
)
def test_invalid_channel(override: dict[str, float]) -> None:
    with pytest.raises(ValueError):
        replace(Channel(), **override)


def test_generator_refuses_ambiguous_or_reused_inputs(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        generate(tmp_path / "zero", Channel(pressure_drop_pa=0))
    with pytest.raises(ValueError):
        generate(tmp_path / "duplicates", Channel(), (4, 4))
    with pytest.raises(ValueError):
        Channel(diffusivity=0).study(4)
    generate(tmp_path / "valid", Channel(), (4,))
    with pytest.raises(FileExistsError):
        generate(tmp_path / "valid", Channel(), (4,))


def test_cli_overrides_have_one_porosity(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    directory = tmp_path / "cli"
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "channel",
            "generate",
            str(directory),
            "--days",
            "1",
            "--baths",
            "4",
            "--porosity",
            "0.4",
            "--parameter",
            "f_res_tumor=0.75",
        ],
    )
    main()
    study = json.loads((directory / "convection/inputs/4nM.study.json").read_text())
    parameters = {p["id"]: p["value"] for p in study["cells"]["parameters"]}
    assert parameters["phi_ext"] == study["fields"][0]["porosity"] == 0.4
    assert parameters["f_res_tumor"] == 0.75


def test_decimal_dose_logs_cannot_collide(tmp_path: Path) -> None:
    binary = tmp_path / "fake"
    binary.write_text('#!/bin/sh\nprintf "%s\\n" "$2"\n')
    binary.chmod(0o700)
    for dose in ("0.1nM", "0.4nM"):
        run_native(binary, sha256(binary), Path(dose), tmp_path / dose, 1)
        assert (tmp_path / f"{dose}.log").read_text().strip() == dose


def test_published_paired_reference() -> None:
    """The report preserves the matched study, voxel budget and response data."""
    report = Path(__file__).parents[1] / "docs/studies/hcc-convection"
    trace = pd.read_csv(report / "timecourses.csv")
    assert len(trace) == 8 * 336
    assert set(trace["mode"]) == {"diffusion", "convection"}
    columns = [
        f"center_f_voxel_{name}"
        for name in ("sensitive", "resistant", "dead", "liver", "ext")
    ]
    np.testing.assert_allclose(trace[columns].sum(axis=1), 1, atol=1e-7)
    assert trace[columns].min().min() >= 0
    final = trace[trace.day == 168].pivot(
        index="bath_nM", columns="mode", values="viable_mm3"
    )
    assert len(final) == 4
    assert final.loc[0, "diffusion"] == pytest.approx(
        final.loc[0, "convection"], abs=1e-12
    )
    assert final.loc[4, "convection"] == pytest.approx(0.0247178, rel=1e-5)
    assert (
        final.loc[[0.4, 4, 40], "convection"] < final.loc[[0.4, 4, 40], "diffusion"]
    ).all()
    records = json.loads((report / "provenance.json").read_text())
    assert len(records) == 8
    assert all(not record["engine"]["dirty"] for record in records)
    assert max(record["max_relative_balance_residual"] for record in records) < 1e-12
    assert (
        max(record["max_profile_error_fraction_of_inlet"] for record in records) < 0.04
    )


@pytest.mark.skipif(
    "VOXSTRATA_BIN" not in os.environ,
    reason="Set VOXSTRATA_BIN to a channel-enabled executable.",
)
def test_native_matched_convection_changes_exposure_not_volume_budget(
    tmp_path: Path,
) -> None:
    directory = tmp_path / "native"
    paths = generate(directory, Channel(days=1), (0, 4))
    for path in paths:
        study = json.loads(path.read_text())
        study["cells"]["split_step"] = 225
        study["time"].update(dt=112.5, outputs=[0, 900, 21600, DAY])
        path.write_text(json.dumps(study))
    run(directory, Path(os.environ["VOXSTRATA_BIN"]), threads=2)
    traces = {}
    for mode in ("diffusion", "convection"):
        for bath in (0, 4):
            store = directory / mode / "runs" / f"{bath}nM/result.zarr"
            trace, _, record = read_channel(store)
            assert (
                store.parent / COMPOSITION_PATH.name
            ).read_bytes() == COMPOSITION_PATH.read_bytes()
            assert record["max_relative_balance_residual"] < 1e-10
            assert record["max_profile_error_fraction_of_inlet"] < 0.04
            assert trace.seed_voxels.eq(552).all()
            traces[mode, bath] = trace
    np.testing.assert_allclose(
        traces["diffusion", 0].viable_mm3,
        traces["convection", 0].viable_mm3,
        atol=1e-13,
    )
    assert (
        traces["convection", 4].center_nM.iloc[-1]
        > traces["diffusion", 4].center_nM.iloc[-1]
    )
    assert (
        traces["convection", 4].viable_mm3.iloc[-1]
        < traces["diffusion", 4].viable_mm3.iloc[-1]
    )
