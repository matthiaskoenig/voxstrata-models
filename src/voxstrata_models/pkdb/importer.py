"""Import the liver models of pkdb_models as metabolism models of the library.

A PBPK model of pkdb_models has a liver with the metabolism and the transporters of
its substances. The importer translates every liver into a metabolism model of the
tissue and writes it to `liver/pbpkpd` with a manifest, from which the library of
`voxstrata_models.compose` lists the models as `pkdb.<model>_liver`.

The liver comes in two layouts (`Layout`). A model built with the PBPK library of
pkpdsim has its liver in the body model, `<model>_body_flat.xml`, from which
`voxstrata_models.pkdb.body` takes it. A hand-written model has a liver submodel of
its own, `<model>_liver.xml`, which `translate` takes as it is.

The translation has one rule: what is outside of the liver is no part of the tissue.
Of a liver submodel the compartments of the feces and of the intestinal lumen
(`OUTSIDE`), their species and the reactions with one of them are removed, with what
only they use (parameters, rules and ports). The models are read, translated,
validated and written with the comp API of sbmlsim-core
(`sbmlsim_core.sbml.CompDocument`). The bile stays a phase of the model: what the
cell exports into the bile stays in it, and there is no enterohepatic circulation.

The liver submodels of pkdb_models follow two conventions the translation relies on
and checks: the cell exports into the bile and only the bile into the feces or the
lumen, so that the removal takes no elimination out of the cell; and every model has
the basolateral and the apical membrane, `MEMBRANES`, with an area.

`synchronize` brings `liver/pbpkpd` in line with a checkout of pkdb_models: it writes
the models which are new or changed and removes the ones which are gone, so that a
second run changes nothing.
"""

import hashlib
import json
import math
import subprocess
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path
from typing import TypedDict

from sbmlsim.simulator import Simulator
from sbmlsim_core import sbml

from voxstrata_models.common.document import INDENT
from voxstrata_models.pkdb import body
from voxstrata_models.pkdb.body import Excluded, TranslationError

__all__ = ["Excluded", "TranslationError"]

#: the compartments outside of the liver, which are no part of the tissue: the feces
#: and the intestinal lumen
OUTSIDE = ("Vfeces", "Vlumen", "Vduodenum")
#: the membranes of every liver model: basolateral (sinusoidal), apical (canalicular)
MEMBRANES = ("Vbaso", "Vapical")
#: the directory of the imported models
MODELS = Path(__file__).parents[1] / "liver" / "pbpkpd"
#: the manifest of the imported models
MANIFEST = MODELS / "manifest.json"
#: the format of the manifest
FORMAT = "voxstrata.pkdb-import/2"
#: where the models of a package are in a checkout of pkdb_models
DIRECTORY = "pkdb_models/models/*/models/output/models"
#: the liver submodels of a checkout of pkdb_models
PATTERN = f"{DIRECTORY}/*_liver*.xml"
#: the flat body models, with the liver of the PBPK library; the body of another
#: sex, `<model>_body_female_flat.xml`, has the same liver with other values
BODY_SUFFIX = "_body_flat"
BODY_PATTERN = f"{DIRECTORY}/*{BODY_SUFFIX}.xml"
#: liver models which are no single hepatocyte: the zonated livers
SKIPPED = ("zonated",)
#: how close a value of an imported liver is to the one of the body, relative
TOLERANCE = 1e-9


class Layout(StrEnum):
    """Where the liver of a model of pkdb_models is.

    `LIVER` is a liver submodel of its own, `<model>_liver.xml`, and `BODY` the
    liver of the PBPK library in the flat body model, `<model>_body_flat.xml`.
    """

    LIVER = "liver"
    BODY = "body"


class Entry(TypedDict):
    """An imported model in the manifest.

    Attributes:
        id: the id of the model, the name of its file.
        name: the name of the SBML model.
        layout: where the liver is in pkdb_models, see `Layout`.
        source: the path of the model in pkdb_models.
        sha256: the hash of the source file.
        removed: what the translation removed, see `Removed`.
        frozen: the parameters of the body which change in time and are constants
            of the liver, with their value at the start.
    """

    id: str
    name: str
    layout: str
    source: str
    sha256: str
    removed: dict[str, list[str]]
    frozen: list[str]


