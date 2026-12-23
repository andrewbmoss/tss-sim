"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07

WP6 first-lamina plan, step 1: how far the linear first lamina is exposed.  Measure only.

THE QUESTION
------------
The lamination (:mod:`tss.l4_retrieval.lamination`) takes the plasma frequency as linear in height inside each
lamina.  The first lamina runs from the plasma frequency at the spacecraft ``f0`` to the first detected echo ``f1``,
and one measurement sets its thickness.  When ``f1 / f0`` is large the real profile is closer to exponential than to
linear across that interval.  The scaled-F2 test on ISIS-2 (``wp6_scaled_f2``, exploratory) found the retrieved profile
higher than TOPIST's by a median 11.6, 17.2 and 85.6 km when the first sample was under 1.2, 1.2 to 1.6 and 1.6 or
more times the plasma frequency at the spacecraft.  ``Plans/WP6_first_lamina_plan.md`` (Dissertation repository) asks
how much of the Phase 1, Phase 2 and ISIS-1 results is exposed to the same effect.  Nothing is changed by this study:
no lamination, no tracker, no pinned reference and no number.

WHAT IS MEASURED
----------------
**(a) The pinned runs.**  From ``wp5_rebaseline_campaign`` (``wp6_default_campaign`` before the re-baseline, ``trk_both_campaign`` before 12 December 2026) (860 chain runs: 60 Chapman and 800 ISIS-1, clutter on and off), and
the runs of ``wp6_peak_chapman`` and ``wp6_peak_isis1`` (the Phase 2 runs, all of them in the campaign by run id), the
distribution of ``f1 / f0`` where ``f0`` is the true plasma frequency at the spacecraft and ``f1`` the plasma frequency
of the first retrieved level under the spacecraft point (the lowest traced sample).  ``f1 / f0_used`` is given as well
(``f0_used`` is the starting value the retrieval used, the tracker's onboard estimate).  The height error at the first
level, at the deepest level and its median over the levels are tabulated against ``f1 / f0``; these are the whole chain's
errors (range bias, starting value, noise, labelling), not the first lamina's alone, so they are an association and
not a measurement of the effect.  The ``wp6_peak_*`` input files hold only the lowest 24 retrieved points, which is why
the campaign's level file is the source of ``f1``.

**(b) A synthetic sweep.**  Exact truth profiles (the six Chapman classes of ``wp4_campaign`` at the campaign's 500 km,
and three exponential topsides), the L1 analytic tier with the magnetoionic group index for exact ordinary-mode ranges,
no instrument, no noise, no tracker.  The sounding grid is the campaign's stepped sweep (5 % steps capped at 150 kHz); the exponential topsides are run on a second
grid of 0.6 % steps as well, the median step of the TOPIST traces, for the comparison with them.
The lowest echoes are removed so that ``f1 / f0`` takes the values of :data:`TARGET_RATIOS` (a Chapman class can reach
only as far as its foF2 over ``f0`` allows), and the present magnetoionic lamination retrieves the profile with the true
``f0`` as the in-situ start, so that the only error is the lamination's.  The height bias is reported at equal plasma
frequency (the first level, the deepest level and the median over the levels, retrieved less true, so positive is
too high) and at the peak (the completion to the peak of ``tss.l4_retrieval.peak`` given the true foF2 as a cusp with no
error, so that what remains is the inherited height shift; Chapman classes only).  At a ratio of 1 the figures are the
lamination's discretisation bias, which is the reference for the rest.

**(c) The exposure.**  The share of runs above each ``f1 / f0``, the synthetic bias there, and a comparison of the
synthetic curve with the TOPIST round-trip offsets (``data/reference/wp6_scaled_f2``, variant ``roundtrip``) in the same
three bands.

RUNNING
-------
``tss study wp6_first_lamina --out results/wp6_first_lamina --strict``.  The synthetic sweep is 9 profiles of 8
ratios on the campaign grid and 3 on the TOPIST-like grid, each ratio one retrieval, and takes about a minute.  Options under ``wp6_first_lamina`` in the
config: ``reference_root`` (default ``data/reference``), ``pinned`` (folder names that replace entries of :data:`PINNED`),
``ratios``, ``profiles``.
"""

from __future__ import annotations

import csv
import gzip
import math
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

EDGES = (1.2, 1.6, 2.0)
"""The levels of ``f1 / f0`` the plan and the TOPIST bands use."""
TARGET_RATIOS = (1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.5, 3.0)
EPOCH = "2026-01-01T12:00:00Z"
START_TOL = 1.0e-6
"""A level whose plasma frequency is within this fraction of ``f0`` is the spacecraft point."""
MIN_LEVELS = 6
FN_EDGES_MHZ = (1.5, 4.0)
"""The bands of the plasma frequency at the spacecraft used by the ISIS-1 reports (under 1.5, 1.5 to 4, 4 or more)."""

SCI05_THRESHOLD = 0.15
SCI07_THRESHOLD_M = 20.0e3
"""The thresholds of Rev H (``config/requirements/requirements.yaml``): a run above either fails it."""

PINNED = {"campaign": "wp5_rebaseline_campaign", "peak_chapman": "wp5_rebaseline_peak_chapman", "peak_isis1": "wp5_rebaseline_peak_isis1"}
TOPIST_REFERENCE = "wp6_scaled_f2"

#: The exponential topsides: name -> (spacecraft altitude m, plasma frequency at it Hz, density scale height m).
EXPONENTIALS: dict[str, tuple[float, float, float]] = {
    "exp_800km": (8.0e5, 1.0e6, 1.5e5),
    "exp_1400km": (1.4e6, 1.2e6, 2.0e5),
    "exp_1400km_wide": (1.4e6, 1.15e6, 5.0e5),
}
"""``exp_800km`` is ``field_inversion``'s topside at an ISIS-1 height; ``exp_1400km_wide`` is ISIS-2's height with the
equivalent exponential scale height the TOPIST profiles imply between the plasma frequency at the spacecraft and the
first scaled sample (a median 520 to 690 km in the three bands of 46 passes, from ``depth / (2 ln(f1 / f0))``)."""
STEP_FRACTION = 0.05
STEP_CAP_HZ = 1.5e5
F_START_HZ = 3.3e5
F_STOP_HZ = 2.0e7
CHAPMAN_SAT_ALT_M = 5.0e5
TOPIST_STEP_FRACTION = 0.006
"""The median relative step of the O traces of the 46 selected TOPIST passes is 0.59 % (10th to 90th percentile 0.45 to 0.91 %)."""
L1_ECHO_SEED = 0
"""The analytic L1 tier is deterministic and draws nothing; the generator is the protocol's argument."""


# -- helpers --------------------------------------------------------------------------------------


def band_labels(edges: tuple[float, ...] = EDGES) -> list[str]:
    lab = [f"under {edges[0]:.1f}"]
    lab += [f"{a:.1f} to {b:.1f}" for a, b in zip(edges[:-1], edges[1:], strict=True)]
    return lab + [f"{edges[-1]:.1f} or more"]


def band_index(ratio: Any, edges: tuple[float, ...] = EDGES) -> np.ndarray:
    """The band of each ratio (0 under the first edge ... ``len(edges)`` at or over the last); -1 where it is NaN."""
    r = np.asarray(ratio, dtype=float)
    idx = np.digitize(r, np.asarray(edges, dtype=float))
    return np.where(np.isfinite(r), idx, -1)


def _quartiles(v: np.ndarray) -> tuple[float, float, float]:
    if v.size == 0:
        return float("nan"), float("nan"), float("nan")
    q = np.percentile(v, [25.0, 50.0, 75.0])
    return float(q[0]), float(q[1]), float(q[2])


def ratio_summary(ratio: Any, edges: tuple[float, ...] = EDGES) -> dict[str, Any]:
    """Median, quartiles and the share at or above each level of a set of ratios (NaN are not counted)."""
    r = np.asarray(ratio, dtype=float)
    r = r[np.isfinite(r)]
    q1, med, q3 = _quartiles(r)
    shares = {f"{e:.1f}": (float(np.mean(r >= e)) if r.size else float("nan")) for e in edges}
    return {"n": int(r.size), "median": med, "q1": q1, "q3": q3, "share_ge": shares}


def by_band(ratio: Any, value: Any, edges: tuple[float, ...] = EDGES) -> list[dict[str, Any]]:
    """The median and quartiles of ``value`` in each band of ``ratio`` (non-finite values are left out)."""
    r = np.asarray(ratio, dtype=float)
    v = np.asarray(value, dtype=float)
    idx = band_index(r, edges)
    rows = []
    for k, lab in enumerate(band_labels(edges)):
        sel = v[(idx == k) & np.isfinite(v)]
        q1, med, q3 = _quartiles(sel)
        rows.append({"label": lab, "n": int(sel.size), "median": med, "q1": q1, "q3": q3})
    return rows


def fail_share_by_band(ratio: Any, value: Any, threshold: float, edges: tuple[float, ...] = EDGES) -> list[dict[str, Any]]:
    """The share of runs whose ``value`` is above ``threshold`` in each band of ``ratio`` (runs with no value are not counted)."""
    r = np.asarray(ratio, dtype=float)
    v = np.asarray(value, dtype=float)
    idx = band_index(r, edges)
    rows = []
    for k, lab in enumerate(band_labels(edges)):
        sel = v[(idx == k) & np.isfinite(v)]
        rows.append({"label": lab, "n": int(sel.size), "n_fail": int(np.count_nonzero(sel > threshold)),
                     "share_fail": float(np.mean(sel > threshold)) if sel.size else float("nan")})
    return rows


def first_echo_ratio(freq_hz: Any, f0_hz: float) -> float:
    """The lowest sounding frequency above ``f0`` over ``f0`` (NaN if there is none)."""
    f = np.asarray(freq_hz, dtype=float)
    above = f[np.isfinite(f) & (f > f0_hz)]
    return float(above.min() / f0_hz) if above.size else float("nan")


def lowest_echoes_removed(freq_hz: Any, f0_hz: float, ratio: float) -> np.ndarray:
    """The sounding frequencies above ``f0`` and at or above ``ratio * f0``."""
    f = np.asarray(freq_hz, dtype=float)
    keep = (f > f0_hz * (1.0 + 1e-9)) & (f >= ratio * f0_hz * (1.0 - 1e-9))
    return f[keep]


def _below_spacecraft(plasma_hz: np.ndarray, f0_hz: float) -> np.ndarray:
    return np.isfinite(plasma_hz) & (plasma_hz > f0_hz * (1.0 + START_TOL))


def f1_from_levels(plasma_freq_hz: Any, alt_m: Any, *, f0_hz: float) -> float:
    """The plasma frequency of the first level under the spacecraft point of a retrieved profile.

    The profile begins at the spacecraft with the starting plasma frequency; the next level is the lowest traced
    sample.  NaN if the profile has no level below the spacecraft point.
    """
    del alt_m
    pf = np.asarray(plasma_freq_hz, dtype=float)
    ok = _below_spacecraft(pf, f0_hz)
    return float(pf[ok].min()) if ok.any() else float("nan")


def level_errors(alt_m: Any, plasma_freq_hz: Any, error_m: Any, *, f0_hz: float) -> tuple[float, float, float]:
    """The height error at the first level, at the deepest level and its median over the levels below the spacecraft."""
    alt = np.asarray(alt_m, dtype=float)
    pf = np.asarray(plasma_freq_hz, dtype=float)
    err = np.asarray(error_m, dtype=float)
    ok = _below_spacecraft(pf, f0_hz) & np.isfinite(alt)
    if not ok.any():
        return float("nan"), float("nan"), float("nan")
    i_first = np.flatnonzero(ok)[np.argmin(pf[ok])]
    i_deep = np.flatnonzero(ok)[np.argmin(alt[ok])]
    e = err[ok]
    return float(err[i_first]), float(err[i_deep]), float(np.median(e[np.isfinite(e)])) if np.isfinite(e).any() else float("nan")


def sweep_grid(f_start_hz: float = F_START_HZ, f_stop_hz: float = F_STOP_HZ, step_fraction: float = STEP_FRACTION,
               step_cap_hz: float = STEP_CAP_HZ) -> np.ndarray:
    """The stepped sweep's sounding frequencies: each step is ``step_fraction`` of the frequency, capped at ``step_cap_hz``."""
    out = [float(f_start_hz)]
    while out[-1] < f_stop_hz:
        out.append(out[-1] + min(step_fraction * out[-1], step_cap_hz))
    return np.asarray(out[:-1] if out[-1] > f_stop_hz else out)


# -- the synthetic cases --------------------------------------------------------------------------


def exponential_state(*, sat_alt_m: float, f_sat_hz: float, scale_height_m: float, lat_deg: float, lon_deg: float) -> Any:
    """An exponential topside, ``ne = ne_sat exp((sat_alt - h) / H)`` over the campaign's altitude grid.

    The magnetic field, the collision frequency and the grid are those of the Chapman tier at the same place.
    """
    from tss.constants import density_from_plasma_frequency
    from tss.registry import build

    alt = np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3)
    base = build("l0", "chapman").state_at(lat_deg, lon_deg, EPOCH, alt)
    ne = float(density_from_plasma_frequency(f_sat_hz)) * np.exp((float(sat_alt_m) - np.asarray(base.alt_m)) / float(scale_height_m))
    extra = {k: v for k, v in dict(base.extra or {}).items() if k not in ("fof2_hz", "nmf2", "hmf2_m")}
    return replace(base, ne=ne, extra=extra, source=f"exponential topside, H = {scale_height_m / 1e3:g} km")


