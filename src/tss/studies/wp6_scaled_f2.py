"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07

WP6, the scaled-F2 test: the peak estimator of Phase 2 on ISIS-2 passes that have a hand-scaled (TOPIST)
profile, scored against TOPIST's scaled foF2 and hmF2.

WHAT IS COMPARED, AND WHAT IT IS NOT
------------------------------------
TOPIST (B. W. Reinisch and colleagues, University of Massachusetts Lowell) scales the O trace of a digitised
topside ionogram, fits a smooth function of height against plasma frequency to it, and reports the foF2 and the
hmF2 of the peak of that function.  The function reaches the peak by a fit to the cusp, as it is scaled, and
not by a measurement of the layer under it.  Our estimator is also a fit to a cusp (a Chapman layer through the
lowest retrieved points, with foF2 from the tracker's cusp).  Two fits to the same trace agreeing is therefore
no proof that either is right, and disagreeing is a difference of inversion and of peak model.  Nothing here is
a truth test; ISIS-2 has no truth for the peak.  The study says this wherever it reports a number.

STAGE A (this study)
--------------------
TOPIST's own O trace (item 14, its frequencies from item 10, the zero entries dropped) is the trace.  It goes
into the magnetoionic lamination retrieval (:class:`tss.l4_retrieval.lamination.MagnetoionicLaminationRetrieval`)
with the field TOPIST used (the gyro-frequency at the satellite and the dip of item 02, a dipole cubic law and a
constant angle), the satellite's height, and the plasma frequency at the satellite (TOPIST's FNS, item 09) as
the start.  Then :func:`tss.l4_retrieval.peak.complete_to_peak` estimates NmF2, hmF2 and the scale height.
Nothing of the tracker is used (there is no ionogram): the range sigma of each sample is
``sqrt((15 km)^2 / 12 + spread^2)``, the quantisation of the ISIS-2 range cell (15 km) and TOPIST's reported
spread of its trace (item 14), which is an assumption of this study and not a calibration.  The uncertainty
switch is on (``with_uncertainty``, uncalibrated, the half-step starting-frequency rule); the total sigma the
peak step reads is the random sigma alone (no bias terms: there is no tracker to bias it).

Three variants of the same passes are run, so that the effect of each choice can be read off:

``as_scaled``
    The trace as TOPIST scaled it, with TOPIST's foF2 in the place of the cusp's.  This is the headline: the
    difference of hmF2 is then the inversion and the peak model, and NmF2 is pinned by foF2.
``free_fo``
    The same trace, no foF2: the peak step fits the density as well as the height.  NmF2 is then a difference
    of its own, against TOPIST's.
``consistent_trace``
    The trace with the samples TOPIST's own function does not reproduce taken out (:func:`consistent_mask`).
    This is a diagnostic: it isolates the inversion from the choice of samples.  It uses TOPIST's profile to
    choose which samples to keep, and so is not an estimate a satellite could make.
``roundtrip``
    A closed-loop check of the inversion alone.  The trace is replaced by the range TOPIST's fitted profile
    implies at the same frequencies (:func:`implied_trace_km`), with TOPIST's foF2 and the same sigmas.  TOPIST's
    profile is then the exact truth of the case, and what is left of a difference is the lamination model
    (its linear steps between sounding frequencies, the first of them from the plasma frequency at the
    satellite to the first sample) and the peak step.  No trace, scaled or not, is involved.

SELECTION
---------
:func:`selectable` is the rule, and it looks at TOPIST's file and at nothing of ours: conclusion code 0 (a
successful inversion, no warning), quality at least 2 (3 and 2 are reported apart), a scaled foF2 and hmF2
above zero, an O-trace cutoff at the satellite below foF2, and at least 10 O-trace points.  Every cached file is
listed in ``wp6_scaled_f2_selection.csv`` with its SHA-256 and the reason it was kept or refused; the files were
cached by ``scripts/fetch_topist_sample.py`` (evenly spaced down the name-sorted listing of four station-years, 40
a cell) before any of this was run.  The passes are grouped by latitude band and light (:func:`classify`) like
the Chapman classes of ``wp4_campaign``, not chosen by them.  The station in a file name is the tape readout
station, not where the satellite was.

STAGE B (the tracker on the ionogram)
-------------------------------------
For the first selected pass of each latitude-band-by-light class whose OS2 ionogram is in the cache (a rule that does
not look at any result), the WP4 tracker is run on the ionogram itself through :mod:`tss.l3_signal.isis_tracking` and
its O and X traces are compared with TOPIST's O trace (:func:`trace_agreement`).  The adapter's changes to the
tracker are listed in that module and in the output; the ground-echo branch is switched off
(``ground_min_frac_hsat`` 9) because on these ionograms it takes a timing stripe for the ground echo and caps the O
trace at 1.5 MHz.  No inversion or peak estimate is made from a tracked trace: the trace is not good enough to give
one a meaning (see the output), and that is a result.

RUNNING
-------
``tss study wp6_scaled_f2 --out results/wp6_scaled_f2 --strict``; the settings are ``wp6_scaled_f2.data_dir``
(default the cache of ``spdf_topist``), ``min_quality``, ``variants``, ``uncertainty``, ``lamina_law`` and ``workers``.

