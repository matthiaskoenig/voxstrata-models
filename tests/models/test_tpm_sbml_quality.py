"""The SBML of the tpm cell models follows the best practices.

Every element has a name and an SBO term, the compartments and species are annotated,
all values have units, a species in a kinetic law is declared in its reaction, the
SBO terms of the parameters state what the parameters are, and the validation with
the checks of the units and the modelling practice is free of warnings.
"""

import re
from collections import Counter
from pathlib import Path

import libsbml
import pytest
from sbmlutils.io.sbml import validate_sbml
from sbmlutils.metadata import SBO
from sbmlutils.validation import ValidationOptions

TPM = Path(__file__).parents[2] / "src" / "voxstrata_models" / "liver"
SBML_PATHS = sorted(TPM.glob("*/models/output/**/*.xml"))
IDS = [path.stem for path in SBML_PATHS]

# states of a model for which no ontology term exists
NOT_ANNOTATED = re.compile(r"necrosis|protein_.*|CYP2E1|tg\d|tgd|Vbil")


def model_of(path: Path) -> libsbml.Model:
    """Read the model of an SBML file (the document is kept alive with it)."""
    document = libsbml.readSBMLFromFile(str(path))
    model = document.getModel()
    model.document_reference = document
    return model


def elements(model: libsbml.Model) -> list[libsbml.SBase]:
    """Get the compartments, species, reactions and parameters of a model."""
    return [
        *model.getListOfCompartments(),
        *model.getListOfSpecies(),
        *model.getListOfReactions(),
        *model.getListOfParameters(),
    ]


@pytest.fixture(params=SBML_PATHS, ids=IDS)
def model(request: pytest.FixtureRequest) -> libsbml.Model:
    """Get a cell model."""
    return model_of(request.param)


def test_models_found() -> None:
    """The SBML files of the cell models are found."""
    assert "droplets_liver" in IDS
    assert "spt_liver" in IDS
    assert "gdeobdtpa_liver" in IDS


def test_elements_have_names(model: libsbml.Model) -> None:
    """Every element has a name."""
    assert [e.getId() for e in elements(model) if not e.isSetName()] == []


def test_no_two_species_share_a_name(model: libsbml.Model) -> None:
    """Every species of a model has a name of its own."""
    counts = Counter(species.getName() for species in model.getListOfSpecies())
    assert [name for name, count in counts.items() if count > 1] == []


def test_elements_have_sbo(model: libsbml.Model) -> None:
    """Every element has an SBO term."""
    assert [e.getId() for e in elements(model) if not e.isSetSBOTerm()] == []


def test_species_and_compartments_are_annotated(model: libsbml.Model) -> None:
    """Every compartment and species has CV terms, but states without a term."""
    missing = [
        e.getId()
        for e in [*model.getListOfCompartments(), *model.getListOfSpecies()]
        if e.getNumCVTerms() == 0 and not NOT_ANNOTATED.fullmatch(e.getId())
    ]
    assert missing == []


def test_units_defined(model: libsbml.Model) -> None:
    """Every compartment, species and parameter has units."""
    assert [
        c.getId() for c in model.getListOfCompartments() if not c.isSetUnits()
    ] == []
    assert [
        s.getId() for s in model.getListOfSpecies() if not s.isSetSubstanceUnits()
    ] == []
    assert [p.getId() for p in model.getListOfParameters() if not p.isSetUnits()] == []


def test_modifiers_declared(model: libsbml.Model) -> None:
    """A species in a kinetic law is a reactant, a product or a modifier."""
    species = {s.getId() for s in model.getListOfSpecies()}
    missing: list[str] = []
    for reaction in model.getListOfReactions():
        declared = {
            ref.getSpecies()
            for refs in (
                reaction.getListOfReactants(),
                reaction.getListOfProducts(),
                reaction.getListOfModifiers(),
            )
            for ref in refs
        }
        law = libsbml.formulaToL3String(reaction.getKineticLaw().getMath())
        used = set(re.findall(r"[A-Za-z_]\w*", law))
        missing += [f"{reaction.getId()}: {s}" for s in (used & species) - declared]
    assert missing == []


def term(sbo: SBO) -> str:
    """Get the term id of an SBO term as SBML states it."""
    return str(sbo.value).replace("_", ":")