def _case(profile: str) -> tuple[Any, Any, bool]:
    """``(truth state, platform, has a peak)`` of a synthetic case."""
    from tss.interfaces import PlatformState

    if profile in EXPONENTIALS:
        sat, f_sat, h = EXPONENTIALS[profile]
        lat, lon = 40.0, 0.0
        truth = exponential_state(sat_alt_m=sat, f_sat_hz=f_sat, scale_height_m=h, lat_deg=lat, lon_deg=lon)
        peak = False
    else:
        from tss.studies import wp4_campaign as w

        if profile not in w.PROFILES:
            raise ValueError(f"unknown profile {profile!r}; expected one of {sorted(w.PROFILES)} or {sorted(EXPONENTIALS)}")
        lat, lt, *_ = w.PROFILES[profile]
        lon = w._lon_for_local_time(lt)
        sat = CHAPMAN_SAT_ALT_M
        truth = w._l0_for(profile).state_at(lat, lon, EPOCH, np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3))
        peak = True
    platform = PlatformState(alt_m=float(sat), lat_deg=float(lat), lon_deg=float(lon), velocity_ned_mps=np.zeros(3), epoch=EPOCH)
    return truth, platform, peak


def _truth_peak(truth: Any) -> tuple[float, float]:
    alt = np.asarray(truth.alt_m, dtype=float)
    ne = np.asarray(truth.ne, dtype=float)
    k = int(np.nanargmax(ne))
    return float(alt[k]), float(ne[k])


