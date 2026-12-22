"""Standalone voxel export for native and imported liver models."""

from pathlib import Path

import numpy as np
import pytest

from voxstrata_models.common.document import real
from voxstrata_models.common.simulation import load_model, load_sbml
from voxstrata_models.compose import LIBRARY, CompositionError, Kind
from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.build import volumes
from voxstrata_models.compose.library import instance_document
from voxstrata_models.liver.adaptation import build_voxel
from voxstrata_models.phases import TEMPLATES
from voxstrata_models.pkdb import importer

MODELS = sorted(key for key, entry in LIBRARY.items() if entry.kind == Kind.METABOLISM)
FRACTIONS = {p.id: p.value for p in TEMPLATES["liver"].phases}


def test_library_sources() -> None:
    """Each imported liver has one source. Only three families use local factories."""
    assert (
        Path(__file__).parents[1] / "src" / "voxstrata_models" / "liver" / "pbpkpd"
    ) == importer.MODELS
    assert {key for key in MODELS if not key.startswith("pkdb.")} == {
        "fat.fat_liver",
        "fat.droplets_liver",
        "iri.iri_liver",
        "spt.spt_liver",
    }
    for drug in ("acetaminophen", "icg", "gdeobdtpa"):
        sid = f"{drug}_liver"
        assert LIBRARY[f"pkdb.{sid}"].target == importer.MODELS / f"{sid}.xml"


@pytest.mark.parametrize("model", MODELS)
def test_voxel_geometry(model: str) -> None:
    """Every metabolism entry exports without changing its reusable definition."""
    entry = LIBRARY[model]
    original = instance_document(entry).to_xml()
    built = build_voxel(model, volume=1e-9)
    assert not built.messages
    assert set(built.composition.mapping) == set(volumes(built.flat))
    assert instance_document(entry).to_xml() == original
    assert real(built.flat, "Vvoxel", "size") == 1e-9
    cell = load_sbml(built.flat.to_xml(), absolute_tolerance=1e-22)
    assert cell.value("f_voxel_ext") == pytest.approx(FRACTIONS["plasma"])
    extra = cell.value("Vfat") / 1e-9 if "Vfat" in built.composition.mapping else 0
    assert cell.value("f_voxel_tissue") == pytest.approx(
        FRACTIONS["hepatocyte"] + extra
    )
    if "Vbile" in built.composition.mapping:
        assert cell.value("f_voxel_bile") == pytest.approx(FRACTIONS["bile"])


@pytest.mark.parametrize(
    ("model", "external", "internal"),
    [
        ("pkdb.acetaminophen_liver", "Cpl_apap", "Cti_apap"),
        ("pkdb.icg_liver", "Cpl_icg", "Cic_icg"),
        ("pkdb.gdeobdtpa_liver", "Cpl_ged", "Cic_ged"),
        ("fat.droplets_liver", "ffa_ext", "ffa"),
        ("fat.fat_liver", "ffa_ext", "ffa"),
        ("iri.iri_liver", "o2_ext", "o2"),
        ("spt.spt_liver", "S_ext", "S"),
    ],
)
def test_voxel_export_scales_inputs(
    model: str, external: str, internal: str, tmp_path: Path
) -> None:
    """A plasma pulse has the same concentration course at two physical sizes."""
    assert main(["voxel", model, "--volume", "1e-9", "-o", str(tmp_path)]) == 0
    path = tmp_path / f"{model.split('.')[1]}_voxel.xml"
    cell = load_model(path, absolute_tolerance=1e-22, relative_tolerance=1e-11)
    assert cell.value("Vvoxel") == 1e-9
    runs = []
    for volume in (1e-9, 8e-9):
        cell.reset({f"[{external}]": 0.1, "Vvoxel": volume})
        assert cell.value(external) == pytest.approx(
            0.1 * FRACTIONS["plasma"] * volume, abs=1e-20
        )
        runs.append(
            cell.simulate(0, 0.1, 4, [f"[{external}]", f"[{internal}]"]).to_numpy()
        )
    assert np.isfinite(runs).all()
    assert np.any(runs[0][0] != runs[0][-1])
    np.testing.assert_allclose(runs[0], runs[1], rtol=1e-6, atol=1e-9)


@pytest.mark.parametrize("volume", [0.0, -1.0, float("inf"), float("nan")])
def test_bad_volume(volume: float) -> None:
    with pytest.raises(CompositionError, match="volume"):
        build_voxel("iri.iri_liver", volume=volume)


@pytest.mark.parametrize("model", ["blocks.decay", "fat.beta_oxidation_atp", "missing"])
def test_voxel_needs_a_standalone_model(model: str) -> None:
    with pytest.raises(CompositionError, match="metabolism"):
        build_voxel(model)
