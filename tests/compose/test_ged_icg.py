"""The livers of two PBPK models as the members of one top model."""

from pathlib import Path

import pytest

from voxstrata_models.common.document import flag, ids
from voxstrata_models.common.simulation import load_sbml
from voxstrata_models.compose.build import build
from voxstrata_models.compose.format import load, save

EXAMPLE = (
    Path(__file__).parents[2] / "docs/examples/ged_icg/ged_icg_liver.composition.json"
)


def test_the_example_is_saved_as_the_format_writes_it(tmp_path: Path) -> None:
    """The file is the composition as `save` writes it."""
    path = tmp_path / EXAMPLE.name
    save(load(EXAMPLE), path)
    assert path.read_text(encoding="utf-8") == EXAMPLE.read_text(encoding="utf-8")


def test_two_pbpk_livers_share_the_volumes_of_one_voxel() -> None:
    """The top model joins the liver of both and sizes it by its phases."""
    built = build(load(EXAMPLE))
    assert not built.messages
    flat = built.flat
    # each substance keeps its species, the volumes and the liver are joined
    assert set(ids(flat, "species")) == {
        f"C{where}_{substance}"
        for where in ("pl", "is", "ic", "bile")
        for substance in ("ged", "icg")
    }
    assert set(built.composition.mapping) == {
        "Vplasma",
        "Vinterstitial",
        "Vcell",
        "Vbile",
    }
    cell = load_sbml(flat.to_xml())
    # the phases of the typical liver, which do not fill the voxel
    shares = {
        sid: cell.value(sid) / cell.value("Vvoxel")
        for sid in ("Vplasma", "Vinterstitial", "Vcell", "Vbile")
    }
    assert shares == pytest.approx(
        {"Vplasma": 0.058, "Vinterstitial": 0.049, "Vcell": 0.78, "Vbile": 0.004}
    )
    # what follows the volumes follows them in every voxel: by a rule
    for sid in ("Vli", "PS_vas"):
        assert flat.element(sid, by="rule") is not None
        assert flat.element(sid, by="initial_assignment") is None
        assert not flag(flat, sid, "constant")
    assert cell.value("Vli") == pytest.approx(
        cell.value("Vcell")
        / (
            (1 - cell.value("f_vas_li") - cell.value("f_int_li"))
            * cell.value("f_functional")
        )
    )
