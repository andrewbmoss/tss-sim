"""Layer: L4
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-01

A reliability label for the peak estimate (Andrew, 1 January 2027, after ``docs/hmf2-misses.md``).

The peak step can be wrong by 100 to 300 km in hmF2 when the tracked O trace runs past the cusp onto clutter echoes.  The profile it
completes shows this in quantities the retrieval already reports.  This module reads those quantities, scores them with a fixed ridge
logistic rule (``peak_flag_rule``: coefficients fitted on the pinned sweep ``wp7_p3_sweep_defaults2``) and sets ``unreliable`` when the score
is over the threshold that throws away 10 % of the good scenes of that sweep.

It is **reporting only**.  It changes no estimate, no sigma, no measured point and no other flag: ``attach_peak`` adds the record
``flags["peak_flag"]`` to the profile and reads nothing back from it.  A peak with no estimate is labelled unreliable (``reason`` says so).
On the fresh draw ``wp7_p3_flag_fresh`` (1579 in-band scenes, none of which the rule saw) the flag caught 97 % of the misses over 50 km and
threw away 8.8 % of the good profiles; kept profiles have hmF2 RMS 11 and 16 km at 500 and 700 km against 24 and 66 km for all.

``score_of`` works on the quantities alone, so that a stored run row can be scored with :func:`features_from_row` and reproduce the record
exactly (the test does this on the whole fresh draw).
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from tss.l4_retrieval import peak_flag_rule as rule

#: The record's ``version``: changes when the coefficients do.
VERSION = "1.0"


def _f(v: Any) -> float:
    try:
        return float(v)
    except (TypeError, ValueError):
        return float("nan")


def _ratio(a: float, b: float) -> float:
    with np.errstate(divide="ignore", invalid="ignore"):
        return float(np.float64(a) / np.float64(b))


def _fill(v: float, value: float) -> float:
    return v if np.isfinite(v) else value


def _features(q: Mapping[str, float]) -> dict[str, float]:
    """The 21 inputs, in the units and with the missing-value rules of the fit (``scripts/hmf2_miss_flags.py``)."""
    f_top, fo = q["f_top_hz"], q["fo_used_hz"]
    return {
        "hmf2_sigma_km": q["hmf2_sigma_m"] / 1e3,
        "fit_sigma_km": q["fit_sigma_hmf2_m"] / 1e3,
        "model_spread_km": q["model_spread_hmf2_m"] / 1e3,
        "chi2_per_dof": q["chi2_per_dof"],
        "gap_scale_heights": q["gap_scale_heights"],
        "gap_km": q["gap_m"] / 1e3,
        "fit_at_bound": 1.0 if q["fit_at_bound"] else 0.0,
        "fo_disagree_flag": 1.0 if q["fo_disagree"] else 0.0,
        "fo_cusp_vs_ground": _fill(abs(_ratio(q["fo_cusp_hz"] - q["fo_ground_hz"], q["fo_cusp_hz"])), 1.0),
        "cusp_rms_km": _fill(q["cusp_rms_m"] / 1e3, rule.CUSP_FILL_KM),
        "cusp_n_dropped": _fill(q["cusp_n_dropped"], 4.0),
        "lowest_retrieved_km": q["lowest_retrieved_alt_m"] / 1e3,
        "hmf2_est_km": q["hmf2_est_m"] / 1e3,
        "nmf2_rel_sigma": _ratio(q["nmf2_sigma"], q["nmf2_est"]),
        "fo_rel_sigma": _fill(_ratio(q["fo_sigma_hz"], fo), 1.0),
        "scale_height_km": q["scale_height_m"] / 1e3,
        "fo_used_mhz": fo / 1e6,
        "start_mhz": q["f0_hz"] / 1e6,
        "n_traced": q["n_traced"],
        "f_top_over_sweep_top": _ratio(f_top, q["sweep_top_hz"]),
        "fo_extrapolation": _ratio(fo - f_top, f_top),
    }


def score_of(features: Mapping[str, float]) -> float:
    """The fixed rule's score of the 21 inputs (a missing or infinite one takes its median in the fitting set; all are winsorised)."""
    x = np.array([_f(features[k]) for k in rule.FEATURES], dtype=float)
    x = np.where(np.isfinite(x), x, np.array(rule.MEDIAN))
    x = np.clip(x, np.array(rule.LO), np.array(rule.HI))
    z = (x - np.array(rule.MU)) / np.array(rule.SD)
    return float(rule.BETA[0] + np.dot(np.array(rule.BETA[1:]), z))


def record_of(features: Mapping[str, float]) -> dict[str, Any]:
    s = score_of(features)
    return {"version": VERSION, "unreliable": bool(rule.SIGN * s > rule.THRESHOLD), "score": s, "threshold": float(rule.THRESHOLD),
            "budget": float(rule.BUDGET), "reason": "score over threshold"}


