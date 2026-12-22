"""Fixed blood, interstitial replacement and paired vascular inputs."""

import json
from pathlib import Path

import libsbml
import numpy as np
import pytest

from voxstrata_models.common.simulation import load_model
from voxstrata_models.identities import CompositionDefinition
from voxstrata_models.liver.hcc_exclusive import STATES
from voxstrata_models.liver.hcc_vascular import (
    COMPOSITION_PATH,
    MODEL_PATH,
    VOXEL_PHASES,
)
from voxstrata_models.studies.hcc_vascular import VascularStudy, generate


@pytest.mark.parametrize("volume, tissue", [(1e-9, 1.0), (1e-6, 0.6)])
def test_fixed_blood_across_identities(volume: float, tissue: float) -> None:
    document = libsbml.readSBMLFromFile(str(MODEL_PATH))
    model = document.getModel()
    assert model.getSpecies("lvn_ext").getCompartment() == "Vblood"
    definition = CompositionDefinition.from_json(COMPOSITION_PATH.read_text())
    definition.validate_sbml(model)
    cell = load_model(MODEL_PATH)
    for code, state in enumerate(STATES):
        cell.reset(
            {
                "Vvoxel": volume,
                "tissue_fraction": tissue,
                "phi_ext": 0.3,
                "state_code": code,
                "[lvn_ext]": 4e-6,
            }
        )
        trace = cell.simulate(
            0,
            60,
            2,
            [
                *VOXEL_PHASES,
                "Vblood",
                "Vli",
                "Vinterstitial",
                "[lvn_ext]",
                "I_lvn",
            ],
        )
        composition = definition.evaluate(trace.to_dict("list"))
        np.testing.assert_allclose(trace["Vblood"], 0.3 * tissue * volume)
        np.testing.assert_allclose(trace["Vli"], 0.7 * tissue * volume)
        np.testing.assert_allclose(trace["[lvn_ext]"], 4e-6)
        np.testing.assert_allclose(trace["I_lvn"], 0.5)
        np.testing.assert_allclose(trace[f"f_voxel_{state}"], 0.7 * tissue)
        np.testing.assert_allclose(composition.fraction("porous_blood"), 0.3 * tissue)
        np.testing.assert_allclose(
            composition.fraction("vessel_lumen"), 1 - tissue, atol=1e-15
        )
        vacant = (state == "vacant") * 0.7 * tissue
        np.testing.assert_allclose(composition.fraction("replacement_fluid"), vacant)
        np.testing.assert_allclose(trace["Vinterstitial"], vacant * volume)


def test_paired_tree_studies(tmp_path: Path) -> None:
    graphs = tmp_path / "trees" / "graphs"
    graphs.mkdir(parents=True)
    for tree in "APV":
        (graphs / f"{tree}.arrow").write_text(tree)
    directory = tmp_path / "inputs"
    generate(directory, graphs.parent, VascularStudy())
    with pytest.raises(FileExistsError):
        generate(directory, graphs.parent, VascularStudy())
    mesh = json.loads((directory / "scene.json").read_text())["mesh"]
    assert mesh["terminals"] == "trees"
    assert mesh["voxel_um"] == 1000
    assert (directory / mesh["path"] / "graphs/A.arrow").read_text() == "A"
    assert (directory / MODEL_PATH.name).read_bytes() == MODEL_PATH.read_bytes()
    studies = []
    for dose in (0, 4):
        study = json.loads((directory / f"{dose}nM.study.json").read_text())
        (field,) = study["fields"]
        assert field.pop("boundaries") == [
            {"tag": tag, "dirichlet": dose * 1e-6} for tag in ("A_root", "P_root")
        ]
        studies.append(study)
    assert studies[0] == studies[1]
    study = studies[0]
    cells = study["cells"]
    assert cells["volumes"] == {"blood": "Vblood", "cells": "Vli", "voxel": "Vvoxel"}
    parameters = {p["id"]: p["value"] for p in cells["parameters"]}
    assert "state_code" not in parameters
    assert parameters["phi_ext"] == study["fields"][0]["porosity"] == 0.2
    assert set(study["voxel"]) == {"exclusive", "precision", "curve_dt"}
    exclusive = study["voxel"]["exclusive"]
    assert exclusive["coupling"] == "fixed_vascular"
    assert exclusive["tumor_fraction"] == 1
    assert exclusive["step_s"] == cells["split_step"] == 3600
    assert study["time"]["outputs"][:4] == [0, 3600, 21600, 86400]
    assert all(t % exclusive["step_s"] == 0 for t in study["time"]["outputs"])
    loading = json.loads((directory / "4nM-loading.study.json").read_text())
    assert loading == VascularStudy().loading_study()


def test_loading_changes_only_the_clock() -> None:
    settings = VascularStudy(seed=13, days=7, step_s=1800)
    chronic = settings.study(4)
    loading = settings.loading_study()
    assert settings.study(4) == chronic
    assert chronic["time"]["end"] == 7 * 86400
    assert chronic["time"]["dt"] == 900
    assert chronic["voxel"]["exclusive"]["step_s"] == 1800
    assert loading["time"] == {
        "end": 300,
        "dt": 0.25,
        "adaptive": False,
        "outputs": [0, 0.5, 1, 2, 5, 10, 30, 60, 120, 300],
    }
    step = loading["voxel"]["exclusive"]["step_s"]
    assert step == loading["cells"]["split_step"] == loading["voxel"]["curve_dt"] == 0.5
    assert all(t % step == 0 for t in loading["time"]["outputs"])
    chronic["time"] = loading["time"]
    chronic["voxel"]["exclusive"]["step_s"] = step
    chronic["voxel"]["curve_dt"] = step
    chronic["cells"]["split_step"] = step
    assert loading == chronic
