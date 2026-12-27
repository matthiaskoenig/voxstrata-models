"""Import the liver models of pkdb_models as metabolism models of the library.

A PBPK model of pkdb_models has a liver with the metabolism and the transporters of
its substances. The importer translates every liver into a metabolism model of the
tissue and writes it to `liver/pbpkpd` with a manifest, from which the library of
`voxstrata_models.compose` lists the models as `pkdb.<model>_liver`.

Every model of pkdb_models is built with the PBPK library of pkpdsim: its liver is
in the body model, `<model>_body_flat.xml`, from which `voxstrata_models.pkdb.body`
takes it. What is outside of the liver is no part of the tissue: the body, the blood
flow through the liver and what drains the bile are removed. The bile stays a phase
of the model: what the cell exports into the bile stays in it, and there is no
enterohepatic circulation. The models are read, translated, validated and written
with the comp API of sbmlsim-core (`sbmlsim_core.sbml.CompDocument`).

A liver with explicit cell membranes has the basolateral and the apical membrane,
`MEMBRANES`, with an area.

`synchronize` brings `liver/pbpkpd` in line with a checkout of pkdb_models: it writes
new or changed models and removes retired main-package models. Optional OSP
exports survive a checkout without the corresponding local build artifacts.
"""

import hashlib
import json
import math
import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypedDict

from sbmlsim.simulator import Simulator
from sbmlsim_core import sbml

from voxstrata_models.common.annotations import MEMBRANES
from voxstrata_models.common.document import INDENT, ids, real
from voxstrata_models.pkdb import body
from voxstrata_models.pkdb.body import Excluded, TranslationError

__all__ = ["Excluded", "TranslationError"]

# Earlier pkpdsim exports abbreviate local compartment IDs. Keep species,
# organ parameters and blood pools in the source model's namespace.
_LEGACY_VOLUMES = {
    "Vpl": "Vplasma",
    "Vbc": "Verythrocytes",
    "Vis": "Vinterstitial",
    "Vic": "Vcell",
    "Vti": "Vtissue",
    "Vor": "Vorgan",
}

#: Human-facing names follow the native liver factories.
LIVER_NAMES = {
    "Vplasma": "plasma",
    "Verythrocytes": "erythrocytes",
    "Vinterstitial": "interstitial fluid",
    "Vcell": "hepatocytes",
    "Vbile": "bile",
    "Vtissue": "liver tissue",
    "Vorgan": "whole liver",
    **{sid: f"{side} plasma membrane" for sid, side in MEMBRANES.items()},
}
#: the directory of the imported models
MODELS = Path(__file__).parents[1] / "liver" / "pbpkpd"
#: the manifest of the imported models
MANIFEST = MODELS / "manifest.json"
#: the format of the manifest
FORMAT = "voxstrata.pkdb-import/3"
#: where the models of a package are in a checkout of pkdb_models
DIRECTORY = "pkdb_models/models/*/models/output/models"
#: the flat body models, with the liver of the PBPK library; the body of another
#: sex, `<model>_body_female_flat.xml`, has the same liver with other values
BODY_SUFFIX = "_body_flat"
BODY_PATTERN = f"{DIRECTORY}/*{BODY_SUFFIX}.xml"
#: how close a value of an imported liver is to the one of the body, relative
TOLERANCE = 1e-9


class Entry(TypedDict):
    """An imported model in the manifest.

    Attributes:
        id: the id of the model, the name of its file.
        name: the name of the SBML model.
        source: the path of the flat body model in pkdb_models.
        sha256: the hash of the source file.
        removed: what the translation removed, see `Removed`.
        frozen: the parameters of the body which change in time and are constants
            of the liver, with their value at the start.
    """

    id: str
    name: str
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
    """What takes a substance out of the liver and was removed, by the ids of the body.

    The rest of the body is not listed.

    Attributes:
        reactions: the reactions which drain the bile.
        flows: the reactions of the blood flow through the liver.
    """

    reactions: list[str] = field(default_factory=list)
    flows: list[str] = field(default_factory=list)

    def to_json(self) -> dict[str, list[str]]:
        """Get the non-empty classes as JSON."""
        return {key: value for key, value in vars(self).items() if value}


def check_membranes(document: sbml.CompDocument) -> None:
    """Check that the membranes of a liver model have an area.

    A liver has the membranes with explicit cell membranes only: the ones it has
    are checked.

    Raises:
        TranslationError: for a membrane which is no compartment with an area.
    """
    for sid in MEMBRANES:
        membrane = document.element(sid)
        if membrane is None:
            continue
        size = None
        if membrane.kind == "compartment":
            size = document.attribute(sid, "size")
        if (
            size is None
            or not math.isfinite(float(size))
            or float(size) <= 0
            or real(document, sid, "spatialDimensions") != 2
        ):
            raise TranslationError(
                f"'{document.model_attribute('id')}': the membrane '{sid}' has no area."
            )


@dataclass(frozen=True)
class Source:
    """A flat body model of a checkout of pkdb_models."""

    path: Path
    relative: str

    @property
    def id(self) -> str:
        """The id of the liver model: `<model>_liver`."""
        return f"{self.path.stem.removesuffix(BODY_SUFFIX)}_liver"


