"""Matching of compartments with phases, the liver template and subdivided volumes."""

import json
from pathlib import Path
from typing import Any

import jsonschema
import pytest
from sbmlutils.factory import Compartment, Model

from voxstrata_models.common import templates
from voxstrata_models.common.document import real
from voxstrata_models.compose import Kind, LibraryModel
from voxstrata_models.compose.build import build, phase_values
from voxstrata_models.compose.format import Composition, CompositionError
from voxstrata_models.compose.inventory import model_inventory
from voxstrata_models.compose.matching import default_mapping, parts, suggest_mapping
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


#: the volumes of the liver of caffeine, a liver of the PBPK library without cells:
#: plasma, merged tissue and the capacities of the blood of its substances
CAFFEINE: dict[str, Any] = {
    "Vplasma": None,
    "Vtissue": None,
    "Vplasma_caf": None,
    "Vplasma_px": None,
}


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
    """The template has the fluids and the hepatocytes of the parenchyma, with a source.

    The rest of the voxel are the cells which are no hepatocytes, without a phase.
    """
    template = TEMPLATES["liver"]
    assert [p.phase_key for p in template.phases] == [
        "plasma",
        "erythrocyte",
        "interstitial_fluid",
        "hepatocyte",
        "bile",
    ]
    assert sum(p.value for p in template.phases) == pytest.approx(0.939)
    assert "Blouin" in template.reference


def test_membranes_keep_their_area_and_follow_the_flat_pools() -> None:
    """The membrane annotation survives prefixing and is never a phase volume."""
    draft = composition(
        instances=[{"id": "icg", "model": "pkdb.icg_liver", "prefix": "drug"}],
        phases=LIVER,
    )
    flat = build(draft).flat
    catalog = {p["id"]: p for p in LIVER}
    mapping = default_mapping(draft, flat, catalog)
    info = {c["id"]: c for c in model_inventory(flat)["compartments"]}
    assert info["drug__Vbile"]["phase_key"] == mapping["drug__Vbile"] == "bile"
    assert info["drug__Vbaso"]["membrane"] == "basolateral"
    assert info["drug__Vbaso"]["adjacent"] == ["drug__Vcell", "drug__Vinterstitial"]
    assert info["drug__Vapical"]["membrane"] == "apical"
    assert info["drug__Vapical"]["adjacent"] == ["drug__Vbile", "drug__Vcell"]
    assert not {"drug__Vbaso", "drug__Vapical"} & mapping.keys()
    invalid = composition(
        instances=[{"id": "icg", "model": "pkdb.icg_liver"}],
        phases=LIVER,
        mapping={"Vapical": "bile"},
    )
    result = build(invalid)
    assert "not-volume" in {m.code for m in result.messages}
    assert real(result.flat, "Vapical", "size") == 1.0


def test_a_pbpk_liver_maps_onto_the_liver_template() -> None:
    """The volumes of a liver of the PBPK library are the phases of the voxel."""
    draft = composition(
        instances=[{"id": "icg", "model": "pkdb.icg_liver"}], phases=LIVER
    )
    built = build(draft)
    known = {p["id"]: p for p in LIVER}
    suggested = suggest_mapping(draft, built.flat, known)
    assert suggested == {
        "Vplasma": "plasma",
        "Vinterstitial": "interstitial_fluid",
        "Vcell": "hepatocyte",
        "Vbile": "bile",
    }

    mapped = composition(
        instances=[{"id": "icg", "model": "pkdb.icg_liver"}],
        phases=LIVER,
        mapping=suggested,
    )
    built = build(mapped)
    assert built.messages == []
    model = built.flat
    assert suggest_mapping(mapped, model, known) == {}
    # the fractions of the template are the sizes of the compartments
    assert real(model, "Vplasma", "size") == pytest.approx(0.058)
    assert real(model, "Vinterstitial", "size") == pytest.approx(0.049)
    assert real(model, "Vcell", "size") == pytest.approx(0.78)
    assert real(model, "Vbile", "size") == pytest.approx(0.004)
    assert real(model, "Vvoxel", "size") == pytest.approx(1.0)


def test_a_flow_limited_organ_maps_onto_the_hepatocytes_and_is_not_sized() -> None:
    """The organ of a flow limited substance follows the liver volume."""
    draft = composition(
        instances=[{"id": "limax", "model": "pkdb.limax_liver"}], phases=LIVER
    )
    known = {p["id"]: p for p in LIVER}
    suggested = suggest_mapping(draft, build(draft).flat, known)
    assert suggested == {
        "Vplasma": "plasma",
        "Vinterstitial": "interstitial_fluid",
        "Vcell": "hepatocyte",
        # 13C-CO2 in the flow limited organ
        "Vorgan": "hepatocyte",
        "Vplasma_metc13": "plasma",
        "Vplasma_apap": "plasma",
    }

    mapped = composition(
        instances=[{"id": "limax", "model": "pkdb.limax_liver"}],
        phases=LIVER,
        mapping=suggested,
    )
    built = build(mapped)
    assert built.messages == []
    model = built.flat
    assert real(model, "Vplasma", "size") == pytest.approx(0.058)
    assert real(model, "Vcell", "size") == pytest.approx(0.78)
    assert model.attribute("Vorgan", "size") is None


