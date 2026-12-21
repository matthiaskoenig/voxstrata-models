"""Import the liver models of pkdb_models as metabolism models of the library.

A PBPK model of pkdb_models has a liver submodel with the metabolism and the
transporters of its substances, `<model>_liver.xml`. The importer translates every
liver submodel into a metabolism model of the tissue and writes it to `pkdb/models`
with a manifest, from which the library of `voxstrata_models.compose` lists the
models as `pkdb.<model>`.

The translation has one rule: what is outside of the liver is no part of the tissue.
The compartments of the feces and of the intestinal lumen (`OUTSIDE`), their species
and the reactions with one of them are removed, with what only they use (parameters,
rules and ports). The bile stays a phase of the model: what the cell exports into the
bile stays in it, and there is no enterohepatic circulation.

The liver models of pkdb_models follow two conventions the translation relies on and
checks: the cell exports into the bile and only the bile into the feces or the
lumen, so that the removal takes no elimination out of the cell; and every model has
the basolateral and the apical membrane, `MEMBRANES`, with an area.

`synchronize` brings `pkdb/models` in line with a checkout of pkdb_models: it writes
the models which are new or changed and removes the ones which are gone, so that a
second run changes nothing.
"""

import hashlib
import json
import math
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict

import libsbml

#: the compartments outside of the liver, which are no part of the tissue: the feces
#: and the intestinal lumen
OUTSIDE = ("Vfeces", "Vlumen", "Vduodenum")
#: the membranes of every liver model: basolateral (sinusoidal), apical (canalicular)
MEMBRANES = ("Vbaso", "Vapical")
#: the directory of the imported models
MODELS = Path(__file__).parent / "models"
#: the manifest of the imported models
MANIFEST = MODELS / "manifest.json"
#: the format of the manifest
FORMAT = "voxstrata.pkdb-import/1"
#: where the liver submodels are in a checkout of pkdb_models
PATTERN = "pkdb_models/models/*/models/output/models/*_liver*.xml"
#: liver models which are no single hepatocyte: the zonated livers
SKIPPED = ("zonated",)


class Entry(TypedDict):
    """An imported model in the manifest.

    Attributes:
        id: the id of the model, the name of its file.
        name: the name of the SBML model.
        source: the path of the model in pkdb_models.
        sha256: the hash of the source file.
        removed: what the translation removed, see `Removed`.
    """

    id: str
    name: str
    source: str
    sha256: str
    removed: dict[str, list[str]]


class Manifest(TypedDict):
    """The imported models and the commit of pkdb_models they are from."""

    format: str
    revision: str | None
    models: list[Entry]


class TranslationError(ValueError):
    """A liver model cannot be translated."""


@dataclass
class Removed:
    """What the translation removed from a model, sorted ids per class.

    Attributes:
        compartments: the compartments outside of the liver.
        species: their species.
        reactions: the reactions with one of these species.
        parameters: the parameters only the removed elements used.
        rules: the variables of the rules and initial assignments removed.
        ports: the ports of the removed elements.
    """

    compartments: list[str] = field(default_factory=list)
    species: list[str] = field(default_factory=list)
    reactions: list[str] = field(default_factory=list)
    parameters: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)
    ports: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, list[str]]:
        """Get the non-empty classes as JSON."""
        return {key: value for key, value in vars(self).items() if value}


def _names(math: libsbml.ASTNode | None) -> set[str]:
    """Get the ids a formula names."""
    if math is None:
        return set()
    names = {math.getName()} if math.isName() else set()
    for k in range(math.getNumChildren()):
        names |= _names(math.getChild(k))
    return names


def _formulas(model: libsbml.Model) -> list[set[str]]:
    """Get the ids of every formula of a model."""
    maths = [rule.getMath() for rule in model.getListOfRules()]
    maths += [a.getMath() for a in model.getListOfInitialAssignments()]
    maths += [
        r.getKineticLaw().getMath()
        for r in model.getListOfReactions()
        if r.isSetKineticLaw()
    ]
    return [_names(math) for math in maths]


def _referenced(model: libsbml.Model) -> set[str]:
    """Get the ids the formulas, species and reactions of a model name."""
    names: set[str] = set()
    for formula in _formulas(model):
        names |= formula
    for species in model.getListOfSpecies():
        names.add(species.getCompartment())
        if species.isSetConversionFactor():
            names.add(species.getConversionFactor())
    for reaction in model.getListOfReactions():
        names |= {ref.getSpecies() for ref in _participants(reaction)}
    return names


def _participants(reaction: libsbml.Reaction) -> list[libsbml.SimpleSpeciesReference]:
    """Get the reactants, products and modifiers of a reaction."""
    return [
        *reaction.getListOfReactants(),
        *reaction.getListOfProducts(),
        *reaction.getListOfModifiers(),
    ]


