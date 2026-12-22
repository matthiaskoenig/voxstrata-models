"""Matching of compartments with phases, the liver template and subdivided volumes."""

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest

from voxstrata_models.compose.build import build, phase_values
from voxstrata_models.compose.format import Composition, CompositionError
from voxstrata_models.compose.matching import parts, suggest_mapping
from voxstrata_models.compose.service import Service
from voxstrata_models.phases import TEMPLATES, PhaseKey, match_phase_keys

SCHEMA = json.loads(
    (
        Path(__file__).parents[2]
        / "src"
        / "voxstrata_models"
        / "data"
        / "model_composition.schema.json"
    ).read_text(encoding="utf-8")
)
LIVER: list[dict[str, Any]] = [
    {"id": p.id, "phase_key": p.phase_key, "name": p.name, "value": p.value}
    for p in TEMPLATES["liver"].phases
]


def composition(**data: object) -> Composition:
    """Get a composition of the library, valid for the schema."""
    document = {"schema": "voxstrata.model-composition/1", "id": "liver"} | data
    jsonschema.validate(document, SCHEMA)
    return Composition.from_json(document)


def best(name: str, *annotations: str) -> PhaseKey:
    """Get the phase key a compartment matches best."""
    scores = match_phase_keys(name, annotations)
    return max(scores, key=lambda key: scores[key])


def test_compartments_match_by_name_and_annotation() -> None:
    """An ontology term counts more than a word, a broader term the least."""
    assert best("plasma", "https://identifiers.org/UBERON:0001969") == PhaseKey.PLASMA
    assert best("blood", "https://identifiers.org/FMA:9670") == PhaseKey.BLOOD
    assert best("liver", "https://identifiers.org/UBERON:0002107") == (
        PhaseKey.HEPATOCYTE
    )
    assert best("bile") == PhaseKey.BILE
    assert best("liver fat volume", "uberon/UBERON:0002107") == PhaseKey.LIPID
    assert best("hepatocytes without lipid", "cl/CL:0000182") == PhaseKey.HEPATOCYTE
    assert match_phase_keys("placeholder") == {}


def test_the_liver_template_is_the_typical_liver() -> None:
    """The template has the plasma, the hepatocytes and the bile, which fill the voxel."""
    template = TEMPLATES["liver"]
    assert [p.phase_key for p in template.phases] == ["plasma", "hepatocyte", "bile"]
    assert sum(p.value for p in template.phases) == pytest.approx(1.0)


def test_a_pbpk_liver_maps_onto_the_liver_template() -> None:
    """The blood of a PBPK liver is the plasma of the voxel when there is no blood."""
    draft = composition(
        instances=[{"id": "icg", "model": "pkdb.icg_liver"}], phases=LIVER
    )
    built = build(draft)
    known = {p["id"]: p for p in LIVER}
    suggested = suggest_mapping(draft, built.flat.getModel(), known)
    assert suggested["Vext"] == "plasma"
    assert suggested["Vli"] == "hepatocyte"
    assert suggested["Vbi"] == "bile"

    mapped = composition(
        instances=[{"id": "icg", "model": "pkdb.icg_liver"}],
        phases=LIVER,
        mapping={k: v for k, v in suggested.items() if k in ("Vext", "Vli", "Vbi")},
    )
    model = build(mapped).flat.getModel()
    assert suggest_mapping(mapped, model, known).keys().isdisjoint(mapped.mapping)
    # the fractions of the template are the sizes of the compartments
    assert model.getCompartment("Vext").getSize() == pytest.approx(0.21)
    assert model.getCompartment("Vli").getSize() == pytest.approx(0.78)
    assert model.getCompartment("Vbi").getSize() == pytest.approx(0.01)
    assert model.getCompartment("Vvoxel").getSize() == pytest.approx(1.0)


