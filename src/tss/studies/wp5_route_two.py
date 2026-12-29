"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-23

WP5 Phase 6a, route two at signal level: two passes of one ground track through the
full chain, the heights differenced at matched plasma frequencies
(``docs/route-two.md``).

WHAT IS RUN
-----------
The six Chapman ionospheres of ``wp4_campaign``, clutter on, A1 stepped sweep.  The
truth of the second pass is the first one's moved by ``l0/translated``.  Every case
drifts at ``w_mps``; to that it adds nothing (``shift``), a ramp of 1 or 3 degrees
rising along the track with the second pass 0, 16 or 32 km along it (``ramp*``), or
a layer 10 % thicker (``thick``).  The noise of the two passes is independent.  The
L2 Doppler impairment is on, and under a ramp the echoes close at ``v_h sin(tilt)``
in both passes (:class:`~tss.studies.wp5_ins09.TiltedEchoes`).  Both starting
values are inverted from the same ionogram: the true one and the tracker's.

The same set is run once without noise or clutter and inverted from the true starting
value, which gives the differential bias the two passes do not share.  (The tracker
takes its detection floor from the noise, so without noise it has no starting value;
for it the median error over the seeds stands in.)

WHAT IS COUNTED
---------------
``d = (z2 - z1) - (t2 - t1)`` at each matched plasma frequency, ``z`` retrieved and
``t`` true; ``d / dt`` is the error of the vertical drift against the truth over the
two places.  ``ratio_formula_mc`` is its scatter over seeds against
``sqrt(2) sigma_z / dt`` with ``sigma_z`` the scatter of the first pass over seeds;
``ratio_formula_linear`` is the same against the linearised ``alt_sigma_m``;
``ratio_formula_robust`` uses median absolute deviations.  The pairing offset moves
``(z2 - z1) / dt`` away from ``w`` by ``dx tan(tilt) / dt`` and is reported as a
term of its own.

THE TILT IS PARAMETER LEVEL
---------------------------
The analytic L1 tier sounds at vertical incidence, so the ionogram holds no arrival
angle.  The tilt of each pass comes from
:func:`~tss.l3_signal.novel.second_look_estimator.estimate_second_look` with the
change of virtual range taken from the two ionograms, referred to free space by the
refractive index at the spacecraft (:func:`change_of_range_m`, true plasma frequency
there), and the line-of-sight rate taken as the truth plus ``rate_noise_mps`` of
Gaussian noise.

CONFIGURATION
-------------
``wp5_route_two`` block, all optional::

    seeds: [1, ..., 30]
    profiles: [mid_day_max, ...]      # default: all six
    dts_s: [60, 120, 264, 522]        # the ramp offsets of 0 and 32 km run at 120 s only
    cases: [shift, thick, ...]        # default: all
    w_mps: 25.0
    rate_noise_mps: 10.0
    n_freq: 25
    configuration: leo_500km_single
    noise_free: true
    truth_trace: false                # WP7 diagnostic: the noise-free passes invert the true O and X ranges
    workers: null                     # default: cores less two
    checkpoint: null                  # a path: each finished pass is kept there and a rerun skips it

RUNNING
-------
``tss study wp5_route_two --out results/wp5_route_two --strict``.  One run of the
chain per pass, profile and seed: 23 per profile and seed.
"""

from __future__ import annotations

import io
import json
import os
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies.jobs import record_seeds

DEFAULTS: dict[str, Any] = {
    "seeds": list(range(1, 31)), "profiles": None, "dts_s": [60.0, 120.0, 264.0, 522.0], "cases": None,
    "w_mps": 25.0, "rate_noise_mps": 10.0, "n_freq": 25, "configuration": "leo_500km_single",
    "noise_free": True, "workers": None, "checkpoint": None,
    "truth_trace": False,     # a WP7 diagnostic: the noise-free passes invert the TRUE O and X ranges, not the tracker's
}
STARTS = ("truth", "tracker")
"""The starting plasma frequency at the spacecraft: the true one, or the tracker's."""
UNCERTAINTY = {"calibration": "default", "bias": False, "jacobian_method": "frozen", "f0_method": "normal_quadrature"}
TILT_GRADE_DEG = 0.08
_SUBSET_DT_S = 120.0


