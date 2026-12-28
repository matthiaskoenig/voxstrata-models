"""Model validity, tissue mapping and native compatibility remain separate."""

import sys
from dataclasses import replace
from pathlib import Path

import pytest

from voxstrata_models.compose.format import Composition, Field
from voxstrata_models.compose.runner import Simulator
from voxstrata_models.compose.service import Service
from voxstrata_models.compose.studies import Geometry, example, injury_example


def _report(service: Service, model: Composition) -> dict:
    response = service.composition_build(
        {"composition": model.to_json(), "readiness": True}
    )
    assert "flat" in response, response["messages"]
    return response["readiness"]


@pytest.mark.parametrize("grid", list(Geometry))
def test_ready_requires_study_and_simulator(tmp_path: Path, grid: Geometry) -> None:
    service = Service(tmp_path)
    board = replace(
        injury_example(grid),
        domain_library=grid.library_id,
    )
    report = _report(service, board)
    assert not report["sbml"] and not report["tissue"]
    assert report["grids"][grid] is None
    other = Geometry.TREES if grid == Geometry.CHANNEL else Geometry.CHANNEL
    assert "cannot run" in report["grids"][other]
    fields = [
        {"id": "S", "phase": "plasma", "species": "S_ext"},
        {"id": "P", "phase": "plasma", "species": "P_ext"},
    ]
    if grid == Geometry.TREES:
        fields.append({"id": "tracer", "phase": "bile"})
    assert report["transport"] == {grid: fields}
    assert report["available"] == []
    # Readiness must not launch anything, create a run or write a study.
    service.simulator = Simulator(Path(sys.executable), tmp_path, tmp_path / "runs")
    assert _report(service, board)["available"] == ["lobulus", "channel"]
    (tmp_path / "graphs").mkdir()
    for tag in "APVB":
        (tmp_path / "graphs" / f"{tag}.arrow").touch()
    assert _report(service, board)["available"] == list(Geometry)
    assert list(tmp_path.iterdir()) == [tmp_path / "graphs"]


def test_incomplete_mapping_preserves_valid_sbml(tmp_path: Path) -> None:
    service = Service(tmp_path)
    model = example(Geometry.CHANNEL)
    for board, reason in [
        (replace(model, mapping={"Vcell": "hepatocyte"}), "Vplasma"),
        (replace(model, domains={}), "Enable a tissue domain"),
        (replace(model, domains={"parenchyma": ()}), "Assign at least one phase"),
        (replace(model, domains={"parenchyma": ("plasma",)}), "hepatocyte"),
        (replace(model, fields=(Field("orphan", ()),)), "orphan"),
    ]:
        report = _report(service, board)
        assert report["sbml"] is None
        assert reason in report["tissue"]
        assert report["grids"] is None


def test_valid_tissue_can_be_incompatible_with_study(tmp_path: Path) -> None:
    service = Service(tmp_path)
    model = replace(example(Geometry.TREES), domain_library="Liver_10")
    report = _report(service, model)
    assert not report["sbml"] and not report["tissue"]
    assert "Liver_10" in report["grids"]["trees"]
    report = _report(service, replace(example(Geometry.CHANNEL), voxel_volume=1e-8))
    assert "Vvoxel" in report["grids"]["channel"]
    assert "readiness" not in service.composition_build(
        {"composition": model.to_json()}
    )