def test_the_liver_volume_is_subdivided_into_cell_and_fat() -> None:
    """`Vli` of a fat model is mapped onto its parts, which carry the phases."""
    phases = [*LIVER, {"id": "lipid", "phase_key": "lipid", "part_of": "hepatocyte"}]
    draft = composition(
        instances=[{"id": "fat", "model": "fat.fat_liver"}], phases=phases
    )
    model = build(draft).flat.getModel()
    # without a lipid phase the lipid is not suggested for the hepatocytes
    liver = suggest_mapping(
        composition(instances=[{"id": "fat", "model": "fat.fat_liver"}], phases=LIVER),
        model,
        {p["id"]: p for p in LIVER},
    )
    assert "Vfat" not in liver
    assert liver["Vcell"] == "hepatocyte"
    assert parts(model, "Vli") == ("Vcell", "Vfat")
    suggested = suggest_mapping(draft, model, {p["id"]: p for p in phases})
    assert suggested["Vli"] == ["Vcell", "Vfat"]
    assert suggested["Vcell"] == "hepatocyte"
    assert suggested["Vfat"] == "lipid"
    assert suggested["Vext"] == "plasma"

    mapped = composition(
        instances=[{"id": "fat", "model": "fat.fat_liver"}],
        phases=phases,
        mapping={k: v for k, v in suggested.items() if k.startswith("V")},
    )
    built = build(mapped)
    assert "unmapped" not in [m.code for m in built.errors]
    assert Composition.from_json(mapped.to_json()).mapping["Vli"] == ("Vcell", "Vfat")
    assert built.flat.getModel().getCompartment("Vcell").getSize() == pytest.approx(
        0.78
    )


def test_a_part_takes_its_volume_from_its_phase() -> None:
    """Lipid with a value is removed from the hepatocytes."""
    phases = [
        *LIVER,
        {"id": "lipid", "phase_key": "lipid", "part_of": "hepatocyte", "value": 0.08},
    ]
    values = phase_values(composition(instances=[], phases=phases))
    assert values["hepatocyte"] == pytest.approx(0.70)
    assert values["lipid"] == pytest.approx(0.08)
    assert sum(values.values()) == pytest.approx(1.0)

    # the constant fat of acetaminophen is sized, the cell is what is left
    mapped = composition(
        instances=[{"id": "apap", "model": "acetaminophen.apap_liver_minimal_11"}],
        phases=phases,
        mapping={
            "Vext": "plasma",
            "Vcell": "hepatocyte",
            "Vfat": "lipid",
            "Vli": ["Vcell", "Vfat"],
        },
    )
    built = build(mapped)
    model = built.flat.getModel()
    assert model.getCompartment("Vcell").getSize() == pytest.approx(0.70)
    assert model.getCompartment("Vfat").getSize() == pytest.approx(0.08)


@pytest.mark.parametrize(
    ("phases", "mapping", "code"),
    [
        (
            [{"id": "a", "phase_key": "lipid", "part_of": "nowhere"}],
            {"Vext": None, "Vli": None, "Vbi": None},
            "unknown-phase",
        ),
        (LIVER, {"Vext": None, "Vli": ["Vnone", "Vext"], "Vbi": None}, "unknown-part"),
        (
            [
                {"id": "a", "phase_key": "hepatocyte", "value": 0.1},
                {"id": "b", "phase_key": "lipid", "part_of": "a", "value": 0.2},
            ],
            {"Vext": None, "Vli": "a", "Vbi": None},
            "phase-value",
        ),
    ],
)
def test_invalid_phases_and_parts(
    phases: list[dict[str, Any]], mapping: dict[str, Any], code: str
) -> None:
    """A part of an unknown phase, an unknown part and too large parts are errors."""
    built = build(
        composition(
            instances=[{"id": "caffeine", "model": "pkdb.caffeine_liver"}],
            phases=phases,
            mapping=mapping,
        )
    )
    assert code in [m.code for m in built.errors]


def test_a_value_is_a_fraction() -> None:
    """The value of a phase is between 0 and 1."""
    with pytest.raises(CompositionError):
        Composition.from_json(
            {
                "schema": "voxstrata.model-composition/1",
                "id": "a",
                "instances": [],
                "phases": [{"id": "p", "phase_key": "plasma", "value": 1.5}],
            }
        )


def test_the_service_gives_templates_and_suggestions(tmp_path: Path) -> None:
    """The editor gets the templates and, with a build, the suggested mapping."""
    service = Service(tmp_path)
    templates = service.phases_templates({})
    assert [t["id"] for t in templates] == ["liver"]
    assert templates[0]["phases"][0]["value"] == pytest.approx(0.21)
    built = service.composition_build(
        {
            "composition": {
                "schema": "voxstrata.model-composition/1",
                "id": "liver",
                "instances": [{"id": "icg", "model": "pkdb.icg_liver"}],
                "phases": LIVER,
            }
        }
    )
    assert built["suggestions"]["Vbi"] == "bile"
    assert built["phases"][0]["value"] == pytest.approx(0.21)