def cases() -> list[dict[str, Any]]:
    """The truth cases of the second pass.  ``dts_s`` of ``None`` means every interval."""
    def case(name: str, *, tilt: float = 0.0, offset: float = 0.0, thick: float = 1.0, dts: Any = None) -> dict:
        return {"name": name, "tilt_deg": tilt, "offset_m": offset, "thickness": thick, "dts_s": dts}

    out = [case("shift"), case("thick", thick=1.1)]
    for tilt in (1.0, 3.0):
        for km in (0, 16, 32):
            out.append(case(f"ramp{tilt:.0f}_{km}km", tilt=tilt, offset=km * 1.0e3,
                            dts=None if km == 16 else (_SUBSET_DT_S,)))
    return out


def _dts_of(case: Mapping[str, Any], dts_s: Sequence[float]) -> list[float]:
    own = case["dts_s"]
    return [float(d) for d in dts_s if own is None or float(d) in own]


def pass_jobs(chosen: Sequence[Mapping[str, Any]], dts_s: Sequence[float]) -> list[tuple]:
    """The passes of one profile and seed: the first passes (one per tilt) and the second ones."""
    first = [("p1", t) for t in sorted({float(c["tilt_deg"]) for c in chosen})]
    return first + [("p2", c["name"], d) for c in chosen for d in _dts_of(c, dts_s)]


def moved_truth(profile: str, case: Mapping[str, Any], dt_s: float, *, w_mps: float, lat_deg: float,
                lon_deg: float, heading_rad: float) -> Any:
    """The L0 tier of the second pass: the profile's, drifted and reshaped as the case says.

    A ramp rises along the heading from a point ``offset_m`` behind the second pass's place,
    so the plasma there is ``w dt + offset tan(tilt)`` above the first pass's.
    """
    from tss.constants import R_EARTH_M
    from tss.l0_ionosphere import TranslatedTruth
    from tss.studies import wp4_campaign as w

    kwargs: dict[str, Any] = {}
    if case["tilt_deg"]:
        dx = float(case["offset_m"])
        ref_lat = float(lat_deg) - float(np.degrees(dx * np.cos(heading_rad) / R_EARTH_M))
        ref_lon = float(lon_deg) - float(np.degrees(dx * np.sin(heading_rad)
                                                    / (R_EARTH_M * np.cos(np.radians(ref_lat)))))
        kwargs = {"tilt_deg": float(case["tilt_deg"]), "tilt_azimuth_deg": float(np.degrees(heading_rad)),
                  "ref_lat_deg": ref_lat, "ref_lon_deg": ref_lon}
    return TranslatedTruth(w._l0_for(profile), offset_m=float(w_mps) * float(dt_s),
                           thickness_factor=float(case["thickness"]), **kwargs)


def _site(profile: str, configuration: str) -> tuple[Any, float, float]:
    """The platform state over a profile's place, and the latitude and longitude."""
    from tss.config import load_yaml, resolve_path
    from tss.studies import platform_for
    from tss.studies import wp4_campaign as w

    conf = load_yaml(resolve_path(configuration, subdir="configurations"))
    lat, lt, *_ = w.PROFILES[profile]
    lon = w._lon_for_local_time(lt)
    return replace(platform_for(conf, w.EPOCH), lat_deg=float(lat), lon_deg=lon), float(lat), lon


def matched_frequencies_hz(profile: str, *, spacecraft_alt_m: float, n: int = 25) -> np.ndarray:
    """``n`` plasma frequencies between the one at the spacecraft and foF2 of the profile.

    From a tenth to nine tenths of the way, so that they lie between the two also where the
    spacecraft is just above the peak and the two are close.
    """
    from tss.constants import plasma_frequency
    from tss.studies import wp4_campaign as w

    lat, lt, *_ = w.PROFILES[profile]
    alt = np.arange(9.0e4, float(spacecraft_alt_m) + 1.0, 200.0)
    state = w._l0_for(profile).state_at(float(lat), w._lon_for_local_time(lt), w.EPOCH, alt)
    f = plasma_frequency(np.asarray(state.ne, dtype=float))
    lo, span = float(f[-1]), float(np.max(f) - f[-1])
    return np.linspace(lo + 0.1 * span, lo + 0.9 * span, int(n))


def true_trace_ionogram(ionogram: Any, echoes: Any) -> Any:
    """``ionogram`` with the tracker's ranges replaced by the true O and X virtual ranges of the echoes.

    A diagnostic of WP7: the frequencies, the SNR and the tracker's flags (its starting priors) stay as they were, so
    the retrieval differs from the tracker's by the trace alone.  Where no echo of a mode returns, the range is NaN.
    """
    from tss.studies.wp6_depletion import true_range_m

    freq = np.asarray(ionogram.freq_hz, dtype=float)
    modes = tuple(ionogram.modes)
    cols = [true_range_m(echoes, freq, m) if m in ("O", "X") else np.full(freq.shape, np.nan) for m in modes]
    return replace(ionogram, virtual_range_m=np.stack(cols, axis=1))