def _remove_rules(model: libsbml.Model, gone: set[str]) -> list[str]:
    """Remove the rules and initial assignments of or with removed ids."""
    variables: list[str] = []
    for rule in list(model.getListOfRules()):
        if rule.getVariable() in gone or _names(rule.getMath()) & gone:
            variables.append(rule.getVariable())
            rule.removeFromParentAndDelete()
    for assignment in list(model.getListOfInitialAssignments()):
        if assignment.getSymbol() in gone or _names(assignment.getMath()) & gone:
            variables.append(assignment.getSymbol())
            assignment.removeFromParentAndDelete()
    return variables


def translate(document: libsbml.SBMLDocument) -> Removed:
    """Translate a liver model of pkdb_models into a metabolism model, in place.

    Raises:
        TranslationError: if what stays of the model depends on what is removed, or
            a removed reaction takes its substrate from the cell and not from the
            bile.
    """
    model = document.getModel()
    removed = Removed()
    outside = [sid for sid in OUTSIDE if model.getCompartment(sid) is not None]
    if not outside:
        return removed
    before = _referenced(model)

    species = {
        s.getId() for s in model.getListOfSpecies() if s.getCompartment() in outside
    }
    gone = {*outside, *species}
    for reaction in list(model.getListOfReactions()):
        if not {ref.getSpecies() for ref in _participants(reaction)} & species:
            continue
        removed.reactions.append(reaction.getId())
        substrates = [
            model.getSpecies(ref.getSpecies()).getCompartment()
            for ref in reaction.getListOfReactants()
        ]
        if any(c not in outside and not c.startswith("Vbi") for c in substrates):
            raise TranslationError(
                f"'{model.getId()}': the reaction '{reaction.getId()}' leaves the "
                f"liver without the bile; its removal would take the elimination "
                f"out of the cell. Route it through the bile in pkdb_models."
            )
        gone.add(reaction.getId())
        reaction.removeFromParentAndDelete()
    for sid in sorted(species):
        model.removeSpecies(sid)
    for sid in outside:
        model.removeCompartment(sid)
    removed.compartments = outside
    removed.species = sorted(species)

    # what the removed elements defined is gone with them, then what only they used
    while True:
        variables = _remove_rules(model, gone)
        defined = {
            sid for sid in variables if sid not in gone and model.getParameter(sid)
        }
        kept = [sid for sid in variables if sid not in gone and sid not in defined]
        if kept:
            raise TranslationError(
                f"'{model.getId()}': the definition of {sorted(kept)} depends on the "
                f"removed compartments."
            )
        removed.rules.extend(variables)
        now = _referenced(model)
        ruled = {rule.getVariable() for rule in model.getListOfRules()}
        orphans = {
            p.getId()
            for p in model.getListOfParameters()
            if p.getId() in before and p.getId() not in now and p.getId() not in ruled
        }
        new = (defined | orphans) - gone
        if not new and not variables:
            break
        for sid in new:
            model.removeParameter(sid)
            removed.parameters.append(sid)
        gone |= new
        if not new:
            break

    for names in _formulas(model):
        if names & gone:
            raise TranslationError(
                f"'{model.getId()}': a formula depends on the removed "
                f"{sorted(names & gone)}."
            )
    if any(
        _names(trigger) & gone
        for event in model.getListOfEvents()
        for trigger in [event.getTrigger().getMath() if event.isSetTrigger() else None]
    ):
        raise TranslationError(
            f"'{model.getId()}': an event depends on the removed elements."
        )

    plugin = model.getPlugin("comp")
    if plugin is not None:
        for port in list(plugin.getListOfPorts()):
            if port.getIdRef() in gone:
                removed.ports.append(port.getId())
                port.removeFromParentAndDelete()

    for key in ("reactions", "parameters", "rules", "ports"):
        setattr(removed, key, sorted(set(getattr(removed, key))))
    return removed


def check_membranes(model: libsbml.Model) -> None:
    """Check that a liver model has its membranes with an area.

    Raises:
        TranslationError: for a missing membrane or one without an area.
    """
    for sid in MEMBRANES:
        membrane = model.getCompartment(sid)
        if (
            membrane is None
            or not membrane.isSetSize()
            or math.isnan(membrane.getSize())
        ):
            raise TranslationError(
                f"'{model.getId()}': the membrane '{sid}' is missing or has no area."
            )


@dataclass(frozen=True)
class Source:
    """A liver model of a checkout of pkdb_models."""

    path: Path
    relative: str

    @property
    def id(self) -> str:
        """The id of the model, the name of its file."""
        return self.path.stem


def sources(checkout: Path) -> list[Source]:
    """Get the liver models of a checkout of pkdb_models, sorted by their id.

    Raises:
        FileNotFoundError: if the checkout has no liver model.
    """
    found = [
        Source(path, path.relative_to(checkout).as_posix())
        for path in checkout.glob(PATTERN)
        if not any(word in path.stem for word in SKIPPED)
    ]
    if not found:
        raise FileNotFoundError(
            f"No liver model in '{checkout}' ('{PATTERN}'): is it a checkout of "
            f"pkdb_models?"
        )
    return sorted(found, key=lambda source: source.id)


