"""The liver of the PBPK library is taken out of a body model of pkdb_models.

The translation of a body model, the synchronization with a checkout and the
composition of the liver; the imported models are in `test_importer.py`.
"""

import json
from pathlib import Path
from typing import Any, Literal

import numpy as np
import pytest
from sbmlsim_core import sbml

from voxstrata_models.common.document import add_math, flag, real
from voxstrata_models.common.simulation import load_sbml
from voxstrata_models.compose.build import build, volumes
from voxstrata_models.compose.format import SCHEMA, Composition
from voxstrata_models.compose.library import Kind, LibraryModel
from voxstrata_models.compose.matching import suggest_mapping
from voxstrata_models.phases import TEMPLATES
from voxstrata_models.pkdb import body, importer

DIRECTORY = Path("pkdb_models/models/drug/models/output/models")
LIVER: list[dict[str, Any]] = [
    {"id": p.id, "phase_key": p.phase_key, "name": p.name, "value": p.value}
    for p in TEMPLATES["liver"].phases
]
#: the volumes of the liver of the fixture, of a liver of 1.5 litre
VPL, VBC, VIS, VIC = 0.165, 0.135, 0.24, 0.96


def body_model(
    cells: bool = True,
    membranes: bool = False,
    metabolism: bool = True,
    direct: bool = False,
) -> sbml.CompDocument:
    """Get a flat body model with a liver of the PBPK library.

    The drug has kinetic erythrocytes and, with `cells`, the full form of the liver
    (interstitium and cells), else the merged tissue. Its metabolite has
    erythrocytes in equilibrium (the capacity `LI__Vplasma_met`) and the merged tissue,
    from which it is secreted into the bile, which the gut drains. An enzyme is
    induced by the drug in the liver (`f_ind`), and the fraction unbound of the
    metabolite follows the arterial blood (`fu_met`).

    Args:
        cells: whether the drug has interstitium and cells.
        membranes: whether the liver has the membranes of its hepatocytes.
        metabolism: whether the liver metabolizes the drug and secretes.
        direct: whether the metabolite leaves the liver without the bile.
    """
    litre = {"units": "litre"}
    where = "LI__Cic_drug" if cells else "LI__Cti_drug"
    compartments = [
        {"id": "Var_pl", "name": "arterial plasma", "size": 1.0, **litre},
        {"id": "Vve_pl", "name": "venous plasma", "size": 1.0, **litre},
        {"id": "Vlumen", "name": "intestinal lumen", "size": 1.0, **litre},
        {"id": "Vbile", "name": "bile", "size": 0.058, **litre},
        {"id": "LI__Vplasma", "name": "plasma liver", **litre},
        {"id": "LI__Verythrocytes", "name": "erythrocytes liver", **litre},
        {"id": "LI__Vtissue", "name": "tissue liver", **litre},
        {
            "id": "LI__Vplasma_met",
            "name": "plasma-equivalent capacity V*f_vas*BP of met, liver",
            **litre,
        },
    ]
    assignments = {
        "Vli": "BW * FVli",
        "LI__Vplasma": "Vli * f_vas_li * (1 - HCT)",
        "LI__Verythrocytes": "Vli * f_vas_li * HCT",
        "LI__Vtissue": "Vli * (1 - f_vas_li) * f_functional",
        "LI__Vplasma_met": "Vli * f_vas_li * BP_met",
        "LI__PS_vas": "LI__k_vas * Vli",
    }
    species = {
        "Car_drug": "Var_pl",
        "Cve_drug": "Vve_pl",
        "Car_met": "Var_pl",
        "Cve_met": "Vve_pl",
        "Clumen_met": "Vlumen",
        "Cbile_met": "Vbile",
        "LI__Cpl_drug": "LI__Vplasma",
        "LI__Cbc_drug": "LI__Verythrocytes",
        "LI__Cpl_met": "LI__Vplasma_met",
        "LI__Cti_met": "LI__Vtissue",
    }
    reactions: dict[str, tuple[str, str, str, str | None]] = {
        "LI__J_in_ar_pl_drug": (
            "Car_drug",
            "LI__Cpl_drug",
            "Qh * (1 - HCT) * Car_drug",
            None,
        ),
        "LI__J_in_ar_bc_drug": (
            "Car_drug",
            "LI__Cbc_drug",
            "Qh * HCT * Car_drug",
            None,
        ),
        "LI__J_out_pl_drug": (
            "LI__Cpl_drug",
            "Cve_drug",
            "Qh * (1 - HCT) * LI__Cpl_drug",
            None,
        ),
        "LI__J_shunt_ar_pl_drug": ("Car_drug", "Cve_drug", "0 * Qh * Car_drug", None),
        "LI__J_bc_drug": (
            "LI__Cpl_drug",
            "LI__Cbc_drug",
            "LI__Verythrocytes * (LI__Cpl_drug - LI__Cbc_drug)",
            None,
        ),
        "LI__J_in_ar_pl_met": ("Car_met", "LI__Cpl_met", "Qh * BP_met * Car_met", None),
        "LI__J_out_pl_met": (
            "LI__Cpl_met",
            "Cve_met",
            "Qh * BP_met * LI__Cpl_met",
            None,
        ),
        "LI__J_ti_met": (
            "LI__Cpl_met",
            "LI__Cti_met",
            "PS_ref_met * fu_met * (LI__Cpl_met - LI__Cti_met)",
            None,
        ),
        "GU__J_bile_met": (
            "Cbile_met",
            "Clumen_met",
            "k_bile * Vbile * Cbile_met",
            None,
        ),
    }
    if cells:
        compartments += [
            {"id": "LI__Vinterstitial", "name": "interstitium liver", **litre},
            {"id": "LI__Vcell", "name": "intracellular space liver", **litre},
        ]
        assignments |= {
            "LI__Vinterstitial": "Vli * f_int_li * f_functional",
            "LI__Vcell": "Vli * (1 - f_vas_li - f_int_li) * f_functional",
        }
        species |= {"LI__Cis_drug": "LI__Vinterstitial", "LI__Cic_drug": "LI__Vcell"}
        reactions |= {
            "LI__J_is_drug": (
                "LI__Cpl_drug",
                "LI__Cis_drug",
                "LI__PS_vas * (LI__Cpl_drug - LI__Cis_drug)",
                None,
            ),
            "LI__J_ic_drug": (
                "LI__Cis_drug",
                "LI__Cic_drug",
                "LI__PS_vas * (LI__Cis_drug - LI__Cic_drug)",
                "LI__Vbaso" if membranes else None,
            ),
        }
    else:
        species |= {"LI__Cti_drug": "LI__Vtissue"}
        reactions["LI__J_ti_drug"] = (
            "LI__Cpl_drug",
            "LI__Cti_drug",
            "LI__PS_vas * (LI__Cpl_drug - LI__Cti_drug)",
            None,
        )
    if metabolism:
        reactions |= {
            "LI__MET": (
                where,
                "LI__Cti_met",
                f"f_functional * LI__MET_Vmax * Vli * {where}",
                "LI__Vcell" if cells else "LI__Vtissue",
            ),
            "LI__METBIL": (
                "LI__Cti_met",
                "Clumen_met" if direct else "Cbile_met",
                "f_functional * LI__METBIL_k * Vli * LI__Cti_met",
                "LI__Vapical" if membranes else "LI__Vtissue",
            ),
        }
    if membranes:
        compartments += [
            {
                "id": sid,
                "name": name,
                "size": 1.0,
                "units": "LI__m2",
                "spatial_dimensions": 2.0,
            }
            for sid, name in (
                ("LI__Vbaso", "basolateral membrane"),
                ("LI__Vapical", "apical membrane"),
            )
        ]
    constants = {
        "BW": 75.0,
        "FVli": 0.02,
        "HCT": 0.45,
        "f_vas_li": 0.2,
        "f_int_li": 0.16,
        "f_functional": 1.0,
        "BP_met": 0.8,
        "Qh": 1.5,
        "PS_ref_met": 0.3,
        "k_bile": 0.01,
        "LI__k_vas": 10.0,
        "LI__MET_base": 0.1,
        "LI__METBIL_k": 0.05,
    }
    document = sbml.CompDocument(
        sbml.build(
            {
                "id": "drug_body",
                "name": "Drug body model",
                "version": 2,
                "units": [
                    {"id": "LI__m2", "expression": "m^2"},
                    {"id": "l_per_min", "expression": "l/min"},
                ],
                "compartments": compartments,
                "species": [
                    {
                        "id": sid,
                        "compartment": compartment,
                        "initial_concentration": 0.0,
                    }
                    for sid, compartment in species.items()
                ],
                "parameters": [
                    *(
                        {"id": sid, "value": value, "constant": True}
                        for sid, value in constants.items()
                    ),
                    {"id": "Vli", "units": "litre", "constant": True},
                    {"id": "LI__PS_vas", "units": "l_per_min", "constant": True},
                    {"id": "f_ind", "value": 1.0, "constant": False},
                    {"id": "fu_met", "constant": False},
                    {"id": "LI__MET_Vmax", "constant": False},
                ],
                "assignments": [
                    {"symbol": symbol, "math": formula}
                    for symbol, formula in assignments.items()
                ],
                "rules": [
                    {
                        "kind": "rate",
                        "variable": "f_ind",
                        "math": f"0.01 * {where} - 0.01 * (f_ind - 1)",
                    },
                    {
                        "kind": "assignment",
                        "variable": "fu_met",
                        "math": "0.5 / (1 + Car_drug)",
                    },
                    {
                        "kind": "assignment",
                        "variable": "LI__MET_Vmax",
                        "math": "LI__MET_base * f_ind",
                    },
                ],
                "reactions": [
                    {
                        "id": sid,
                        "reversible": False,
                        "equation": f"{substrate} -> {product}",
                        "math": formula,
                    }
                    for sid, (substrate, product, formula, _) in reactions.items()
                ],
            }
        )
    )
    document.set_attribute("PS_ref_met", "units", "l_per_min")
    for sid, (_, _, _, compartment) in reactions.items():
        if compartment is not None:
            document.set_attribute(sid, "compartment", compartment)
    return document