def run_pass(job: tuple[str, int, tuple], config: Mapping[str, Any], opts: Mapping[str, Any], *,
             noise: bool = True) -> dict[str, Any]:
    """One pass of one profile and seed through the chain, both starting values."""
    from tss.config import load_yaml, resolve_path
    from tss.constants import density_from_plasma_frequency, plasma_frequency
    from tss.interfaces import DensityProfile
    from tss.l4_retrieval.error_budget import height_at_plasma_frequency_m, with_uncertainty
    from tss.l5_assessment.scoring import truth_altitude_at_density_m
    from tss.pipeline import build_tiers
    from tss.studies import build_instrument, campaign_grids, sweep_from_config
    from tss.studies import wp4_campaign as w
    from tss.studies.wp5_ins09 import TiltedEchoes

    profile, seed, key = job
    t0 = time.perf_counter()
    every = cases()
    platform, lat, lon = _site(profile, str(opts["configuration"]))
    heading = float(np.arctan2(platform.velocity_ned_mps[1], platform.velocity_ned_mps[0]))
    conf = load_yaml(resolve_path(str(opts["configuration"]), subdir="configurations"))
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    p_index = list(w.PROFILES).index(profile)
    if key[0] == "p1":
        tilt = float(key[1])
        l0 = w._l0_for(profile)
        stream = [int(seed), p_index, 1]           # the same for every tilt
    else:
        case = next(c for c in every if c["name"] == key[1])
        tilt = float(case["tilt_deg"])
        l0 = moved_truth(profile, case, float(key[2]), w_mps=float(opts["w_mps"]), lat_deg=lat, lon_deg=lon,
                         heading_rad=heading)
        stream = [int(seed), p_index, 2, every.index(case), int(round(float(key[2])))]

    f_req = matched_frequencies_hz(profile, spacecraft_alt_m=platform.alt_m, n=int(opts["n_freq"]))
    fine = l0.state_at(lat, lon, w.EPOCH, np.arange(9.0e4, float(platform.alt_m) + 1.0, 200.0))
    ne_req = density_from_plasma_frequency(f_req)
    t_m = truth_altitude_at_density_m(DensityProfile(alt_m=np.zeros_like(ne_req), ne=ne_req), fine)
    f0_true = float(plasma_frequency(np.asarray(fine.ne, dtype=float)[-1]))
    nan = np.full(f_req.shape, np.nan)
    rec: dict[str, Any] = {"t_m": np.asarray(t_m, dtype=float), "z_m": {s: nan for s in STARTS},
                           "sigma_m": {s: nan for s in STARTS}, "range_m": np.empty(0), "freq_hz": np.empty(0),
                           "f0_hz": f0_true, "error": ""}
    try:
        state = l0.state_at(lat, lon, w.EPOCH, alt_m)
        tiers = build_tiers({k: config["tiers"][k] for k in ("l1", "l3")})
        l1 = TiltedEchoes(tiers["l1"], tilt) if tilt else tiers["l1"]
        l2 = build_instrument(config["tiers"]["l2"], config, conf)
        l2.impairments = replace(l2.impairments, doppler=True)
        l2.thermal_noise = bool(noise)
        clutter = w._clutter_for(dict(config), "on") if noise else None
        echoes = l1.echoes(state, platform, freq_hz, np.random.default_rng([*stream, 0]))
        if clutter is not None:
            echoes = clutter.augment(echoes, state, platform, freq_hz, np.random.default_rng([*stream, 1]))
        signal = l2.receive(echoes, sweep, np.random.default_rng([*stream, 2]))
        ionogram = tiers["l3"].form_ionogram(signal, platform)
        if opts.get("truth_trace") and not noise:
            ionogram = true_trace_ionogram(ionogram, echoes)
        r = np.asarray(ionogram.virtual_range_m, dtype=float)
        rec["range_m"] = r[:, 0] if r.ndim == 2 else r
        rec["freq_hz"] = np.asarray(ionogram.freq_hz, dtype=float)
        spec = config["tiers"]["l4"]
        spec = {"name": spec} if isinstance(spec, str) else dict(spec)
        z_m, sigma_m = {}, {}
        for start in STARTS:
            l4 = build_tiers({"l4": {**spec, "start_plasma_hz": f0_true} if start == "truth" else spec})["l4"]
            prof = l4.invert(ionogram, platform)
            prof = with_uncertainty(prof, ionogram, platform, l4=l4, k_f_hz_per_s=sweep.k_f_hz_per_s,
                                    direction=sweep.direction, **UNCERTAINTY)
            if (prof.flags or {}).get("no_trace"):
                z_m[start], sigma_m[start] = nan, nan
            else:
                z_m[start], sigma_m[start] = (np.asarray(v, dtype=float)
                                              for v in height_at_plasma_frequency_m(prof, f_req))
        rec["z_m"], rec["sigma_m"] = z_m, sigma_m
    except (ValueError, FloatingPointError, np.linalg.LinAlgError) as exc:    # recorded, the study goes on
        rec["error"] = f"{type(exc).__name__}: {exc}"
    rec["run_s"] = time.perf_counter() - t0
    return rec