class Exclusion(TypedDict):
    """A model of pkdb_models which has no liver to import, with the reason."""

    id: str
    source: str
    reason: str


class Manifest(TypedDict):
    """The imported models and the commit of pkdb_models they are from."""

    format: str
    revision: str | None
    models: list[Entry]
    excluded: list[Exclusion]


@dataclass
class Removed:
    """What the translation removed from a model, sorted ids per class.

    Of a liver in a body model this is what takes a substance out of the liver, by
    the ids of the body: the rest of the body is not listed.

    Attributes:
        compartments: the compartments outside of the liver.
        species: their species.
        reactions: the reactions with one of these species, of a body the ones
            which drain the bile.
        flows: the reactions of the blood flow through the liver of a body.
        parameters: the parameters only the removed elements used.
        rules: the variables of the rules and initial assignments removed.
        ports: the ports of the removed elements.
    """

    compartments: list[str] = field(default_factory=list)
    species: list[str] = field(default_factory=list)
    reactions: list[str] = field(default_factory=list)
    flows: list[str] = field(default_factory=list)
    parameters: list[str] = field(default_factory=list)
    rules: list[str] = field(default_factory=list)
    ports: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, list[str]]:
        """Get the non-empty classes as JSON."""
        return {key: value for key, value in vars(self).items() if value}


#: the kinds of the elements with a variable: rules and initial assignments
RULES = ("assignmentRule", "rateRule", "initialAssignment")


def translate(document: sbml.CompDocument) -> Removed:
    """Translate a liver model of pkdb_models into a metabolism model, in place.

    The compartments outside of the liver are removed with what depends on them
    (`CompDocument.remove_with_dependents`): their species, the reactions of these
    species, the rules and initial assignments of or with a removed element with the
    parameter they define, the parameters only the removed elements used, and the
    ports of the removed elements.

    Raises:
        TranslationError: if what stays of the model depends on what is removed, or
            a removed reaction takes its substrate from the cell and not from the
            bile. The document is left as it was.
    """
    model_id = document.model_attribute("id")
    removed = Removed()
    kinds = {e.id: e.kind for e in document.elements() if e.id is not None}
    outside = [sid for sid in OUTSIDE if kinds.get(sid) == "compartment"]
    if not outside:
        return removed

    # the compartment of every species: a species has one
    compartment = {
        sid: document.attribute(sid, "compartment") or ""
        for sid, kind in kinds.items()
        if kind == "species"
    }
    species = {sid for sid, c in compartment.items() if c in outside}
    for reaction in (sid for sid, kind in kinds.items() if kind == "reaction"):
        participants = document.participants(reaction)
        if not {p.species for p in participants} & species:
            continue
        substrates = [
            compartment[p.species] for p in participants if p.role == "reactant"
        ]
        if any(c not in outside and not c.startswith("Vbi") for c in substrates):
            raise TranslationError(
                f"'{model_id}': the reaction '{reaction}' leaves the "
                f"liver without the bile; its removal would take the elimination "
                f"out of the cell. Route it through the bile in pkdb_models."
            )

    try:
        removal = document.remove_with_dependents(outside)
    except ValueError as err:
        raise TranslationError(
            f"'{model_id}': what stays of the model depends on the removed "
            f"compartments: {err}"
        ) from err
    removed.compartments = outside
    removed.species = sorted(removal.ids("species"))
    removed.reactions = sorted(removal.ids("reaction"))
    removed.parameters = sorted(removal.ids("parameter"))
    removed.rules = sorted({sid for kind in RULES for sid in removal.ids(kind)})
    removed.ports = sorted(port.id for port in removal.ports)
    return removed


def check_membranes(document: sbml.CompDocument, required: bool = True) -> None:
    """Check that a liver model has its membranes with an area.

    Args:
        document: the liver model.
        required: whether the model must have the membranes; else the ones it has
            are checked. The liver of the PBPK library has them with its cells.

    Raises:
        TranslationError: for a missing membrane or one without an area.
    """
    for sid in MEMBRANES:
        membrane = document.element(sid)
        if membrane is None and not required:
            continue
        size = None
        if membrane is not None and membrane.kind == "compartment":
            size = document.attribute(sid, "size")
        if size is None or math.isnan(float(size)):
            raise TranslationError(
                f"'{document.model_attribute('id')}': the membrane '{sid}' is "
                f"missing or has no area."
            )