def translated(document: sbml.CompDocument) -> body.Liver:
    """Translate a body model with the values of its start, in place."""
    return body.translate(document, importer.initial_values(document.to_xml(), "drug"))


def ids(document: sbml.CompDocument, kind: str) -> list[str | None]:
    """Get the ids of the elements of a kind, in the order of the document."""
    return [e.id for e in document.elements() if e.kind == kind]


def formula(
    document: sbml.CompDocument, sid: str, by: Literal["rule", "initial_assignment"]
) -> str:
    """Get the formula of a rule or an initial assignment."""
    math = document.math(sid, by=by)
    assert math is not None
    return sbml.mathml_formula(math)


def checkout(root: Path, **documents: sbml.CompDocument) -> Path:
    """Write body models into the layout of a checkout of pkdb_models, by their names."""
    for name, document in documents.items():
        directory = root / str(DIRECTORY).replace("drug", name)
        directory.mkdir(parents=True, exist_ok=True)
        (directory / f"{name}_body_flat.xml").write_text(document.to_xml())
    return root


# --- translation ---------------------------------------------------------------


def test_import_legacy_compartments(tmp_path: Path) -> None:
    """Old and current flat bodies produce the same compartment references."""
    document = body_model()
    document.rename_ids(
        {
            "LI__Vplasma": "LI__Vpl",
            "LI__Verythrocytes": "LI__Vbc",
            "LI__Vtissue": "LI__Vti",
            "LI__Vplasma_met": "LI__Vpl_met",
            "LI__Vinterstitial": "LI__Vis",
            "LI__Vcell": "LI__Vic",
        }
    )
    document.set_notes("Vpl_met, Vpl, Vic and Vti_total_ref_met", "LI__Vpl_met")
    checkout(tmp_path, drug=document)
    (source,) = importer.sources(tmp_path)
    text, _ = importer.convert(source)
    liver = sbml.CompDocument(text)
    assert liver.attribute("Cic_drug", "compartment") == "Vcell"
    assert liver.attribute("Cpl_met", "compartment") == "Vplasma_met"
    assert "Vplasma_met, Vplasma, Vcell and Vti_total_ref_met" in (
        liver.notes("Vplasma_met") or ""
    )
    assert formula(liver, "Vplasma_met", "rule") == (
        "Vplasma * BP_met / (1 dimensionless - HCT)"
    )