_NAMES = ("hmf2_sigma_m", "fit_sigma_hmf2_m", "model_spread_hmf2_m", "chi2_per_dof", "gap_scale_heights", "gap_m", "fit_at_bound", "fo_disagree",
          "fo_cusp_hz", "fo_ground_hz", "cusp_rms_m", "cusp_n_dropped", "lowest_retrieved_alt_m", "hmf2_est_m", "nmf2_sigma", "nmf2_est",
          "fo_sigma_hz", "fo_used_hz", "scale_height_m", "f0_hz", "n_traced", "f_top_hz", "sweep_top_hz")


def features_from_row(row: Mapping[str, Any], *, f_top_hz: float, sweep_top_hz: float) -> dict[str, float]:
    """The inputs from a run row of ``wp6_peak.peak_row`` (column names as stored), the top frequency of the retrieved levels and the sweep top."""
    q: dict[str, Any] = {"hmf2_sigma_m": row["hmf2_sigma_m"], "fit_sigma_hmf2_m": row["fit_sigma_hmf2_m"], "model_spread_hmf2_m": row["model_spread_hmf2_m"],
                         "chi2_per_dof": row["chi2_per_dof"], "gap_scale_heights": row["gap_scale_heights"], "gap_m": row["gap_m"],
                         "fit_at_bound": str(row["fit_at_bound"]) == "True", "fo_disagree": str(row["fo_disagree"]) == "True",
                         "fo_cusp_hz": row["fo_cusp_hz"], "fo_ground_hz": row["fo_ground_hz"], "cusp_rms_m": row["cusp_rms_m"],
                         "cusp_n_dropped": row["cusp_n_dropped"], "lowest_retrieved_alt_m": row["lowest_retrieved_alt_m"],
                         "hmf2_est_m": row["hmf2_est_m"], "nmf2_sigma": row["nmf2_sigma"], "nmf2_est": row["nmf2_est"],
                         "fo_sigma_hz": row["fo_sigma_hz"], "fo_used_hz": row["fo_used_hz"], "scale_height_m": row["scale_height_m"],
                         "f0_hz": row["f0_hz"], "n_traced": row["n_traced"], "f_top_hz": f_top_hz, "sweep_top_hz": sweep_top_hz}
    q = {k: (q[k] if k in ("fit_at_bound", "fo_disagree") else _f(q[k])) for k in _NAMES}
    return _features(q)


def evaluate(profile: Any, ionogram: Any) -> dict[str, Any]:
    """The record for a profile that carries a peak estimate (``attach_peak`` has run) and the ionogram it came from."""
    from tss.constants import plasma_frequency

    pflags = dict(profile.flags or {})
    pk = dict(pflags.get("peak") or {})
    pf = dict(pk.get("flags") or {})
    if not pk or str(pf.get("status", "absent")) != "estimated" or not np.isfinite(_f(pk.get("hmf2_m"))):
        return {"version": VERSION, "unreliable": True, "score": float("nan"), "threshold": float(rule.THRESHOLD), "budget": float(rule.BUDGET),
                "reason": "no peak estimate"}
    ne = np.asarray(profile.ne, dtype=float)
    with np.errstate(invalid="ignore"):
        pfreq = plasma_frequency(np.where(ne > 0.0, ne, np.nan)) if ne.size else np.array([np.nan])
    f_top = float(np.nanmax(pfreq)) if np.isfinite(pfreq).any() else float("nan")
    fr = np.asarray(ionogram.freq_hz, dtype=float)
    vr = np.asarray(ionogram.virtual_range_m, dtype=float)
    r_o = vr[:, 0] if vr.ndim == 2 else vr
    cusp = dict(((ionogram.flags or {}).get("tracker") or {}).get("cusp") or {})
    row = {"hmf2_sigma_m": pk.get("hmf2_sigma_m"), "fit_sigma_hmf2_m": pf.get("fit_sigma_hmf2_m"), "model_spread_hmf2_m": pf.get("model_spread_hmf2_m"),
           "chi2_per_dof": pf.get("chi2_per_dof"), "gap_scale_heights": pf.get("gap_scale_heights"), "gap_m": pf.get("gap_m"),
           "fit_at_bound": bool(pf.get("fit_at_bound", False)), "fo_disagree": bool(pf.get("fo_disagree", False)), "fo_cusp_hz": pf.get("fo_cusp_hz"),
           "fo_ground_hz": pf.get("fo_ground_hz"), "cusp_rms_m": pf.get("cusp_rms_m"), "cusp_n_dropped": cusp.get("n_dropped"),
           "lowest_retrieved_alt_m": pf.get("lowest_retrieved_alt_m"), "hmf2_est_m": pk.get("hmf2_m"), "nmf2_sigma": pk.get("nmf2_sigma"),
           "nmf2_est": pk.get("nmf2"), "fo_sigma_hz": pf.get("fo_sigma_hz"), "fo_used_hz": pf.get("fo_used_hz"), "scale_height_m": pk.get("scale_height_m"),
           "f0_hz": pflags.get("start_plasma_hz"), "n_traced": int(np.count_nonzero(np.isfinite(r_o)))}
    return record_of(features_from_row(row, f_top_hz=f_top, sweep_top_hz=float(np.nanmax(fr)) if fr.size else float("nan")))