# -- the counting --------------------------------------------------------------------------


def tilt_per_pass(*, dp_m: float, dt_s: float, rate1_mps: float, rate2_mps: float,
                  velocity_mps: Sequence[float]) -> tuple[float, float]:
    """The along-track tilt at each pass, degrees, positive for a surface rising ahead."""
    from tss.l3_signal.novel.second_look_estimator import PassMeasurement, estimate_second_look

    v = (float(velocity_mps[0]), float(velocity_mps[1]))
    est = estimate_second_look(PassMeasurement(0.0, 0.0, float(rate1_mps), v),
                               PassMeasurement(float(dt_s), float(dp_m), float(rate2_mps), v))
    # the estimator returns the horizontal part of the upward normal, which leans back from a rise
    return tuple(float(-np.degrees(np.arcsin(np.clip(a, -1.0, 1.0))))
                 for a in (est.slope_along_1, est.slope_along_2))


def change_of_range_m(first_m: np.ndarray, second_m: np.ndarray, freq_hz: np.ndarray, *, f0_hz: float) -> float:
    """The change of virtual range between two passes, referred to free space at the spacecraft.

    A layer that rises by ``d`` under a spacecraft inside the plasma shortens the virtual range
    by ``d / mu``, ``mu`` the refractive index at the spacecraft at that sounding frequency.
    Each column's change is multiplied by ``mu`` (field-free) and the median is taken.
    """
    f = np.asarray(freq_hz, dtype=float)
    d = np.asarray(second_m, dtype=float) - np.asarray(first_m, dtype=float)
    ok = np.isfinite(d) & (f > float(f0_hz))
    if not ok.any():
        return float("nan")
    return float(np.median(d[ok] * np.sqrt(1.0 - (float(f0_hz) / f[ok]) ** 2)))


def _pairs(records: Mapping[tuple, Mapping[str, Any]], case: Mapping[str, Any], dt: float):
    """``(profile, seed, first, second)`` of every complete pair of one case and interval."""
    second = ("p2", case["name"], float(dt))
    for (profile, seed, key), b in records.items():
        if key != second:
            continue
        a = records.get((profile, seed, ("p1", float(case["tilt_deg"]))))
        if a is not None:
            yield profile, seed, a, b


def _nanstd(a: np.ndarray) -> np.ndarray:
    """Standard deviation down the seeds where at least two are finite, else NaN."""
    n = np.isfinite(a).sum(axis=0)
    out = np.full(a.shape[1:], np.nan)
    if (n >= 2).any():
        out[n >= 2] = np.nanstd(a[:, n >= 2], axis=0, ddof=1)
    return out


def _nanmad(a: np.ndarray) -> np.ndarray:
    """1.4826 times the median absolute deviation down the seeds, NaN below three."""
    n = np.isfinite(a).sum(axis=0)
    out = np.full(a.shape[1:], np.nan)
    if (n >= 3).any():
        x = a[:, n >= 3]
        out[n >= 3] = 1.4826 * np.nanmedian(np.abs(x - np.nanmedian(x, axis=0)), axis=0)
    return out


def _median_finite(x: np.ndarray) -> float:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    return float(np.median(x)) if x.size else float("nan")