def test_the_liver_is_taken_out_of_the_body() -> None:
    """The liver stays without its prefix, the blood flow and the body go."""
    document = body_model()
    liver = translated(document)
    assert liver.flows == [
        "LI__J_in_ar_bc_drug",
        "LI__J_in_ar_pl_drug",
        "LI__J_in_ar_pl_met",
        "LI__J_out_pl_drug",
        "LI__J_out_pl_met",
        "LI__J_shunt_ar_pl_drug",
    ]
    assert ids(document, "compartment") == [
        "Vbile",
        "Vplasma",
        "Verythrocytes",
        "Vtissue",
        "Vplasma_met",
        "Vinterstitial",
        "Vcell",
    ]
    assert ids(document, "reaction") == [
        "J_bc_drug",
        "J_ti_met",
        "J_is_drug",
        "J_ic_drug",
        "MET",
        "METBIL",
    ]
    assert set(ids(document, "species")) == {
        "Cbile_met",
        "Cpl_drug",
        "Cbc_drug",
        "Cpl_met",
        "Cti_met",
        "Cis_drug",
        "Cic_drug",
    }
    # the parameters of the body the liver does not read are gone
    assert {"BW", "FVli", "Qh", "k_bile"}.isdisjoint(ids(document, "parameter"))
    assert document.check() == []
    report = sbml.validate(document.to_xml(), options={"units_consistency": False})
    assert [f for f in report["findings"] if f["severity"] == "error"] == []