def body_paths(checkout: Path) -> list[Path]:
    """Find standard PBPK bodies, preferring the main package for a shared id.

    Follow the human study registry of pkdb_models.osp and its project layout.
    A study is eligible once its own flat body exists. This keeps raw OSP
    inputs, interaction projects and incomplete conversions out of both
    the liver importer and the whole-body catalogue.
    """
    paths = {path.stem: path for path in checkout.glob(BODY_PATTERN)}
    for study in checkout.glob("pkdb_models/osp/*/study.json"):
        package = study.parent
        path = package / "models" / f"{package.name}{BODY_SUFFIX}.xml"
        if path.is_file():
            paths.setdefault(path.stem, path)
    return [paths[key] for key in sorted(paths)]


def sources(checkout: Path) -> list[Source]:
    """Get the flat body models of a checkout of pkdb_models, sorted by their id.

    Raises:
        FileNotFoundError: if the checkout has no such model.
    """
    found = [
        Source(path, path.relative_to(checkout).as_posix())
        for path in body_paths(checkout)
    ]
    if not found:
        raise FileNotFoundError(
            f"No flat body model in '{checkout}' under pkdb_models/models or "
            "pkdb_models/osp."
        )
    return sorted(found, key=lambda source: source.id)


def _read(path: Path) -> sbml.CompDocument:
    """Read an SBML file.

    Raises:
        TranslationError: for a file which is no SBML model of Level 3.
    """
    try:
        document = sbml.CompDocument(path.read_text(encoding="utf-8"))
        rename = {}
        for sid in ids(document, "compartment"):
            organ, sep, local = sid.rpartition("__")
            base, suffix, rest = local.partition("_")
            if sep and base in _LEGACY_VOLUMES:
                rename[sid] = f"{organ}__{_LEGACY_VOLUMES[base]}{suffix}{rest}"
        if rename:
            document.rename_ids(rename)
        return document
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
        # A newly localized reaction has a fixed reference surface. Check
        # that surface too, while retaining every measured area from the source.
        fallback = 1.0 if sid in MEMBRANES else math.nan
        expected = values.get(body.PREFIX + sid, values.get(sid, fallback))
        if math.isnan(expected) and math.isnan(value):
            continue
        if not math.isclose(value, expected, rel_tol=TOLERANCE):
            raise TranslationError(
                f"'{model_id}': '{sid}' is {value} in the liver and {expected} in "
                f"the body."
            )


def _volume_notes(document: sbml.CompDocument) -> None:
    """Update shorthand in XHTML equations, which SBML ID renaming leaves alone."""
    names = _LEGACY_VOLUMES | {
        "Vpl_" + sid.removeprefix(body.CAPACITY): sid
        for sid in ids(document, "compartment")
        if sid.startswith(body.CAPACITY)
    }
    pattern = re.compile(r"\b(?:" + "|".join(names) + r")\b")
    for element in document.elements():
        if (
            element.kind not in {"compartment", "reaction", "parameter", "species"}
            or not element.id
        ):
            continue
        notes = document.notes(element.id)
        if notes and pattern.search(notes):
            document.set_notes(pattern.sub(lambda m: names[m[0]], notes), element.id)


def convert(source: Source) -> tuple[str, Entry]:
    """Translate a flat body model into its liver: its SBML and its manifest entry.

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
    values = initial_values(document.to_xml(), source.id)
    name = document.model_attribute("name") or source.id
    liver = body.translate(document, values)
    document.set_model_attribute("id", source.id)
    document.set_model_attribute("name", f"Liver of {name}")
    check_membranes(document)
    for sid, label in LIVER_NAMES.items():
        element = document.element(sid)
        if element is not None and element.kind == "compartment":
            document.set_attribute(sid, "name", label)
    _volume_notes(document)
    _check(document, source.id)
    check_values(document.to_xml(), values, source.id)
    entry: Entry = {
        "id": source.id,
        "name": f"Liver of {name}",
        "source": source.relative,
        "sha256": hashlib.sha256(source.path.read_bytes()).hexdigest(),
        "removed": Removed(reactions=liver.drains, flows=liver.flows).to_json(),
        "frozen": liver.frozen,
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
        FileNotFoundError: if the checkout has no body model.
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
        # OSP flat bodies are optional build outputs. A clean checkout may
        # have the same revision and no local OSP builds at all.
        gone = sorted(
            key
            for key, entry in entries.items()
            if key not in found and not entry["source"].startswith("pkdb_models/osp/")
        )
        for model_id in gone:
            del entries[model_id]
        result.removed = sorted([*result.removed, *gone])
        # Absent build outputs do not retire a study. A populated study
        # registry, however, lets us drop exclusions of removed packages.
        studies = {
            f"{path.parent.name}_liver"
            for path in checkout.glob("pkdb_models/osp/*/study.json")
        }
        exclusions = {
            k: v
            for k, v in exclusions.items()
            if k in found
            or (
                v["source"].startswith("pkdb_models/osp/")
                and (not studies or k in studies)
            )
        }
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