def summarise(records: Mapping[tuple, Mapping[str, Any]], noise_free: Mapping[tuple, Mapping[str, Any]],
              chosen: Sequence[Mapping[str, Any]], dts_s: Sequence[float], *, w_mps: float,
              rate_noise_mps: float, v_h_mps: float, heading_rad: float = 0.0) -> dict[str, Any]:
    """The table of each case, interval and starting value, the noise-free bias and the tilts."""
    velocity = (v_h_mps * np.cos(heading_rad), v_h_mps * np.sin(heading_rad))
    pairs_out: list[dict[str, Any]] = []
    free_out: list[dict[str, Any]] = []
    tilt_out: list[dict[str, Any]] = []
    # The tilt draw is keyed on the case's place in the full list, so a run of a subset of cases
    # draws what the full run draws for the same case.
    place = {c["name"]: k for k, c in enumerate(cases())}
    for i_case, case in enumerate(chosen):
        i_case = place.get(case["name"], i_case)
        tilt = float(case["tilt_deg"])
        for dt in _dts_of(case, dts_s):
            term = float(case["offset_m"]) * float(np.tan(np.radians(tilt))) / dt
            found = list(_pairs(records, case, dt))
            profiles = list(dict.fromkeys(p for p, *_ in found))
            for start in STARTS:
                errors, drifts, sig_d, mad_d, f_mc, f_lin, f_mad = [], [], [], [], [], [], []
                for p in profiles:
                    mine = [(a, b) for q, _, a, b in found if q == p]
                    d = np.array([(b["z_m"][start] - a["z_m"][start]) - (b["t_m"] - a["t_m"]) for a, b in mine])
                    e1 = np.array([a["z_m"][start] - a["t_m"] for a, _ in mine])
                    lin = np.sqrt(np.array([a["sigma_m"][start] ** 2 + b["sigma_m"][start] ** 2 for a, b in mine]))
                    errors.append(d.ravel() / dt)
                    drifts.append(np.array([(b["z_m"][start] - a["z_m"][start]) / dt - w_mps for a, b in mine]).ravel())
                    s, m = _nanstd(d), _nanmad(d)
                    with np.errstate(invalid="ignore", divide="ignore"):
                        rss = np.sqrt(np.array([_median_finite(col**2) for col in lin.T]))
                        sig_d.append(s / dt)
                        mad_d.append(m / dt)
                        f_mc.append(s / (np.sqrt(2.0) * _nanstd(e1)))
                        f_mad.append(m / (np.sqrt(2.0) * _nanmad(e1)))
                        f_lin.append(s / rss)
                if not errors:
                    continue
                e = np.concatenate(errors)
                ok = e[np.isfinite(e)]
                q = np.percentile(np.abs(ok), [50, 90, 95, 99]) if ok.size else [np.nan] * 4
                dr = np.concatenate(drifts)
                pairs_out.append({
                    "case": case["name"], "dt_s": float(dt), "start": start, "n": int(ok.size),
                    "coverage": float(ok.size / e.size),
                    "mean_error_mps": float(np.mean(ok)) if ok.size else float("nan"),
                    "median_error_mps": _median_finite(ok),
                    "median_abs_mps": float(q[0]), "p90_abs_mps": float(q[1]), "p95_abs_mps": float(q[2]),
                    "p99_abs_mps": float(q[3]),
                    "rms_mps": float(np.sqrt(np.mean(ok**2))) if ok.size else float("nan"),
                    "sigma_w_mps": _median_finite(np.concatenate(sig_d)),
                    "sigma_w_robust_mps": _median_finite(np.concatenate(mad_d)),
                    "ratio_formula_mc": _median_finite(np.concatenate(f_mc)),
                    "ratio_formula_robust": _median_finite(np.concatenate(f_mad)),
                    "ratio_formula_linear": _median_finite(np.concatenate(f_lin)),
                    "pairing_offset_term_mps": term,
                    "median_drift_minus_w_mps": _median_finite(dr),
                })
            # -- the differential bias, noise free
            clean = list(_pairs(noise_free, case, dt))
            for start in STARTS[:1]:        # without noise the tracker has no floor to start from
                if not clean:
                    break
                d = np.concatenate([(b["z_m"][start] - a["z_m"][start]) - (b["t_m"] - a["t_m"]) for *_, a, b in clean])
                d = d[np.isfinite(d)]
                if not d.size:
                    continue
                free_out.append({"case": case["name"], "dt_s": float(dt), "start": start, "n": int(d.size),
                                 "mean_m": float(np.mean(d)), "median_abs_m": float(np.median(np.abs(d))),
                                 "rms_m": float(np.sqrt(np.mean(d**2))), "max_abs_m": float(np.max(np.abs(d)))})
            # -- the tilt at each pass, parameter-level rate
            truth_rate = w_mps * np.cos(np.radians(tilt)) + v_h_mps * np.sin(np.radians(tilt))
            errs = []
            for profile, seed, a, b in found:
                if a["range_m"].size != b["range_m"].size:
                    continue
                dp = change_of_range_m(a["range_m"], b["range_m"], a["freq_hz"],
                                       f0_hz=0.5 * (a["f0_hz"] + b["f0_hz"]))
                if not np.isfinite(dp):
                    continue
                rng = np.random.default_rng([int(seed), i_case, int(round(dt)), sum(map(ord, profile))])
                r1, r2 = truth_rate + float(rate_noise_mps) * rng.standard_normal(2)
                got = tilt_per_pass(dp_m=dp, dt_s=dt, rate1_mps=r1, rate2_mps=r2,
                                    velocity_mps=velocity)
                errs += [got[0] - tilt, got[1] - tilt]
            if errs:
                tilt_out.append({"case": case["name"], "dt_s": float(dt), "n": len(errs),
                                 "mean_error_deg": float(np.mean(errs)),
                                 "std_error_deg": float(np.std(errs, ddof=1)) if len(errs) > 1 else float("nan")})
    return {"pairs": pairs_out, "noise_free": free_out, "tilt": tilt_out,
            "by_profile": _by_profile(records, chosen, dts_s)}


