"""The ``wp6_campaign`` harness (WP6 Phase 1b): its case list and its outputs.

The case list is what the plan fixes: six Chapman profiles by five seeds with
clutter on and off, the 400-record ISIS-1 development sample of WP4 Phase 6, and
the exponential cases.  The slow tests run a Chapman profile and an ISIS-1
record through the chain with the uncertainty switch on and hold the scores to
those of the studies they reproduce (``wp4_campaign``, ``isis1_retrieval``): the
switch must change no number.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from tss.studies import STUDIES
from tss.studies import wp6_campaign as wc


def test_the_study_is_registered_for_wp6():
    s = STUDIES["wp6_campaign"]
    assert s.work_packages == ("WP6",) and "SCI-18" in s.requirements


def test_the_chain_cases_are_those_of_the_plan():
    jobs = wc.job_list({**wc.DEFAULTS}, 7790)
    chapman = [j for j in jobs if j[0] == "chapman"]
    isis = [j for j in jobs if j[0] == "isis"]
    assert len(chapman) == 6 * 5 * 2 and len(isis) == 400 * 2
    assert {j[2] for j in chapman} == {1, 2, 3, 4, 5}
    assert {j[3] for j in jobs} == {"on", "off"}
    assert len({wc.run_id(j) for j in jobs}) == len(jobs), "run ids are unique"


def test_the_isis_sample_is_the_wp4_phase_6_draw():
    idx = wc.isis_sample_indices(7790, 400, 20261105)
    expect = sorted(int(i) for i in np.random.default_rng(20261105).choice(7790, 400, replace=False))
    assert idx == expect and len(set(idx)) == 400 and max(idx) < 7790
    assert wc.isis_sample_indices(7790, 0, 20261105) == []


def test_the_isis_noise_seed_is_the_record_index_plus_one():
    jobs = wc.job_list({**wc.DEFAULTS, "isis_indices": [7, 9], "profiles": ["smoke"], "seeds": [1]}, 7790)
    assert [(j[1], j[2]) for j in jobs if j[0] == "isis"] == [(7, 8), (7, 8), (9, 10), (9, 10)]


def test_the_gz_writer_has_no_timestamp(tmp_path):
    rows = [["a", 1, "0.5"], ["b", 2, "nan"]]
    wc._write_gz(tmp_path / "x.csv.gz", ["run_id", "k", "v"], rows)
    first = (tmp_path / "x.csv.gz").read_bytes()
    wc._write_gz(tmp_path / "y.csv.gz", ["run_id", "k", "v"], rows)
    assert first == (tmp_path / "y.csv.gz").read_bytes()
    assert [r["v"] for r in wc.read_gz(tmp_path / "x.csv.gz")] == ["0.5", "nan"]


def test_the_exponential_rows_cover_each_angle():
    rows = wc.exponential_rows([10.0, 70.0])
    assert {r["theta_deg"] for r in rows} == {10.0, 70.0}
    assert all(r["range_m"] > 0 and r["freq_hz"] > r["f0_true_hz"] for r in rows)


def _config():
    from tss.config import load_campaign

    return load_campaign("wp4_campaign").config if "wp4_campaign" in _campaigns() else load_campaign("baseline").config


def _campaigns() -> set[str]:
    return {p.stem for p in (Path(__file__).resolve().parents[2] / "config" / "campaigns").glob("*.yaml")}


@pytest.mark.slow
def test_a_chapman_run_keeps_its_intermediates_and_scores_as_wp4_campaign_does():
    from tss.pipeline import build_tiers
    from tss.studies import base_config
    from tss.studies import wp4_campaign as w

    config = base_config([])
    opts = {**wc.DEFAULTS}
    wc._init(config, opts)
    out = wc.run_job(("chapman", "mid_day_max", 1, "on"))
    run, s, lv = out["run"], out["samples"], out["levels"]
    assert not run["error"] and run["f0_source"] in ("onboard", "lowest_trace")
    assert run["n_levels"] == len(lv["alt_m"]) > 5 and len(s["freq_hz"]) > run["n_traced"]
    # the truth range exists where the tracker found a trace, and the two agree to the tolerance of
    # the wp4_campaign trace match (2 cells and 15 km); the bias inside it is Phase 1b's
    both = np.isfinite(s["truth_range_m"]) & np.isfinite(s["track_range_m"])
    assert np.count_nonzero(both) > 5
    assert np.median(np.abs(s["track_range_m"][both] - s["truth_range_m"][both])) < 2.0e4
    assert np.all(np.isfinite(lv["alt_sigma_m"])) and np.all(np.isfinite(lv["sigma_f0_m"]))
    np.testing.assert_allclose(np.sqrt(lv["sigma_range_m"] ** 2 + lv["sigma_f0_m"] ** 2), lv["alt_sigma_m"], rtol=1e-9)
    # the same run as wp4_campaign's, scored the same: the switch changes no number
    shared = build_tiers({k: v for k, v in config["tiers"].items() if k not in ("l0", "l2")})
    ref = w.run_one("mid_day_max", 1, config=config, configuration="leo_500km_single",
                    clutter=w._clutter_for(config, "on"), shared=shared)
    assert run["sci05"] == ref["sci05"] and run["sci07_m"] == ref["sci07_m"]


@pytest.mark.slow
def test_an_isis_run_scores_as_isis1_retrieval_does():
    from tss.data import spdf_isis
    from tss.studies import base_config
    from tss.studies import isis1_retrieval as iso

    if not spdf_isis.local_ne_path():
        pytest.skip("the ISIS-1 archive is not on this machine")
    config = base_config([])
    wc._init(config, {**wc.DEFAULTS})
    iso._init(config, [4, 5, 6, 7, 8, 9], None)
    ours = wc.run_job(("isis", 49, 50, "on"))["run"]
    ref = iso.run_record(49, "on")
    assert not ours["error"] and not ref["error"]
    assert ours["sci05_span"] == ref["sci05_span"] and ours["sci07_span_m"] == ref["sci07_span_m"]
    assert ours["sci05"] == ref["sci05"]


def _row(folder: str, rid: str) -> dict[str, str]:
    import csv

    path = Path(__file__).resolve().parents[2] / "data" / "reference" / folder / "wp6_campaign_runs.csv"
    with path.open(encoding="utf-8", newline="") as fh:
        return next(r for r in csv.DictReader(fh) if r["run_id"] == rid)


@pytest.mark.slow
@pytest.mark.parametrize(("tracker", "folder"), [({"preset": "legacy"}, "wp5_rebaseline_lam_legacy_campaign"),
                         ({"preset": "pre_freeze", "uh_start": False}, "wp5_rebaseline_lam_both_campaign"),
                          ({"preset": "pre_freeze"}, "wp5_rebaseline_lam_start_fix_campaign")])
def test_the_tracker_defaults_and_the_legacy_preset_reproduce_their_references(tracker, folder):
    """The fixes are on by default since 2026-12-05; ``preset: legacy`` gives back the references made before.

    ``uh_start`` is on by default since 2026-12-12 and the low start and the relaxed rise limit since the freeze of
    2026-12-15; ``preset: pre_freeze`` gives back ``wp6_start_fix_campaign``, and with ``uh_start: false``
    ``trk_both_campaign``.  The frozen defaults have their own test (``test_tracker_freeze.py``).

    The references are those three campaigns made again on the simulator after the lamination field iteration (A-L11,
    21 December 2026), steps ``lam_*_campaign`` of ``scripts/pin_rebaseline.py``.  The originals stay pinned; the
    iteration moves their scores by 1e-6 to 1e-5 relative.

    The run is the one the start offset makes worse (chapman:high_night:4:off), so both
    sides of the change are checked on it.
    """
    from tss.studies import base_config

    config = base_config([])
    config["tiers"] = {**config["tiers"], "l3": {"name": "baseline", "tracker": tracker}}
    wc._init(config, {**wc.DEFAULTS})
    run = wc.run_job(("chapman", "high_night", 4, "off"))["run"]
    ref = _row(folder, "chapman:high_night:4:off")
    assert not run["error"]
    for key in ("sci05", "sci07_m", "f0_hz"):
        assert run[key] == pytest.approx(float(ref[key]), rel=1e-9, abs=1e-9), key
    assert run["f0_method"] == ref["f0_method"] and int(run["n_traced"]) == int(ref["n_traced"])


def test_ground_peaks_are_read_from_json_and_put_on_the_records(tmp_path):
    import json
    from types import SimpleNamespace

    path = tmp_path / "peaks.json"
    path.write_text(json.dumps({"1": {"fof2_mhz": 7.5, "hmf2_km": 310.0, "station": "OT945", "distance_km": 120.0},
                                "9": {"fof2_mhz": 6.0, "hmf2_km": 280.0}}))
    peaks = wc.load_ground_peaks(str(path))
    assert sorted(peaks) == [1, 9]
    records = [SimpleNamespace(extra={}) for _ in range(3)]
    assert wc.apply_ground_peaks(records, peaks) == 1       # record 9 does not exist here
    assert records[1].extra["fof2_ground_mhz"] == 7.5 and records[1].extra["hmf2_ground_km"] == 310.0
    assert records[1].extra["ground_station"] == "OT945" and records[1].extra["ground_distance_km"] == 120.0
    assert "fof2_ground_mhz" not in records[0].extra and "fof2_ground_mhz" not in records[2].extra