def test_the_bile_stays_and_is_not_drained() -> None:
    """What the liver secretes into the bile stays in it: the drain of the body goes."""
    document = body_model()
    liver = translated(document)
    assert liver.drains == ["GU__J_bile_met"]
    assert document.attribute("Cbile_met", "compartment") == "Vbile"
    assert real(document, "Vbile", "size") == 0.058
    consumed = {
        p.species
        for reaction in ids(document, "reaction")
        if reaction is not None
        for p in document.participants(reaction)
        if p.role == "reactant"
    }
    assert "Cbile_met" not in consumed
    assert document.element("Vlumen") is None


def test_the_volumes_are_constants_which_the_liver_volume_follows() -> None:
    """The phases can size the volumes: what the body calculates them from follows."""
    document = body_model()
    translated(document)
    for sid, size in (
        ("Vplasma", VPL),
        ("Verythrocytes", VBC),
        ("Vinterstitial", VIS),
        ("Vcell", VIC),
    ):
        assert real(document, sid, "size") == pytest.approx(size)
        assert flag(document, sid, "constant")
        assert document.element(sid, by="initial_assignment") is None
    assert formula(document, "Vli", "rule") == (
        "Vcell / ((1 dimensionless - f_vas_li - f_int_li) * f_functional)"
    )
    # Only composition knows the independent phase sizes.
    assert formula(document, "Vtissue", "rule") == (
        "Vli * (1 - f_vas_li) * f_functional"
    )
    # what follows a volume follows it by an assignment rule, not at the start alone
    for sid in ("Vli", "Vtissue", "PS_vas"):
        assert not flag(document, sid, "constant")
        assert document.element(sid, by="initial_assignment") is None
    assert formula(document, "PS_vas", "rule") == "k_vas * Vli"
    values = importer.initial_values(document.to_xml(), "drug")
    assert values["Vli"] == pytest.approx(1.5)
    assert values["Vtissue"] == pytest.approx(VIS + VIC)


def test_a_liver_without_cells_follows_its_merged_tissue() -> None:
    """The merged tissue is the volume of the tissue of a liver without cells."""
    document = body_model(cells=False)
    translated(document)
    assert real(document, "Vtissue", "size") == pytest.approx(1.2)
    assert flag(document, "Vtissue", "constant")
    assert formula(document, "Vli", "rule") == (
        "Vtissue / ((1 dimensionless - f_vas_li) * f_functional)"
    )
    assert document.element("Vcell") is None


def test_the_capacity_of_the_blood_follows_the_plasma() -> None:
    """`Vplasma_<s>` is no volume of a phase: it is the plasma by `BP / (1 - HCT)`."""
    document = body_model()
    translated(document)
    assert not flag(document, "Vplasma_met", "constant")
    assert document.attribute("Vplasma_met", "size") is None
    assert document.element("Vplasma_met", by="initial_assignment") is None
    assert formula(document, "Vplasma_met", "rule") == (
        "Vplasma * BP_met / (1 dimensionless - HCT)"
    )
    values = importer.initial_values(document.to_xml(), "drug")
    assert values["Vplasma_met"] == pytest.approx(1.5 * 0.2 * 0.8)