SBO_OF_SUFFIX: dict[str, set[str]] = {
    r".*_Vmax": {term(SBO.MAXIMAL_VELOCITY)},
    r".*_Km(_.*)?": {term(SBO.MICHAELIS_CONSTANT), "SBO:0000322"},
    r".*_Ka(_.*)?": {term(SBO.ACTIVATION_CONSTANT)},
    r".*_Ki(_.*)?": {term(SBO.INHIBITORY_CONSTANT)},
}


def test_sbo_matches_parameter_kind(model: libsbml.Model) -> None:
    """The SBO term of a kinetic parameter says what the parameter is."""
    wrong = [
        parameter.getId()
        for parameter in model.getListOfParameters()
        for pattern, terms in SBO_OF_SUFFIX.items()
        if re.fullmatch(pattern, parameter.getId())
        and parameter.getSBOTermID() not in terms
    ]
    assert wrong == []


def test_reaction_sbo_is_not_transport_for_conversion(model: libsbml.Model) -> None:
    """A reaction which converts chemicals is no transport reaction."""

    def chemical(species_id: str) -> str:
        """Get the chemical of a species, the same in plasma and in the cell."""
        return re.sub(r"\d+$", "", re.sub(r"_(ext|inflow|bi|feces)$", "", species_id))

    wrong: list[str] = []
    for reaction in model.getListOfReactions():
        if reaction.getSBOTermID() != term(SBO.TRANSPORT_REACTION):
            continue
        chemicals = {
            chemical(ref.getSpecies())
            for refs in (reaction.getListOfReactants(), reaction.getListOfProducts())
            for ref in refs
        }
        if len(chemicals) > 1:
            wrong.append(reaction.getId())
    assert wrong == []


def test_model_has_creators_and_terms_of_use(model: libsbml.Model) -> None:
    """A model states its creators and the terms of use."""
    assert model.getModelHistory() is not None
    assert model.getModelHistory().getNumCreators() > 0
    assert "Terms of use" in model.getNotesString()


@pytest.mark.parametrize("path", SBML_PATHS, ids=IDS)
def test_validation_has_no_warnings(path: Path) -> None:
    """The validation with the units and the modelling practice has no warnings."""
    result = validate_sbml(path, ValidationOptions(units_consistency=True))
    assert result.error_count == 0, path.name
    assert result.warning_count == 0, path.name


def test_no_commented_out_elements() -> None:
    """The model files hold no commented-out elements of a model."""
    pattern = re.compile(
        r"^\s*#\s*(Parameter|Species|Compartment|Reaction|AssignmentRule|RateRule)\("
    )
    found = [
        f"{path.name}: {line.strip()}"
        for path in TPM.glob("*/models/*.py")
        for line in path.read_text(encoding="utf-8").splitlines()
        if pattern.match(line)
    ]
    assert found == []


def test_parameters_without_rule_are_constant(model: libsbml.Model) -> None:
    """A parameter which no rule changes is constant."""
    calculated = {rule.getVariable() for rule in model.getListOfRules()}
    changed = [
        parameter.getId()
        for parameter in model.getListOfParameters()
        if not parameter.getConstant() and parameter.getId() not in calculated
    ]
    assert changed == []


def test_acetaminophen_states_its_creators() -> None:
    """The creators of the acetaminophen model are in its SBML."""
    path = next(p for p in SBML_PATHS if p.stem == "apap_liver_minimal_11")
    model = model_of(path)
    history = model.getModelHistory()
    names = {
        history.getCreator(k).getFamilyName() for k in range(history.getNumCreators())
    }
    assert "Küttner" in names


def test_spt_protein_has_a_branch_for_every_pattern() -> None:
    """The branch of the random initialization tests pattern 5."""
    path = next(p for p in SBML_PATHS if p.stem == "spt_liver")
    model = model_of(path)
    formula = libsbml.formulaToL3String(model.getRuleByVariable("protein").getMath())
    assert formula.count("pattern - 5") == 1
    assert formula.count("pattern - 4") == 1


def test_spt_tumor_declares_no_unused_package() -> None:
    """The liver tumor model uses no distribution and declares no distrib package."""
    path = next(p for p in SBML_PATHS if p.stem == "spt_liver_tumor")
    document = libsbml.readSBMLFromFile(str(path))
    assert not document.isPackageEnabled("distrib")