def _by_profile(records: Mapping[tuple, Mapping[str, Any]], chosen: Sequence[Mapping[str, Any]],
                dts_s: Sequence[float]) -> list[dict[str, Any]]:
    """The rigid shift at two minutes, profile by profile (or the nearest case and interval run)."""
    case = next((c for c in chosen if c["name"] == "shift"), chosen[0] if chosen else None)
    if case is None or not _dts_of(case, dts_s):
        return []
    dt = min(_dts_of(case, dts_s), key=lambda d: abs(d - _SUBSET_DT_S))
    found = list(_pairs(records, case, dt))
    out = []
    for profile in dict.fromkeys(p for p, *_ in found):
        for start in STARTS:
            d = np.concatenate([(b["z_m"][start] - a["z_m"][start]) - (b["t_m"] - a["t_m"])
                                for p, _, a, b in found if p == profile]) / dt
            ok = d[np.isfinite(d)]
            q = np.percentile(np.abs(ok), [50, 95]) if ok.size else [np.nan, np.nan]
            out.append({"case": case["name"], "dt_s": float(dt), "profile": profile, "start": start,
                        "coverage": float(ok.size / d.size), "median_error_mps": _median_finite(ok),
                        "median_abs_mps": float(q[0]), "p95_abs_mps": float(q[1])})
    return out


# -- the run -------------------------------------------------------------------------------


def _worker(args: tuple) -> dict[str, Any]:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    job, config, opts, noise = args
    return run_pass(job, config, opts, noise=noise)


def _checkpoint_key(config: Mapping[str, Any], opts: Mapping[str, Any], n_jobs: int) -> str:
    """What decides the passes: the settings, the configuration, the commit and its dirty files.  Where the file is
    kept and how many workers run do not change a pass."""
    import json
    import zlib

    from tss.provenance import git_state

    state = git_state()
    code = {"commit": state.get("commit"), "dirty": state.get("dirty"), "dirty_files": sorted(state.get("dirty_files") or [])}
    given = {k: v for k, v in opts.items() if k not in ("checkpoint", "workers")}
    cfg = {k: v for k, v in config.items() if k != "wp5_route_two"}
    blob = json.dumps({"opts": given, "config": cfg, "jobs": n_jobs, "code": code}, sort_keys=True, default=str)
    return f"{zlib.crc32(blob.encode()):08x}-{len(blob)}"


def _read_checkpoint(path: Path, key: str) -> dict[int, dict[str, Any]]:
    """The passes kept in ``path``; refuses a file another run wrote.  A record cut short when the run stopped is dropped."""
    import pickle

    done: dict[int, dict[str, Any]] = {}
    if not path.exists() or path.stat().st_size == 0:
        return done
    with path.open("rb") as fh:
        try:
            head = pickle.load(fh)
        except (EOFError, pickle.UnpicklingError):
            return done
        if head != {"key": key}:
            raise ValueError(f"{path} was written by a different run (settings, configuration or commit changed);"
                             " move it aside or delete it")
        while True:
            try:
                i, res = pickle.load(fh)
            except (EOFError, pickle.UnpicklingError):
                break
            done[int(i)] = res
    return done