def test_a_capacity_of_another_form_is_an_error() -> None:
    """A capacity which is not `Vli * f_vas_li * BP` is not translated."""
    document = body_model()
    symbols = [e.id for e in document.elements() if e.id is not None]
    document.set_math(
        "LI__Vplasma_met",
        sbml.formula_mathml("Vli * f_vas_li * BP_met * HCT", symbols=symbols),
        by="initial_assignment",
    )
    with pytest.raises(importer.TranslationError, match="capacity 'Vplasma_met'"):
        translated(document)


def test_the_inputs_of_the_body_are_constants() -> None:
    """A parameter of the body is a constant, one which follows the liver stays."""
    document = body_model()
    liver = translated(document)
    # the fraction unbound follows the blood of the body: its value at the start
    assert liver.frozen == ["fu_met"]
    assert real(document, "fu_met", "value") == pytest.approx(0.5)
    assert flag(document, "fu_met", "constant")
    assert document.element("fu_met", by="rule") is None
    # the induction follows the drug in the liver: its rate rule stays
    assert formula(document, "f_ind", "rule") == (
        "0.01 * Cic_drug - 0.01 * (f_ind - 1)"
    )
    assert formula(document, "MET_Vmax", "rule") == "MET_base * f_ind"
    assert real(document, "HCT", "value") == 0.45


def test_a_start_from_the_blood_of_the_body_is_its_value() -> None:
    """A species which the body starts in a steady state starts with that value."""
    document = body_model()
    document.set_attribute("Car_drug", "initialConcentration", "0.2")
    add_math(document, {}, {"LI__Cpl_drug": "2 * Car_drug", "LI__Cis_drug": "HCT"})
    liver = translated(document)
    assert liver.frozen == ["fu_met"]
    assert real(document, "Cpl_drug", "initialConcentration") == pytest.approx(0.4)
    assert document.element("Cpl_drug", by="initial_assignment") is None
    # a start which depends on the liver and its inputs alone stays
    assert formula(document, "Cis_drug", "initial_assignment") == "HCT"


def test_the_membranes_come_with_the_liver() -> None:
    """A liver with membranes keeps them as areas with the reactions across them."""
    document = body_model(membranes=True)
    translated(document)
    importer.check_membranes(document)
    for sid in importer.MEMBRANES:
        assert real(document, sid, "size") == 1.0
        assert real(document, sid, "spatialDimensions") == 2.0
        assert document.attribute(sid, "units") == "m2"
    assert document.attribute("J_ic_drug", "compartment") == "Vbaso"
    assert document.attribute("METBIL", "compartment") == "Vapical"
    # a liver without membranes has none, which is no error
    without = body_model()
    translated(without)
    assert document.element("Vbaso") is not None
    assert without.element("Vbaso") is None
    importer.check_membranes(without)
    # a membrane without an area is an error
    document.set_attribute("Vapical", "size", None)
    with pytest.raises(importer.TranslationError, match="'Vapical' has no area"):
        importer.check_membranes(document)


def test_a_liver_without_metabolism_is_excluded() -> None:
    """A liver into which the substances only distribute is no metabolism model."""
    with pytest.raises(importer.Excluded, match="neither a metabolism"):
        translated(body_model(metabolism=False))
    document = body_model()
    for sid in [e.id for e in document.elements() if e.id and "LI__" in e.id]:
        if document.element(sid) is not None:
            document.remove_with_dependents([sid])
    with pytest.raises(importer.Excluded, match="no liver of the PBPK library"):
        translated(document)


def test_excretion_without_the_bile_is_an_error() -> None:
    """A reaction of the liver into the gut would take its elimination along."""
    with pytest.raises(importer.TranslationError, match="'LI__METBIL' leaves"):
        translated(body_model(direct=True))


def test_dependency_on_the_body_is_an_error() -> None:
    """A rate of the liver with a species of the body cannot be translated."""
    document = body_model()
    symbols = [e.id for e in document.elements() if e.id is not None]
    document.set_math(
        "LI__MET",
        sbml.formula_mathml(
            "LI__MET_Vmax * Vli * LI__Cic_drug * Car_met", symbols=symbols
        ),
    )
    with pytest.raises(importer.TranslationError, match="depends on 'Car_met'"):
        translated(document)


