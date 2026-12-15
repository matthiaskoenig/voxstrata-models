"""Integration with the original flattened lenvatinib PBPK/PD model."""

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from voxstrata_models.hcc_vascular import MODEL_PATH
from voxstrata_models.studies.hcc_pk import DailyPK
from voxstrata_models.studies.hcc_vascular import VascularStudy

DAY = 86400


@pytest.fixture
def body(tmp_path: Path) -> Path:
    source = Path(__file__).parent / "data/lenvatinib/lenvatinib_body_flat.xml.gz"
    path = tmp_path / source.stem
    path.write_bytes(gzip.decompress(source.read_bytes()))
    return path


def test_daily_ode_driver(body: Path, tmp_path: Path) -> None:
    settings = VascularStudy()
    DailyPK(body).write_study(tmp_path, settings.study(0))
    archived = tmp_path / "pk"
    assert (archived / body.name).read_bytes() == body.read_bytes()
    meta = json.loads((archived / "driver.json").read_text())
    assert (
        meta["sha256"]
        == "fa51b5eb62265e855b4912765d8b4c9ee8d2fb99f185159ded186723f01346cf"
    )
    assert meta["sex"] == "male"
    assert meta["preinit_changes"] == {
        "BW": 75,
        "CP_severity": 1,
        "CA_severity": 1,
        "FED": 0,
    }
    assert "PK_20261212_052405__8a168" in meta["fit_ids"]
    events = meta["oral"]["events"]
    assert [event["time_s"] for event in events] == list(range(0, 28 * DAY, DAY))
    for event in events:
        assert event["post_mg"] - event["pre_mg"] == pytest.approx(12)
    profile = pd.read_csv(archived / "profile.csv", index_col="time_s")
    np.testing.assert_array_equal(profile.index, np.arange(0, 28 * DAY + 1, 60))
    assert not profile.loc[0].any()
    # Oral dosing precedes absorption. The second dose sees residual drug.
    assert profile.loc[15 * 60].max() < 1e-14
    arterial = profile.Car_free_lvn_mM
    portal = profile.Cpo_free_lvn_mM
    np.testing.assert_allclose(
        [arterial[7200] * 1e6, portal[7200] * 1e6], [10.73334, 13.90401], rtol=2e-4
    )
    for free, total in ((arterial, profile.Car_lvn_mM), (portal, profile.Cpo_lvn_mM)):
        assert 0 < free[DAY] < free[2 * DAY] < free[28 * DAY]
        assert free[DAY + 7200] > free[7200]
        np.testing.assert_allclose(free[7200] / total[7200], 0.0315012583, rtol=1e-5)
    study = json.loads((tmp_path / "pk-daily.study.json").read_text())
    assert "boundaries" not in study["fields"][0]
    assert study["time"]["dt"] == 60
    assert study["voxel"]["inflow_sampling"] == "step_mean"
    assert study["cells"] == settings.study(0)["cells"]
    assert study["voxel"]["exclusive"] == settings.study(0)["voxel"]["exclusive"]
    streams = study["voxel"]["inflow"]
    assert [stream["tag"] for stream in streams] == ["A_root", "P_root"]
    for stream, expected in zip(streams, (arterial, portal), strict=True):
        assert stream["field"] == "lenvatinib"
        times, levels = np.asarray(stream["points"]).T
        np.testing.assert_array_equal(times, profile.index)
        np.testing.assert_allclose(levels, expected, atol=1e-16)


def test_control_and_patient_settings(body: Path) -> None:
    profile, meta = DailyPK(body, dose_mg=0, weight_kg=60, cp_severity=0).simulate(2)
    assert meta["preinit_changes"]["BW"] == 60
    assert meta["preinit_changes"]["CP_severity"] == 0
    assert not profile.to_numpy().any()
    with pytest.raises(ValueError, match="flat"):
        DailyPK(MODEL_PATH).simulate(1)