def test_cytosol_and_mitochondria_of_the_liver_map_onto_the_hepatocytes() -> None:
    """The organelles of the glucose liver subdivide the cells, which they follow."""
    draft = composition(
        instances=[{"id": "glucose", "model": "pkdb.glucose_liver"}], phases=LIVER
    )
    known = {p["id"]: p for p in LIVER}
    for annotations_only in (False, True):
        suggested = suggest_mapping(
            draft, build(draft).flat, known, annotations_only=annotations_only
        )
        assert suggested == {
            "Vplasma": "plasma",
            "Vinterstitial": "interstitial_fluid",
            "Vcell": "hepatocyte",
            "Vcyto": "hepatocyte",
            "Vmito": "hepatocyte",
            "Vplasma_glc": "plasma",
            "Vplasma_lac": "plasma",
        }
    mapped = composition(
        instances=[{"id": "glucose", "model": "pkdb.glucose_liver"}],
        phases=LIVER,
        mapping=suggested,
    )
    built = build(mapped)
    assert built.messages == []
    # the phase sizes the cells alone
    assert real(built.flat, "Vcell", "size") == pytest.approx(0.78)
    assert built.flat.attribute("Vcyto", "size") is None
    assert built.flat.attribute("Vmito", "size") is None


def test_the_merged_tissue_of_a_pbpk_liver_is_subdivided_or_the_cells() -> None:
    """The merged tissue is interstitium and cells, without them it is the cells."""
    known = {p["id"]: p for p in LIVER}
    # a liver with cells and a substance in the merged tissue
    mixed = composition(
        instances=[{"id": "m", "model": "pkdb.apixaban_liver"}], phases=LIVER
    )
    model = build(mixed).flat
    assert parts(model, "Vtissue") == ("Vcell", "Vinterstitial")
    assert suggest_mapping(mixed, model, known)["Vtissue"] == ["Vcell", "Vinterstitial"]
    # a liver without cells: the capacity of the blood of a substance is its plasma
    merged = composition(
        instances=[{"id": "m", "model": "pkdb.caffeine_liver"}], phases=LIVER
    )
    assert suggest_mapping(merged, build(merged).flat, known) == {
        "Vplasma": "plasma",
        "Vtissue": "hepatocyte",
        "Vplasma_caf": "plasma",
        "Vplasma_px": "plasma",
    }


def test_fat_maps_cell_and_lipid_without_an_aggregate_volume() -> None:
    """Only the physical compartments of a fat model need phase mappings."""
    phases = [*LIVER, {"id": "lipid", "phase_key": "lipid", "part_of": "hepatocyte"}]
    draft = composition(
        instances=[{"id": "fat", "model": "fat.fat_liver"}], phases=phases
    )
    model = build(draft).flat
    # without a lipid phase the lipid is not suggested for the hepatocytes
    liver = suggest_mapping(
        composition(instances=[{"id": "fat", "model": "fat.fat_liver"}], phases=LIVER),
        model,
        {p["id"]: p for p in LIVER},
    )
    assert "Vfat" not in liver
    assert liver["Vcell"] == "hepatocyte"
    assert model.element("Vli") is None
    suggested = suggest_mapping(draft, model, {p["id"]: p for p in phases})
    assert suggested["Vcell"] == "hepatocyte"
    assert suggested["Vfat"] == "lipid"
    assert suggested["Vplasma"] == "plasma"

    mapped = composition(
        instances=[{"id": "fat", "model": "fat.fat_liver"}],
        phases=phases,
        mapping={k: v for k, v in suggested.items() if k.startswith("V")},
    )
    built = build(mapped)
    assert "unmapped" not in [m.code for m in built.errors]
    assert Composition.from_json(mapped.to_json()).mapping == suggested
    assert real(built.flat, "Vcell", "size") == pytest.approx(0.78)


def test_a_part_takes_its_volume_from_its_phase() -> None:
    """Lipid with a value is removed from the hepatocytes."""
    phases = [
        *LIVER,
        {"id": "lipid", "phase_key": "lipid", "part_of": "hepatocyte", "value": 0.08},
    ]
    values = phase_values(composition(instances=[], phases=phases))
    assert values["hepatocyte"] == pytest.approx(0.70)
    assert values["lipid"] == pytest.approx(0.08)
    assert sum(values.values()) == pytest.approx(0.939)

    # Size both constant compartments using the remaining cell and lipid fractions.
    model = Model("sample", units=templates.U, model_units=templates.model_units)
    model.compartments = [
        Compartment(sid, value=1.0, unit=templates.U.liter) for sid in ("Vcell", "Vfat")
    ]
    entry = LibraryModel("sample", Kind.METABOLISM, "sample", "sample", model)
    mapped = composition(
        instances=[{"id": "sample", "model": entry.id}],
        phases=phases,
        mapping={"Vcell": "hepatocyte", "Vfat": "lipid"},
    )
    built = build(mapped, library={entry.id: entry})
    assert not built.errors
    flat = built.flat
    assert real(flat, "Vcell", "size") == pytest.approx(0.70)
    assert real(flat, "Vfat", "size") == pytest.approx(0.08)
    # the model does not fill the voxel, whose volume is stated
    assert real(flat, "Vvoxel", "size") == pytest.approx(1.0)