# --- import and composition ----------------------------------------------------


def test_synchronization_imports_and_excludes(tmp_path: Path) -> None:
    """A body model is imported as `<model>_liver`, one without metabolism listed."""
    source = checkout(
        tmp_path / "pkdb_models",
        drug=body_model(),
        tracer=body_model(metabolism=False),
    )
    target = tmp_path / "models"
    result = importer.synchronize(source, target)
    assert result.added == ["drug_liver"]
    assert list(result.excluded) == ["tracer_liver"]
    assert not result.failed
    content = json.loads((target / "manifest.json").read_text())
    entry = content["models"][0]
    assert entry["id"] == "drug_liver"
    assert content["format"] == importer.FORMAT
    assert entry["name"] == "Liver of Drug body model"
    assert entry["source"].endswith("drug/models/output/models/drug_body_flat.xml")
    assert entry["removed"]["reactions"] == ["GU__J_bile_met"]
    assert len(entry["removed"]["flows"]) == 6
    assert entry["frozen"] == ["fu_met"]
    assert [(e["id"], e["reason"][:10]) for e in content["excluded"]] == [
        ("tracer_liver", "the liver ")
    ]
    assert not (target / "tracer_liver.xml").exists()
    imported = sbml.CompDocument((target / "drug_liver.xml").read_text())
    assert imported.model_attribute("id") == "drug_liver"

    again = importer.synchronize(source, target)
    assert (again.changed, again.unchanged) == (False, ["drug_liver"])
    assert list(again.excluded) == ["tracer_liver"]

    # a model which loses its metabolism is removed and listed
    checkout(source, drug=body_model(metabolism=False))
    third = importer.synchronize(source, target)
    assert third.removed == ["drug_liver"]
    assert not (target / "drug_liver.xml").exists()
    content = json.loads((target / "manifest.json").read_text())
    assert content["models"] == []
    assert [e["id"] for e in content["excluded"]] == ["drug_liver", "tracer_liver"]


def test_synchronization_adds_updates_and_removes(tmp_path: Path) -> None:
    """The imported models follow the checkout, and a second run changes nothing."""
    source = checkout(tmp_path / "pkdb_models", a=body_model(), b=body_model())
    target = tmp_path / "models"
    first = importer.synchronize(source, target)
    assert (first.added, first.changed) == (["a_liver", "b_liver"], True)
    content = json.loads((target / "manifest.json").read_text())
    assert [e["id"] for e in content["models"]] == ["a_liver", "b_liver"]

    again = importer.synchronize(source, target)
    assert (again.changed, again.unchanged) == (False, ["a_liver", "b_liver"])

    (source / str(DIRECTORY).replace("drug", "b") / "b_body_flat.xml").unlink()
    changed = body_model()
    changed.set_attribute("LI__MET_Vmax", "value", "2")
    checkout(source, a=changed, c=body_model(cells=False))
    third = importer.synchronize(source, target)
    assert (third.added, third.updated, third.removed) == (
        ["c_liver"],
        ["a_liver"],
        ["b_liver"],
    )
    assert not (target / "b_liver.xml").exists()
    updated = sbml.CompDocument((target / "a_liver.xml").read_text())
    assert updated.attribute("MET_Vmax", "value") == "2"


def test_check_writes_nothing(tmp_path: Path) -> None:
    """A check reports the changes and leaves the imported models as they are."""
    source = checkout(tmp_path / "pkdb_models", a=body_model())
    target = tmp_path / "models"
    result = importer.synchronize(source, target, check=True)
    assert result.added == ["a_liver"]
    assert not target.exists()


def test_selected_models_leave_the_others(tmp_path: Path) -> None:
    """A synchronization of some models neither changes nor removes the others."""
    source = checkout(tmp_path / "pkdb_models", a=body_model(), b=body_model())
    target = tmp_path / "models"
    importer.synchronize(source, target)
    (source / str(DIRECTORY).replace("drug", "b") / "b_body_flat.xml").unlink()
    result = importer.synchronize(source, target, only=["a_liver"])
    assert not result.changed
    assert (target / "b_liver.xml").exists()
    with pytest.raises(KeyError, match="x_liver"):
        importer.synchronize(source, target, only=["x_liver"])


