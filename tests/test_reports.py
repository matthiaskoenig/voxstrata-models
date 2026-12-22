"""Integration tests of model discovery, report downloads and simulated data."""

import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from voxstrata_models import reports


def test_reports_cover_packaged_models(tmp_path: Path) -> None:
    families = {p.parents[1] for p in reports.PACKAGE.glob("liver/*/models/factory.py")}
    assert {family.name for family in families} == set(reports.FAMILIES)
    sources = {
        Path(family.name) / p.name: p.read_bytes()
        for family in families
        for p in (family / "models/output").rglob("*.xml")
    }
    reports.generate_reports(tmp_path)
    assert {
        p.relative_to(tmp_path): p.read_bytes() for p in tmp_path.glob("*/*.xml")
    } == sources

    # Starting at the index, follow every local link and check for orphan files.
    pending = [tmp_path / "index.md"]
    seen = set()
    while pending:
        path = pending.pop()
        assert path.stat().st_size
        if path.suffix == ".md" and path not in seen:
            for href in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if not href.startswith("https://"):
                    pending.append(path.parent / href)
        seen.add(path)
    assert seen == {p for p in tmp_path.rglob("*") if p.is_file()}
    for xml in sources:
        path = tmp_path / xml
        run = json.loads(path.with_suffix(".json").read_text())
        assert run["sha256"] == hashlib.sha256(sources[xml]).hexdigest()
        assert run["model"] == xml.stem
        assert run["solver"]["relative_tolerance"] > 0
        assert run["versions"]["sbmlsim-core"]
        frame = pd.read_csv(path.with_suffix(".csv"))
        assert set(frame) == set(run["units"])
        assert np.isfinite(frame.to_numpy()).all()
        np.testing.assert_allclose(
            frame["time"], np.linspace(run["start"], run["end"], run["steps"] + 1)
        )
        assert ("balance" in run) == (xml.stem in {"spt_liver", "spt_liver_cell"})
        if "balance" in run:
            total = frame[run["balance"]["species"]].sum(axis=1)
            np.testing.assert_allclose(total, run["balance"]["initial"], rtol=1e-9)
            assert run["balance"]["max_abs_drift"] < 1e-9


def test_selected_family(tmp_path: Path) -> None:
    reports.generate_reports(tmp_path, ["iri"])
    assert sorted(p.name for p in tmp_path.iterdir()) == ["index.md", "iri"]
    assert {p.stem for p in (tmp_path / "iri").glob("*.xml")} == {
        "iri_liver",
        "iri_perfusion",
    }


def test_invalid_destination_and_selection(tmp_path: Path) -> None:
    with pytest.raises(ValueError):
        reports.generate_reports(reports.PACKAGE)
    with pytest.raises(ValueError):
        reports.generate_reports(tmp_path, ["deprecated"])
    assert not list(tmp_path.iterdir())


def test_failed_build_preserves_previous_reports(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    index = tmp_path / "index.md"
    index.write_text("previous")
    monkeypatch.setitem(reports.VARIANTS, "iri_liver", reports.FAMILIES["spt"])
    with pytest.raises(RuntimeError, match="iri/iri_liver"):
        reports.generate_reports(tmp_path, ["fat", "iri"])
    assert index.read_text() == "previous"
    assert list(tmp_path.iterdir()) == [index]