def synthetic_case(profile: str, *, ratios: tuple[float, ...] = TARGET_RATIOS, step_fraction: float = STEP_FRACTION,
                   step_cap_hz: float = STEP_CAP_HZ, grid: str = "campaign",
                   lamina_law: str = "linear_f") -> list[dict[str, Any]]:
    """The bias of the present magnetoionic lamination against ``f1 / f0`` on one exact profile; see the module docstring.

    One row per target ratio, labelled with ``grid`` (the name of the sounding grid used).  A ratio the profile cannot reach (the lowest remaining echo would be above foF2) gives a row
    with ``status`` ``"too_few_echoes"`` and no bias.  ``lamina_law`` is the retrieval's law (``linear_f``, the default
    and the law of every pinned table; ``log`` or ``jackson`` to measure the first lamina of an optional law, for
    ``config/uncertainty/first_lamina_laws.yaml``).
    """
    from tss.constants import plasma_frequency
    from tss.interfaces import Ionogram
    from tss.l4_retrieval.lamination import MagnetoionicLaminationRetrieval
    from tss.l4_retrieval.peak import complete_to_peak
    from tss.l5_assessment.scoring import truth_altitude_at_density_m
    from tss.registry import build

    truth, platform, has_peak = _case(profile)
    l1 = build("l1", "analytic", modes=["O"])
    f0 = float(l1.plasma_frequency_at(truth, platform.alt_m))
    f_grid = sweep_grid(step_fraction=step_fraction, step_cap_hz=step_cap_hz)
    echoes = l1.echoes(truth, platform, f_grid, np.random.default_rng(L1_ECHO_SEED))
    c = 299_792_458.0
    o = np.asarray(echoes.mode) == "O"
    f_all = np.asarray(echoes.freq_hz, dtype=float)[o]
    r_all = 0.5 * c * np.asarray(echoes.group_delay_s, dtype=float)[o]
    hm_true, nm_true = _truth_peak(truth)
    fo_true = float(plasma_frequency(nm_true))
    retr = MagnetoionicLaminationRetrieval(start_plasma_hz=f0, lamina_law=lamina_law)
    rows: list[dict[str, Any]] = []
    for target in ratios:
        keep = np.isin(f_all, lowest_echoes_removed(f_all, f0, float(target))) & np.isfinite(r_all)
        row: dict[str, Any] = {"profile": profile, "grid": grid, "step_fraction": float(step_fraction), "ratio_target": float(target), "f0_hz": f0, "n_echoes": int(keep.sum()),
                               "ratio_actual": float("nan"), "status": "ok", "n_levels": 0, "err_first_m": float("nan"),
                               "err_deep_m": float("nan"), "err_median_m": float("nan"), "hmf2_err_m": float("nan"),
                               "nmf2_err_frac": float("nan")}
        if keep.sum() < MIN_LEVELS:
            row["status"] = "too_few_echoes"
            rows.append(row)
            continue
        vr = np.full((f_all.size, 1), np.nan)
        vr[keep, 0] = r_all[keep]
        flags: dict[str, Any] = {"tracker": {"cusp": {"fo_hz": fo_true}}}
        ion = Ionogram(freq_hz=f_all, virtual_range_m=vr, snr_db=np.where(np.isfinite(vr), 30.0, np.nan), modes=("O",),
                       flags=flags)
        prof = retr.invert(ion, platform)
        alt = np.asarray(prof.alt_m, dtype=float)
        ne = np.asarray(prof.ne, dtype=float)
        pf = np.asarray(plasma_frequency(np.where(ne > 0.0, ne, np.nan)))
        err = alt - truth_altitude_at_density_m(prof, truth)
        first, deep, med = level_errors(alt, pf, err, f0_hz=f0)
        row.update(ratio_actual=f1_from_levels(pf, alt, f0_hz=f0) / f0, n_levels=int(alt.size), err_first_m=first,
                   err_deep_m=deep, err_median_m=med)
        if has_peak:
            try:
                _, est = complete_to_peak(prof, ion, model="chapman", fo_source="cusp")
                if math.isfinite(est.hmf2_m):
                    row["hmf2_err_m"] = float(est.hmf2_m - hm_true)
                    row["nmf2_err_frac"] = float(est.nmf2 / nm_true - 1.0)
            except Exception as exc:  # a peak that cannot be made is a result, not a failure of the sweep
                row["status"] = f"peak_failed: {type(exc).__name__}"
        rows.append(row)
    return rows