def compute(config: dict[str, Any]) -> dict[str, Any]:
    from tss.studies import wp4_campaign as w

    opts = {**DEFAULTS, **dict(config.get("wp5_route_two", {}) or {})}
    profiles = list(opts["profiles"] or w.PROFILES)
    chosen = [c for c in cases() if opts["cases"] is None or c["name"] in opts["cases"]]
    keys = pass_jobs(chosen, opts["dts_s"])
    jobs = [((p, int(s), k), True) for p in profiles for s in opts["seeds"] for k in keys]
    if opts["noise_free"]:
        jobs += [((p, 0, k), False) for p in profiles for k in keys]
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    workers = max(1, min(workers, len(jobs)))
    t0 = time.perf_counter()
    done: dict[tuple, dict[str, Any]] = {}
    path = Path(str(opts["checkpoint"])) if opts.get("checkpoint") else None
    key = _checkpoint_key(config, opts, len(jobs))
    kept = _read_checkpoint(path, key) if path else {}
    out_fh = None
    if path:
        import pickle

        path.parent.mkdir(parents=True, exist_ok=True)
        out_fh = path.open("wb")           # the header and the passes kept: a record cut short at the end is dropped
        pickle.dump({"key": key}, out_fh)
        for i, res in kept.items():
            pickle.dump((i, res), out_fh)
        out_fh.flush()
    for i, (job, noise) in enumerate(jobs):
        if i in kept:
            done[(job, noise)] = kept[i]
    if kept:
        print(f"wp5_route_two: {len(kept)}/{len(jobs)} passes taken from the checkpoint", flush=True)
    todo = [i for i, (job, noise) in enumerate(jobs) if (job, noise) not in done]

    def keep(i: int, res: dict[str, Any]) -> None:
        done[jobs[i]] = res
        if out_fh:
            import pickle

            pickle.dump((i, res), out_fh)
            out_fh.flush()

    try:
        if workers == 1:
            for i in todo:
                keep(i, run_pass(jobs[i][0], config, opts, noise=jobs[i][1]))
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                futures = {ex.submit(_worker, (jobs[i][0], config, opts, jobs[i][1])): i for i in todo}
                for n, fut in enumerate(as_completed(futures), 1):
                    keep(futures[fut], fut.result())
                    if n % 200 == 0:
                        print(f"wp5_route_two: {len(done)}/{len(jobs)} passes, {(time.perf_counter() - t0) / 60:.1f} min",
                              flush=True)
    finally:
        if out_fh:
            out_fh.close()
    wall = time.perf_counter() - t0
    records = {job: done[(job, True)] for job, noise in jobs if noise}
    free = {job: done[(job, False)] for job, noise in jobs if not noise}
    platform, *_ = _site(profiles[0], str(opts["configuration"]))
    v = platform.velocity_ned_mps
    summary = summarise(records, free, chosen, opts["dts_s"], w_mps=float(opts["w_mps"]),
                        rate_noise_mps=float(opts["rate_noise_mps"]), v_h_mps=float(np.hypot(v[0], v[1])),
                        heading_rad=float(np.arctan2(v[1], v[0])))
    errors = [f"{job}: {rec['error']}" for job, rec in {**records, **free}.items() if rec["error"]]
    return {"profiles": profiles, "seeds": [int(s) for s in opts["seeds"]], "dts_s": list(opts["dts_s"]),
            "cases": [c["name"] for c in chosen], "w_mps": float(opts["w_mps"]),
            "rate_noise_mps": float(opts["rate_noise_mps"]), "workers": workers, "n_passes": len(jobs),
            "wall_s": wall, "chain_s": float(sum(r.get("run_s", 0.0) for r in done.values())),
            "errors": errors, "summary": summary, "records": {**records, **free},
            "truth_trace": bool(opts["truth_trace"])}