``wp6_scaled_f2.lamina_law`` (default ``"linear_f"``, the law of every pinned result) selects the lamina law of the
inversion (``"log"`` or ``"jackson"``, :class:`tss.l4_retrieval.lamination.LaminationRetrieval`).  The propagated uncertainty is
defined for the default law only, so with another law the uncertainty switch is forced off; compare a run with it off against
one with ``uncertainty: false`` and the default law, not against the pinned run.
"""

from __future__ import annotations

import csv
import hashlib
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

VARIANTS = ("as_scaled", "free_fo", "consistent_trace", "roundtrip")
RANGE_CELL_M = 15.0e3
"""The ISIS-2 standard-resolution range cell (the OS2 ionogram's 15 km bin)."""
MIN_O_POINTS = 10
MAX_PASSES = 60
TRACKER_SETTINGS: dict[str, Any] = {"ground_min_frac_hsat": 9.0}
"""Tracker settings Stage B gives on top of the adapter's (:data:`tss.l3_signal.isis_tracking.ISIS_SETTINGS`): the
ground-echo branch off (it needs a path at 0.6 of the satellite height or more, so 9 times it finds none)."""

DEFAULTS: dict[str, Any] = {
    "data_dir": None,
    "min_quality": 2,
    "variants": list(VARIANTS),
    "uncertainty": True,
    "lamina_law": "linear_f",
    "workers": 0,
    "max_passes": MAX_PASSES,
    "tracker": True,
    "os2_dir": None,
}

#: A sample is "not reproduced" when it is further from TOPIST's function than this many robust sigmas of the
#: pass's own residuals, and at least ``CONSISTENT_FLOOR_KM``.
CONSISTENT_SIGMAS = 5.0
CONSISTENT_FLOOR_KM = 30.0


# -- the selection rule and the classes ------------------------------------------------------------------------


def selectable(rec: Any, *, min_quality: int = 2, min_o_points: int = MIN_O_POINTS) -> tuple[bool, str]:
    """Whether a TOPIST pass is used, and the reason: ``"selected"`` or the first rule it breaks."""
    if rec.conclusion_code != 0:
        return False, "conclusion_code"
    if rec.quality < min_quality:
        return False, "quality"
    if not (rec.fof2_mhz > 0.0 and rec.hmf2_km > 0.0):
        return False, "no_scaled_peak"
    if not rec.f_n_mhz > 0.0:
        return False, "no_cutoff_at_satellite"
    if not rec.fof2_mhz > rec.f_n_mhz:
        return False, "foF2_below_cutoff"
    if rec.o_trace_mhz_km[0].size < min_o_points:
        return False, "o_points"
    return True, "selected"


def classify(rec: Any) -> dict[str, str]:
    """Latitude band (low under 25 degrees, mid under 60, high) and light (day: sun above the horizon; twilight:
    to 100 degrees from the zenith; night)."""
    lat = abs(float(rec.lat_deg))
    z = float(rec.zenith_deg)
    return {"lat_band": "low" if lat < 25.0 else ("mid" if lat < 60.0 else "high"),
            "light": "day" if z < 90.0 else ("twilight" if z <= 100.0 else "night")}


# -- the ionogram a TOPIST trace is made into ----------------------------------------------------------------------


def _trace_index(rec: Any, first: int, rng_km: np.ndarray) -> np.ndarray:
    """Positions on the frequency grid of the samples of a trace whose range is above zero."""
    idx = first - rec.index_first + np.arange(rng_km.size)
    return idx[np.asarray(rng_km) > 0.0]


def build_ionogram(rec: Any, *, fo_prior: bool = True, keep: np.ndarray | None = None, o_range_km: np.ndarray | None = None) -> Any:
    """The :class:`~tss.interfaces.Ionogram` of a TOPIST pass: its O and X traces on its frequency grid.

    ``keep`` selects among the samples of the O trace; ``o_range_km`` replaces their ranges (one per sample, kilometres).  The tracker flags carry the plasma frequency at the
    satellite as the start (the "onboard" policy of the retrieval), TOPIST's foF2 as the cusp when ``fo_prior``
    is set, and the per-sample range sigma in ``flags["range_sigma_m"]``.
    """
    from tss.interfaces import Ionogram

    n = rec.freq_mhz.size
    vr = np.full((n, 2), np.nan)
    io = _trace_index(rec, rec.o_first, rec.o_range_km)
    ro = rec.o_range_km[rec.o_range_km > 0.0] if o_range_km is None else np.asarray(o_range_km, dtype=float)
    if keep is not None:
        k = np.asarray(keep, dtype=bool)
        io, ro = io[k], ro[k]
    vr[io, 0] = ro * 1e3
    ix = _trace_index(rec, rec.x_first, rec.x_range_km)
    vr[ix, 1] = rec.x_range_km[rec.x_range_km > 0.0] * 1e3
    sigma = math.sqrt(RANGE_CELL_M**2 / 12.0 + (rec.o_spread_km * 1e3) ** 2)
    tracker: dict[str, Any] = {"priors": {"f_n_hz": rec.f_n_mhz * 1e6}}
    if fo_prior:
        tracker["cusp"] = {"fo_hz": rec.fof2_mhz * 1e6, "a_m": 0.0, "b_m": 0.0, "rms_m": 0.0, "n": 0, "n_dropped": 0}
    return Ionogram(freq_hz=rec.freq_mhz * 1e6, virtual_range_m=vr, snr_db=np.full((n, 2), np.nan), modes=("O", "X"),
                    flags={"range_sigma_m": np.full(n, sigma), "tracker": tracker})


def platform_for(rec: Any) -> Any:
    from tss.interfaces import PlatformState

    epoch = f"{rec.year:04d}-{rec.month:02d}-{rec.day:02d}T{rec.hour:02d}:{rec.minute:02d}:{rec.second:02d}Z"
    return PlatformState(alt_m=rec.sat_alt_km * 1e3, lat_deg=rec.lat_deg, lon_deg=rec.lon_deg, epoch=epoch)


# -- TOPIST's fit as a check on its own trace ------------------------------------------------------------------------


def implied_trace_km(rec: Any, n_fine: int = 600) -> np.ndarray:
    """The virtual range of each O-trace sample that TOPIST's fitted profile would give, through our forward model.

    The profile is cut into ``n_fine`` laminae, finest at the satellite end, and run through the magnetoionic
    forward operator with TOPIST's field, so the result differs from TOPIST's own integration only by the
    lamination.  Samples above TOPIST's ``fm`` (outside its function) are NaN.
    """
    from tss.l1_propagation.lamination import virtual_range_from_laminae_magnetoionic_m

    f, _ = rec.o_trace_mhz_km
    f0, fm = float(rec.f_n_mhz), float(rec.fm_mhz)
    top = min(float(f.max()) + 0.05, fm)
    u = np.linspace(0.0, 1.0, n_fine + 1)[1:]
    fine = f0 + (top - f0) * u**2
    h_edges = rec.profile_height_km(np.concatenate(([f0], fine))) * 1e3
    thickness = np.abs(np.diff(h_edges))
    v = virtual_range_from_laminae_magnetoionic_m(thickness, fine * 1e6, f0 * 1e6, rec.sat_alt_km * 1e3, rec.dipole_field) / 1e3
    out = np.interp(f, fine, v)
    out[f > top] = np.nan
    return out


def consistent_mask(rec: Any) -> np.ndarray:
    """True for the O-trace samples TOPIST's function reproduces (NaN residuals, above its ``fm``, are kept)."""
    _, r = rec.o_trace_mhz_km
    res = implied_trace_km(rec) - r
    ok = np.isfinite(res)
    if not ok.any():
        return np.ones(r.shape, dtype=bool)
    mad = float(np.median(np.abs(res[ok] - np.median(res[ok]))))
    thr = max(CONSISTENT_FLOOR_KM, CONSISTENT_SIGMAS * 1.4826 * mad)
    return ~(ok & (np.abs(res) > thr))


# -- the numbers compared -------------------------------------------------------------------------------------------------


def profile_difference(profile: Any, rec: Any) -> dict[str, Any]:
    """Our profile's height less TOPIST's at the same plasma frequency, over the frequencies both cover.

    Counts of points within one and two of our own sigma (``flags["alt_sigma_total_m"]`` if there, else
    ``alt_sigma_m``) are given with the median and rms of the difference, in kilometres.
    """
    from tss.constants import plasma_frequency

    f, h = rec.true_height_mhz_km
    fn = np.asarray(plasma_frequency(np.asarray(profile.ne, dtype=float))) / 1e6
    alt = np.asarray(profile.alt_m, dtype=float) / 1e3
    sig = (profile.flags or {}).get("alt_sigma_total_m")
    sig = np.asarray(sig, dtype=float) if sig is not None and np.asarray(sig).shape == alt.shape else (
        np.asarray(profile.alt_sigma_m, dtype=float) if profile.alt_sigma_m is not None else np.full(alt.shape, np.nan))
    inside = (fn >= f[0]) & (fn <= f[-1]) & np.isfinite(alt)
    if not inside.any():
        return {"n": 0, "dh_median_km": float("nan"), "dh_rms_km": float("nan"), "within_1sigma": 0, "within_2sigma": 0,
                "n_sigma": 0}
    dh = alt[inside] - np.interp(fn[inside], f, h)
    s = sig[inside] / 1e3
    s = np.where(s > 0.0, s, np.nan)       # a point with no sigma has no coverage to count
    z = np.abs(dh) / s
    fin = np.isfinite(z)
    return {"n": int(dh.size), "dh_median_km": float(np.median(dh)), "dh_rms_km": float(np.sqrt(np.mean(dh**2))),
            "within_1sigma": int(np.sum(z[fin] <= 1.0 + 1e-9)), "within_2sigma": int(np.sum(z[fin] <= 2.0 + 1e-9)),
            "n_sigma": int(fin.sum())}


def quartiles(x: Any) -> dict[str, float]:
    a = np.asarray([v for v in np.asarray(list(x), dtype=float) if np.isfinite(v)], dtype=float)
    if a.size == 0:
        return {"n": 0, "q1": float("nan"), "median": float("nan"), "q3": float("nan")}
    q1, med, q3 = (float(v) for v in np.percentile(a, [25.0, 50.0, 75.0]))
    return {"n": int(a.size), "q1": q1, "median": med, "q3": q3}


def coverage(z: Any) -> dict[str, float]:
    """Fraction of the finite ``|z|`` within 1 and within 2."""
    a = np.abs(np.asarray([v for v in np.asarray(list(z), dtype=float) if np.isfinite(v)], dtype=float))
    if a.size == 0:
        return {"n": 0, "within_1sigma": float("nan"), "within_2sigma": float("nan")}
    return {"n": int(a.size), "within_1sigma": float(np.mean(a <= 1.0)), "within_2sigma": float(np.mean(a <= 2.0))}


def nearest_line(freq_hz: Any, f_query_hz: Any, *, rel_tol: float = 1e-3) -> np.ndarray:
    """Index of the scan line nearest to each query frequency, or -1 where none is within ``rel_tol`` (relative).

    TOPIST's frequencies sit a few parts in 10,000 either side of the ionogram's scan lines, so the nearest line is as
    often the one below as the one above.  (The first version of :func:`trace_agreement` looked only at the line
    above and counted about half of TOPIST's samples as off the grid.)  ``freq_hz`` is ascending."""
    f = np.asarray(freq_hz, dtype=float)
    q = np.asarray(f_query_hz, dtype=float)
    hi = np.clip(np.searchsorted(f, q), 0, f.size - 1)
    lo = np.clip(hi - 1, 0, f.size - 1)
    near = np.where(np.abs(f[lo] - q) <= np.abs(f[hi] - q), lo, hi)
    return np.where(np.abs(f[near] - q) <= rel_tol * q, near, -1)


def trace_agreement(freq_hz: Any, tracked_m: Any, rec: Any, *, cell_m: float = 15.0e3) -> dict[str, Any]:
    """How a tracked pair of traces lies on TOPIST's O trace.

    ``tracked_m`` is (n, 2), column 0 the tracker's O and 1 its X, on ``freq_hz``.  For each TOPIST O sample the
    tracked samples at the same frequency are looked up (the grids are the scan lines of one ionogram).  Reported:
    the share of TOPIST's samples that have a tracked sample within one cell in column 0 (``o_within_cell``), in
    either column (``either_within_cell``, which sets the path finding apart from the labelling), the median and the
    median absolute difference in column 0 over the samples that have one, and the counts.
    """
    freq = np.asarray(freq_hz, dtype=float)
    tr = np.asarray(tracked_m, dtype=float)
    f_t, r_t = rec.o_trace_mhz_km
    i = nearest_line(freq, f_t * 1e6)
    have = i >= 0
    n = int(f_t.size)
    d_o = np.where(have, tr[np.maximum(i, 0), 0] / 1e3 - r_t, np.nan)
    d_x = np.where(have, tr[np.maximum(i, 0), 1] / 1e3 - r_t, np.nan)
    c = cell_m / 1e3
    within_o = np.isfinite(d_o) & (np.abs(d_o) <= c)
    within_x = np.isfinite(d_x) & (np.abs(d_x) <= c)
    ok = np.isfinite(d_o)
    return {"n_topist_o": n, "n_on_grid": int(have.sum()), "n_tracked_o": int(np.isfinite(tr[:, 0]).sum()),
            "n_tracked_x": int(np.isfinite(tr[:, 1]).sum()), "n_compared_o": int(ok.sum()),
            "o_within_cell": float(within_o.sum() / n) if n else float("nan"),
            "either_within_cell": float((within_o | within_x).sum() / n) if n else float("nan"),
            "o_diff_median_km": float(np.median(d_o[ok])) if ok.any() else float("nan"),
            "o_abs_diff_median_km": float(np.median(np.abs(d_o[ok]))) if ok.any() else float("nan")}


def track_pass(topist_path: str | Path, os2_path: str | Path, *, settings: dict[str, Any] | None = None) -> dict[str, Any]:
    """The tracker on one ionogram, against TOPIST's trace.  A failure is a row with ``error``."""
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal.isis_tracking import ISIS_SETTINGS, track_ionogram

    rec = tp.read_topist(topist_path)
    row: dict[str, Any] = {"file": Path(topist_path).name, "ionogram": Path(os2_path).name, **classify(rec), "quality": rec.quality,
                           "f_n_topist_mhz": rec.f_n_mhz, "fof2_topist_mhz": rec.fof2_mhz, "error": ""}
    try:
        ion = isis_os2.read_os2(os2_path)
        res = track_ionogram(ion, ion.dipole_field, **{**TRACKER_SETTINGS, **dict(settings or {})})
        pri = res.info["priors"]
        cusp = res.info.get("cusp") or {}
        row.update(trace_agreement(res.freq_hz, res.range_m, rec, cell_m=ISIS_SETTINGS["grid_m"]))
        row.update(f_n_tracker_mhz=pri["f_n_hz"] / 1e6, f_n_method=str(pri.get("f_n_method")),
                   fof2_cusp_mhz=cusp.get("fo_hz", float("nan")) / 1e6, db_per_count=res.info["adapter"]["db_per_count_median"])
    except Exception as exc:
        row["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    return row


def first_of_each_class(chosen: list[Path], recs: dict[str, Any]) -> list[Path]:
    """The first selected pass (in name order) of each latitude-band-by-light class: the passes Stage B takes."""
    seen: dict[tuple[str, str], Path] = {}
    for p in sorted(chosen):
        c = classify(recs[p.name])
        seen.setdefault((c["lat_band"], c["light"]), p)
    return list(seen.values())


# -- one pass --------------------------------------------------------------------------------------------------------------


def _nan() -> float:
    return float("nan")


def run_pass(path: str | Path, *, variant: str = "as_scaled", uncertainty: bool = True,
             lamina_law: str = "linear_f") -> dict[str, Any]:
    """One TOPIST pass through the inversion and the peak step, as one row of numbers.  A failure is a row with ``error``."""
    import dataclasses

    from tss.constants import density_from_plasma_frequency
    from tss.data import spdf_topist as tp
    from tss.l4_retrieval import MagnetoionicLaminationRetrieval, complete_to_peak, with_uncertainty

    path = Path(path)
    rec = tp.read_topist(path)
    f_o, r_o = rec.o_trace_mhz_km
    row: dict[str, Any] = {
        "file": path.name, "variant": variant, "readout_station": tp.stem(path.name).split("_")[1].upper(),
        "year": rec.year, "doy": rec.doy, "lat_deg": rec.lat_deg, "lmt_hour": rec.lmt_hour, "zenith_deg": rec.zenith_deg,
        "sunspot": rec.sunspot, "quality": rec.quality, **classify(rec), "sat_alt_km": rec.sat_alt_km,
        "f_n_topist_mhz": rec.f_n_mhz, "fof2_topist_mhz": rec.fof2_mhz, "hmf2_topist_km": rec.hmf2_km,
        "n_trace_points": int(f_o.size), "trace_first_mhz": float(f_o.min()), "first_over_fn": float(f_o.min() / rec.f_n_mhz),
        "trace_top_mhz": float(f_o.max()),
        "trace_reach": float(f_o.max() / rec.fof2_mhz), "error": "", "n_used_points": 0,
        "hmf2_ours_km": _nan(), "hmf2_sigma_km": _nan(), "hmf2_diff_km": _nan(), "hmf2_z": _nan(),
        "nmf2_ours": _nan(), "nmf2_topist": float(density_from_plasma_frequency(rec.fof2_mhz * 1e6)),
        "nmf2_frac_diff": _nan(), "nmf2_sigma_frac": _nan(), "nmf2_z": _nan(), "scale_height_km": _nan(),
        "peak_source": "", "peak_status": "", "fit_at_bound": "", "chi2_per_dof": _nan(), "gap_km": _nan(), "large_gap": "", "poor_fit": "", "reaches_peak": "",
        "n_profile_points": 0, "lowest_alt_km": _nan(), "dh_n": 0, "dh_median_km": _nan(), "dh_rms_km": _nan(),
        "dh_within_1sigma": 0, "dh_within_2sigma": 0, "dh_n_sigma": 0,
    }
    try:
        keep = consistent_mask(rec) if variant == "consistent_trace" else None
        replaced = None
        if variant == "roundtrip":      # samples above TOPIST's fm have no implied range and keep the scaled one
            implied = implied_trace_km(rec)
            replaced = np.where(np.isfinite(implied), implied, r_o)
        ion = build_ionogram(rec, fo_prior=variant != "free_fo", keep=keep, o_range_km=replaced)
        row["n_used_points"] = int(np.isfinite(ion.virtual_range_m[:, 0]).sum())
        plat = platform_for(rec)
        l4 = MagnetoionicLaminationRetrieval(field=rec.dipole_field, lamina_law=lamina_law)
        prof = l4.invert(ion, plat)
        if uncertainty:
            prof = with_uncertainty(prof, ion, plat, l4=l4)
            prof = dataclasses.replace(prof, flags={**prof.flags, "alt_sigma_total_m": [float(v) for v in prof.alt_sigma_m]})
        comp, est = complete_to_peak(prof, ion)
        d = profile_difference(prof, rec)
        row.update(n_profile_points=int(np.asarray(prof.alt_m).size), lowest_alt_km=float(np.min(prof.alt_m)) / 1e3,
                   dh_n=d["n"], dh_median_km=d["dh_median_km"], dh_rms_km=d["dh_rms_km"], dh_within_1sigma=d["within_1sigma"],
                   dh_within_2sigma=d["within_2sigma"], dh_n_sigma=d["n_sigma"])
        fl = dict(est.flags or {})
        row.update(peak_source=str(est.source), peak_status=str(fl.get("status", "")), gap_km=float(fl.get("gap_m", _nan())) / 1e3,
                   large_gap=fl.get("large_gap", ""), poor_fit=fl.get("poor_fit", ""), reaches_peak=fl.get("reaches_peak", ""),
                   fit_at_bound=fl.get("fit_at_bound", ""), chi2_per_dof=float(fl.get("chi2_per_dof", _nan())))
        if math.isfinite(est.hmf2_m) and math.isfinite(est.nmf2):
            row["hmf2_ours_km"] = est.hmf2_m / 1e3
            row["hmf2_sigma_km"] = est.hmf2_sigma_m / 1e3
            row["hmf2_diff_km"] = est.hmf2_m / 1e3 - rec.hmf2_km
            row["hmf2_z"] = row["hmf2_diff_km"] / row["hmf2_sigma_km"] if row["hmf2_sigma_km"] > 0.0 else _nan()
            row["nmf2_ours"] = float(est.nmf2)
            row["nmf2_frac_diff"] = est.nmf2 / row["nmf2_topist"] - 1.0
            row["nmf2_sigma_frac"] = est.nmf2_sigma / est.nmf2 if est.nmf2 > 0.0 else _nan()
            row["nmf2_z"] = row["nmf2_frac_diff"] / row["nmf2_sigma_frac"] if row["nmf2_sigma_frac"] and row["nmf2_sigma_frac"] > 0.0 else _nan()
            row["scale_height_km"] = est.scale_height_m / 1e3
    except Exception as exc:  # a pass the inversion cannot take is a result, with its reason
        row["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
    return row


def _job(args: tuple[str, str, bool, str]) -> dict[str, Any]:
    path, variant, uncertainty, lamina_law = args
    return run_pass(path, variant=variant, uncertainty=uncertainty, lamina_law=lamina_law)


# -- the summary tables ------------------------------------------------------------------------------------------------------


def _stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    ok = [r for r in rows if not r["error"]]
    est = [r for r in ok if math.isfinite(r["hmf2_diff_km"])]
    n1 = sum(r["dh_within_1sigma"] for r in ok)
    n2 = sum(r["dh_within_2sigma"] for r in ok)
    ns = sum(r["dh_n_sigma"] for r in ok)
    return {
        "n_passes": len(rows), "n_failed": len(rows) - len(ok), "n_estimated": len(est),
        "hmf2_diff_km": quartiles(r["hmf2_diff_km"] for r in est),
        "hmf2_abs_diff_km": quartiles(abs(r["hmf2_diff_km"]) for r in est),
        "hmf2_sigma_km": quartiles(r["hmf2_sigma_km"] for r in est),
        "hmf2_coverage": coverage(r["hmf2_z"] for r in est),
        "nmf2_frac_diff": quartiles(r["nmf2_frac_diff"] for r in est),
        "nmf2_abs_frac_diff": quartiles(abs(r["nmf2_frac_diff"]) for r in est),
        "nmf2_coverage": coverage(r["nmf2_z"] for r in est),
        "profile_dh_median_km": quartiles(r["dh_median_km"] for r in ok),
        "profile_dh_rms_km": quartiles(r["dh_rms_km"] for r in ok),
        "profile_pooled_coverage": {"n": ns, "within_1sigma": n1 / ns if ns else _nan(), "within_2sigma": n2 / ns if ns else _nan()},
    }


def _stratum(r: dict[str, Any]) -> str:
    x = r["trace_reach"]
    return "reach >= 0.9" if x >= 0.9 else ("reach 0.6 to 0.9" if x >= 0.6 else "reach < 0.6")


def _start(r: dict[str, Any]) -> str:
    x = r["first_over_fn"]
    return "first O sample / f_N,sat < 1.2" if x < 1.2 else ("first O sample / f_N,sat 1.2 to 1.6" if x < 1.6 else "first O sample / f_N,sat >= 1.6")


def groupings(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    out: dict[str, dict[str, Any]] = {"all": _stats(rows)}
    keyfns = {"station": lambda r: r["readout_station"], "light": lambda r: r["light"], "lat_band": lambda r: r["lat_band"],
              "quality": lambda r: f"q{r['quality']}", "class": lambda r: f"{r['lat_band']}/{r['light']}", "reach": _stratum, "start": _start}
    for gname, fn in keyfns.items():
        for key in sorted({fn(r) for r in rows}):
            out[f"{gname}={key}"] = _stats([r for r in rows if fn(r) == key])
    return out


def _fmt(x: float, nd: int = 1) -> str:
    return "-" if x is None or not math.isfinite(x) else f"{x:.{nd}f}"


def _table(title: str, cells: dict[str, dict[str, Any]], names: list[str]) -> list[str]:
    lines = [f"### {title}", "", "| Group | Passes (estimated) | hmF2 diff, median [Q1, Q3] (km) | hmF2 sigma, median (km) | hmF2 within 1 (2) sigma | "
             "NmF2 diff, median [Q1, Q3] (%) | NmF2 within 1 (2) sigma | profile diff, median of medians (km) | profile points within 1 (2) sigma |",
             "|---|---|---|---|---|---|---|---|---|"]
    for k in names:
        s = cells[k]
        h, c, nm, pc, nc = s["hmf2_diff_km"], s["hmf2_coverage"], s["nmf2_frac_diff"], s["profile_pooled_coverage"], s["nmf2_coverage"]
        lines.append(
            f"| {k} | {s['n_passes']} ({s['n_estimated']}) | {_fmt(h['median'])} [{_fmt(h['q1'])}, {_fmt(h['q3'])}] | "
            f"{_fmt(s['hmf2_sigma_km']['median'])} | {_fmt(c['within_1sigma'], 2)} ({_fmt(c['within_2sigma'], 2)}) | "
            f"{_fmt(100 * nm['median'])} [{_fmt(100 * nm['q1'])}, {_fmt(100 * nm['q3'])}] | {_fmt(nc['within_1sigma'], 2)} ({_fmt(nc['within_2sigma'], 2)}) | "
            f"{_fmt(s['profile_dh_median_km']['median'])} | "
            f"{_fmt(pc['within_1sigma'], 2)} ({_fmt(pc['within_2sigma'], 2)}) |")
    lines.append("")
    return lines


# -- the study -------------------------------------------------------------------------------------------------------------------


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_csv(path: Path, rows: list[dict[str, Any]], first: tuple[str, ...] = ("file",)) -> None:
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k not in first, first.index(k) if k in first else 0, k))
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)


@register_study(
    "wp6_scaled_f2",
    description="WP6: the Phase 2 peak estimator on ISIS-2 passes with TOPIST scaled profiles, against TOPIST's scaled foF2 and hmF2",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-01", "SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.data import cache
    from tss.data import spdf_topist as tp

    t0 = time.perf_counter()
    opts = {**DEFAULTS, **dict(config.get("wp6_scaled_f2", {}) or {})}
    data_dir = Path(opts["data_dir"]) if opts["data_dir"] else cache.source_dir("spdf_topist") / "files"
    files = sorted(data_dir.glob("*.asc"))
    if not files:
        raise FileNotFoundError(f"no TOPIST files in {data_dir}; fetch them with scripts/fetch_topist_sample.py")

    sel_rows: list[dict[str, Any]] = []
    chosen: list[Path] = []
    for p in files:
        rec = tp.read_topist(p)
        ok, why = selectable(rec, min_quality=int(opts["min_quality"]))
        sel_rows.append({"file": p.name, "sha256": _sha256(p), "conclusion_code": rec.conclusion_code, "quality": rec.quality,
                         "fof2_mhz": rec.fof2_mhz, "hmf2_km": rec.hmf2_km, "n_o_points": int(rec.o_trace_mhz_km[0].size),
                         "lat_deg": rec.lat_deg, "zenith_deg": rec.zenith_deg, **classify(rec), "decision": why})
        if ok:
            chosen.append(p)
    cap = int(opts["max_passes"])
    if len(chosen) > cap:      # evenly spaced down the name-sorted list, so the cap does not choose by anything but order
        pick = np.unique(np.round(np.linspace(0, len(chosen) - 1, cap)).astype(int))
        keepers = {chosen[i].name for i in pick}
        chosen = [p for p in chosen if p.name in keepers]
        for r in sel_rows:
            if r["decision"] == "selected" and r["file"] not in keepers:
                r["decision"] = "over_the_cap"
    for p in chosen:
        manifest.add_input(p, role="TOPIST scaled ISIS-2 profile (SPDF)")
    manifest.seeds = dict(getattr(manifest, "seeds", {}) or {})

    variants = [v for v in opts["variants"] if v in VARIANTS]
    if opts["lamina_law"] != "linear_f":    # the propagated uncertainty is defined for the default law only
        opts["uncertainty"] = False
    jobs = [(str(p), v, bool(opts["uncertainty"]), str(opts["lamina_law"])) for v in variants for p in chosen]
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    workers = max(1, min(workers, len(jobs)))
    if workers == 1:
        results = [_job(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_job, jobs, chunksize=1))
    rows = sorted(results, key=lambda r: (variants.index(r["variant"]), r["file"]))

    trk_rows: list[dict[str, Any]] = []
    if opts["tracker"]:
        os2_dir = Path(opts["os2_dir"]) if opts["os2_dir"] else cache.source_dir("spdf_topist") / "os2"
        recs = {p.name: tp.read_topist(p) for p in chosen}
        for p in first_of_each_class(chosen, recs):
            have = [os2_dir / n for n in tp.os2_names(p.name) if (os2_dir / n).exists()]
            if have:
                manifest.add_input(have[0], role="ISIS-2 OS2 ionogram (SPDF)")
                trk_rows.append(track_pass(p, have[0]))
    p_sel = out_dir / "wp6_scaled_f2_selection.csv"
    p_pass = out_dir / "wp6_scaled_f2_passes.csv"
    _write_csv(p_sel, sel_rows)
    _write_csv(p_pass, rows, first=("file", "variant"))
    outputs = [p_sel, p_pass]
    if trk_rows:
        p_trk = out_dir / "wp6_scaled_f2_tracker.csv"
        _write_csv(p_trk, trk_rows)
        outputs.append(p_trk)

    tables = {v: groupings([r for r in rows if r["variant"] == v]) for v in variants}
    refused: dict[str, int] = {}
    for r in sel_rows:
        refused[r["decision"]] = refused.get(r["decision"], 0) + 1
    p_json = out_dir / "wp6_scaled_f2.json"
    p_json.write_text(json.dumps({"options": opts, "selection_counts": refused, "tables": tables, "tracker": trk_rows,
                                                 "tracker_settings": TRACKER_SETTINGS}, indent=2, default=str), encoding="utf-8")

    lines = [
        f"{len(files)} TOPIST files read, {len(chosen)} selected ({', '.join(f'{k}: {v}' for k, v in sorted(refused.items()))}); "
        f"{len(jobs)} inversions on {workers} workers in {(time.perf_counter() - t0) / 60:.1f} min.  "
        f"Lamina law: {opts['lamina_law']}.  The uncertainty switch is {'on' if opts['uncertainty'] else 'off'} (uncalibrated; sigma per sample = "
        "sqrt((15 km)^2/12 + TOPIST's spread^2)).  Differences are ours less TOPIST's.", "",
        "**What this measures.**  TOPIST's hmF2 and foF2 are the peak of a function fitted to the scaled trace, scaled from the cusp as "
        "the trace reaches it; they are not measurements of the layer under the trace.  Ours is also a fit through the lowest retrieved points.  "
        "A difference here is a difference of inversion and of peak model, and agreement is not truth.", ""]
    names_main = ["all"] + [k for k in tables[variants[0]] if k.startswith(("light=", "lat_band=", "quality=", "reach=", "start="))]
    for v in variants:
        title = {"as_scaled": "as_scaled: TOPIST's trace and TOPIST's foF2 as the cusp",
                 "roundtrip": "roundtrip: the trace TOPIST's own profile implies (TOPIST's profile is the truth), TOPIST's foF2",
                 "free_fo": "free_fo: TOPIST's trace, no foF2 (density fitted)",
                 "consistent_trace": "consistent_trace: the samples TOPIST's own function reproduces, TOPIST's foF2"}[v]
        lines += _table(title, tables[v], names_main)
    lines += _table("as_scaled by readout station and class", tables[variants[0]],
                    [k for k in tables[variants[0]] if k.startswith(("station=", "class="))])
    if trk_rows:
        lines += ["### Stage B: the tracker on the ionogram, against TOPIST's O trace", "",
                  "The WP4 tracker through the ISIS-2 adapter (`tss.l3_signal.isis_tracking`; ground-echo branch off), the first selected "
                  "pass of each class.  `O within a cell` is the share of TOPIST's O samples with a tracked O sample within 15 km at the same "
                  "frequency; `either` counts the tracked X as well, which separates finding the trace from labelling it.  No inversion is made "
                  "from a tracked trace.", "",
                  "| Pass | Class | TOPIST O samples | tracked O (X) | O within a cell | either within a cell | median diff, O (km) | "
                  "f_N tracker / TOPIST (MHz) | foF2 cusp / TOPIST (MHz) |", "|---|---|---|---|---|---|---|---|---|"]
        for r in trk_rows:
            if r["error"]:
                lines.append(f"| {r['file'][:14]} | {r['lat_band']}/{r['light']} | error: {r['error']} | | | | | | |")
                continue
            lines.append(f"| {r['file'][:14]} | {r['lat_band']}/{r['light']} | {r['n_topist_o']} | {r['n_tracked_o']} ({r['n_tracked_x']}) | "
                         f"{_fmt(r['o_within_cell'], 2)} | {_fmt(r['either_within_cell'], 2)} | {_fmt(r['o_diff_median_km'])} | "
                         f"{_fmt(r['f_n_tracker_mhz'], 2)} / {_fmt(r['f_n_topist_mhz'], 2)} | {_fmt(r['fof2_cusp_mhz'], 2)} / {_fmt(r['fof2_topist_mhz'], 2)} |")
        lines.append("")
    metrics = {f"{v}/all": {"n": t["all"]["n_passes"], "n_estimated": t["all"]["n_estimated"],
                            "hmf2_diff_median_km": t["all"]["hmf2_diff_km"]["median"],
                            "hmf2_within_1sigma": t["all"]["hmf2_coverage"]["within_1sigma"],
                            "hmf2_within_2sigma": t["all"]["hmf2_coverage"]["within_2sigma"],
                            "nmf2_frac_diff_median": t["all"]["nmf2_frac_diff"]["median"]} for v, t in tables.items()}
    if trk_rows:
        ok_t = [r for r in trk_rows if not r["error"]]
        metrics["tracker"] = {"n": len(trk_rows), "o_within_cell_median": quartiles(r["o_within_cell"] for r in ok_t)["median"],
                              "either_within_cell_median": quartiles(r["either_within_cell"] for r in ok_t)["median"]}
    return StudyResult(outputs=[*outputs, p_json], summary="\n".join(lines) + "\n", metrics=metrics)
