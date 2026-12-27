"""Conservation checks for the HCC design example, independent of the native solver."""

import json
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pytest

from voxstrata_models.identities import CompositionDefinition

EXAMPLE = Path(__file__).parents[1] / "docs/examples/hcc"


def test_geometry_seeds_only_the_lesion() -> None:
    study = json.loads((EXAMPLE / "hcc.remodeling.json").read_text())
    model = CompositionDefinition.from_json(
        (EXAMPLE / study["composition"]).read_text()
    )
    geometry = study["geometry"]
    shares = study["initialize_once"]["tissue_shares"]
    tumor = shares["cells"] * np.asarray(geometry["tumor_share_of_cells"])
    dead = tumor * geometry["dead_share_of_tumor"]
    resistant = (tumor - dead) * geometry["resistant_share_of_viable_tumor"]
    ones = np.ones_like(tumor)
    snapshot = model.evaluate(
        {
            "f_voxel_lumen": 1 - np.asarray(geometry["tissue_fraction"]),
            "f_voxel_plasma": ones * shares["plasma"],
            "f_voxel_is": ones * shares["interstitium"],
            "f_voxel_matrix": ones * shares["matrix"],
            "f_voxel_bile": ones * shares["bile"],
            "f_voxel_healthy_nonlipid": shares["cells"] - tumor,
            "f_voxel_healthy_lipid": ones
            * study["initialize_once"]["healthy_lipid_share"],
            "f_voxel_sensitive": tumor - dead - resistant,
            "f_voxel_resistant": resistant,
            "f_voxel_dead": dead,
        }
    )
    np.testing.assert_allclose(snapshot.fraction("tumor_derived"), [0, 0.5, 0])
    np.testing.assert_allclose(
        snapshot.select(response=("lenvatinib", "resistant")), [0, 0.08, 0]
    )
    np.testing.assert_allclose(
        snapshot.conditional("sensitive", "cells"), [0, 32 / 70, 0]
    )


def test_hcc_interactive_example() -> None:
    node = shutil.which("node")
    if not node:
        pytest.skip("Node required for the interactive documentation example")
    # Execute the browser's actual kernel, including its per-leaf closure checks.
    result = subprocess.run(
        [
            node,
            "-e",
            """
const {initialize,step,capacity}=require("./remodel.js");
const data=require("./hcc.remodeling.json");
const start=initialize(data);
const run=(action,n=9,flex=2,fluid=true,wall=false,free=4)=>
  step(start,action,n,flex,fluid,wall,free);
const growth=run("growth"),lipid=run("lipid");
console.log(JSON.stringify({
  growth, lipid,
  uptake:lipid.after.map(v=>capacity(v,0.5,1.5)),
  death:run("kill"),clear:run("clear"),control:run("pd",9,2,true,false,0),
  treated:run("pd"),rigid:run("growth",9,0),sealed:run("growth",9,2,false),
  wall:run("growth",9,2,true,true),infeasible:run("growth",9,2,false,true)
}));
""",
        ],
        cwd=EXAMPLE,
        check=True,
        text=True,
        capture_output=True,
    )
    cases = json.loads(result.stdout)
    assert cases["growth"]["flows"] == [2, 3]
    assert cases["growth"]["drain"] == 7
    assert cases["growth"]["growth"] == 2
    assert cases["lipid"]["flows"] == [2, 3]
    assert sum(cases["uptake"]) == pytest.approx(160 + 0.5 * 32 + 1.5 * 8)
    assert cases["death"]["after"][1] == [20, 23, 8, 19, 0, 20, 10]
    assert cases["clear"]["flows"] == [-2, -3]
    assert cases["clear"]["drain"] == -7
    assert cases["wall"]["flows"][1] == 0
    assert cases["infeasible"] is None
    assert cases["rigid"]["growth"] == 0
    assert cases["sealed"]["growth"] == pytest.approx(9)
    # Check integrated cohorts after redistribution against the source rates.
    minutes = 9 * 1440
    for name, free in (("control", 0), ("treated", 4e-6)):
        kg, kd, kc = 1.96326018235585e-6, 1.18725651895233e-4, 1.42023014236641e-5
        kill = kd * free / (4e-6 + free)
        arrest = free / (free + 1.00000000030113e-9)
        s = 32 * math.exp((kg - kill) * minutes)
        r = 8 * math.exp(kg * (1 - arrest) * minutes)
        decay = math.exp(-kc * minutes)
        d = 10 * decay + kill * (s - 32 * decay) / (kg - kill + kc)
        totals = np.sum(cases[name]["after"], axis=0)
        np.testing.assert_allclose(totals[:4], [160, s, r, d], rtol=1e-12)