def _read(path: Path) -> libsbml.SBMLDocument:
    """Read an SBML file.

    Raises:
        TranslationError: for a file which is no valid SBML.
    """
    document = libsbml.readSBMLFromFile(str(path))
    if document.getModel() is None or document.getNumErrors(libsbml.LIBSBML_SEV_ERROR):
        raise TranslationError(f"'{path}' is no valid SBML model.")
    return document


def _check(document: libsbml.SBMLDocument, model_id: str) -> None:
    """Check that a translated model is valid SBML.

    Raises:
        TranslationError: with the errors of libsbml.
    """
    document.setConsistencyChecks(libsbml.LIBSBML_CAT_UNITS_CONSISTENCY, False)
    document.checkConsistency()
    errors = [
        document.getError(k).getMessage().strip()
        for k in range(document.getNumErrors())
        if document.getError(k).getSeverity() >= libsbml.LIBSBML_SEV_ERROR
    ]
    if errors:
        raise TranslationError(f"'{model_id}' is invalid: {errors[0]}")


def convert(source: Source) -> tuple[str, Entry]:
    """Translate a liver model: get its SBML and its entry of the manifest."""
    document = _read(source.path)
    # the level and version of the library, so that the models compose
    if (document.getLevel(), document.getVersion()) != (
        3,
        2,
    ) and not document.setLevelAndVersion(3, 2, False):
        raise TranslationError(f"'{source.id}' does not convert to SBML L3V2.")
    removed = translate(document)
    model = document.getModel()
    check_membranes(model)
    _check(document, source.id)
    entry: Entry = {
        "id": source.id,
        "name": model.getName() or source.id,
        "source": source.relative,
        "sha256": hashlib.sha256(source.path.read_bytes()).hexdigest(),
        "removed": removed.to_json(),
    }
    return libsbml.writeSBMLToString(document), entry


def revision(checkout: Path) -> str | None:
    """Get the commit of a checkout, None if it is no git repository."""
    try:
        result = subprocess.run(
            ["git", "-C", str(checkout), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except OSError, subprocess.CalledProcessError:
        return None
    return result.stdout.strip() or None


def manifest(path: Path = MANIFEST) -> Manifest:
    """Read the manifest of the imported models, an empty one if there is none."""
    if not path.exists():
        return {"format": FORMAT, "revision": None, "models": []}
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class Result:
    """What a synchronization did, or would do with `check`.

    Attributes:
        added: the models which are new.
        updated: the models whose source or translation changed.
        removed: the models which are gone from pkdb_models.
        unchanged: the models which are up to date.
        failed: the models which cannot be translated, with the reason.
    """

    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    failed: dict[str, str] = field(default_factory=dict)

    @property
    def changed(self) -> bool:
        """Whether the imported models differ from pkdb_models."""
        return bool(self.added or self.updated or self.removed)


def synchronize(
    checkout: Path,
    target: Path = MODELS,
    only: list[str] | None = None,
    check: bool = False,
) -> Result:
    """Bring the imported models in line with a checkout of pkdb_models.

    A model which cannot be translated is reported and keeps its imported version.

    Args:
        checkout: the root of a checkout of pkdb_models.
        target: the directory of the imported models.
        only: the ids of the models to synchronize, all if None; the other models
            stay as they are.
        check: report what would change and write nothing.

    Raises:
        FileNotFoundError: if the checkout has no liver model.
        KeyError: for an id of `only` which is no liver model of the checkout.
    """
    found = {source.id: source for source in sources(checkout)}
    if only is not None:
        unknown = sorted(set(only) - set(found))
        if unknown:
            raise KeyError(f"No liver model {unknown} in '{checkout}'.")
    path = target / "manifest.json"
    old = {entry["id"]: entry for entry in manifest(path)["models"]}
    entries = dict(old)
    result = Result()
    texts: dict[str, str] = {}

    for model_id, source in found.items():
        if only is not None and model_id not in only:
            continue
        try:
            text, entry = convert(source)
        except TranslationError as err:
            result.failed[model_id] = str(err)
            continue
        file = target / f"{model_id}.xml"
        current = file.read_text(encoding="utf-8") if file.exists() else None
        if current == text and old.get(model_id) == entry:
            result.unchanged.append(model_id)
            continue
        (result.updated if model_id in old else result.added).append(model_id)
        entries[model_id] = entry
        texts[model_id] = text

    if only is None:
        result.removed = sorted(set(old) - set(found))
        for model_id in result.removed:
            del entries[model_id]

    if check:
        return result
    target.mkdir(parents=True, exist_ok=True)
    for model_id, text in texts.items():
        (target / f"{model_id}.xml").write_text(text, encoding="utf-8")
    for model_id in result.removed:
        (target / f"{model_id}.xml").unlink(missing_ok=True)
    if result.changed or not path.exists():
        content: Manifest = {
            "format": FORMAT,
            "revision": revision(checkout),
            "models": [entries[key] for key in sorted(entries)],
        }
        path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    return result