def test_the_states_of_a_phase_are_symbols_of_the_model() -> None:
    """A state of the cells of a phase names the symbol which is its fraction."""
    hepatocyte = {"id": "hepatocyte", "phase_key": "hepatocyte"}
    built = build(
        composition(
            instances=[{"id": "iri", "model": "iri.iri_liver"}],
            phases=[hepatocyte | {"states": {"necrotic": "necrosis"}}],
        )
    )
    assert built.composition.to_json()["phases"][0]["states"] == {
        "necrotic": "necrosis"
    }
    assert not [m for m in built.messages if m.code == "phase-state"]

    missing = build(
        composition(
            instances=[{"id": "iri", "model": "iri.iri_liver"}],
            phases=[hepatocyte | {"states": {"necrotic": "nowhere"}}],
        )
    )
    assert [m.code for m in missing.messages if m.code == "phase-state"] == [
        "phase-state"
    ]


def test_the_top_model_has_an_id_of_its_own() -> None:
    """A composition cannot have the id of the model of one of its instances."""
    with pytest.raises(CompositionError) as raised:
        build(
            Composition.from_json(
                {
                    "schema": "voxstrata.model-composition/1",
                    "id": "iri_liver",
                    "instances": [{"id": "iri", "model": "iri.iri_liver"}],
                }
            )
        )
    assert [m.code for m in raised.value.messages] == ["id"]


@pytest.mark.parametrize(
    ("phases", "mapping", "code"),
    [
        (
            [{"id": "a", "phase_key": "lipid", "part_of": "nowhere"}],
            CAFFEINE,
            "unknown-phase",
        ),
        (LIVER, CAFFEINE | {"Vtissue": ["Vnone", "Vplasma"]}, "unknown-part"),
        (
            [
                {"id": "a", "phase_key": "hepatocyte", "value": 0.1},
                {"id": "b", "phase_key": "lipid", "part_of": "a", "value": 0.2},
            ],
            CAFFEINE | {"Vtissue": "a"},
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
    assert templates[0]["phases"][0]["value"] == pytest.approx(0.058)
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
    assert built["suggestions"]["Vbile"] == "bile"
    assert built["phases"][0]["value"] == pytest.approx(0.058)


def test_defaults_skip_ambiguous_names_and_respect_manual_choices(
    tmp_path: Path,
) -> None:
    service = Service(tmp_path)
    draft = composition(
        instances=[{"id": "cell", "model": "pkdb.icg_liver"}],
        phases=[*LIVER, {"id": "second", "phase_key": "plasma"}],
        mapping={"Vbile": None, "Vinterstitial": "hepatocyte"},
    )
    result = service.composition_build({"composition": draft.to_json()})
    assert result["defaults"] == {"Vcell": "hepatocyte"}
    plasma = next(c for c in result["flat"]["compartments"] if c["id"] == "Vplasma")
    assert plasma["sbo_title"] == "physical compartment"
    assert any(a["title"] == "Blood plasma" for a in plasma["annotations"])
    assert any(a["title"] == "plasma compartment" for a in plasma["annotations"])


def test_liver_phase_defaults_use_ontology_without_names() -> None:
    draft = composition(
        instances=[{"id": "cell", "model": "pkdb.icg_liver"}], phases=LIVER
    )
    flat = build(draft).flat
    flat.set_attribute("Vcell", "name", "plasma")
    flat.set_attribute("Vinterstitial", "name", "plasma")
    flat.set_annotation(None, "Vinterstitial")
    known = {p["id"]: p for p in LIVER}
    defaults = suggest_mapping(draft, flat, known, annotations_only=True)
    assert defaults == {"Vplasma": "plasma", "Vcell": "hepatocyte", "Vbile": "bile"}
    assert suggest_mapping(draft, flat, known)["Vinterstitial"] == "plasma"


def test_annotation_identifiers_are_normalized() -> None:
    from voxstrata_models.common.ontology import title

    for resource in (
        "UBERON:0001969",
        "https://identifiers.org/uberon/UBERON:0001969",
        "http://purl.obolibrary.org/obo/UBERON_0001969",
        "urn:miriam:uberon:UBERON%3A0001969",
    ):
        assert title(resource) == "Blood plasma"
        assert best("", resource) == PhaseKey.PLASMA
    assert title("https://identifiers.org/example:unregistered") is None
