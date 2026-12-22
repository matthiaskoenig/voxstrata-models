"""Build coupled test cases outside the installed model library."""

from pathlib import Path

import pytest

from voxstrata_models.compose import create_composition


@pytest.fixture(scope="session")
def composed_models(tmp_path_factory: pytest.TempPathFactory) -> dict[str, Path]:
    """Build the composition fixtures once per test session."""
    output = tmp_path_factory.mktemp("compositions")
    fixtures = Path(__file__).parent / "data" / "compose"
    paths = sorted(fixtures.glob("*/models/*.composition.json"))
    return {path.stem: path for path in (create_composition(p, output) for p in paths)}
