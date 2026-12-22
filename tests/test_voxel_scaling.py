"""Simulate every packaged model at different reference voxel volumes."""

from pathlib import Path

import libsbml
import numpy as np
import pytest

from voxstrata_models.common.simulation import load_model

MODELS = {
    path.stem: path
    for path in (Path(__file__).parents[1] / "src/voxstrata_models/liver").glob(
        "*/models/output/**/*.xml"
    )
}


@pytest.mark.parametrize(
    "name", [*sorted(MODELS), "droplets_iri_liver", "droplets_spt_liver"]
)
def test_voxel_scaling(name: str, composed_models: dict[str, Path]) -> None:
    """Changing size scales amounts and rates but preserves composition over time."""
    path = MODELS[name] if name in MODELS else composed_models[name]
    document = libsbml.readSBMLFromFile(str(path))
    model = document.getModel()
    voxel = model.getCompartment("Vvoxel")
    assert voxel.getConstant() and voxel.getUnits() == "litre"
    reference = voxel.getSize()
    extensive = [
        c.getId() for c in model.getListOfCompartments() if c.getUnits() == "litre"
    ]
    extensive.extend(r.getId() for r in model.getListOfReactions())
    intensive = []
    inputs = {}
    for p in model.getListOfParameters():
        key = p.getId()
        if p.getUnits() in {"l_per_min", "mmole_per_min", "litre"}:
            if key.endswith("_ref"):
                inputs[key] = 0.001
            else:
                extensive.append(key)
        elif key.startswith("f_") or key == "necrosis":
            intensive.append(key)
    for species in model.getListOfSpecies():
        sid = species.getId()
        if species.getSubstanceUnits() == "dimensionless":
            intensive.append(sid)
        else:
            extensive.append(sid)
            intensive.append(f"[{sid}]")
        if sid == "S_ext":
            inputs["[S_ext]"] = 0.1

    cell = load_model(path, absolute_tolerance=1e-22, relative_tolerance=1e-11)
    columns = intensive + extensive
    cell.reset(inputs)
    baseline = cell.simulate(0, 0.01, 2, columns)
    tissue = "Vcell" if "Vcell" in extensive else "Vli"
    np.testing.assert_allclose(baseline["Vext"] + baseline[tissue], reference)
    np.testing.assert_allclose(baseline["f_voxel_ext"], baseline["Vext"] / reference)
    np.testing.assert_allclose(baseline["f_voxel_tissue"], baseline["Vli"] / reference)
    for factor in (2, 10):
        cell.reset({**inputs, "Vvoxel": factor * reference})
        resized = cell.simulate(0, 0.01, 2, columns)
        for key in columns:
            scale = factor if key in extensive else 1
            np.testing.assert_allclose(
                resized[key], scale * baseline[key], rtol=1e-6, atol=1e-16, err_msg=key
            )


def test_reference_flux_and_absolute_override() -> None:
    """Apply reference fluxes before initialization and absolute changes afterwards."""
    cell = load_model(MODELS["spt_liver_perfusion"])
    inputs = {"k_inflow_S_ref": 0.02, "Vvoxel": 2 * cell.value("Vvoxel")}
    cell.reset(inputs)
    assert cell.value("k_inflow_S") == pytest.approx(0.04)
    cell.reset({"k_inflow_S": 0.03, **inputs})
    assert cell.value("k_inflow_S") == pytest.approx(0.03)


def test_voxel_size_is_an_initialization_input() -> None:
    """Reject invalid or live geometry changes without altering existing state."""
    cell = load_model(MODELS["iri_liver"])
    size = cell.value("Vvoxel")
    for value in (0, -1, float("inf"), float("nan")):
        with pytest.raises(ValueError, match="Vvoxel"):
            cell.reset({"Vvoxel": value})
    with pytest.raises(ValueError, match="reset"):
        cell.set_values({"Vvoxel": 2 * size})
    assert cell.value("Vvoxel") == size


def test_phase_fraction_and_concentration_follow_initialization_order() -> None:
    """Apply a concentration to the resized plasma volume, regardless of key order."""
    cell = load_model(MODELS["spt_liver"])
    fraction = cell.value("f_voxel_ext")
    cell.reset({"[S_ext]": 0.1, "Vvoxel": 2e-9})
    assert cell.value("Vext") == pytest.approx(2e-9 * fraction, abs=1e-22)
    assert cell.value("S_ext") == pytest.approx(2e-10 * fraction, abs=1e-22)