@dataclass(frozen=True)
class Source:
    """A model of a checkout of pkdb_models with a liver."""

    path: Path
    relative: str
    layout: Layout = Layout.LIVER

    @property
    def id(self) -> str:
        """The id of the liver model: the name of its file, of a body `<model>_liver`."""
        if self.layout is Layout.BODY:
            return f"{self.path.stem.removesuffix(BODY_SUFFIX)}_liver"
        return self.path.stem


def sources(checkout: Path) -> list[Source]:
    """Get the models of a checkout of pkdb_models with a liver, sorted by their id.

    These are the flat body models with the liver of the PBPK library and, of the
    other packages, the liver submodels: a package with a liver of the library is
    imported from its body, also when it still has a liver submodel.

    Raises:
        FileNotFoundError: if the checkout has no such model.
    """
    submodels = [
        Source(path, path.relative_to(checkout).as_posix())
        for path in checkout.glob(PATTERN)
        if not any(word in path.stem for word in SKIPPED)
    ]
    packages = {source.path.parent for source in submodels}
    found = [
        Source(path, path.relative_to(checkout).as_posix(), Layout.BODY)
        for path in checkout.glob(BODY_PATTERN)
        if path.parent not in packages or body.is_library(_read(path))
    ]
    bodies = {source.path.parent for source in found}
    found += [source for source in submodels if source.path.parent not in bodies]
    if not found:
        raise FileNotFoundError(
            f"No liver model in '{checkout}' ('{PATTERN}', '{BODY_PATTERN}'): is it "
            f"a checkout of pkdb_models?"
        )
    return sorted(found, key=lambda source: source.id)


