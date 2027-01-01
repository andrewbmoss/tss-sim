"""The peak-reliability flag (``tss.l4_retrieval.peak_flag``): fixed coefficients, reporting only, and reproducing the fresh draw.

The fixture ``tests/fixtures/peak_flag_rows.csv`` is 159 run rows of the fresh draw (``wp7_p3_flag_fresh``, none of which the coefficients
were fitted on), chosen for nearness to the threshold, at random and for missing inputs, with the score and flag the offline implementation of
``scripts/hmf2_miss_flags.py`` gave.  The module must reproduce both.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from tss.constants import plasma_frequency
from tss.interfaces import DensityProfile, Ionogram
from tss.l0_ionosphere.chapman import chapman_density
from tss.l4_retrieval import peak_flag as pf
from tss.l4_retrieval import peak_flag_rule as rule
from tss.l4_retrieval.peak import attach_peak

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "peak_flag_rows.csv"
NM, HM, HP = 1.2e12, 300.0e3, 120.0e3


def test_the_rule_is_the_frozen_one():
    assert len(rule.FEATURES) == 21 and len(rule.BETA) == 22
    for name in ("MEDIAN", "LO", "HI", "MU", "SD"):
        assert len(getattr(rule, name)) == 21
    assert rule.BUDGET == 0.10 and rule.SIGN == 1.0
    root = Path(__file__).resolve().parents[2] / "data" / "exploratory" / "hmf2_misses" / "flag_rules_frozen.json"
    if root.exists():  # the checked-in source of the module
        c = json.loads(root.read_text(encoding="utf-8"))["combined"]
        assert list(rule.FEATURES) == c["features"] and list(rule.BETA) == c["beta"] and rule.THRESHOLD == c["threshold"]["10"]


def test_it_reproduces_the_scores_and_flags_of_the_fresh_draw():
    d = pd.read_csv(FIXTURE)
    assert len(d) == 159 and d.unreliable.any() and (~d.unreliable).any() and d.drop(columns=["cell", "run_id"]).isna().any().any()
    for _, r in d.iterrows():
        rec = pf.record_of(pf.features_from_row(r, f_top_hz=r.f_top_hz, sweep_top_hz=20.0e6))
        assert rec["score"] == pytest.approx(r.score, abs=1e-9)
        assert rec["unreliable"] is bool(r.unreliable)
        assert rec["budget"] == 0.10 and rec["version"] == pf.VERSION


def test_a_higher_sigma_and_a_bound_fit_raise_the_score():
    r = pd.read_csv(FIXTURE).iloc[0]
    base = pf.features_from_row(r, f_top_hz=r.f_top_hz, sweep_top_hz=20.0e6)
    worse = dict(base, hmf2_sigma_km=base["hmf2_sigma_km"] * 2.0, fit_at_bound=1.0)
    assert pf.score_of(worse) > pf.score_of(base)


def test_missing_inputs_take_the_median_and_extremes_are_winsorised():
    x = {k: math.nan for k in rule.FEATURES}
    assert math.isfinite(pf.score_of(x))
    y = {k: rule.MEDIAN[i] for i, k in enumerate(rule.FEATURES)}
    z = dict(y, hmf2_sigma_km=1.0e9)
    w = dict(y, hmf2_sigma_km=rule.HI[0])
    assert pf.score_of(z) == pytest.approx(pf.score_of(w))


def _res():
    alt = np.linspace(HM + 59.0e3, 550.0e3, 40)
    sig = np.full(40, 220.0)
    prof = DensityProfile(alt_m=alt, ne=chapman_density(alt, NM, HM, HP), alt_sigma_m=sig, alt_cov_m2=np.diag(sig**2),
                          flags={"magnetoionic": True, "alt_sigma_total_m": np.full(40, 400.0).tolist(), "start_plasma_hz": 1.0e6,
                                 "uncertainty": {"sigma_terms_m": {"f0": np.full(40, 150.0).tolist()}}})
    f = np.linspace(0.5e6, 12.0e6, 120)
    r = np.full((120, 2), np.nan)
    r[:80, 0] = 800.0e3
    tracker = {"cusp": {"fo_hz": float(plasma_frequency(NM)) * 1.004, "rms_m": 300.0, "a_m": 0.0, "b_m": 1.0, "n": 8, "n_dropped": 1},
               "ground": {"fo_from_ground_hz": float(plasma_frequency(NM)) * 0.99}}
    ion = Ionogram(freq_hz=f, virtual_range_m=r, snr_db=np.full((120, 2), np.nan), modes=("O", "X"), flags={"tracker": tracker})
    return prof, ion


def test_attach_peak_adds_the_record_and_changes_nothing_else():
    prof, ion = _res()
    out = attach_peak(prof, ion)
    rec = out.flags["peak_flag"]
    assert set(rec) == {"version", "unreliable", "score", "threshold", "budget", "reason"}
    assert isinstance(rec["unreliable"], bool) and math.isfinite(rec["score"])
    # reporting only: the profile, its sigmas and the estimate are what they would be without the record
    np.testing.assert_array_equal(out.alt_m, prof.alt_m)
    np.testing.assert_array_equal(out.ne, prof.ne)
    est = {k: v for k, v in out.flags.items() if k != "peak_flag"}
    assert "peak" in est and est["peak"]["flags"]["status"] == "estimated"
    again = attach_peak(prof, ion)
    assert again.flags["peak"] == out.flags["peak"] and again.flags["peak_flag"] == rec


def test_the_record_is_the_score_of_the_reported_quantities():
    prof, ion = _res()
    out = attach_peak(prof, ion)
    pk = out.flags["peak"]
    row = {"hmf2_sigma_m": pk["hmf2_sigma_m"], **{k: pk["flags"].get(k) for k in
           ("fit_sigma_hmf2_m", "model_spread_hmf2_m", "chi2_per_dof", "gap_scale_heights", "gap_m", "fo_cusp_hz", "fo_ground_hz", "cusp_rms_m",
            "lowest_retrieved_alt_m", "fo_sigma_hz", "fo_used_hz")},
           "fit_at_bound": bool(pk["flags"].get("fit_at_bound")), "fo_disagree": bool(pk["flags"].get("fo_disagree")), "cusp_n_dropped": 1.0,
           "hmf2_est_m": pk["hmf2_m"], "nmf2_sigma": pk["nmf2_sigma"], "nmf2_est": pk["nmf2"], "scale_height_m": pk["scale_height_m"],
           "f0_hz": 1.0e6, "n_traced": 80}
    ne = np.asarray(out.ne)
    want = pf.record_of(pf.features_from_row(row, f_top_hz=float(np.nanmax(plasma_frequency(ne))), sweep_top_hz=12.0e6))
    assert out.flags["peak_flag"]["score"] == pytest.approx(want["score"], abs=1e-9)
    assert out.flags["peak_flag"]["unreliable"] is want["unreliable"]


def test_no_estimate_is_unreliable():
    prof = DensityProfile(alt_m=np.array([]), ne=np.array([]), alt_sigma_m=np.array([]), flags={"magnetoionic": True})
    ion = Ionogram(freq_hz=np.linspace(1e6, 2e6, 5), virtual_range_m=np.full((5, 2), np.nan), snr_db=np.full((5, 2), np.nan), modes=("O", "X"), flags={})
    rec = pf.evaluate(attach_peak(prof, ion), ion)
    assert rec["unreliable"] is True and rec["reason"] == "no peak estimate"
    assert attach_peak(prof, ion).flags["peak_flag"]["unreliable"] is True


def test_a_failing_label_never_stops_the_estimate(monkeypatch):
    prof, ion = _res()

    def boom(*a, **k):
        raise RuntimeError("x")

    monkeypatch.setattr(pf, "evaluate", boom)
    out = attach_peak(prof, ion)
    assert out.flags["peak"]["flags"]["status"] == "estimated"
    assert out.flags["peak_flag"]["unreliable"] is True and out.flags["peak_flag"]["reason"].startswith("flag failed")


def test_the_run_row_carries_the_label():
    from tss.studies import wp6_peak as wp

    prof, ion = _res()
    out = attach_peak(prof, ion)
    ta = np.arange(90.0e3, 2.0e6, 2.0e3)
    from tss.interfaces import IonosphereState

    truth = IonosphereState(alt_m=ta, ne=chapman_density(ta, NM, HM, HP), lat_deg=40.0, lon_deg=0.0, epoch="x", source="t",
                            extra={"plasma_scale_height_km": HP / 1e3})
    row = wp.peak_row(SimpleNamespace(retrieved=out, truth=truth, ionogram=ion))
    assert row["peak_unreliable"] is out.flags["peak_flag"]["unreliable"]
    assert row["peak_flag_score"] == pytest.approx(out.flags["peak_flag"]["score"])