# -- the pinned runs ------------------------------------------------------------------------------


def _read_csv(path: Path) -> list[dict[str, str]]:
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt", encoding="utf-8", newline="") as fh:  # type: ignore[operator]
        return list(csv.DictReader(fh))


def _f(v: str | None) -> float:
    try:
        return float(v) if v not in (None, "") else float("nan")
    except ValueError:
        return float("nan")


def pinned_runs(reference_root: Path, pinned: dict[str, str] | None = None) -> list[dict[str, Any]]:
    """One row per campaign run: ``f1 / f0`` and the height errors at the first and deepest level, and the Phase 2 flag."""
    camp = reference_root / {**PINNED, **(pinned or {})}["campaign"]
    runs = _read_csv(camp / "wp6_campaign_runs.csv")
    by_run: dict[str, list[tuple[float, float, float]]] = {}
    for r in _read_csv(camp / "wp6_campaign_levels.csv.gz"):
        by_run.setdefault(r["run_id"], []).append((_f(r["alt_m"]), _f(r["plasma_freq_hz"]), _f(r["height_error_m"])))
    echo_by_run: dict[str, list[tuple[float, float, float]]] = {}
    samples = camp / "wp6_campaign_samples.csv.gz"
    if samples.exists():
        for r in _read_csv(samples):
            echo_by_run.setdefault(r["run_id"], []).append((_f(r["freq_hz"]), _f(r["truth_range_m"]), _f(r["track_range_m"])))
    phase2: set[str] = set()
    for k in ("peak_chapman", "peak_isis1"):
        p = reference_root / {**PINNED, **(pinned or {})}[k] / "wp6_peak_runs.csv"
        if p.exists():
            phase2 |= {r["run_id"] for r in _read_csv(p)}
    out = []
    for r in runs:
        lv = np.asarray(by_run.get(r["run_id"], []), dtype=float).reshape(-1, 3)
        f0_true, f0_used = _f(r["fn_sat_true_hz"]), _f(r["f0_hz"])
        f1 = f1_from_levels(lv[:, 1], lv[:, 0], f0_hz=f0_used) if lv.size else float("nan")
        first, deep, med = level_errors(lv[:, 0], lv[:, 1], lv[:, 2], f0_hz=f0_used) if lv.size else (float("nan"),) * 3
        ec = np.asarray(echo_by_run.get(r["run_id"], []), dtype=float).reshape(-1, 3)
        # the lowest frequency at which the truth returned an O echo (what a perfect extractor would start from), and the
        # number of such echoes under the first level the retrieval used
        truth_f = ec[np.isfinite(ec[:, 1]) & (ec[:, 0] > f0_true), 0] if ec.size else np.empty(0)
        out.append({
            "run_id": r["run_id"], "set": r["set"], "case": r["case"], "clutter": r["clutter"], "stratum": r["stratum"],
            "fn_band": r["fn_band"], "phase2": r["run_id"] in phase2, "f0_true_hz": f0_true, "f0_used_hz": f0_used, "f1_hz": f1,
            "ratio_true": f1 / f0_true if f0_true > 0 else float("nan"),
            "ratio_used": f1 / f0_used if f0_used > 0 else float("nan"),
            "ratio_truth_echo": float(truth_f.min() / f0_true) if truth_f.size and f0_true > 0 else float("nan"),
            "n_truth_echoes_below_f1": int(np.count_nonzero(truth_f < f1)) if truth_f.size and math.isfinite(f1) else 0,
            "err_first_m": first, "err_deep_m": deep, "err_median_m": med, "no_trace": r["no_trace"],
            "sci05": _f(r["sci05_span"]) if r["set"] == "isis1" else _f(r["sci05"]),
            "sci07_m": _f(r["sci07_span_m"]) if r["set"] == "isis1" else _f(r["sci07_m"]),
        })
    return out


