"""Layer: L5
WP: WP6, WP7
Claims: C1, C2
Status: implemented
Requirements: INS-01a, INS-01b, INS-02, INS-04, INS-05, INS-07, INS-08, INS-09, INS-10, SCI-09, SCI-18

Truth-versus-retrieval error metrics, and the achieved instrument numbers read
off the ionogram.

This module computes; it does not judge.  It returns a plain dictionary of
metrics keyed by name, and :mod:`tss.l5_assessment.requirements_check` maps
those names onto requirement IDs and decides verdicts.  The separation is
deliberate.  Changing what is measured and changing what counts as passing are
different changes, and a module that did both would make it impossible to see
which of the two moved when a verdict changed.

Every metric is either a number, a boolean, or ``None``.  ``None`` means the
metric could not be computed from what was supplied, and the requirements check
turns it into ``not_evaluated``.  There is no metric that defaults to a
plausible value, because a default would be scored as though it had been
measured.

The metrics
-----------

*Density accuracy.*  Fractional and absolute, both as an RMS and as a bias.
Both forms are reported because they answer different questions: the fractional
error is what the science requirement is written in, and the absolute error is
what shows whether the fractional error is being driven by the low-density top
of the profile where a small absolute error is a large fraction.

*Height error at matched density.*  For each retrieved point, the altitude at
which the truth profile has the same electron density, subtracted from the
altitude the retrieval put it at.  This is the metric that a topside inversion
should be judged on, because the inversion's job is to place a density at a
height, and comparing densities at a common height instead converts a height
error into a density error through whatever the local gradient happens to be.
Where the profile is steep a small height error looks like a large density
error, and where it is flat a large height error looks like none at all.  Both
are reported; the height error is the more honest of the two.

*Achieved instrument numbers.*  Range resolution, unambiguous range, ionogram
period, the realised frequency step law, the signal to noise ratio per range
cell, the lowest frequency at which an echo was obtained, and along-track
sampling.  These are read from the ionogram and its flags rather than from the
configuration, so that what is scored is what the processing achieved and not
what the campaign asked for.

A note on the along-track number
---------------------------------
``along_track_sampling_m`` is the ionogram period times the horizontal speed of
the platform.  Two things about it.  The horizontal speed is the magnitude
of the north and east components of ``PlatformState.velocity_ned_mps``, the
frame the interface carries the velocity in.  And the spacing
that matters for SCI-09 is the spacing of the reflection points, which are
below the spacecraft and therefore move slightly slower, by the factor
``(R_E + h_r) / (R_E + h_s)``.  Using the spacecraft speed overstates the
spacing by a few per cent, which is the conservative direction, and the
correction is not applied because the reflection altitude varies across the
sweep and picking one would be arbitrary.

It is also sampling and not resolution.  The along-track cell is the antenna
footprint, which for an electrically small antenna with no directivity is very
much larger than the sampling interval.  Making the resolution match the
sampling is what along-track aperture synthesis would be for; it was
exploratory and was retired in WP5 (decision D9, 2026-11-24).  SCI-09 as
written asks for sampling, so sampling is what is reported, and the gap
between the two is recorded here rather than left implicit.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.interfaces import DensityProfile, EchoSet, Ionogram, IonosphereState, PlatformState

__all__ = [
    "INS02_GOAL_STEP_CROSSOVER_HZ",
    "INS02_STEP_CROSSOVER_HZ",
    "compute_metrics",
    "profile_metrics",
    "ionogram_metrics",
    "height_error_at_matched_density_m",
    "truth_altitude_at_density_m",
    "sigma_coverage_metrics",
    "peak_metrics",
    "measured_part",
    "along_track_sampling_m",
    "profile_scoring_basis",
    "truth_echo_cells",
    "truth_echo_metrics",
]

#: Row flags of an EchoSet that mean there is no echo.
_NO_ECHO_FLAGS = ("evanescent", "penetrating")

#: Frequency at which the INS-02 step law changes from the fractional rule to
#: the absolute cap: ``150 kHz / 0.05``.  Below it the 5 per cent fraction is
#: the binding constraint; above it the 150 kHz cap is.  The requirement's own
#: note names the 3 MHz crossover, and this is where that number comes from.
INS02_STEP_CROSSOVER_HZ = 150.0e3 / 0.05

#: The same crossover for the INS-02 goal law, ``min(0.025 f, 150 kHz)``, which
#: is ``150 kHz / 0.025`` = 6 MHz.  The goal keeps the 150 kHz cap of the
#: threshold law (SRM Rev H, INS-02 and the INS-03 goal of 211 steps), so one
#: fraction normalised at 3 MHz cannot express both laws.
INS02_GOAL_STEP_CROSSOVER_HZ = 150.0e3 / 0.025


def _finite_pairs(a: np.ndarray, b: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Rows where both arrays are finite."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    keep = np.isfinite(a) & np.isfinite(b)
    return a[keep], b[keep]


def _topside_segment(truth: IonosphereState) -> tuple[np.ndarray, np.ndarray]:
    """The part of the truth profile above the density peak, altitude ascending.

    Restricting to the topside is what makes density a monotonic function of
    altitude, which is what lets a density be inverted back to a height.  Below
    the peak the same density occurs twice and the question "at what height does
    the truth have this density" has two answers.
    """
    alt = np.asarray(truth.alt_m, dtype=float)
    ne = np.asarray(truth.ne, dtype=float)
    if alt.ndim != 1 or ne.shape != alt.shape:
        raise ValueError("IonosphereState.alt_m and .ne must be parallel 1-D arrays")
    peak = int(np.argmax(ne))
    return alt[peak:], ne[peak:]


def truth_altitude_at_density_m(
    retrieved: DensityProfile,
    truth: IonosphereState,
) -> np.ndarray:
    """The truth altitude at the density of each retrieved point, metres.

    One entry per retrieved point, in its order, NaN where the point has no
    match: a non-finite or non-positive density, or a density outside the range
    the truth topside covers.  Points outside that range are marked rather than
    extrapolated, because the height at a density the truth never reaches is
    not defined.  :func:`height_error_at_matched_density_m` is the retrieved
    altitude less this, where it exists.
    """
    alt_r = np.asarray(retrieved.alt_m, dtype=float)
    ne_r = np.asarray(retrieved.ne, dtype=float)
    out = np.full(alt_r.shape, np.nan)
    alt_t, ne_t = _topside_segment(truth)
    if alt_t.size < 2:
        return out

    # Density falls with altitude on the topside, so reverse to get an
    # increasing x axis for the interpolation and work in log density, which is
    # close to linear in altitude for an exponential topside.
    good = np.isfinite(ne_t) & (ne_t > 0.0)
    alt_t, ne_t = alt_t[good], ne_t[good]
    if alt_t.size < 2:
        return out
    log_ne = np.log(ne_t)[::-1]
    alt_rev = alt_t[::-1]
    if not np.all(np.diff(log_ne) > 0.0):
        # Not strictly monotonic, usually because the grid undersamples the
        # peak.  Keep each point whose density exceeds every one above it, so the
        # kept series is strictly increasing (code review M-06; the earlier test
        # compared each point with its neighbour only and could keep a dip).
        keep = np.concatenate(([True], log_ne[1:] > np.maximum.accumulate(log_ne)[:-1]))
        log_ne, alt_rev = log_ne[keep], alt_rev[keep]
        if log_ne.size < 2:
            return out

    inside = (
        np.isfinite(alt_r)
        & np.isfinite(ne_r)
        & (ne_r > 0.0)
        & (np.log(np.where(ne_r > 0.0, ne_r, 1.0)) >= log_ne[0])
        & (np.log(np.where(ne_r > 0.0, ne_r, 1.0)) <= log_ne[-1])
    )
    if np.any(inside):
        out[inside] = np.interp(np.log(ne_r[inside]), log_ne, alt_rev)
    return out


def height_error_at_matched_density_m(
    retrieved: DensityProfile,
    truth: IonosphereState,
) -> np.ndarray:
    """Retrieved altitude minus the truth altitude at the same density, metres.

    One entry per retrieved point whose density falls inside the range the
    truth topside covers (:func:`truth_altitude_at_density_m`, finite part).
    Points outside that range are dropped rather than extrapolated.

    Returns an empty array when there is no overlap, which is a result and not
    an error.
    """
    t = truth_altitude_at_density_m(retrieved, truth)
    ok = np.isfinite(t)
    return np.asarray(retrieved.alt_m, dtype=float)[ok] - t[ok]


def profile_scoring_basis(retrieved: DensityProfile) -> tuple[bool, str]:
    """Whether a retrieved profile may be scored against SCI-05 and SCI-07.

    Returns ``(scorable, reason)``.  The magnetic field changes the group path
    of the ordinary wave by enough to move a topside profile tens of
    kilometres, so a profile is evidence about the instrument only when the
    echoes were made with the magnetoionic group index and the inversion
    corrected for it.  Two cases are refused:

    * the inversion was field-free, whatever made the echoes.  If the echoes
      were field-free as well the pair is self-consistent and still says
      nothing about a real ionosphere;
    * the inversion was magnetoionic and the echoes were field-free, which
      corrects for a field that was not there.

    A profile that says nothing about how it was made is scored.  That keeps a
    profile from outside the pipeline, such as a measured one, scorable, and
    every tier in this package does say.
    """
    flags: Mapping[str, Any] = retrieved.flags or {}
    inversion = flags.get("magnetoionic")
    forward = flags.get("forward_group_index")
    if inversion is False:
        return False, (
            "the inversion was field-free.  SCI-05 and SCI-07 are scored only from "
            "a magnetoionic inversion of echoes made with the magnetoionic group "
            "index (Requirements Rev G, SW-01)"
        )
    if inversion is True and forward == "field_free":
        return False, (
            "the inversion was magnetoionic and the echoes were made with the "
            "field-free group index, so the inversion corrected for a field the "
            "forward model did not have"
        )
    return True, ""


def measured_part(profile: Any) -> Any:
    """The measured points of a profile: the points ``flags["model_derived"]`` marks are cut off.

    :func:`tss.l4_retrieval.peak.complete_to_peak` adds model points from the estimated peak up to
    the lowest measured point and marks them.  They are not measurements and never enter SCI-05,
    SCI-07 or SCI-18 (WP6 Phase 2, decision 4).  Every one-dimensional flag with one entry per point
    is cut with them, the covariance too and the per-term sigmas of ``flags["uncertainty"]["sigma_terms_m"]``.  A profile with no mask, or with a mask of the wrong
    length, is returned as it is.
    """
    flags: Mapping[str, Any] = getattr(profile, "flags", None) or {}
    raw = flags.get("model_derived")
    alt = np.asarray(profile.alt_m, dtype=float)
    if raw is None or np.asarray(raw).shape != alt.shape or not np.any(np.asarray(raw, dtype=bool)):
        return profile
    keep = ~np.asarray(raw, dtype=bool)
    n = alt.size

    def cut(v: Any) -> Any:
        if v is None:
            return None
        a = np.asarray(v)
        if a.ndim == 1 and a.shape == (n,):
            out = a[keep]
            return out.tolist() if isinstance(v, list) else out
        return v

    new_flags = {k: cut(v) for k, v in flags.items()}
    # The per-term sigmas of the uncertainty switch are one entry per point too, one level down.
    unc = flags.get("uncertainty")
    if isinstance(unc, Mapping) and isinstance(unc.get("sigma_terms_m"), Mapping):
        new_flags["uncertainty"] = {
            **unc, "sigma_terms_m": {k: cut(v) for k, v in unc["sigma_terms_m"].items()}}
    cov = getattr(profile, "alt_cov_m2", None)
    if cov is not None and np.asarray(cov).shape == (n, n):
        cov = np.asarray(cov)[np.ix_(keep, keep)]
    return DensityProfile(
        alt_m=alt[keep], ne=np.asarray(profile.ne, dtype=float)[keep], ne_sigma=cut(getattr(profile, "ne_sigma", None)),
        alt_sigma_m=cut(getattr(profile, "alt_sigma_m", None)), alt_cov_m2=cov, flags=new_flags,
        source=str(getattr(profile, "source", "")),
    )


def _truth_peak(truth: IonosphereState) -> tuple[float, float] | None:
    alt_t = np.asarray(truth.alt_m, dtype=float)
    ne_t = np.asarray(truth.ne, dtype=float)
    ok = np.isfinite(ne_t) & np.isfinite(alt_t)
    if alt_t.size < 2 or not np.any(ok):
        return None
    k = int(np.argmax(np.where(ok, ne_t, -np.inf)))
    return float(alt_t[k]), float(ne_t[k])


def peak_metrics(retrieved: DensityProfile, truth: IonosphereState) -> dict[str, Any]:
    """The coverage gap, and the NmF2 and hmF2 errors of a peak estimate (SCI-01, SCI-02, SW-01).

    ``coverage_gap_m`` is the lowest measured point above the true hmF2, zero where the profile reaches it
    (the model points of a completed profile are not measured).  The rest are present when the profile
    carries ``flags["peak"]`` (:func:`tss.l4_retrieval.peak.attach_peak`): ``nmf2_error_fractional`` and
    ``hmf2_error_m`` are the estimate less the truth's own peak (signed), ``nmf2_zscore`` and
    ``hmf2_zscore`` those errors over the estimate's sigma, ``peak_gap_scale_heights`` the gap the estimate
    reports, ``peak_scale_height_error_fractional`` the scale height against the truth's where the truth
    states one (the Chapman tier does), and ``peak_estimate_delivered`` whether an NmF2, an hmF2 and a scale
    height were estimated, each with a finite positive sigma (what SCI-01 is scored on).  Every entry is
    ``None`` when it cannot be computed.  Where the truth is a profile with a measured topside and a model
    cap below it, its peak is the cap's.
    """
    out: dict[str, Any] = {
        "coverage_gap_m": None, "nmf2_error_fractional": None, "hmf2_error_m": None, "nmf2_zscore": None,
        "hmf2_zscore": None, "peak_gap_scale_heights": None, "peak_scale_height_error_fractional": None,
        "peak_estimate_delivered": None,
    }
    retrieved = measured_part(retrieved)
    tp = _truth_peak(truth)
    alt_r = np.asarray(retrieved.alt_m, dtype=float)
    ne_r = np.asarray(retrieved.ne, dtype=float)
    ok = np.isfinite(alt_r) & np.isfinite(ne_r)
    if tp is not None and np.any(ok):
        out["coverage_gap_m"] = float(max(float(np.min(alt_r[ok])) - tp[0], 0.0))
    pk = (retrieved.flags or {}).get("peak")
    if not isinstance(pk, Mapping):
        return out

    def num(key: str) -> float:
        try:
            v = float(pk.get(key))
        except (TypeError, ValueError):
            return float("nan")
        return v

    vals = {k: num(k) for k in ("nmf2", "nmf2_sigma", "hmf2_m", "hmf2_sigma_m", "scale_height_m", "scale_height_sigma_m")}
    out["peak_estimate_delivered"] = bool(
        all(np.isfinite(vals[k]) and vals[k] > 0.0 for k in vals)
    )
    pf = pk.get("flags") or {}
    if isinstance(pf, Mapping) and pf.get("gap_scale_heights") is not None:
        out["peak_gap_scale_heights"] = _as_float(pf.get("gap_scale_heights"))
    if tp is None:
        return out
    hm_t, nm_t = tp
    if np.isfinite(vals["nmf2"]) and nm_t > 0.0:
        out["nmf2_error_fractional"] = float((vals["nmf2"] - nm_t) / nm_t)
        if np.isfinite(vals["nmf2_sigma"]) and vals["nmf2_sigma"] > 0.0:
            out["nmf2_zscore"] = float((vals["nmf2"] - nm_t) / vals["nmf2_sigma"])
    if np.isfinite(vals["hmf2_m"]):
        out["hmf2_error_m"] = float(vals["hmf2_m"] - hm_t)
        if np.isfinite(vals["hmf2_sigma_m"]) and vals["hmf2_sigma_m"] > 0.0:
            out["hmf2_zscore"] = float((vals["hmf2_m"] - hm_t) / vals["hmf2_sigma_m"])
    h_true = _as_float((getattr(truth, "extra", None) or {}).get("plasma_scale_height_km"))
    if h_true and np.isfinite(vals["scale_height_m"]):
        out["peak_scale_height_error_fractional"] = float(vals["scale_height_m"] / (h_true * 1.0e3) - 1.0)
    return out


def profile_metrics(
    retrieved: DensityProfile,
    truth: IonosphereState,
) -> dict[str, Any]:
    """Density and height error metrics for one retrieval against its truth, and the peak numbers.

    The span metrics are those of :func:`_span_metrics` over the measured points
    (:func:`measured_part`: a completed profile's model points are left out); the peak numbers are
    :func:`peak_metrics`.
    """
    measured = measured_part(retrieved)
    out = _span_metrics(measured, truth)
    out.update(peak_metrics(measured, truth))
    return out


def _span_metrics(
    retrieved: DensityProfile,
    truth: IonosphereState,
) -> dict[str, Any]:
    """Density and height error metrics for one retrieval against its truth.

    Densities are compared on the retrieved altitude grid, restricted to the
    topside the sounder can observe: from the truth density peak up to the
    highest altitude both profiles cover, which is the scope SW-01 of
    Requirements Rev G states.  Retrieved points below the peak are not
    scored, because a topside sounder has no echo from there and any such
    point is an artefact of the retrieval rather than a measurement.  Heights
    are compared at matched density.  Every entry is ``None`` when it could not
    be computed.
    """
    out: dict[str, Any] = {
        "ne_rms_fractional": None,
        "ne_bias_fractional": None,
        "ne_rms_absolute": None,
        "ne_bias_absolute": None,
        "height_error_rms_m": None,
        "height_error_bias_m": None,
        "n_points_compared": 0,
        "n_height_points_compared": 0,
        "overlap_min_alt_m": None,
        "overlap_max_alt_m": None,
        "n_points_below_peak": 0,
        "profile_scorable": None,
        "profile_not_scorable_reason": None,
        "inversion_magnetoionic": None,
        "forward_group_index": None,
    }
    scorable, why = profile_scoring_basis(retrieved)
    out["profile_scorable"] = bool(scorable)
    out["profile_not_scorable_reason"] = why or None
    r_flags: Mapping[str, Any] = retrieved.flags or {}
    if "magnetoionic" in r_flags:
        out["inversion_magnetoionic"] = bool(r_flags["magnetoionic"])
    if r_flags.get("forward_group_index") is not None:
        out["forward_group_index"] = str(r_flags["forward_group_index"])

    alt_r = np.asarray(retrieved.alt_m, dtype=float)
    ne_r = np.asarray(retrieved.ne, dtype=float)
    alt_t = np.asarray(truth.alt_m, dtype=float)
    ne_t = np.asarray(truth.ne, dtype=float)
    if alt_r.size == 0 or alt_t.size < 2:
        return out

    finite_t = np.isfinite(ne_t)
    if not np.any(finite_t):
        return out
    hm_t = float(alt_t[finite_t][int(np.argmax(ne_t[finite_t]))])
    lo = max(float(np.nanmin(alt_r)), float(np.min(alt_t)), hm_t)
    hi = min(float(np.nanmax(alt_r)), float(np.max(alt_t)))
    if not np.isfinite(lo) or not np.isfinite(hi) or hi <= lo:
        return out

    out["n_points_below_peak"] = int(np.count_nonzero(np.isfinite(alt_r) & (alt_r < hm_t)))
    inside = np.isfinite(alt_r) & np.isfinite(ne_r) & (alt_r >= lo) & (alt_r <= hi)
    a, r = alt_r[inside], ne_r[inside]
    if a.size == 0:
        return out

    a, r = _finite_pairs(a, r)
    t = np.interp(a, alt_t, ne_t)
    usable = np.isfinite(t) & (t > 0.0)
    if not np.any(usable):
        return out
    r, t = r[usable], t[usable]

    absolute = r - t
    fractional = absolute / t
    out["ne_rms_fractional"] = float(np.sqrt(np.mean(fractional**2)))
    out["ne_bias_fractional"] = float(np.mean(fractional))
    out["ne_rms_absolute"] = float(np.sqrt(np.mean(absolute**2)))
    out["ne_bias_absolute"] = float(np.mean(absolute))
    out["n_points_compared"] = int(r.size)
    out["overlap_min_alt_m"] = float(lo)
    out["overlap_max_alt_m"] = float(hi)

    dh = height_error_at_matched_density_m(retrieved, truth)
    if dh.size:
        out["height_error_rms_m"] = float(np.sqrt(np.mean(dh**2)))
        out["height_error_bias_m"] = float(np.mean(dh))
        out["n_height_points_compared"] = int(dh.size)
    out.update(sigma_coverage_metrics(retrieved, truth))
    return out


def sigma_coverage_metrics(retrieved: DensityProfile, truth: IonosphereState) -> dict[str, Any]:
    """Whether a sigma is delivered for every point, and the coverage with its tails (SCI-18, SW-01).

    Empty unless the profile carries ``flags["alt_sigma_total_m"]`` (``with_uncertainty(bias=True)``).
    ``sigma_delivered_for_every_point`` is False if any point has no finite sigma; it is what SCI-18
    is scored on (G1, Andrew, 5 December 2026: the coverage is stated with its tails, with no band).
    The height error at matched density is compared with that sigma, the random sigma and the bias
    terms in quadrature: ``height_coverage_1sigma`` and ``height_coverage_2sigma`` are the shares
    within one and two sigma, ``height_beyond_3sigma`` the share beyond three, and
    ``height_outside_1sigma_high_share`` the share of the points outside one sigma that lie too
    high (the error is the retrieved height less the true one).  ``height_coverage_1sigma_random``
    is the error against the random sigma alone, which is low where biases dominate.  The density
    error at matched height is compared with ``ne_sigma`` (``density_coverage_1sigma``).  A point
    with no uncertainty (the spacecraft's own, whose height is exact) is left out and counted in
    ``n_exact_points``.  None of these shares is scored.
    """
    flags: Mapping[str, Any] = retrieved.flags or {}
    raw = flags.get("alt_sigma_total_m")
    alt_r = np.asarray(retrieved.alt_m, dtype=float)
    if raw is None:
        return {}
    total = np.asarray(raw, dtype=float)
    if total.shape != alt_r.shape:
        return {}
    out: dict[str, Any] = {"sigma_delivered_for_every_point": bool(np.all(np.isfinite(total)))}
    err = alt_r - truth_altitude_at_density_m(retrieved, truth)
    ok = np.isfinite(err) & np.isfinite(total)
    use = ok & (total > 0.0)
    out["n_exact_points"] = int(np.count_nonzero(ok & (total <= 0.0)))
    out["height_coverage_1sigma_points"] = int(np.count_nonzero(use))
    if np.any(use):
        z = np.abs(err[use]) / total[use]
        out["height_coverage_1sigma"] = float(np.mean(z <= 1.0))
        out["height_coverage_2sigma"] = float(np.mean(z <= 2.0))
        out["height_beyond_3sigma"] = float(np.mean(z > 3.0))
        outside = z > 1.0
        out["height_outside_1sigma_high_share"] = (
            float(np.mean(err[use][outside] > 0.0)) if np.any(outside) else float("nan"))
        out["height_zscore_abs_median"] = float(np.median(z))
    if getattr(retrieved, "alt_sigma_m", None) is not None:
        rnd = np.asarray(retrieved.alt_sigma_m, dtype=float)
        use_r = ok & np.isfinite(rnd) & (rnd > 0.0) if rnd.shape == alt_r.shape else np.zeros(alt_r.shape, dtype=bool)
        if np.any(use_r):
            out["height_coverage_1sigma_random"] = float(np.mean(np.abs(err[use_r]) <= rnd[use_r]))
    if getattr(retrieved, "ne_sigma", None) is not None:
        ne_s = np.asarray(retrieved.ne_sigma, dtype=float)
        alt_t, ne_t = _topside_segment(truth)
        if ne_s.shape == alt_r.shape and alt_t.size >= 2:
            ne_r = np.asarray(retrieved.ne, dtype=float)
            in_span = (alt_r >= alt_t[0]) & (alt_r <= alt_t[-1])
            t = np.interp(alt_r, alt_t, ne_t)
            use_n = in_span & np.isfinite(ne_s) & (ne_s > 0.0) & np.isfinite(ne_r) & np.isfinite(t)
            if np.any(use_n):
                out["density_coverage_1sigma"] = float(np.mean(np.abs(ne_r[use_n] - t[use_n]) <= ne_s[use_n]))
    return out


def along_track_sampling_m(
    ionogram_period_s: float | None,
    platform: PlatformState | None,
) -> float | None:
    """Along-track spacing between successive ionograms, metres.

    ``None`` when either the period or the platform velocity is missing.  See
    the module docstring for the frame convention assumed and for why this is
    sampling and not resolution.
    """
    if ionogram_period_s is None or platform is None:
        return None
    v = platform.velocity_ned_mps
    if v is None:
        return None
    v = np.asarray(v, dtype=float)
    if v.shape != (3,):
        return None
    horizontal = float(np.hypot(v[0], v[1]))
    if not np.isfinite(horizontal) or horizontal <= 0.0:
        return None
    return float(ionogram_period_s) * horizontal


def ionogram_metrics(
    ionogram: Ionogram,
    *,
    platform: PlatformState | None = None,
) -> dict[str, Any]:
    """Achieved instrument numbers read off an ionogram and its flags.

    Anything the L3 tier did not record is ``None`` here and
    ``not_evaluated`` downstream.

    Two pairs of band edges are reported and they mean different things.
    ``sweep_min_frequency_hz`` and ``sweep_max_frequency_hz`` are the band the
    transmitted sweep covered, which is the instrument capability INS-01a and
    INS-01b ask for.  ``min_sounding_frequency_hz`` and
    ``max_sounding_frequency_hz`` are the lowest and highest frequencies at
    which an echo was detected, which the ionosphere sets: the plasma frequency
    at the spacecraft and the X-mode penetration frequency.  The detected pair
    is a diagnostic and must not be scored against INS-01a/b.  Nothing in this function invents a value
    from the campaign configuration; what is scored is what the processing
    achieved.
    """
    flags: Mapping[str, Any] = ionogram.flags or {}
    freq = np.asarray(ionogram.freq_hz, dtype=float)
    vr = np.asarray(ionogram.virtual_range_m, dtype=float)
    snr = np.asarray(ionogram.snr_db, dtype=float)

    out: dict[str, Any] = {
        "virtual_range_resolution_m": _as_float(flags.get("range_resolution_m")),
        # Per column, for INS-05 stated per band.  None when the tier did not
        # report one resolution per column.
        "virtual_range_resolution_by_frequency": None,
        "unambiguous_range_m": _as_float(flags.get("unambiguous_range_m")),
        "ionogram_period_s": _as_float(flags.get("ionogram_period_s")),
        "coherent_interval_s": _as_float(flags.get("coherent_interval_s")),
        "block_duration_s": _as_float(flags.get("block_duration_s")),
        "noise_bandwidth_hz": _as_float(flags.get("noise_bandwidth_hz")),
        "min_sounding_frequency_hz": None,
        "max_sounding_frequency_hz": None,
        "sweep_min_frequency_hz": _as_float(flags.get("sweep_min_frequency_hz")),
        "sweep_max_frequency_hz": _as_float(flags.get("sweep_max_frequency_hz")),
        "frequency_step_fraction_max": None,
        "frequency_step_fraction_goal_max": None,
        "frequency_step_count": None,
        "snr_db_min": None,
        "snr_db_median": None,
        "n_detected": None,
        "mode_discrimination": None,
        # a speed taken from the ephemeris (L3 ``ionogram_doppler``) is not a resolved one
        "doppler_resolved": ionogram.doppler_mps is not None and "doppler_processing" not in flags,
        "residual_range_bias_cells": None,
        "drift_resolution_mps": _as_float(flags.get("drift_resolution_mps")),
        "los_velocity_accuracy_mps": _as_float(flags.get("los_velocity_accuracy_mps")),
    }

    if "mode_discrimination" in flags:
        out["mode_discrimination"] = bool(flags["mode_discrimination"])

    by_column = flags.get("range_resolution_m_by_column")
    if by_column is not None and len(by_column) == freq.size:
        out["virtual_range_resolution_by_frequency"] = {
            "freq_hz": [float(x) for x in freq],
            "value": [float(x) for x in by_column],
        }

    detected = np.isfinite(vr).any(axis=1) if vr.ndim == 2 else np.isfinite(vr)
    detected &= np.isfinite(freq)
    out["n_detected"] = int(np.count_nonzero(detected))
    if np.any(detected):
        f_det = freq[detected]
        out["min_sounding_frequency_hz"] = float(np.min(f_det))
        out["max_sounding_frequency_hz"] = float(np.max(f_det))

    # INS-02 is scored as df <= min(0.05 f, 150 kHz).  Dividing the step by
    # min(f, crossover) turns both branches into one fraction, so the single
    # number can be compared against the 0.05 threshold directly.
    f_sorted = np.sort(freq[np.isfinite(freq)])
    # INS-03: one column per frequency step.  Counted from the columns, not
    # from the configuration, for the same reason as every number here.
    out["frequency_step_count"] = int(np.unique(f_sorted).size)
    if f_sorted.size >= 2:
        steps = np.diff(f_sorted)
        reference = np.minimum(f_sorted[:-1], INS02_STEP_CROSSOVER_HZ)
        with np.errstate(divide="ignore", invalid="ignore"):
            fraction = steps / reference
        fraction = fraction[np.isfinite(fraction)]
        # Round away floating-point residue.  The A1 stepped sweep is designed
        # exactly on the 0.05 limit, and 0.05 + 2e-16 is not a violation.
        fraction = np.round(fraction, 12)
        if fraction.size:
            out["frequency_step_fraction_max"] = float(np.max(fraction))
        # The goal law has its own crossover (6 MHz), so it needs its own
        # fraction, scored against the goal of 0.025 in check_requirements.
        goal_reference = np.minimum(f_sorted[:-1], INS02_GOAL_STEP_CROSSOVER_HZ)
        with np.errstate(divide="ignore", invalid="ignore"):
            goal_fraction = steps / goal_reference
        goal_fraction = goal_fraction[np.isfinite(goal_fraction)]
        goal_fraction = np.round(goal_fraction, 12)
        if goal_fraction.size:
            out["frequency_step_fraction_goal_max"] = float(np.max(goal_fraction))

    snr_values = snr[np.isfinite(snr)] if snr.size else np.empty(0)
    if snr_values.size:
        out["snr_db_min"] = float(np.min(snr_values))
        out["snr_db_median"] = float(np.median(snr_values))

    # INS-09: the worst sample, each counted in the cell of its own dwell where
    # the tier states it (WP5 Phase 5), else in the reported resolution.
    if ionogram.residual_range_bias_m is not None:
        residual = np.abs(np.asarray(ionogram.residual_range_bias_m, dtype=float))
        cell = flags.get("residual_range_bias_cell_m")
        if cell is not None and len(cell) == residual.shape[0]:
            cell = np.asarray(cell, dtype=float).reshape((-1,) + (1,) * (residual.ndim - 1))
        else:
            cell = out["virtual_range_resolution_m"]
        if cell is not None and np.all(np.asarray(cell) > 0.0):
            cells = residual / cell
            cells = cells[np.isfinite(cells)]
            if cells.size:
                out["residual_range_bias_cells"] = float(np.max(cells))

    out["along_track_sampling_m"] = along_track_sampling_m(
        out["ionogram_period_s"], platform
    )
    return out


def _as_float(value: Any) -> float | None:
    """Coerce a flag value to float, or ``None`` if it is absent or not a number."""
    if value is None or isinstance(value, bool):
        return None
    if type(value).__module__ == "numpy" and getattr(value, "dtype", None) is not None:
        if value.dtype == bool:
            # A numpy bool is not a Python bool and would otherwise coerce to
            # 1.0, turning a capability flag into a scored number.
            return None
    try:
        out = float(value)
    except (TypeError, ValueError):
        return None
    return out if np.isfinite(out) else None


def truth_echo_cells(echoes: EchoSet) -> dict[str, Any]:
    """Every echo the truth returned, as (frequency, mode, virtual range) cells.

    A row is an echo when its frequency and group delay are finite and
    positive and it is not flagged evanescent or penetrating.  Rows the clutter
    generator added (flag ``clutter:<kind>``, WP4 Phase 1) are not echoes of
    the profile and are never cells.  The virtual
    range is ``c tau / 2``, the range the de-chirp maps the echo to.  Both
    modes are kept: INS-10 is about whether the instrument can see what the
    ionosphere returns, and the X echo is returned.

    ``cutoff_step`` marks the echoes of each mode's last step below its
    penetration frequency: the highest frequency at which that mode returned
    an echo, when the same mode penetrates at a higher frequency in the same
    echo set.  INS-10 does not score them (decision G5c, 2026-10-29); they are
    reported separately, because the SNR there depends on where the step
    happens to land against foF2 or fxF2 (WP3 Phase 0: a fraction of a per
    cent of foF2 moves it by 7 dB).
    """
    freq = np.asarray(echoes.freq_hz, dtype=float)
    delay = np.asarray(echoes.group_delay_s, dtype=float)
    if echoes.flags is not None:
        flags = [str(x) for x in np.asarray(echoes.flags, dtype=object).ravel()[: freq.size]]
    else:
        flags = [""] * freq.size
    mode = (
        [str(m) for m in np.asarray(echoes.mode, dtype=object).ravel()[: freq.size]]
        if echoes.mode is not None and np.size(echoes.mode) == freq.size
        else [""] * freq.size
    )
    ok = (
        np.isfinite(freq) & np.isfinite(delay) & (delay > 0.0)
        & np.array([fl not in _NO_ECHO_FLAGS and not fl.startswith("clutter:") for fl in flags], dtype=bool)
    )
    kept_mode = [m for m, k in zip(mode, ok, strict=True) if k]
    kept_freq = freq[ok]
    cutoff = np.zeros(kept_freq.size, dtype=bool)
    for m in set(kept_mode):
        mine = np.array([x == m for x in kept_mode], dtype=bool)
        top = float(np.max(kept_freq[mine]))
        penetrates_above = any(
            fl == "penetrating" and mo == m and np.isfinite(f) and f > top
            for fl, mo, f in zip(flags, mode, freq, strict=True)
        )
        if penetrates_above:
            cutoff |= mine & (kept_freq == top)
    return {
        "freq_hz": kept_freq,
        "range_m": C_LIGHT * delay[ok] / 2.0,
        "mode": kept_mode,
        "cutoff_step": cutoff,
    }


def truth_echo_metrics(truth_echo_snr: Mapping[str, Any] | None) -> dict[str, Any]:
    """INS-10 numbers from the SNR measured at every truth echo.

    ``truth_echo_snr`` is :func:`truth_echo_cells` with an ``snr_db`` array
    beside it, as the pipeline assembles it from L3's measurement.  NaN SNRs
    are echoes that could not be measured (folded beyond the unambiguous
    range, or outside every column); they are counted and not scored.
    """
    out: dict[str, Any] = {
        "snr_db_min_at_truth_echoes": None,
        "snr_db_median_at_truth_echoes": None,
        "snr_db_min_at_truth_echoes_freq_hz": None,
        "snr_db_min_at_truth_echoes_o": None,
        "snr_db_min_at_truth_echoes_x": None,
        "n_truth_echoes": None,
        "n_truth_echoes_measured": None,
        "n_truth_echoes_unmeasured": None,
        "snr_db_min_at_cutoff_steps": None,
        "snr_db_min_at_truth_echoes_incl_cutoff": None,
        "n_cutoff_step_echoes": None,
        "snr_db_min_at_truth_echoes_vs_column": None,
    }
    if not truth_echo_snr:
        return out
    snr = np.asarray(truth_echo_snr.get("snr_db", []), dtype=float)
    freq = np.asarray(truth_echo_snr.get("freq_hz", []), dtype=float)
    mode = list(truth_echo_snr.get("mode", [""] * snr.size))
    measured = np.isfinite(snr)
    out["n_truth_echoes"] = int(snr.size)
    out["n_truth_echoes_measured"] = int(np.count_nonzero(measured))
    out["n_truth_echoes_unmeasured"] = int(snr.size - np.count_nonzero(measured))
    if not np.any(measured):
        return out
    # G5c (2026-10-29): each mode's last step below its cutoff is reported
    # separately and not scored.
    cut = np.asarray(truth_echo_snr.get("cutoff_step", np.zeros(snr.size, dtype=bool)), dtype=bool)
    if cut.size != snr.size:
        cut = np.zeros(snr.size, dtype=bool)
    out["n_cutoff_step_echoes"] = int(np.count_nonzero(cut))
    out["snr_db_min_at_truth_echoes_incl_cutoff"] = float(np.min(snr[measured]))
    if np.any(measured & cut):
        out["snr_db_min_at_cutoff_steps"] = float(np.min(snr[measured & cut]))
    measured = measured & ~cut
    if not np.any(measured):
        return out
    worst = int(np.flatnonzero(measured)[np.argmin(snr[measured])])
    out["snr_db_min_at_truth_echoes"] = float(snr[worst])
    # Signal to noise plus clutter (WP4 Phase 2, G1): reported, not scored.
    col = np.asarray(truth_echo_snr.get("snr_db_column", []), dtype=float)
    if col.size == snr.size and np.any(measured & np.isfinite(col)):
        out["snr_db_min_at_truth_echoes_vs_column"] = float(np.min(col[measured & np.isfinite(col)]))
    out["snr_db_median_at_truth_echoes"] = float(np.median(snr[measured]))
    if freq.size == snr.size:
        out["snr_db_min_at_truth_echoes_freq_hz"] = float(freq[worst])
    for label in ("O", "X"):
        sel = measured & np.array([str(m) == label for m in mode], dtype=bool)
        if np.any(sel):
            out[f"snr_db_min_at_truth_echoes_{label.lower()}"] = float(np.min(snr[sel]))
    return out


def compute_metrics(
    retrieved: DensityProfile,
    truth: IonosphereState,
    ionogram: Ionogram,
    *,
    platform: PlatformState | None = None,
    extra: Mapping[str, Any] | None = None,
    truth_echo_snr: Mapping[str, Any] | None = None,
) -> dict[str, Any]:
    """All metrics for one run, as a flat dictionary.

    ``extra`` merges in metrics computed elsewhere, which is how an L2-owned
    number such as the transmit power or the achieved leakage isolation reaches
    the requirements check without this module pretending to have measured it.
    Keys in ``extra`` override the computed ones, and a study that uses that to
    override a measured metric should say why in its own record.

    No input is modified.
    """
    metrics: dict[str, Any] = {}
    metrics.update(profile_metrics(retrieved, truth))
    metrics.update(ionogram_metrics(ionogram, platform=platform))
    metrics.update(truth_echo_metrics(truth_echo_snr))
    if extra:
        metrics.update(dict(extra))
    return metrics