def _read(path: Path) -> sbml.CompDocument:
    """Read an SBML file.

    Raises:
        TranslationError: for a file which is no SBML model of Level 3.
    """
    try:
        return sbml.CompDocument(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as err:
        raise TranslationError(f"'{path}' is no valid SBML model: {err}") from err


def _check(document: sbml.CompDocument, model_id: str) -> None:
    """Check that a translated model is valid SBML.

    Raises:
        TranslationError: with the first reference of the package which does not
            resolve, or the first error of the validation without the units.
    """
    errors = document.check()
    if not errors:
        report = sbml.validate(document.to_xml(), options={"units_consistency": False})
        errors = [
            " ".join(finding["message"].split())
            for finding in report["findings"]
            if finding["severity"] == "error"
        ]
    if errors:
        raise TranslationError(f"'{model_id}' is invalid: {errors[0]}")


def initial_values(text: str, model_id: str) -> dict[str, float]:
    """Get the values of a model at its start, by the ids of its elements.

    These are the values of the parameters and the compartments and the
    concentrations of the species, after the initial assignments and the rules,
    which the engine of sbmlsim evaluates.

    Raises:
        TranslationError: for a model the engine does not load.
    """
    try:
        model = Simulator(n_workers=1).load(text)
        stepper = model.loaded.stepper(model.request_settings(), None)
        symbols = model.symbols
        ids = sorted(symbols.parameters | symbols.compartments | symbols.species)
        values = stepper.values(
            [f"[{sid}]" if sid in symbols.species else sid for sid in ids]
        )
    except Exception as err:
        raise TranslationError(f"'{model_id}' does not load: {err}") from err
    return {sid: float(value) for sid, value in zip(ids, values, strict=True)}


def check_values(text: str, values: dict[str, float], model_id: str) -> None:
    """Check that a liver has the values of its body, at the start of a simulation.

    Raises:
        TranslationError: with the first parameter, compartment or species whose
            value differs.
    """
    for sid, value in initial_values(text, model_id).items():
        expected = values.get(body.PREFIX + sid, values.get(sid, math.nan))
        if math.isnan(expected) and math.isnan(value):
            continue
        if not math.isclose(value, expected, rel_tol=TOLERANCE):
            raise TranslationError(
                f"'{model_id}': '{sid}' is {value} in the liver and {expected} in "
                f"the body."
            )


def _convert_body(document: sbml.CompDocument, source: Source) -> tuple[Removed, list]:
    """Translate a flat body model into its liver: what was removed and frozen."""
    values = initial_values(document.to_xml(), source.id)
    name = document.model_attribute("name") or source.id
    liver = body.translate(document, values)
    document.set_model_attribute("id", source.id)
    document.set_model_attribute("name", f"Liver of {name}")
    check_membranes(document, required=False)
    _check(document, source.id)
    check_values(document.to_xml(), values, source.id)
    return Removed(reactions=liver.drains, flows=liver.flows), liver.frozen


def convert(source: Source) -> tuple[str, Entry]:
    """Translate the liver of a model: get its SBML and its entry of the manifest.

    Raises:
        Excluded: for a body model without a liver to import.
        TranslationError: for a liver which cannot be translated.
    """
    document = _read(source.path)
    # the level and version of the library, so that the models compose
    if document.version != 2:
        try:
            document.set_version(2)
        except ValueError as err:
            raise TranslationError(
                f"'{source.id}' does not convert to SBML L3V2: {err}"
            ) from err
    frozen: list[str] = []
    if source.layout is Layout.BODY:
        removed, frozen = _convert_body(document, source)
    else:
        removed = translate(document)
        check_membranes(document)
        _check(document, source.id)
    entry: Entry = {
        "id": source.id,
        "name": document.model_attribute("name") or source.id,
        "layout": source.layout.value,
        "source": source.relative,
        "sha256": hashlib.sha256(source.path.read_bytes()).hexdigest(),
        "removed": removed.to_json(),
        "frozen": frozen,
    }
    return document.to_xml(indent=INDENT), entry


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
        return {"format": FORMAT, "revision": None, "models": [], "excluded": []}
    content = json.loads(path.read_text(encoding="utf-8"))
    content.setdefault("excluded", [])
    return content


@dataclass
class Result:
    """What a synchronization did, or would do with `check`.

    Attributes:
        added: the models which are new.
        updated: the models whose source or translation changed.
        removed: the models which are gone from pkdb_models, or have no liver to
            import any more.
        unchanged: the models which are up to date.
        excluded: the models without a liver to import, with the reason.
        failed: the models which cannot be translated, with the reason.
        stale: whether the manifest differs in what it excludes.
    """

    added: list[str] = field(default_factory=list)
    updated: list[str] = field(default_factory=list)
    removed: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    excluded: dict[str, str] = field(default_factory=dict)
    failed: dict[str, str] = field(default_factory=dict)
    stale: bool = False

    @property
    def changed(self) -> bool:
        """Whether the imported models differ from pkdb_models."""
        return bool(self.added or self.updated or self.removed or self.stale)


def synchronize(
    checkout: Path,
    target: Path = MODELS,
    only: list[str] | None = None,
    check: bool = False,
) -> Result:
    """Bring the imported models in line with a checkout of pkdb_models.

    A model which cannot be translated is reported and keeps its imported version.
    A model without a liver to import is listed in the manifest with the reason.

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
    before = manifest(path)
    old = {entry["id"]: entry for entry in before["models"]}
    entries = dict(old)
    exclusions = {entry["id"]: entry for entry in before["excluded"]}
    result = Result()
    texts: dict[str, str] = {}

    for model_id, source in found.items():
        if only is not None and model_id not in only:
            continue
        exclusions.pop(model_id, None)
        try:
            text, entry = convert(source)
        except Excluded as reason:
            result.excluded[model_id] = str(reason)
            exclusions[model_id] = {
                "id": model_id,
                "source": source.relative,
                "reason": str(reason),
            }
            if entries.pop(model_id, None) is not None:
                result.removed.append(model_id)
            continue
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
        gone = sorted(set(entries) - set(found))
        for model_id in gone:
            del entries[model_id]
        result.removed = sorted([*result.removed, *gone])
        exclusions = {k: v for k, v in exclusions.items() if k in found}
    excluded = [exclusions[key] for key in sorted(exclusions)]
    result.stale = excluded != before["excluded"] or before["format"] != FORMAT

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
            "excluded": excluded,
        }
        path.write_text(json.dumps(content, indent=2) + "\n", encoding="utf-8")
    return result
