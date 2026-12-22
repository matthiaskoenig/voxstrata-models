"""Kinetics and mass balance of the three-phase gadoxetate liver model."""

import libsbml
import numpy as np
import pytest

from voxstrata_models.common.simulation import load_model
from voxstrata_models.liver.gdeobdtpa import MODEL_PATH
from voxstrata_models.liver.gdeobdtpa.simulations.pulse import run_pulse

AMOUNTS = ["ged_ext", "ged", "ged_bi"]
CONCENTRATIONS = ["[ged_ext]", "[ged]", "[ged_bi]"]


def test_voxel_phases() -> None:
    """Only the three storage phases remain, with no gut drain or perfusion."""
    doc = libsbml.readSBMLFromFile(str(MODEL_PATH))
    model = doc.getModel()
    assert model.getId() == "gdeobdtpa_liver"
    assert not doc.isPackageEnabled("comp")
    assert not doc.isPackageEnabled("distrib")
    assert {c.getId() for c in model.getListOfCompartments()} == {
        "Vvoxel",
        "Vext",
        "Vli",
        "Vbi",
    }
    assert model.getCompartment("Vvoxel").getSize() == pytest.approx(
        sum(model.getCompartment(sid).getSize() for sid in ("Vext", "Vli", "Vbi"))
    )
    assert {s.getId(): s.getCompartment() for s in model.getListOfSpecies()} == {
        "ged_ext": "Vext",
        "ged": "Vli",
        "ged_bi": "Vbi",
    }
    assert {r.getId() for r in model.getListOfReactions()} == {
        "GEDIM_OATP1B1",
        "GEDIM_OATP1B3",
        "GEDEX2PL",
        "GEDEX",
    }


def test_source_fluxes() -> None:
    """Independent reference from the standalone liver SBML, mmol/min."""
    model = load_model(MODEL_PATH)
    model.set_values({"[ged_ext]": 0.2, "[ged]": 0.5})
    free = 0.9 * 0.2
    uptake = 0.601991717446819
    ratio = 0.57 * 7.43 / 6.32
    assert model.value("GEDIM_OATP1B1") == pytest.approx(
        1.5 * uptake * free / (free + 1.17)
    )
    assert model.value("GEDIM_OATP1B3") == pytest.approx(
        1.5 * uptake * ratio * free / (free + 0.532)
    )
    assert model.value("GEDEX2PL") == pytest.approx(
        1.5 * 0.219859764067861 * 0.5 / (0.5 + 1.8)
    )
    assert model.value("GEDEX") == pytest.approx(
        1.5 * 0.0174707387272233 * 0.5 / (0.5 + 1.0)
    )


def test_closed_pulse() -> None:
    """MRP2 accumulates intact gadoxetate in bile throughout the pulse."""
    data = run_pulse()
    assert (data[AMOUNTS] >= 0).all().all()
    assert data["ged_ext"].iloc[-1] < data["ged_ext"].iloc[0]
    assert data["ged"].max() > 0
    assert (np.diff(data["ged_bi"]) > 0).all()
    np.testing.assert_allclose(data[AMOUNTS].sum(axis=1), 0.15, rtol=1e-8)


def test_transport_blockade() -> None:
    """Uptake and canalicular secretion can be switched off independently."""
    blocked = run_pulse({"f_OATP1B1": 0, "f_OATP1B3": 0})
    np.testing.assert_allclose(blocked["[ged_ext]"], 0.1)
    assert (blocked[["ged", "ged_bi"]] == 0).all().all()

    retained = run_pulse({"f_MRP2": 0})
    assert retained["ged"].iloc[-1] > 0
    assert (retained["ged_bi"] == 0).all()


def test_voxel_volumes() -> None:
    """Uniform scaling preserves concentrations. Only Vbi dilutes secreted drug."""
    volumes = {"Vext": 0.3, "Vli": 0.65, "Vbi": 0.05}
    data = run_pulse(volumes)
    assert data["[ged_ext]"].iloc[0] == pytest.approx(0.1)
    np.testing.assert_allclose(data[AMOUNTS].sum(axis=1), 0.03, rtol=1e-8)
    scaled = run_pulse({key: value * 0.1 for key, value in volumes.items()})
    np.testing.assert_allclose(scaled[CONCENTRATIONS], data[CONCENTRATIONS], rtol=1e-5)
    diluted = run_pulse({**volumes, "Vbi": 0.1})
    np.testing.assert_allclose(diluted[AMOUNTS], data[AMOUNTS], rtol=1e-5)
    np.testing.assert_allclose(diluted["[ged_bi]"] * 2, data["[ged_bi]"], rtol=1e-5)
