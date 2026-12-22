"""Behaviour of the SPT models of the tissue and perfusion models."""

import libsbml
import numpy as np
import pytest

from voxstrata_models.common import simulation
from voxstrata_models.liver.spt import MODEL_BASE_PATH
from voxstrata_models.liver.spt.models import zonation

CYP2E1_SID = 6
# the Hill fitted to the measured CYP2E1 profile of the mouse liver, see
# `src/voxstrata_models/liver/spt/data/README.md`
CYP2E1_K = 0.5847
CYP2E1_N = 1.954
# the patterns of a profile, normalized to a maximum of 1
PROFILES = (1, 2, 3, 4, CYP2E1_SID)


@pytest.fixture(scope="module")
def liver() -> simulation.CellModel:
    """Load the liver cell model."""
    return simulation.load_model(
        MODEL_BASE_PATH / "spt_liver.xml", ["time", "position", "pattern", "protein"]
    )


def protein(r: simulation.CellModel, pattern: int, position: float) -> float:
    """Evaluate the protein of a pattern at a position."""
    r.reset({"pattern": pattern, "position": position})
    r.simulate(start=0.0, end=1.0, steps=2)
    return r.value("protein")


@pytest.mark.parametrize("pattern", PROFILES)
def test_patterns_are_normalized_to_a_maximum_of_one(
    liver: simulation.CellModel, pattern: int
) -> None:
    """The protein of a pattern of a profile lies in [0, 1] with the maximum 1."""
    proteins = [protein(liver, pattern, p) for p in np.linspace(0, 1, 101)]
    assert min(proteins) >= 0.0
    assert max(proteins) == pytest.approx(1.0, abs=1e-6)


def test_the_constant_pattern_is_one_half(liver: simulation.CellModel) -> None:
    """The constant pattern is the 0.5 of the mean of the random draws."""
    for position in (0.0, 0.3, 1.0):
        assert protein(liver, 0, position) == pytest.approx(0.5), position


def test_the_random_pattern_draws_in_zero_one(liver: simulation.CellModel) -> None:
    """The random pattern draws in [0, 1], the mean of its draws is 0.5."""
    draws = [protein(liver, 5, 0.5) for _ in range(200)]
    assert min(draws) >= 0.0
    assert max(draws) <= 1.0
    assert np.mean(draws) == pytest.approx(0.5, abs=0.1)


def test_cyp2e1_data_is_the_measured_profile() -> None:
    """The data of the pattern are the forty positions of the pattern scan."""
    positions, values = zonation.load_cyp2e1()
    # the positions of the data are rounded to six digits
    assert positions == pytest.approx(np.linspace(0, 1, 40), abs=1e-6)
    # every mouse curve runs from 0 at its portal end to 1 at its top
    assert values[0] == pytest.approx(0.0, abs=0.01)
    assert values[-1] == pytest.approx(1.0, abs=0.01)
    assert np.all(np.diff(values) > 0)


def test_cyp2e1_pattern_is_the_fitted_hill(liver: simulation.CellModel) -> None:
    """The pattern is the Hill rise of pattern 2, 0 at pp and 1 at pv."""
    hill = CYP2E1_K**CYP2E1_N

    def profile(position: float) -> float:
        distance = (1.0 - position) ** CYP2E1_N
        return 1.0 - (1.0 + hill) * distance / (distance + hill)

    for position in np.linspace(0, 1, 21):
        assert protein(liver, CYP2E1_SID, float(position)) == pytest.approx(
            profile(float(position)), abs=1e-6
        ), position
    # half of the rise at the position of the measured rise
    assert protein(liver, CYP2E1_SID, 0.555) == pytest.approx(0.5, abs=0.005)


def test_cyp2e1_pattern_follows_the_measured_profile(
    liver: simulation.CellModel,
) -> None:
    """The pattern follows the measured profile within its uncertainty."""
    positions, values = zonation.load_cyp2e1()
    proteins = np.array([protein(liver, CYP2E1_SID, p) for p in positions])
    deviation = proteins - np.array(values)
    assert np.sqrt(np.mean(deviation**2)) < 0.02
    assert np.abs(deviation).max() < 0.035


def test_cyp2e1_pattern_increases_towards_the_perivenous_pole(
    liver: simulation.CellModel,
) -> None:
    """CYP2E1 is a perivenous protein, the pattern rises from pp to pv."""
    proteins = [
        protein(liver, CYP2E1_SID, float(position))
        for position in np.linspace(0, 1, 50)
    ]
    assert np.all(np.diff(proteins) > 0)
    # no protein at the periportal pole
    assert proteins[0] == pytest.approx(0.0, abs=1e-6)


CELL_PATH = MODEL_BASE_PATH / "spt_liver_cell.xml"


def test_cell_variant_has_no_packages() -> None:
    """The cell variant is SBML core: no `comp`, no `distrib`, no required package."""
    text = CELL_PATH.read_text(encoding="utf-8")
    assert "sbml/level3/version1/comp" not in text
    assert "sbml/level3/version1/distrib" not in text
    assert "required=" not in text.replace('required="false"', "").replace(
        "required='false'", ""
    ), "a package is required"
    doc = libsbml.readSBMLFromFile(str(CELL_PATH))
    assert doc.getNumErrors(libsbml.LIBSBML_SEV_ERROR) == 0
    # l3v2extendedmath is part of SBML L3V2 core, not a package
    packages = {doc.getPlugin(i).getPackageName() for i in range(doc.getNumPlugins())}
    assert packages <= {"l3v2extendedmath"}
    model = doc.getModel()
    assert model.getId() == "spt_liver_cell"
    protein_random = model.getParameter("protein_random")
    assert protein_random.getValue() == 0.5
    assert model.getInitialAssignmentBySymbol("protein_random") is None
    assert model.getParameter("protein_ext").getValue() == 0.5


def test_cell_variant_matches_liver_model() -> None:
    """The variant simulates as the liver model with pattern 6."""
    for position in (0.3, 0.8):
        results = []
        for path in (MODEL_BASE_PATH / "spt_liver.xml", CELL_PATH):
            r = simulation.load_model(path)
            r.set_values({"pattern": 6, "position": position, "[S_ext]": 2.0})
            results.append(r.simulate(start=0.0, end=1440.0, steps=100))
        liver, cell = results
        assert list(liver.columns) == list(cell.columns)
        # the liver model draws `protein_random` (0.5 in the variant), which pattern 6
        # does not use
        keep = [i for i, name in enumerate(liver.columns) if name != "protein_random"]
        np.testing.assert_allclose(
            np.asarray(cell)[:, keep], np.asarray(liver)[:, keep], rtol=1e-8, atol=1e-12
        )


def test_pattern_7_is_protein_ext() -> None:
    """The pattern 7 sets the protein from outside through `protein_ext`."""
    for path in (MODEL_BASE_PATH / "spt_liver.xml", CELL_PATH):
        r = simulation.load_model(path, ["time", "protein"])
        r.set_values({"pattern": 7, "protein_ext": 0.37})
        r.simulate(start=0.0, end=1.0, steps=2)
        assert r.value("protein") == pytest.approx(0.37), path.name