def fn_band(f0_hz: float) -> str:
    f = f0_hz / 1e6
    if not math.isfinite(f):
        return "unknown"
    if f < FN_EDGES_MHZ[0]:
        return f"under {FN_EDGES_MHZ[0]:g} MHz"
    return f"{FN_EDGES_MHZ[0]:g} to {FN_EDGES_MHZ[1]:g} MHz" if f < FN_EDGES_MHZ[1] else f"{FN_EDGES_MHZ[1]:g} MHz or more"


def exposure_tables(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The distribution of ``f1 / f0`` by group, with the share above each level and the errors by band."""
    groups: dict[str, list[dict[str, Any]]] = {}

    def add(name: str, sel: list[dict[str, Any]]) -> None:
        if sel:
            groups[name] = sel

    for s in ("chapman", "isis1"):
        for c in ("on", "off"):
            add(f"{s} / clutter {c}", [r for r in rows if r["set"] == s and r["clutter"] == c])
    add("Phase 2 runs (wp6_peak, clutter on)", [r for r in rows if r["phase2"]])
    add("ISIS-1 in Phase 2", [r for r in rows if r["phase2"] and r["set"] == "isis1"])
    for case in sorted({r["case"] for r in rows if r["set"] == "chapman"}):
        add(f"chapman / {case} (both clutters)", [r for r in rows if r["set"] == "chapman" and r["case"] == case])
    for band in sorted({fn_band(r["f0_true_hz"]) for r in rows if r["set"] == "isis1"}):
        add(f"isis1 / f_N at spacecraft {band}", [r for r in rows if r["set"] == "isis1" and fn_band(r["f0_true_hz"]) == band])
    for strat in sorted({r["stratum"] for r in rows if r["set"] == "isis1" and r["stratum"]}):
        add(f"isis1 / {strat}", [r for r in rows if r["set"] == "isis1" and r["stratum"] == strat])
    out: dict[str, Any] = {}
    for name, sel in groups.items():
        rt = np.array([r["ratio_true"] for r in sel])
        out[name] = {
            "n_runs": len(sel), "ratio_true": ratio_summary(rt),
            "ratio_used": ratio_summary(np.array([r["ratio_used"] for r in sel])),
            "ratio_truth_echo": ratio_summary(np.array([r["ratio_truth_echo"] for r in sel])),
            "exposed_ratio_truth_echo": ratio_summary(np.array([r["ratio_truth_echo"] for r in sel if r["ratio_true"] >= EDGES[0]])),
            "exposed_n_truth_echoes_below_f1_median": float(np.median([r["n_truth_echoes_below_f1"] for r in sel
                                                                       if r["ratio_true"] >= EDGES[0]] or [float("nan")])),
            "sci05_fail_by_band": fail_share_by_band(rt, np.array([r["sci05"] for r in sel]), SCI05_THRESHOLD),
            "sci07_fail_by_band": fail_share_by_band(rt, np.array([r["sci07_m"] for r in sel]), SCI07_THRESHOLD_M),
            "first_level_error_by_band": by_band(rt, np.array([r["err_first_m"] for r in sel])),
            "deep_level_error_by_band": by_band(rt, np.array([r["err_deep_m"] for r in sel])),
            "median_level_error_by_band": by_band(rt, np.array([r["err_median_m"] for r in sel])),
        }
    return out


def topist_comparison(reference_root: Path, synthetic: list[dict[str, Any]], curve: str = "exp_1400km_wide",
                      grid: str = "topist") -> dict[str, Any]:
    """The synthetic bias of ``curve`` read at each TOPIST pass's first-sample ratio, against the round-trip offset, by band."""
    p = reference_root / TOPIST_REFERENCE / "wp6_scaled_f2_passes.csv"
    if not p.exists():
        return {"available": False}
    pts = sorted((r["ratio_actual"], r["err_median_m"]) for r in synthetic
                 if r["profile"] == curve and r.get("grid") == grid and r["status"] == "ok" and math.isfinite(r["ratio_actual"]))
    if len(pts) < 2:
        return {"available": False}
    x, y = np.array([a for a, _ in pts]), np.array([b for _, b in pts]) / 1e3
    rows = [r for r in _read_csv(p) if r["variant"] in ("roundtrip", "as_scaled") and r.get("error", "") == ""
            and math.isfinite(_f(r["first_over_fn"])) and math.isfinite(_f(r["dh_median_km"]))]
    out: dict[str, Any] = {"available": True, "curve": curve, "grid": grid}
    for variant in ("as_scaled", "roundtrip"):
        sel = [r for r in rows if r["variant"] == variant]
        ratio = np.array([_f(r["first_over_fn"]) for r in sel])
        meas = np.array([_f(r["dh_median_km"]) for r in sel])
        pred = np.interp(ratio, x, y, left=float(y[0]), right=np.nan)   # under the curve's first ratio the bias is its baseline
        out[variant] = {
            "n": len(sel),
            "measured_by_band": by_band(ratio, meas), "synthetic_at_the_pass_ratio_by_band": by_band(ratio, pred),
            "n_outside_the_curve": int(np.sum(~np.isfinite(pred))),
        }
    return out


# -- the study ------------------------------------------------------------------------------------


def _fmt(v: float, nd: int = 1) -> str:
    return f"{v:.{nd}f}" if isinstance(v, float) and math.isfinite(v) else "-"


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    import csv as _csv

    if not rows:
        return
    cols = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = _csv.DictWriter(fh, fieldnames=cols)
        w.writeheader()
        w.writerows(rows)


def _summary(expo: dict[str, Any], synth: list[dict[str, Any]], topist: dict[str, Any], n_runs: int,
             names: dict[str, str]) -> str:
    lines = ["WP6 first-lamina plan, step 1: how far the linear first lamina is exposed.  Measure only: no lamination, tracker, "
             "pinned reference or number is changed.", "",
             f"Pinned runs: {n_runs} of `{names['campaign']}` (ratio from the first retrieved level), Phase 2 runs flagged from "
             f"`{names['peak_chapman']}` and `{names['peak_isis1']}`.", "",
             "### (a) f1 / f0 on the pinned runs (f0 the true plasma frequency at the spacecraft)", "",
             "| Group | Runs | f1/f0 median [Q1, Q3] | share at or above 1.2 | 1.6 | 2.0 | f1/f0_used median |", "|---|---|---|---|---|---|---|"]
    for name, g in expo.items():
        s = g["ratio_true"]
        lines.append(f"| {name} | {g['n_runs']} | {_fmt(s['median'], 2)} [{_fmt(s['q1'], 2)}, {_fmt(s['q3'], 2)}] | "
                     f"{_fmt(s['share_ge']['1.2'], 2)} | {_fmt(s['share_ge']['1.6'], 2)} | {_fmt(s['share_ge']['2.0'], 2)} | "
                     f"{_fmt(g['ratio_used']['median'], 2)} |")
    lines += ["", "Where the truth's own first O echo is (the lowest frequency above f0 at which the truth returned one), for the runs whose "
              "retrieval starts at f1/f0 of 1.2 or more: median f1_truth/f0 [Q1, Q3], and the median number of truth echoes under the "
              "first level used.", "", "| Group | Runs with f1/f0 at or above 1.2 | f1_truth/f0 median [Q1, Q3] | truth echoes under f1, median |", "|---|---|---|---|"]
    for name, g in expo.items():
        e = g["exposed_ratio_truth_echo"]
        if e["n"]:
            lines.append(f"| {name} | {e['n']} | {_fmt(e['median'], 2)} [{_fmt(e['q1'], 2)}, {_fmt(e['q3'], 2)}] | "
                         f"{_fmt(g['exposed_n_truth_echoes_below_f1_median'], 0)} |")
    lines += ["", f"Share of runs failing SCI-05 (above {SCI05_THRESHOLD:g}) and SCI-07 (above {SCI07_THRESHOLD_M / 1e3:g} km) by band of f1/f0, "
              "each over the span the chain measured (runs): ", "", "| Group | " + " | ".join(band_labels()) + " |", "|---|" + "---|" * 4]
    for name in ("chapman / clutter on", "isis1 / clutter on", "isis1 / clutter off", "Phase 2 runs (wp6_peak, clutter on)"):
        g = expo.get(name)
        if not g:
            continue
        cells = [f"{_fmt(a['share_fail'], 2)} / {_fmt(b['share_fail'], 2)} ({a['n']})"
                 for a, b in zip(g["sci05_fail_by_band"], g["sci07_fail_by_band"], strict=True)]
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += ["", "Height error of the whole chain (retrieved less true, m) by band of f1/f0, median (runs): first level under the "
              "spacecraft point | deepest level | median over levels.  An association, not the first lamina's effect alone.", "",
              "| Group | " + " | ".join(band_labels()) + " |", "|---|" + "---|" * 4]
    for name in ("chapman / clutter on", "isis1 / clutter on", "isis1 / clutter off", "Phase 2 runs (wp6_peak, clutter on)"):
        g = expo.get(name)
        if not g:
            continue
        cells = []
        for a, b, c in zip(g["first_level_error_by_band"], g["deep_level_error_by_band"], g["median_level_error_by_band"], strict=True):
            cells.append(f"{_fmt(a['median'], 0)} / {_fmt(b['median'], 0)} / {_fmt(c['median'], 0)} ({a['n']})")
        lines.append(f"| {name} | " + " | ".join(cells) + " |")
    lines += ["", "### (b) The synthetic sweep: bias of the present lamination against f1/f0 (retrieved less true, m)", "",
              "| Profile | Grid | f1/f0 target | f1/f0 actual | echoes | err first level | err deepest level | err median over levels | hmF2 err (completion to the peak) |",
              "|---|---|---|---|---|---|---|---|---|"]
    for r in synth:
        if r["status"] == "too_few_echoes":
            lines.append(f"| {r['profile']} | {r['grid']} | {r['ratio_target']:g} | - | {r['n_echoes']} | too few echoes | | | |")
            continue
        lines.append(f"| {r['profile']} | {r['grid']} | {r['ratio_target']:g} | {_fmt(r['ratio_actual'], 2)} | {r['n_echoes']} | "
                     f"{_fmt(r['err_first_m'], 0)} | {_fmt(r['err_deep_m'], 0)} | {_fmt(r['err_median_m'], 0)} | "
                     f"{_fmt(r['hmf2_err_m'], 0)} |")
    if topist.get("available"):
        lines += ["", f"### (c) The synthetic curve `{topist['curve']}` ({topist['grid']} grid) against the TOPIST offsets (km, profile at equal plasma frequency)", "",
                  "| Variant | Band of first sample over f_N | Passes | Measured median | Synthetic at the passes' ratios |", "|---|---|---|---|---|"]
        for v in ("as_scaled", "roundtrip"):
            for m, s in zip(topist[v]["measured_by_band"], topist[v]["synthetic_at_the_pass_ratio_by_band"], strict=True):
                lines.append(f"| {v} | {m['label']} | {m['n']} | {_fmt(m['median'])} | {_fmt(s['median'])} ({s['n']}) |")
    return "\n".join(lines) + "\n"


@register_study(
    "wp6_first_lamina",
    description="WP6 first-lamina plan step 1: f1/f0 on the pinned runs and the bias of the linear first lamina (measure only)",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    import json

    from tss.config import repo_root

    opts = dict(config.get("wp6_first_lamina", {}) or {})
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "l1_echoes": L1_ECHO_SEED}
    root = Path(opts.get("reference_root") or (repo_root() / "data" / "reference"))
    ratios = tuple(float(x) for x in (opts.get("ratios") or TARGET_RATIOS))
    law = str(opts.get("lamina_law") or "linear_f")   # off by default: the law of the retrieval in the synthetic sweep
    from tss.studies import wp4_campaign as w

    profiles = list(opts.get("profiles") or [*w.PROFILES, *EXPONENTIALS])
    names = {**PINNED, **dict(opts.get("pinned") or {})}
    pinned = pinned_runs(root, names)
    expo = exposure_tables(pinned)
    synth: list[dict[str, Any]] = []
    for p in profiles:
        synth += synthetic_case(p, ratios=ratios, lamina_law=law)
    for p in profiles:
        if p in EXPONENTIALS:       # the same topsides on a TOPIST-like grid (0.6 % steps), for the comparison with its offsets
            synth += synthetic_case(p, ratios=ratios, step_fraction=TOPIST_STEP_FRACTION, step_cap_hz=1.0e12, grid="topist",
                                    lamina_law=law)
    topist = topist_comparison(root, synth)
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "wp6_first_lamina_pinned.csv", pinned)
    _write_csv(out_dir / "wp6_first_lamina_synthetic.csv", synth)
    (out_dir / "wp6_first_lamina.json").write_text(
        json.dumps({"options": {"lamina_law": law, "ratios": list(ratios), "profiles": profiles, "edges": list(EDGES), "reference_root": str(root)},
                    "exposure": expo, "synthetic": synth, "topist": topist}, indent=1, default=float) + "\n", encoding="utf-8")
    text = _summary(expo, synth, topist, len(pinned), names)
    outputs = [out_dir / n for n in ("wp6_first_lamina_pinned.csv", "wp6_first_lamina_synthetic.csv", "wp6_first_lamina.json")]
    ok = [r for r in synth if r["status"] == "ok"]
    metrics: dict[str, Any] = {"n_pinned_runs": len(pinned), "n_synthetic_rows": len(synth), "n_synthetic_ok": len(ok)}
    for k in ("chapman / clutter on", "isis1 / clutter on", "Phase 2 runs (wp6_peak, clutter on)"):
        if k in expo:
            metrics[k] = {"median_ratio": expo[k]["ratio_true"]["median"], "share_ge": expo[k]["ratio_true"]["share_ge"]}
    return StudyResult(outputs=outputs, summary=text, metrics=metrics)
