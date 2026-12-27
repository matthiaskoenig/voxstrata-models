"""Standalone voxel export for native and imported liver models."""

from pathlib import Path

import numpy as np
import pytest

from voxstrata_models.common.document import real
from voxstrata_models.common.simulation import load_model, load_sbml
from voxstrata_models.compose import LIBRARY, Composition, CompositionError, Kind, build
from voxstrata_models.compose.__main__ import main
from voxstrata_models.compose.build import volumes
from voxstrata_models.compose.inventory import model_inventory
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
    for sid in volumes(built.flat):
        if built.flat.element(sid, by="initial_assignment") is not None:
            size = real(built.flat, sid, "size")
            if size is not None:
                assert cell.value(sid) == pytest.approx(size, rel=1e-12, abs=0), sid
    # Lipid has its own phase and does not change the hepatocyte fraction.
    assert cell.value("f_voxel_tissue") == pytest.approx(FRACTIONS["hepatocyte"])
    if {"Vcell", "Vtissue"} <= built.composition.mapping.keys():
        assert built.composition.mapping["Vtissue"] == ("Vcell", "Vinterstitial")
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


@pytest.mark.parametrize("model", MODELS)
def test_all_reaction_rates_scale_with_voxel_volume(model: str) -> None:
    """Every total flux must scale linearly at the same local concentrations."""
    flat = build_voxel(model).flat
    inventory = model_inventory(flat)
    reactions = [r["id"] for r in inventory["reactions"]]
    assert reactions
    cell = load_sbml(flat.to_xml(), absolute_tolerance=1e-22)

    # Unequal concentrations exercise both sides of reversible transport. A start
    # an initial assignment calculates is replaced, a rule is not.
    inputs = {
        f"[{s['id']}]": 0.001 * (i + 1)
        for i, s in enumerate(inventory["species"])
        if s.get("calculated") in (None, "initial_assignment")
        and s["units"] != "dimensionless"
    }
    # Exercise normally inactive exchange, injury and genotype-dependent
    # reactions too. Set reference inputs, never the resized absolute flux.
    for p in inventory["parameters"]:
        sid = p["id"]
        if p["value"] == 0 and (
            (p["role"] == "input" and sid.endswith(("_ref", "_Vmax")))
            or sid in {"necrosis", "f_tpm", "g_cyp3a5"}
        ):
            inputs[sid] = 0.1

    cell.reset({"Vvoxel": 1.0, **inputs})
    baseline = cell.values(reactions)
    for sid, rate in zip(reactions, baseline, strict=True):
        assert np.isfinite(rate) and rate != 0, f"Inactive or invalid test rate: {sid}"
    for volume in (1e-9, 3e-9):
        cell.reset({"Vvoxel": volume, **inputs})
        assert cell.value("Vvoxel") == volume
        for sid, initial, resized in zip(
            reactions, baseline, cell.values(reactions), strict=True
        ):
            assert resized == pytest.approx(initial * volume, rel=1e-9, abs=0), sid


@pytest.mark.parametrize("keep", ["fat", "drug"])
def test_shared_cell_and_plasma_in_a_mixed_liver(keep: str) -> None:
    """A shared cell volume contributes once, including with a merged drug pool."""
    data = build_voxel("fat.droplets_liver").composition.to_json()
    data["instances"] = [
        {"id": "fat", "model": "fat.droplets_liver"},
        {"id": "drug", "model": "pkdb.apixaban_liver", "prefix": "drug"},
    ]
    data["joins"] = [
        {"id": sid, "members": [f"fat.{sid}", f"drug.{sid}"], "keep": keep}
        for sid in ("Vplasma", "Vcell")
    ]
    data["mapping"].update(
        {
            "drug__Vinterstitial": "interstitial_fluid",
            "drug__Vtissue": ["Vcell", "drug__Vinterstitial"],
            "drug__Vbile": "bile",
        }
    )
    built = build(Composition.from_json(data))
    assert not built.messages
    cell = load_sbml(built.flat.to_xml())
    assert cell.value("f_voxel_ext") == pytest.approx(FRACTIONS["plasma"])
    assert cell.value("f_voxel_tissue") == pytest.approx(FRACTIONS["hepatocyte"])
    assert cell.value("drug__Vtissue") == pytest.approx(
        cell.value("Vcell") + cell.value("drug__Vinterstitial")
    )


def test_voxel_volume_survives_composition_round_trip() -> None:
    """An exported composition rebuilds at its chosen size without a second scale."""
    original = build_voxel("pkdb.glucose_liver", volume=2e-9)
    data = original.composition.to_json()
    assert data["Vvoxel"] == 2e-9
    data["joins"] = [{"id": "kinase_capacity", "members": ["cell.GK_Vmax"]}]
    rebuilt = build(Composition.from_json(data))
    cell = load_sbml(rebuilt.flat.to_xml())
    assert cell.value("Vvoxel") == 2e-9
    assert cell.value("Vcell") == pytest.approx(
        FRACTIONS["hepatocyte"] * 2e-9, rel=1e-12, abs=0
    )
    # the cytosol and the mitochondria fill the cells
    assert cell.value("Vcyto") + cell.value("Vmito") == pytest.approx(
        cell.value("Vcell"), rel=1e-12, abs=0
    )
    # This capacity is already multiplied by the cytosolic volume ratio.
    assert cell.value("kinase_capacity") == real(original.flat, "GK_Vmax", "value")
    rate = cell.value("GK")
    assert rate != 0
    cell.reset({"Vvoxel": 4e-9})
    assert cell.value("GK") == pytest.approx(2 * rate, rel=1e-12, abs=0)


@pytest.mark.parametrize(
    "value", [0, -1, True, None, "1e-9", float("inf"), float("nan")]
)
def test_composition_rejects_bad_voxel_volume(value: object) -> None:
    with pytest.raises(CompositionError, match="Vvoxel"):
        Composition.from_json(
            {
                "schema": "voxstrata.model-composition/1",
                "id": "sample",
                "instances": [],
                "Vvoxel": value,
            }
        )


@pytest.mark.parametrize("model", MODELS)
def test_all_library_annotations_have_display_names(model: str) -> None:
    """The shipped vocabulary can be read offline, including PBPKO and SBO."""
    inventory = model_inventory(build_voxel(model).flat)
    for section in ("compartments", "parameters", "species", "reactions"):
        for item in inventory[section]:
            if item.get("sbo"):
                assert item.get("sbo_title"), item["sbo"]
            for annotation in item.get("annotations", []):
                assert annotation.get("title"), annotation["resource"]
