"""SBML identity, material and transition checks for the exclusive HCC variant."""

import json
import sys
from pathlib import Path

import libsbml
import numpy as np
import pandas as pd
import pytest

from voxstrata_models import reports
from voxstrata_models.common.simulation import load_model
from voxstrata_models.identities import CompositionDefinition
from voxstrata_models.liver.hcc import HCCParameters
from voxstrata_models.liver.hcc_exclusive import (
    COMPOSITION_PATH,
    HAZARDS,
    MODEL_PATH,
    STATES,
    VOXEL_PHASES,
)
from voxstrata_models.liver.hcc_exclusive.reference import isolated_patches
from voxstrata_models.liver.hcc_vascular import MODEL_PATH as VASCULAR_PATH
from voxstrata_models.studies.hcc_exclusive import (
    OUTPUTS,
    ExclusiveChannel,
    generate,
    main,
)

P = HCCParameters()


@pytest.mark.parametrize("code", range(len(STATES)))
def test_one_hot_and_physical_volumes(code: int) -> None:
    document = libsbml.readSBMLFromFile(str(MODEL_PATH))
    model = document.getModel()
    definition = CompositionDefinition.from_json(COMPOSITION_PATH.read_text())
    definition.validate_sbml(model)
    cell = load_model(MODEL_PATH)
    cell.reset({"state_code": code, "phi_ext": 0.3, "Vvoxel": 2e-9})
    trace = cell.simulate(0, 60, 1, [*OUTPUTS, "Vfluid"])
    for i, state in enumerate(STATES):
        np.testing.assert_array_equal(trace[f"is_{state}"], float(code == i))
        np.testing.assert_allclose(trace[f"f_voxel_{state}"], 0.7 * (code == i))
    composition = definition.evaluate(trace.to_dict("list"))
    np.testing.assert_allclose(composition.fraction("fluid"), 1 if code == 4 else 0.3)
    np.testing.assert_allclose(trace["phi_mobile"], composition.fraction("fluid"))
    np.testing.assert_allclose(trace["Vfluid"], trace["phi_mobile"] * 2e-9, atol=1e-22)


@pytest.mark.parametrize("multiple", [0, 1, 10])
@pytest.mark.parametrize("model", [MODEL_PATH, VASCULAR_PATH])
def test_integrated_hazards(multiple: int, model: Path) -> None:
    cell = load_model(model)
    cell.reset({"[lvn_ext]": multiple * P.IC50_lvn, "k_resistance_tumor": 0.001})
    trace = cell.simulate(0, 60, 2, [*HAZARDS, *(f"integral_{k}" for k in HAZARDS)])
    inhibition = multiple / (1 + multiple)
    net = P.kg_tumor * (1 - P.Emax_growth_tumor * inhibition)
    expected = (
        P.kg_tumor,
        P.kd_tumor * inhibition,
        0.001,
        max(net, 0),
        max(-net, 0),
        P.k_clear_tumor,
    )
    for name, rate in zip(HAZARDS, expected, strict=True):
        np.testing.assert_allclose(trace[name], rate, atol=1e-16)
        np.testing.assert_allclose(
            trace[f"integral_{name}"], rate * np.array([0, 30, 60]), atol=1e-14
        )


def test_generated_channel(tmp_path: Path) -> None:
    path = generate(tmp_path / "inputs", ExclusiveChannel())
    study = json.loads(path.read_text())
    assert (path.parent / MODEL_PATH.name).read_bytes() == MODEL_PATH.read_bytes()
    assert (
        path.parent / COMPOSITION_PATH.name
    ).read_bytes() == COMPOSITION_PATH.read_bytes()
    assert (
        json.loads((path.parent / "scene.json").read_text())["mesh"]["voxel_um"] == 150
    )
    assert "initial_states" not in study["voxel"]
    assert study["voxel"]["exclusive"]["tumor_fraction"] == 0.2
    assert study["voxel"]["cell_outputs"] == list(OUTPUTS)
    assert study["time"]["outputs"][:3] == [0, 21600, 86400]
    assert all(t % study["cells"]["split_step"] == 0 for t in study["time"]["outputs"])
    dense = ExclusiveChannel(parameters=HCCParameters(f_tumor_initial=1)).study(4)
    assert dense["voxel"]["exclusive"]["tumor_fraction"] == 1


def test_isolated_patch_report(tmp_path: Path) -> None:
    reports.generate_reports(tmp_path, ["hcc_exclusive"])
    dest = tmp_path / "hcc_exclusive"
    trace = pd.read_csv(dest / "hcc_exclusive.csv")
    np.testing.assert_allclose(trace[list(VOXEL_PHASES)].sum(axis=1), 1)
    counts = pd.read_csv(dest / "isolated.csv")
    np.testing.assert_array_equal(counts.iloc[:, 1:].sum(axis=1), 100_000)
    assert not counts.resistant.any()
    np.testing.assert_allclose(
        counts.sensitive / 100_000,
        np.exp(-P.kd_tumor * 0.5 * counts.time_min),
        atol=0.006,
    )
    assert counts.vacant.iloc[-1] > 0
    trace["hazard_sensitive_resistance"] = 1.0
    switched = isolated_patches(trace, count=10000, seed=1)
    assert switched.resistant.iloc[1] > 9900
    assert switched.dead.iloc[-1] > 0


def test_exclusive_cli(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    directory = tmp_path / "study"
    argv = [
        "hcc_exclusive",
        str(directory),
        "--n",
        "60",
        "--parameter",
        "f_tumor_initial=1",
        "--parameter",
        "phi_ext=0.3",
        "--k-resistance-tumor",
        "1e-7",
        "--rotation-deg",
        "15",
        "30",
        "45",
        "--pressure-drop-pa",
        "0",
    ]
    monkeypatch.setattr(sys, "argv", argv)
    main()
    study = json.loads((directory / "4nM.study.json").read_text())
    assert study["voxel"]["exclusive"]["tumor_fraction"] == 1
    assert study["voxel"]["exclusive"]["rotation_deg"] == [15, 30, 45]
    assert study["fields"][0]["porosity"] == 0.3
    assert json.loads((directory / "scene.json").read_text())["mesh"]["voxel_um"] == 50
    assert study["perfusion"]["boundaries"][0]["pressure"] == 0
    inputs = {p["id"]: p["value"] for p in study["cells"]["parameters"]}
    assert inputs["k_resistance_tumor"] == 1e-7
    assert inputs["phi_ext"] == 0.3
    assert "f_tumor_initial" not in inputs
    with pytest.raises(SystemExit):
        main()


@pytest.mark.parametrize(
    "settings",
    [
        ExclusiveChannel(semiaxes_um=(0, 100, 200)),
        ExclusiveChannel(rotation_deg=(0, 0, np.inf)),
        ExclusiveChannel(seed=2**32),
        ExclusiveChannel(k_resistance_tumor=-1),
        ExclusiveChannel(step_s=123),
    ],
)
def test_invalid_exclusive_settings(settings: ExclusiveChannel) -> None:
    with pytest.raises(ValueError):
        settings.study(4)