def _text(res: dict[str, Any]) -> str:
    s = res["summary"]
    lines = [
        "# wp5_route_two: two passes of one ground track through the full chain",
        "",
        f"{len(res['profiles'])} Chapman profiles x {len(res['seeds'])} seeds; {res['n_passes']} passes,"
        f" {len(res['errors'])} failed; {res['workers']} workers, {res['wall_s'] / 60:.1f} min wall,"
        f" {res['chain_s'] / res['n_passes']:.1f} s per pass.  Drift {res['w_mps']:g} m/s.",
        "",
        *(["**Diagnostic run**, not a result of the chain as it flies: the noise-free passes invert the TRUE O and X"
           " ranges of the echoes (starting priors and sample flags as the tracker left them).  Their noise-free rows"
           " are the retrieval's own error with a perfect trace; the noisy rows are the chain as it flies.", ""]
          if res.get("truth_trace") else []),
        "## Vertical drift error, (z2 - z1) less the truth, over dt",
        "",
        "| Case | dt (min) | start | covered | mean | median | median abs | 95 % | 99 % | sigma_w | robust | / formula |"
        " robust / formula | / linear | pairing term | median (drift - w) |",
        "|" + "---|" * 16,
    ]
    for r in s["pairs"]:
        lines.append(
            f"| {r['case']} | {r['dt_s'] / 60:.1f} | {r['start']} | {r['coverage']:.2f} | {r['mean_error_mps']:.2f}"
            f" | {r['median_error_mps']:.2f} | {r['median_abs_mps']:.2f} | {r['p95_abs_mps']:.2f} | {r['p99_abs_mps']:.2f} | {r['sigma_w_mps']:.2f}"
            f" | {r['sigma_w_robust_mps']:.2f} | {r['ratio_formula_mc']:.2f} | {r['ratio_formula_robust']:.2f}"
            f" | {r['ratio_formula_linear']:.2f} | {r['pairing_offset_term_mps']:.2f}"
            f" | {r['median_drift_minus_w_mps']:.2f} |")
    lines += ["", "All drift figures in m/s.  The absolute columns are of the error against the truth.", "",
              "## By profile", "", "| Profile | start | covered | median | median abs | 95 % |", "|---|---|---|---|---|---|"]
    for r in s["by_profile"]:
        lines.append(f"| {r['profile']} | {r['start']} | {r['coverage']:.2f} | {r['median_error_mps']:.2f}"
                     f" | {r['median_abs_mps']:.2f} | {r['p95_abs_mps']:.2f} |")
    lines += ["", "## Differential bias, noise free, true starting value (m)", "",
              "| Case | dt (min) | start | mean | median | rms | max |", "|---|---|---|---|---|---|---|"]
    for r in s["noise_free"]:
        lines.append(f"| {r['case']} | {r['dt_s'] / 60:.1f} | {r['start']} | {r['mean_m']:.0f} |"
                     f" {r['median_abs_m']:.0f} | {r['rms_m']:.0f} | {r['max_abs_m']:.0f} |")
    lines += ["", f"## Tilt at each pass (parameter level: rate noise of {res['rate_noise_mps']:g} m/s assumed)", "",
              f"The grade is {TILT_GRADE_DEG} degrees per pass.", "",
              "| Case | dt (min) | mean error (deg) | std (deg) |", "|---|---|---|---|"]
    for r in s["tilt"]:
        lines.append(f"| {r['case']} | {r['dt_s'] / 60:.1f} | {r['mean_error_deg']:.3f} | {r['std_error_deg']:.3f} |")
    return "\n".join(lines)


@register_study(
    "wp5_route_two",
    description="WP5 P6a: route two at signal level, two passes of one ground track through the full chain",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-23"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(dict(config))
    record_seeds(manifest, res)
    records = res.pop("records")
    keys = sorted(records, key=str)
    n_col = max(records[k]["range_m"].size for k in keys)

    def column(k: tuple, name: str) -> np.ndarray:    # a failed pass has no columns
        a = records[k][name]
        return a if a.size == n_col else np.full(n_col, np.nan)

    levels = out_dir / "wp5_route_two_levels.npz"
    np.savez_compressed(
        levels,
        keys=np.array([json.dumps(k) for k in keys]),
        t_m=np.array([records[k]["t_m"] for k in keys]),
        **{f"z_{s}_m": np.array([records[k]["z_m"][s] for k in keys]) for s in STARTS},
        **{f"sigma_{s}_m": np.array([records[k]["sigma_m"][s] for k in keys]) for s in STARTS},
        range_m=np.array([column(k, "range_m") for k in keys]),
        freq_hz=np.array([column(k, "freq_hz") for k in keys]),
        f0_hz=np.array([records[k]["f0_hz"] for k in keys]),
    )
    outputs = [levels]
    for name in ("pairs", "by_profile", "noise_free", "tilt"):
        rows = res["summary"][name]
        path = out_dir / f"wp5_route_two_{name}.csv"
        cols = list(rows[0]) if rows else []
        with path.open("w", encoding="utf-8") as fh:
            fh.write(",".join(cols) + "\n")
            for r in rows:
                fh.write(",".join(f"{r[c]:.6g}" if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n")
        outputs.append(path)
    jpath = out_dir / "wp5_route_two.json"
    jpath.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    base = [r for r in res["summary"]["pairs"] if r["case"] == "shift" and r["dt_s"] == _SUBSET_DT_S]
    metrics: dict[str, Any] = {"n_passes": res["n_passes"], "n_failed": len(res["errors"])}
    for r in base:
        metrics[f"sigma_w_{r['start']}_mps"] = r["sigma_w_mps"]
        metrics[f"ratio_formula_{r['start']}"] = r["ratio_formula_mc"]
    # A pass that raised is a hole in the result, not a data point (code review C-M05).
    return StudyResult(outputs=[*outputs, jpath], summary=_text(res), metrics=metrics,
                       exit_code=1 if res["errors"] else 0)