def test_model_which_does_not_translate_keeps_its_import(tmp_path: Path) -> None:
    """A model which fails is reported, its imported version stays."""
    source = checkout(tmp_path / "pkdb_models", a=body_model())
    target = tmp_path / "models"
    importer.synchronize(source, target)
    before = (target / "a_liver.xml").read_text()
    checkout(source, a=body_model(direct=True))
    result = importer.synchronize(source, target)
    assert list(result.failed) == ["a_liver"]
    assert not result.changed
    assert (target / "a_liver.xml").read_text() == before


def test_file_which_is_no_sbml_is_an_error(tmp_path: Path) -> None:
    """A file which is no SBML model fails its model and no other."""
    source = checkout(tmp_path / "pkdb_models", a=body_model())
    directory = source / str(DIRECTORY).replace("drug", "b")
    directory.mkdir(parents=True)
    (directory / "b_body_flat.xml").write_text("<html/>")
    result = importer.synchronize(source, tmp_path / "models")
    assert result.added == ["a_liver"]
    assert "no valid SBML model" in result.failed["b_liver"]


def test_only_the_flat_body_is_a_source(tmp_path: Path) -> None:
    """The body of the other sex and a liver model of the package are no sources."""
    source = checkout(tmp_path / "pkdb_models", drug=body_model())
    directory = source / DIRECTORY
    (directory / "drug_body_female_flat.xml").write_text(body_model().to_xml())
    (directory / "drug_liver.xml").write_text("<sbml/>")
    (directory / "drug_liver_zonated__10_flat.xml").write_text("<sbml/>")
    assert [(s.id, s.path.name) for s in importer.sources(source)] == [
        ("drug_liver", "drug_body_flat.xml")
    ]
    with pytest.raises(FileNotFoundError, match="pkdb_models"):
        importer.sources(tmp_path / "nothing")


def test_osp_study_import(tmp_path: Path) -> None:
    """Only the human study's published flat body supplies its tissue model."""
    root = checkout(tmp_path / "source", drug=body_model())
    osp = root / "pkdb_models/osp"
    for name in ("digoxin", "distribution", "pending", "ddi", "drug"):
        package = osp / name
        models = package / "models"
        models.mkdir(parents=True)
        if name != "ddi":
            (package / "study.json").write_text("{}")
        if name == "pending":
            (models / "raw_body_flat.xml").write_text("<sbml/>")
            continue
        doc = body_model(cells=False, metabolism=name != "distribution")
        (models / f"{name}_body_flat.xml").write_text(doc.to_xml())

    target = tmp_path / "models"
    result = importer.synchronize(root, target)
    assert not result.failed
    assert result.added == ["digoxin_liver", "drug_liver"]
    assert set(result.excluded) == {"distribution_liver"}
    entries = importer.manifest(target / "manifest.json")["models"]
    assert [entry["source"] for entry in entries] == [
        "pkdb_models/osp/digoxin/models/digoxin_body_flat.xml",
        "pkdb_models/models/drug/models/output/models/drug_body_flat.xml",
    ]
    assert (target / "digoxin_liver.xml").is_file()
    assert not importer.synchronize(root, target, check=True).changed
    # The same revision without optional OSP builds must retain its exports.
    clean = checkout(tmp_path / "clean", drug=body_model())
    assert not importer.synchronize(clean, target).changed
    assert (target / "digoxin_liver.xml").is_file()
    # A study without a compiled body is still registered.
    for name in ("digoxin", "distribution"):
        package = clean / "pkdb_models/osp" / name
        package.mkdir(parents=True)
        (package / "study.json").write_text("{}")
    assert not importer.synchronize(clean, target).changed
    # Retiring a package also retires its obsolete exclusion.
    (clean / "pkdb_models/osp/distribution/study.json").unlink()
    assert importer.synchronize(clean, target, check=True).changed
    assert importer.synchronize(clean, target).changed
    assert importer.manifest(target / "manifest.json")["excluded"] == []
    assert (target / "digoxin_liver.xml").is_file()
    assert not importer.synchronize(clean, target, check=True).changed


def test_the_liver_has_the_values_of_the_body(tmp_path: Path) -> None:
    """A value of the liver which differs from the one of the body is an error."""
    document = body_model()
    values = importer.initial_values(document.to_xml(), "drug")
    body.translate(document, values)
    importer.check_values(document.to_xml(), values, "drug")
    with pytest.raises(
        importer.TranslationError, match=r"'Vcell' is 0\.96 in the liver"
    ):
        importer.check_values(document.to_xml(), values | {"LI__Vcell": 1.0}, "drug")


