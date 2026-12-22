"""Check the layout and scope of the active tissue model families."""

import ast
import importlib
from pathlib import Path

import pytest
from sbmlsim_core import sbml

TPM = Path(__file__).parents[1] / "src" / "voxstrata_models"
LIVER = TPM / "liver"
MODELS = sorted(path.parents[1].name for path in LIVER.glob("*/models/factory.py"))


def test_tpm_models_exist() -> None:
    """Every supported tissue model family has a factory."""
    assert not list(TPM.rglob("*.composition.json"))
    assert MODELS == [
        "acetaminophen",
        "fat",
        "gdeobdtpa",
        "hcc",
        "hcc_exclusive",
        "hcc_vascular",
        "icg",
        "iri",
        "spt",
        "tumor_growth",
    ]


@pytest.mark.parametrize("model", MODELS)
def test_tpm_models_are_cell_models(model: str) -> None:
    """No whole-body or zonated model and no composed model is in the output."""
    paths = sorted((LIVER / model / "models" / "output").rglob("*.xml"))
    assert paths
    for path in paths:
        assert "body" not in path.name, path.name
        assert "zonated" not in path.name, path.name
        document = sbml.CompDocument(path.read_text(encoding="utf-8"))
        assert document.submodels() == [], path.name
        assert document.model_definitions() == [], path.name


@pytest.mark.parametrize(
    "module",
    sorted(
        ".".join(path.relative_to(TPM.parent).with_suffix("").parts)
        for family in MODELS
        for path in (LIVER / family / "simulations").rglob("*.py")
        if path.name != "__init__.py"
    ),
)
def test_simulation_imports(module: str) -> None:
    """Every active simulation can be imported without running its main script."""
    importlib.import_module(module)


def test_no_pkdb_models_imports() -> None:
    """The package, including shared tools, is independent of pkdb_models."""
    for path in TPM.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                modules = [alias.name for alias in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                modules = [node.module]
            else:
                continue
            assert all(name.split(".")[0] != "pkdb_models" for name in modules), (
                f"{path}:{node.lineno}"
            )
