"""Validate the tissue model factories, licenses and tracked outputs."""

import importlib
import re
from collections.abc import Callable
from pathlib import Path
from types import ModuleType

import libsbml
import pytest
from factory_rebuild import (
    changed_outputs,
    rebuild_diff,
    rebuilt_outputs,
    tracked_files,
    unaccounted_outputs,
)
from pkpdsim.templates import terms_of_use
from pymetadata.omex import Omex
from sbmlsim.licenses import License, license_text
from sbmlutils.io.sbml import validate_sbml

from voxstrata_models.liver.spt.models import templates as spt_templates

PACKAGE_DIR = Path(__file__).parents[2] / "src" / "voxstrata_models" / "liver"
MODELS = sorted(
    path.parents[1].name for path in PACKAGE_DIR.glob("*/models/factory.py")
)

LICENSE_LINE = (
    'This work is licensed under a <a rel="license" '
    'href="https://creativecommons.org/licenses/by-sa/4.0/">Creative Commons '
    "Attribution-ShareAlike 4.0 International License</a>."
)
"""The license line of the terms of use of `pkpdsim.templates`."""

LICENSES: dict[str, tuple[License, str]] = {
    "spt": (License.CC_BY_4_0, spt_templates.license_line),
}
"""The models with other licenses than CC BY-SA 4.0: the Creative Commons license
of the archive and the license line of the notes."""

MIT_COPYRIGHT = re.compile(
    r"Copyright \(c\) (?P<copyright>\d{4}(-\d{4})? Matthias König)\n"
)
"""The first line of the MIT text, the years of the model and its copyright holder."""


def package_module(model: str) -> ModuleType:
    """Get the package of a model."""
    return importlib.import_module(f"voxstrata_models.liver.{model}")


def package_root(model: str) -> Path:
    """Get the folder of the package of a model id."""
    return Path(str(package_module(model).__file__)).parent


def factory_function(model: str) -> Callable[..., object]:
    """Get the function of the factory module which creates the models."""
    module = importlib.import_module(f"{package_module(model).__name__}.models.factory")
    names = [
        name
        for name in vars(module)
        if name.startswith("create_") and name.endswith("models")
    ]
    assert len(names) == 1, f"no unique `create_*models` function: {names}"
    function: Callable[..., object] = getattr(module, names[0])
    return function


@pytest.fixture(scope="module")
def created_dir(model: str, tmp_path_factory: pytest.TempPathFactory) -> Path:
    """Run the factory of a model into a rebuild with the layout of the package.

    The factory writes into the directory of its output in the package,
    `MODEL_BASE_PATH` of the package, relative to the returned root of the
    rebuild; some factories write the COMBINE archive and the license texts into
    its parent.
    """
    out = tmp_path_factory.mktemp(model)
    output_dir = out / package_module(model).MODEL_BASE_PATH.relative_to(
        package_root(model)
    )
    output_dir.mkdir(parents=True)
    factory_function(model)(output_dir)
    return out


@pytest.mark.parametrize("model", MODELS, scope="module")
def test_model_factory(model: str, created_dir: Path) -> None:
    """The created SBML is valid."""
    sbml_paths = sorted(created_dir.rglob("*.xml"))
    assert sbml_paths
    for sbml_path in sbml_paths:
        result = validate_sbml(sbml_path)
        assert result.error_count == 0, sbml_path.name


@pytest.mark.parametrize("model", MODELS, scope="module")
def test_model_archive_licenses(model: str, created_dir: Path) -> None:
    """The COMBINE archive ships the texts of CC BY-SA 4.0 and of MIT.

    The licenses of the models and of the code; a data license (CC BY 4.0 of
    `sbmlsim.licenses`) is no entry of the archive, which carries no data. A model
    of `LICENSES` ships its Creative Commons license instead of CC BY-SA 4.0.
    """
    cc = LICENSES.get(model, (License.CC_BY_SA_4_0, LICENSE_LINE))[0]
    omex_paths = sorted(created_dir.rglob("*.omex"))
    assert len(omex_paths) == 1, f"no single COMBINE archive: {omex_paths}"
    with Omex.from_omex(omex_paths[0]) as omex:
        texts = {
            license: omex.get_path(f"./{license.filename}").read_text(encoding="utf-8")
            for license in (cc, License.MIT)
        }

    assert texts[cc] == license_text(cc)
    match = MIT_COPYRIGHT.match(texts[License.MIT])
    assert match, f"no copyright of Matthias König: {texts[License.MIT][:80]!r}"
    assert texts[License.MIT] == license_text(License.MIT, copyright=match["copyright"])


@pytest.mark.parametrize("model", MODELS, scope="module")
def test_model_notes_license(model: str, created_dir: Path) -> None:
    """The terms of use in the notes of every SBML model contain the license line."""
    sbml_paths = sorted(created_dir.rglob("*.xml"))
    assert sbml_paths
    line = LICENSES.get(model, (License.CC_BY_SA_4_0, LICENSE_LINE))[1]
    without = [
        sbml_path.name
        for sbml_path in sbml_paths
        if line
        not in libsbml.readSBMLFromFile(str(sbml_path)).getModel().getNotesString()
    ]
    assert not without, f"notes without the license line: {without}"


def test_license_line() -> None:
    """The license line is the one of the terms of use of pkpdsim."""
    assert LICENSE_LINE in terms_of_use


@pytest.mark.parametrize("model", MODELS, scope="module")
def test_the_tracked_output_is_what_the_factory_writes(
    model: str, created_dir: Path
) -> None:
    """Every tracked file the factory writes is what it writes now, but for dates.

    A tracked SBML or antimony file of the directory of the factory is written
    by it, and every file it writes is tracked or ignored.
    """
    root = package_root(model)
    outputs = rebuilt_outputs(root, created_dir)
    assert outputs, f"{model}: the factory wrote no tracked file"
    base = package_module(model).MODEL_BASE_PATH.relative_to(root)
    models = {
        path
        for path in tracked_files(root)
        if path.parent == base and path.suffix in {".xml", ".ant"}
    }
    missing = sorted(models - set(outputs))
    assert not missing, (
        f"{model}: tracked, but the factory writes them no more: {missing}"
    )
    # a file the factory writes is tracked output or ignored
    unaccounted = unaccounted_outputs(root, created_dir)
    assert not unaccounted, (
        f"{model}: the factory writes files the package neither tracks nor "
        f"ignores, add or ignore them: {unaccounted}"
    )
    changed = changed_outputs(root, created_dir, outputs)
    assert not changed, (
        f"{model}: the tracked output is not what the factory writes, run "
        "its factory\n" + rebuild_diff(root, created_dir, changed)
    )


@pytest.mark.parametrize("model", MODELS, scope="module")
def test_tpm_archive_has_one_master(model: str, created_dir: Path) -> None:
    """The COMBINE archive of a tpm model has exactly one master model."""
    omex_paths = sorted(created_dir.rglob("*.omex"))
    assert len(omex_paths) == 1
    with Omex.from_omex(omex_paths[0]) as omex:
        masters = [
            entry.location for entry in omex.manifest.entries if entry.master is True
        ]
    assert len(masters) == 1, masters