@pytest.mark.parametrize("membranes", [False, True])
def test_the_liver_maps_onto_the_phases_and_scales(
    tmp_path: Path, membranes: bool
) -> None:
    """The volumes map onto the phases of the liver, whose fractions size them."""
    source = checkout(tmp_path / "pkdb_models", drug=body_model(membranes=membranes))
    importer.synchronize(source, tmp_path)
    entry = LibraryModel(
        "pkdb.drug_liver", Kind.METABOLISM, "Drug", "", tmp_path / "drug_liver.xml"
    )
    library = {entry.id: entry}
    data = {
        "schema": SCHEMA,
        "id": "voxel",
        "instances": [{"id": "drug", "model": entry.id}],
        "phases": LIVER,
    }
    draft = Composition.from_json(data)
    known = {p["id"]: p for p in LIVER}
    suggested = suggest_mapping(draft, build(draft, library=library).flat, known)
    assert suggested == {
        "Vbile": "bile",
        "Vplasma": "plasma",
        "Verythrocytes": "erythrocyte",
        "Vinterstitial": "interstitial_fluid",
        "Vcell": "hepatocyte",
        "Vtissue": ["Vcell", "Vinterstitial"],
        # the plasma concentrations of the metabolite: no volume which is sized
        "Vplasma_met": "plasma",
    }

    built = build(Composition.from_json(data | {"mapping": suggested}), library=library)
    assert built.messages == []
    flat = built.flat
    assert set(volumes(flat)) == set(suggested)
    values: dict[str, float] = {p["id"]: p["value"] for p in LIVER}
    for sid, phase in suggested.items():
        if isinstance(phase, str) and sid != "Vplasma_met":
            assert real(flat, sid, "size") == pytest.approx(values[phase])
    assert real(flat, "Vvoxel", "size") == 1.0

    # the concentrations do not depend on the size of the voxel
    runs = []
    for voxel in (1.0, 8.0):
        model = load_sbml(
            flat.to_xml(), absolute_tolerance=1e-22, relative_tolerance=1e-11
        )
        model.reset({"Vvoxel": voxel})
        model.set_values({"[Cpl_drug]": 1.0})
        start = model.values(["Vplasma", "Vplasma_met", "Vli", "PS_vas", "PS_ref_met"])
        plasma = values["plasma"] * voxel
        assert start == pytest.approx(
            [
                plasma,
                plasma * 0.8 / (1 - 0.45),
                values["hepatocyte"] * voxel / (1 - 0.2 - 0.16),
                10 * values["hepatocyte"] * voxel / (1 - 0.2 - 0.16),
                0.3 * voxel,
            ]
        )
        species = [f"[{sid}]" for sid in ids(flat, "species")]
        runs.append(model.simulate(0, 100, 20, species).to_numpy())
    assert np.isfinite(runs[0]).all()
    assert runs[0][-1, :].max() > 0.01
    assert runs[1] == pytest.approx(runs[0], rel=1e-6, abs=1e-15)


def test_import_adds_only_missing_transport_areas() -> None:
    """A flat body may designate a cellular transporter as occurring in Vcell."""
    doc = body_model()
    doc.set_attribute("LI__J_ic_drug", "sboTerm", "SBO:0000655")
    doc.set_attribute("LI__J_ic_drug", "compartment", "LI__Vcell")
    doc.set_attribute("LI__MET", "sboTerm", "SBO:0000176")
    translated(doc)
    assert doc.attribute("J_ic_drug", "compartment") == "Vbaso"
    assert doc.attribute("Vbaso", "name") == "basolateral plasma membrane"
    assert doc.attribute("Vbaso", "units") == "m2"
    assert real(doc, "Vbaso", "spatialDimensions") == 2
    assert real(doc, "Vbaso", "size") == 1
    assert "Vbaso" not in volumes(doc)
    assert "GO:0016323" in (doc.annotation_xml("Vbaso") or "")
    assert doc.element("Vapical") is None
    assert doc.attribute("MET", "compartment") == "Vcell"
    importer._check(doc, "drug")
