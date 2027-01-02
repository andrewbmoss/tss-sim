"""Layer: L3
WP: WP4
Claims: C1, C2
Status: implemented
Requirements: SCI-05, SCI-07, INS-05, INS-08, INS-10

The trace tracker (WP4 Phase 4): labelled O and X traces from the column stack.

Decisions of 2026-10-31 (Andrew): track-before-detect, with the O and X traces
labelled by self-consistency; only what is available on board may be used (the
spacecraft position, so the IGRF field, and the ionogram itself); the policy for
blended O and X samples (gate G4) is built as options and chosen on data; the
rate search keeps a rate per detection (:func:`tss.l3_signal.ionogram.assign_rates`).

WHAT IT DOES
------------
1. **Onboard priors.**  The gyrofrequency at the spacecraft comes from the
   geomagnetic field at its position (:func:`tss.l1_propagation.lamination.geomagnetic_field_model`,
   IGRF with a dipole fallback).  The local plasma frequency is estimated from
   the ionogram, as the Alouette and ISIS analysts did: the plasma resonances
   ring through a whole column, so the lowest streak column that is not a
   gyroharmonic is ``f_N`` (``f_UH`` shares its step when ``f_N >> f_H``).
   With no resonance (clutter off) the lowest column with a near-range echo
   is used.  The X trace starts at ``f_x = f_H/2 + sqrt(f_H^2/4 + f_N^2)``.
2. **Masks.**  Streak columns (resonances, broadcast carriers) are left out of
   the tracking.  The ground echo, which every topside ionogram above foF2
   carries at about the spacecraft height and which took the WP3-era extractor
   (P1), is tracked from the top of the band down, where its range rises
   towards the cusp, and every cell at or beyond it is masked.
3. **Track-before-detect.**  A Viterbi search on a common range grid finds the
   monotone path (range non-decreasing with frequency, up to a slope limit,
   with gaps) that maximises the summed log-likelihood ratio of a 10 dB echo
   against noise.  Weak samples on a strong trace are kept; isolated false
   alarms (about 12 per ionogram at 1e-4) are not on any trace.
4. **O and X by self-consistency.**  At a given frequency the X echo is always
   nearer than the O echo, so the two paths are found with that ordering, each
   started near its own cut-off at the spacecraft.  The O path is inverted
   (magnetoionic lamination, the field from step 1) and the X trace that
   profile implies is predicted (:func:`predict_x_range_m`); the X path is then
   gated on the prediction and the O path kept out of it, and the two are
   iterated.  The X residual against the prediction is the consistency
   statistic, and each sample's distance from the predicted X trace gives its
   labelling confidence.
5. **Samples.**  Each path point is refined to the leading edge of the stated
   P_fa detector's run at that range (or kept as a track-only sample, flagged,
   when the echo is under the cell threshold).  Each gets a range uncertainty
   and quality flags: track-only, blended with the other mode, spread, beyond
   the rate-search span (``N > 64``, P3), cusp outlier, rejected.
6. **Cusp model.**  The top of the O trace is fitted with the virtual range of
   a parabolic layer near its critical frequency, ``a + b x ln((1+x)/(1-x))/2``,
   ``x = f / foF2``; foF2 is reported and samples far off the fit are flagged
   (``cusp_policy="flag"``) or replaced by it (``"replace"``).
7. **Gate G4** (``blend_policy``): where the O and X samples of a column are
   within ``blend_cells`` range cells, ``"reject"`` drops the O sample,
   ``"inflate"`` keeps it with its uncertainty raised to the separation, and
   ``"separate"`` fits two echoes to the column (after Paul 1983).

8. **The fixes of 2026-12-03, on by default since 2026-12-05** (WP6 P1b: the
   clean samples read 3.6 km short and the start had rare gross errors; Andrew
   turned them on 5 December 2026).  ``edge_policy`` takes the centroid of the
   echo instead of its leading edge (:func:`echo_range_m`);
   ``dispersion_correction`` adds the echo's lag and, for an edge, the smear
   the rate search left (:func:`echo_lag_m`, :func:`smear_correction_m`);
   ``f0_check`` checks the onboard start against the trace
   (:func:`check_start`).  ``preset="legacy"`` restores the P4 reading (leading
   edge, no correction, no check), which reproduces the references made before
   5 December 2026 (``wp4_m2_*``, ``wp6_baseline`` and the other ``wp6_*``).

9. **The low end** (WP6 follow-on, ``preset="low_start"``, off by default).
   ``wp6_late_start`` found that where the retrieval starts late, the echoes it
   misses lie behind a ledge (the virtual range of the O echo falls by tens of
   kilometres from one step to the next), in masked streak columns, under an
   onboard start that is too high, or are too weak.  With the preset a second O
   search may take such a fall (``ledge_down_m``, at ``ledge_cost``, never onto
   the X trace), and what it finds is added to the O trace in its gaps and, if
   it starts lower, below the point where the two join
   (:func:`merge_ledges`); the trace is then carried down from its first point
   (:func:`extend_low`).  The X path, and every O point above the join, are
   unchanged.  Weak echoes stay lost.

The tracker never reads the truth.  Everything it uses is in the received
record, the sweep and the platform state.

10. **The start read high** (WP6 follow-on, ``uh_start``, **on by default since
   12 December 2026**, Andrew's decision).  Where the resonance at f_N is not
   seen, the lone line left is often the upper hybrid, and the start reads high.
   That line is read as ``sqrt(f_N^2 + f_H^2)`` when nothing in the pattern says
   it is f_N (:func:`uh_reading`).  ``uh_start=False`` gives the start as it was
   before (the references ``trk_both_*`` and the studies built on them);
   ``preset="legacy"`` sets it off with the rest of the P4 reading.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from tss.constants import C_LIGHT

__all__ = [
    "TrackerSettings",
    "TrackResult",
    "Q_TRACK_ONLY", "Q_BLENDED", "Q_SPREAD", "Q_CUSP", "Q_OVER_SPAN", "Q_LOW_CONFIDENCE", "Q_REJECTED",
    "Q_STOPPED", "Q_BELOW_START", "stop_at_loss", "trace_end", "cusp_end", "peak_stop", "longest_echo_run",
    "track_traces",
    "drop_gap_x",
    "predict_x_range_m",
    "viterbi_path",
    "column_image",
    "streak_columns",
    "onboard_priors",
    "cusp_fit",
    "EDGE_POLICIES",
    "LEGACY_TRACKER",
    "LOW_START_TRACKER",
    "PRE_FREEZE_TRACKER",
    "merge_ledges",
    "extend_low",
    "settings_record",
    "TRACKER_PRESETS",
    "XO_ORDERS",
    "echo_range_m",
    "uh_reading",
    "dwell_of",
    "smear_correction_m",
    "echo_lag_m",
    "step_halfwidths",
    "check_start",
]


#: Quality bits per sample.
Q_TRACK_ONLY = 1      # on the track, but no cell over the detector threshold
Q_BLENDED = 2         # within blend_cells of the other mode's sample
Q_SPREAD = 4          # the echo spreads over more than spread_cells
Q_CUSP = 8            # far off the cusp model
Q_OVER_SPAN = 16      # compressed at the edge of the rate-search span (N > span)
Q_LOW_CONFIDENCE = 32  # labelling confidence under 0.5
Q_REJECTED = 64       # removed by the G4 policy
Q_STOPPED = 128       # beyond where the O trace was lost (stop_at_loss, trace_end, peak_stop), or no_echo_reject
Q_BELOW_START = 256   # an O sample under a start that start_support kept (no echo returns below the local plasma frequency)

FieldModel = Callable[[np.ndarray], tuple[np.ndarray, np.ndarray]]

#: ``TrackerSettings.xo_order``: ``o_beyond`` keeps the O path beyond the X path at every frequency, ``predicted`` keeps the
#: two paths apart and leaves the order to the predicted X trace.
XO_ORDERS: tuple[str, ...] = ("o_beyond", "predicted")

#: The ranges a sample may report from its echo (``TrackerSettings.edge_policy``).
EDGE_POLICIES: tuple[str, ...] = ("leading_edge", "half_power", "peak", "centroid")

#: ``TrackerSettings.preset``.  ``current`` takes the fields as given: since the freeze of 15 December 2026 the
#: defaults have the low start on and the rise limit relaxed to 0.60.  The other presets name earlier trackers and
#: keep the rise limit at ``up_frac`` unless ``rise_relaxed`` is given: ``legacy`` is the P4 reading of before
#: 5 December 2026; ``start_fix`` and ``pre_freeze`` are the default from 12 to 15 December; ``low_start`` is that
#: tracker with the ledge falls and the downward extension on.
TRACKER_PRESETS: tuple[str, ...] = ("current", "legacy", "low_start", "start_fix", "pre_freeze")

#: The fields ``preset="pre_freeze"`` sets: the low start off, the start support (27 December 2026) off, and the start rules of
#: 29 December 2026 (``ring_zero``, ``start_agree``) off with ``start_support_floor`` as it was.  ``legacy`` and ``start_fix`` set
#: them too, so that a configuration that names one of them keeps the start check it was run with.
PRE_FREEZE_TRACKER: dict[str, Any] = {"ledge_down_m": 0.0, "extend_low": False, "start_support": False,
                                      "ring_zero": False, "start_agree": False, "start_support_floor": True, "ox_gap": False}

#: The fields ``preset="legacy"`` sets: the P4 reading (leading edge, no
#: dispersion correction, no start check).
LEGACY_TRACKER: dict[str, Any] = {"edge_policy": "leading_edge", "dispersion_correction": False, "f0_check": False,
                                  "uh_start": False}

#: The fields ``preset="low_start"`` sets.  Its two switches (``ledge_down_m``,
#: ``extend_low``) are on by default since 15 December 2026.  While both are off
#: none of these is written to the settings record (:func:`settings_record`), so
#: that a run of an earlier tracker is recorded as it was.
LOW_START_TRACKER: dict[str, Any] = {"ledge_down_m": 160.0e3, "ledge_cost": 50.0, "ledge_min_columns": 3,
                                     "extend_low": True, "extend_db": 7.8}

#: The switch ``preset="start_fix"`` is named for, on by default since 12 December 2026.  The preset also sets
#: :data:`PRE_FREEZE_TRACKER`, so that configurations which name it keep the tracker they were run with.  Not written
#: to the settings record while off.
START_FIX_TRACKER: dict[str, Any] = {"uh_start": True}

#: The two switches on the rise limit, each with the fields it brings.  ``rise_relaxed`` is on by default since
#: 15 December 2026 and ``rise_per_gap`` is off.  A switch's fields are written to the settings record only while it is on (:func:`settings_record`).
RISE_SWITCHES: dict[str, tuple[str, ...]] = {"rise_relaxed": ("rise_relaxed", "up_frac_relaxed"),
                                             "rise_per_gap": ("rise_per_gap",)}


@dataclass(frozen=True)
class TrackerSettings:
    """Tracker settings.  Ranges in metres."""

    grid_m: float = 2.0e3
    max_range_m: float = 1.05e6
    design_snr_db: float = 10.0
    score_clip_db: float = 30.0
    tbd_bias: float = 6.0
    max_gap: int = 3
    gap_cost: float = 1.0
    late_start_cost: float = 8.0
    down_tol_m: float = 4.0e3
    up_max_m: float = 60.0e3
    up_frac: float = 0.35
    up_cap_m: float = 150.0e3
    start_max_m: float = 80.0e3
    start_steps: int = 4
    min_track_score: float = 12.0
    min_track_columns: int = 3
    streak_snr_db: float = 6.0
    streak_near_m: float = 200.0e3
    streak_near_fraction: float = 0.8
    streak_fraction: float = 0.3
    ground_min_frac_hsat: float = 0.6
    ground_margin_m: float = 30.0e3
    ground_min_columns: int = 4
    order_sep_m: float = 2.0e3
    x_gate_m: float = 5.0e3
    x_gate_frac: float = 0.03
    x_gate_slope: float = 0.5
    iterations: int = 3
    blend_cells: float = 2.0
    blend_policy: str = "reject"
    cusp_policy: str = "flag"
    cusp_min_samples: int = 4
    cusp_sigma_factor: float = 3.0
    spread_cells: float = 8.0
    shadow_m: float = 100.0e3
    shadow_db: float = 12.0
    edge_window_m: float = 6.0e3
    edge_drop_db: float = 15.0
    # WP4 Phase 6 (2026-11-05; defaults set from the development sample).
    # ``fn_prior``: ``near_start`` is P4's rule (f_N
    # from the resonances or the lowest near-range echo a trace follows);
    # ``trace_floor`` also takes the lowest frequency at which any persistent
    # trace starts, at any range, as an upper bound on f_N (no echo returns
    # below the local plasma frequency).  Under a shallow topside gradient the
    # O trace starts hundreds of kilometres out while the X trace starts near
    # range, so P4's rule took f_x for f_N.  ``far_start_cost`` is the start
    # cost of a far-range start in the first columns above the prior.
    fn_prior: str = "trace_floor"
    # ``moving_trace`` (F4, blocker 1, 22 December 2026): the prior is taken at the lowest column from which a chain of ``start_steps``
    # rising steps through narrow hot cells can be followed (:func:`moving_start_index`), in place of the trace floor, where one is
    # found; with none the floor prior stands.  Off unless chosen.
    far_start_cost: float = 2.0
    floor_persist: int = 2
    # ``stop_at_loss`` (off: it raised SCI-05 on ISIS-1 by 1.5-3.5 points but
    # cut O completeness on the Chapman campaign from 0.95 to 0.69 with clutter
    # off): end the O trace where it is lost near the top of the band (see
    # :func:`stop_at_loss`).  ``cusp_up_cap_m``: the largest rise per
    # column allowed in the steep parts of the O trace, the top ``cusp_band``
    # of the O search and the first columns above f_N (cusp tracking); equal
    # to ``up_cap_m`` it is off (400 km changed nothing measurable).
    stop_at_loss: bool = False
    stop_run: int = 2
    # ``trace_end``: end the O trace before the cusp fit at the first run of
    # ``trace_end_run`` track-only samples in the upper part of its frequency
    # span, from the fraction ``trace_end_from`` of the span, unless that would
    # remove more than the fraction ``trace_end_max_cut`` of the trace (see
    # :func:`trace_end`).  Not given, it is on with ``preset="current"`` (the
    # default from 22 December 2026) and off with every other preset.
    trace_end: bool | None = None
    trace_end_from: float = 0.5
    trace_end_run: int = 1
    trace_end_max_cut: float = 0.15
    # ``peak_stop`` (prototype, 23 December 2026, off): end the O trace after the
    # best run of strong samples, where the echo is lost (see :func:`peak_stop`).
    # A sample is strong at ``peak_stop_snr_db`` or more and beyond
    # ``peak_stop_near_m``; every other sample counts ``peak_stop_penalty``
    # against it.  Not written to the settings record while off.
    peak_stop: bool = False
    peak_stop_snr_db: float = 10.0
    peak_stop_penalty: float = 2.0
    peak_stop_near_m: float = 200.0e3
    # ``cusp_end`` (2 January 2027, off; exploratory, ``docs/hmf2-misses.md``): end the O trace where it leaves the cusp curve.  In
    # frequency order, the last ``cusp_end_window`` samples up to each candidate end are fitted with the cusp model; the trace is cut
    # after the highest sample whose window fits (rms at most ``cusp_end_rms_m``, critical frequency within the fraction
    # ``cusp_end_fc_margin`` of the sample's own, not at the fit's lower bound) and rises (at least ``cusp_end_rise_m`` over the
    # window, and not falling over its last three steps).  See :func:`cusp_end`.  Not written to the settings record while off.
    cusp_end: bool = False
    cusp_end_window: int = 8
    cusp_end_min_window: int = 5
    cusp_end_rms_m: float = 6.0e3
    cusp_end_fc_margin: float = 0.05
    cusp_end_rise_m: float = 10.0e3
    cusp_end_min_keep: int = 5
    # ``no_echo_reject`` (23 December 2026, off): report no trace where the O path
    # does not run along an echo (see :func:`longest_echo_run`).  The path is
    # rejected unless ``no_echo_run`` samples in a row, in frequency order, have an
    # SNR of at least ``no_echo_snr_db`` at a range beyond ``no_echo_near_m``.
    # Chosen on digitised ISIS ionograms, and not tested on FMCW scenes.  Not
    # written to the settings record while off.
    no_echo_reject: bool = False
    no_echo_run: int = 5
    no_echo_snr_db: float = 20.0
    no_echo_near_m: float = 200.0e3
    cusp_up_cap_m: float = 150.0e3
    cusp_band: float = 0.25
    # The two fixes of 2026-12-03 (WP6 P1b found the clean samples read 3.6 km
    # short and the start's rare gross errors), on by default since Andrew's
    # decision of 5 December 2026 (references ``data/reference/trk_*``).
    # ``preset``: ``legacy`` sets edge_policy, dispersion_correction and
    # f0_check to the P4 reading (:data:`LEGACY_TRACKER`), which reproduces the
    # references made before then; giving one of those fields with it is an error.
    # ``edge_policy``: the range a sample reports from its echo (:func:`echo_range_m`):
    # ``leading_edge`` (P4, the first cell within ``edge_drop_db`` of the
    # peak), ``half_power`` (within 3 dB), ``peak`` (a parabola through the
    # three cells about the peak) or ``centroid`` (the power-weighted range of
    # the contiguous cells within ``centroid_db`` of the peak).
    # ``dispersion_correction``: add, from the local slope of the trace, the
    # echo's lag (:func:`echo_lag_m`: the echo held at a block's centre left at
    # a lower frequency) and, for the two edge policies, how far the edge moves
    # for the smear the rate search did not take out (:func:`smear_correction_m`);
    # the sum capped at ``dispersion_cap_m``.
    # ``f0_check``: check the onboard start against the trace (:func:`check_start`).
    edge_policy: str = "centroid"
    centroid_db: float = 6.0
    dispersion_correction: bool = True
    dispersion_cap_m: float = 10.0e3
    f0_check: bool = True
    f0_check_steps: float = 12.0
    f0_offset_steps: float = 0.65
    # ``start_support`` (WP7, 27 December 2026; on by default since 27 December 2026, Andrew): :func:`check_start` no longer sets the start under a lowest O sample that
    # the trace does not support.  With a sensitive antenna the clutter (plasma-resonance rows, spread F) puts weak O samples far
    # below the trace; the check read "a start above the lowest O sample is wrong" and moved a correct resonance start (or the
    # trace floor) down to the first of them.  With the option on, a resonance or trace-floor start at or above the lowest O
    # sample is kept when the trace floor, the lowest frequency where a strong persistent trace begins, lies more than
    # ``start_support_columns`` columns above that sample and the start is not above the floor by more than two columns.  The
    # samples under a kept start are removed from the O trace (``Q_BELOW_START``): no echo returns below the plasma frequency,
    # and the inversion would otherwise start from the lowest of them.
    start_support: bool = True
    start_support_columns: float = 12.0
    # ``start_support_floor`` (WP7, 27 December 2026; False by default since 29 December 2026, Andrew): True keeps the rule as it was, which
    # also keeps a trace-floor start.  A floor start
    # is the lowest persistent trace, so it cannot show that the weaker samples under it are clutter: in route two at 900 km with a 5 m
    # antenna and f_N under the sweep the floor lies 2 to 6 times f_N, the samples under it are the real trace, and the rule dropped
    # them (median height error 30 to 146 km on two of six profiles).  False limits the rule to the resonance starts.
    start_support_floor: bool = False
    # ``ring_zero`` (WP7, 27 December 2026; on by default since 29 December 2026, Andrew): a column may give the onboard plasma frequency only if it rings from zero
    # range (:func:`ring_columns`).  A resonance is excited at the spacecraft and rings outward from the first range cell.  With a
    # sensitive antenna the first columns of the O trace above the cut-off are hot over a third of the column (the echo and the spread
    # F behind it), which the whole-column rule of :func:`streak_columns` also calls ringing, and the start took the highest of them
    # below the trace floor: 4 to 7 columns above f_N.  A column counts as ringing from zero range when at least ``ring_zero_fraction``
    # of its first ``ring_zero_m`` is hot.  The streak columns themselves (and so the trace search and the floor) are not changed.
    # The window is 22 km and one hot cell of 11 is enough: the resonance of a 5 or 10 m antenna is weaker and first clears the 6 dB cut at
    # 14 to 22 km, a test of 16 km with half the cells hot dropped it, while the false columns (the O trace) first ring at 24 km or more.
    ring_zero: bool = True
    ring_zero_m: float = 22.0e3
    ring_zero_fraction: float = 0.09
    # ``ring_partner`` (WP7, 30 December 2026; on by default): the f_N partner of a ringing upper hybrid need not ring from zero range.
    # At 5 m and 0.1 to 0.5 W the resonance at f_N is weak and first clears the cut at 22 to 30 km, past the ``ring_zero_m`` window,
    # while the upper hybrid beside it (f_UH^2 = f_N^2 + f_H^2) still rings from zero; ``ring_zero`` then drops f_N, and the start reads
    # the upper hybrid as f_N, 1.16 to 1.27 times too high (92 worse 5 m runs of the 29 December defaults).  A column that passes the
    # ring test and has a streak column where its f_N would be (the pair test of :func:`onboard_priors`) is read as the pair, whether
    # or not the lower column rings from zero.  Only a column at the partner position is let in, so the false columns of a strong
    # antenna (the O trace, first ringing at 24 to 30 km) stay out: a longer window that admits every column recovered more 5 m
    # runs but gave back 40, 20 and 10 m runs.  Only with ``ring_zero``; ``ring_partner=False`` gives the start of 29 December 2026.
    ring_partner: bool = True
    # ``start_agree`` (WP7, 27 December 2026; on by default since 29 December 2026, Andrew): the second corroboration of a resonance start.  ``start_support`` keeps
    # a start above the lowest O sample only where the trace floor is more than ``start_support_columns`` columns above that sample,
    # a margin taken from the ISIS cases.  Under a 1 f_H ring of a sensitive antenna the clutter makes a rising string of O samples
    # 4 to 14 columns below the start and the floor, and the check moved a correct start down onto the first of them.  With the option
    # on, a resonance, pair or upper-hybrid start that the floor corroborates (no more than two columns under the floor and not above
    # it by more than two) is kept when the lowest O sample is more than ``start_agree_columns`` columns under the floor.  Two
    # independent observables, the ringing column and the first persistent trace, then agree, and no echo returns below f_N.
    start_agree: bool = True
    start_agree_columns: float = 3.0
    # ``ox_gap`` (WP7, 27 December 2026; on by default since 29 December 2026, Andrew): a run of O samples that begins with a gap or a large rise in the O path and lies on the
    # X echo that the O samples before it imply is not O.  Under a long dwell the O echo can be weak over a stretch of frequency while
    # the X echo is strong; the O path then leaves its echo (over a gap, or in one step of up to ``up_cap_m``) and lands on X, and the
    # retrieval inverts the X echo as O (the lowest levels are tens of kilometres low).  The option looks at the finished O path
    # (:func:`drop_gap_x`): a run begins at a column without a sample or at a rise of more than ``ox_gap_hop_m``; when it begins more
    # than ``ox_gap_hop_m`` beyond the last kept sample, at least ``ox_gap_min_cols`` O samples lie before it, and the first
    # ``ox_gap_min_cols`` columns of the run where the X prediction exists are all within ``ox_gap_gate_frac`` of the range of the
    # predicted X range, the run is taken off the O path and put on the X path where that has no sample.
    ox_gap: bool = True
    ox_gap_hop_m: float = 50.0e3
    ox_gap_gate_frac: float = 0.06
    ox_gap_min_cols: int = 3
    # ``ox_gap_bridge`` (WP7, 30 December 2026; off): a run that the rule would drop stays on the O path when the next run begins within
    # ``ox_gap_hop_m`` of the dropped run's last sample, because the O path then goes on from it (a ledge of the real O trace at 650
    # to 680 km in the high-night profile at 5 m, which the prediction of X from the samples below also reaches); an X run that
    # the O path leaves again begins its successor a hop below it, or has none.
    ox_gap_bridge: bool = False
    preset: str = "current"
    # The WP6 follow-on (the low end of the O trace), on by default since the freeze of 15 December 2026
    # (:data:`LOW_START_TRACKER`); ``preset="pre_freeze"`` turns it off.  ``ledge_down_m``: the largest fall of the O path past a ledge, taken at
    # ``ledge_cost``; an end of the path cut off by such a fall needs ``ledge_min_columns`` points.  Zero is off.
    # ``extend_low``: carry the O trace down from its first point (:func:`extend_low`) over cells above
    # ``extend_db``.
    ledge_down_m: float = 160.0e3
    ledge_cost: float = 50.0
    ledge_min_columns: int = 3
    extend_low: bool = True
    extend_db: float = 7.8
    # ``uh_start``: read a lone resonance as the upper hybrid where the pattern says so (:func:`uh_reading`).
    # On by default (12 December 2026); ``uh_start=False`` gives the earlier start, and ``preset="legacy"`` sets it.
    uh_start: bool = True
    # The rise limit (docs/tracker.md, "The rise limit").  ``rise_relaxed``: use ``up_frac_relaxed`` in place of
    # ``up_frac``.  Not given, it is on with ``preset="current"`` (the freeze of 15 December 2026, at 0.60) and off
    # with every other preset.  ``rise_per_gap``: the limit and its cap count once for each
    # sounding stepped, so a step over one column without a point may rise twice as far.  With
    # ``rise_per_gap_most`` (the guarded form) they count at most that many times, however long the step; 0 sets no
    # such bound.
    rise_relaxed: bool | None = None
    up_frac_relaxed: float = 0.60
    rise_per_gap: bool = False
    rise_per_gap_most: int = 0
    # ``xo_order`` (F4, blocker 3, 22 December 2026): how the O and X paths are kept apart.  ``o_beyond`` (the default and
    # the frozen tracker) keeps O beyond X at every frequency, which holds for the FMCW chain's traces but not for much of
    # an ISIS-2 pass, where the X trace the forward model implies lies beyond O above about 2.4 MHz.  ``predicted`` only
    # keeps the two paths one ``order_sep_m`` apart, and the predicted X trace (:func:`predict_x_range_m`) tells them apart.
    # Not written to the settings record while it is ``o_beyond``.
    xo_order: str = "o_beyond"
    # ``streak_bridge`` (F4, blocker 1, 22 December 2026): ringing columns (see :func:`streak_columns`) are cut out of the
    # search and a path may skip only ``max_gap`` columns, so a run of ringing columns longer than that ends the O and X paths
    # and the trace starts after the last long run (41 % of the columns between TOPIST's first O sample and the tracker's first
    # on 46 ISIS-2 passes).  On, a ringing column neither costs ``gap_cost`` nor counts against ``max_gap``: it carries no
    # evidence either way, so a path may cross it.  No range is reported in such a column.  Off (the default) is the frozen
    # tracker; not written to the settings record while it is off.
    streak_bridge: bool = False
    # ``ox_pair`` (23 December 2026, off): decide which of the two echoes of the ionogram is the O trace for the whole pass, by one
    # density profile and the onboard field (:func:`tss.l3_signal.ox_pair.pair_paths`), and give the O and X paths the two echoes.
    # The settings after it apply only while it is on.  Not written to the settings record while it is off.
    ox_pair: bool = False
    ox_pair_fit_abs_m: float = 200.0e3
    ox_pair_fit_ratio: float = 0.5
    ox_pair_max_sep_m: float = 400.0e3
    ox_pair_min_cols: int = 5
    # ``ox_pair_force``: "lower" or "upper" takes the choice of which echo is O from outside (:mod:`tss.l3_signal.ox_pass`); "" lets the
    # ionogram's own test decide.  Written to the record only when set.
    ox_pair_force: str = ""
    # ``ox_pair_swap`` (23 December 2026, off): keep the tracker's paths except where the tracked O is on the other echo; there
    # move it to the chosen O echo (:func:`tss.l3_signal.ox_pair.pair_paths`, ``swap``).  Written to the record only when set.
    ox_pair_swap: bool = False
    # ``ox_pair_tracked`` (24 December 2026, off): build the pair's curves from the tracked O and X samples only and blank nothing
    # (:func:`tss.l3_signal.ox_pair.pair_paths`, ``tracked_only``).  Written to the record only when set with ``ox_pair``.
    ox_pair_tracked: bool = False
    # ``ox_pair_keep`` (24 December 2026, off): a column the chosen curve does not reach keeps the search's sample instead of being
    # blanked (``keep_unreached``).  Written to the record only when set with ``ox_pair``.
    ox_pair_keep: bool = False
    # ``ox_switch_cost`` (23 December 2026, 0 = off): a rise of the path by more than ``ox_switch_cells`` cells in one step costs this
    # much, unless the path skips a column there (a real gap in the echo, or a ringing column under ``streak_bridge``).  The search
    # otherwise hops up between near ridges (O to X, or to a second echo) for nothing.  Not written to the record while it is off.
    ox_switch_cost: float = 0.0
    ox_switch_cells: int = 3

    @property
    def rise_frac(self) -> float:
        """The share of the range by which a path may rise in one step."""
        return self.up_frac_relaxed if self.rise_relaxed else self.up_frac

    def rise_times(self, stepped: Any) -> Any:
        """How often the rise limit counts for a step over ``stepped`` soundings (a number or an array)."""
        if not self.rise_per_gap:
            return np.ones_like(stepped)
        return np.minimum(stepped, self.rise_per_gap_most) if self.rise_per_gap_most > 0 else stepped

    def __post_init__(self) -> None:
        if self.blend_policy not in ("reject", "inflate", "separate"):
            raise ValueError(f"unknown blend_policy {self.blend_policy!r}; expected reject, inflate or separate")
        if self.cusp_policy not in ("flag", "replace"):
            raise ValueError(f"unknown cusp_policy {self.cusp_policy!r}; expected flag or replace")
        if self.fn_prior not in ("near_start", "trace_floor", "moving_trace"):
            raise ValueError(f"unknown fn_prior {self.fn_prior!r}; expected near_start, trace_floor or moving_trace")
        if self.edge_policy not in EDGE_POLICIES:
            raise ValueError(f"unknown edge_policy {self.edge_policy!r}; expected one of {', '.join(EDGE_POLICIES)}")
        if self.xo_order not in XO_ORDERS:
            raise ValueError(f"unknown xo_order {self.xo_order!r}; expected one of {', '.join(XO_ORDERS)}")
        if self.rise_per_gap_most < 0:
            raise ValueError(f"rise_per_gap_most must be 0 (no bound) or more, got {self.rise_per_gap_most}")
        if self.preset not in TRACKER_PRESETS:
            raise ValueError(f"unknown preset {self.preset!r}; expected one of {', '.join(TRACKER_PRESETS)}")
        if self.rise_relaxed is None:
            object.__setattr__(self, "rise_relaxed", self.preset == "current")
        if self.trace_end is None:
            object.__setattr__(self, "trace_end", self.preset == "current")
        sets = {"legacy": {**LEGACY_TRACKER, **PRE_FREEZE_TRACKER}, "low_start": LOW_START_TRACKER,
                "start_fix": {**START_FIX_TRACKER, **PRE_FREEZE_TRACKER}, "pre_freeze": PRE_FREEZE_TRACKER}.get(self.preset)
        if sets:
            defaults = type(self).__dataclass_fields__
            given = [k for k in sets if getattr(self, k) not in (defaults[k].default, sets[k])]
            if given:
                raise ValueError(f"preset {self.preset!r} sets {', '.join(sets)}; do not also give {', '.join(given)}")
            for k, v in sets.items():
                object.__setattr__(self, k, v)


def settings_record(s: TrackerSettings) -> dict[str, Any]:
    """The settings as written with a result; the follow-on fields only where their switch is on."""
    on = s.ledge_down_m > 0.0 or s.extend_low
    off = {k for switch, keys in RISE_SWITCHES.items() if not getattr(s, switch) for k in keys}
    if not (s.rise_per_gap and s.rise_per_gap_most):
        off.add("rise_per_gap_most")
    if s.xo_order == "o_beyond":
        off.add("xo_order")
    if not s.streak_bridge:
        off.add("streak_bridge")
    if not s.trace_end:
        off |= {"trace_end", "trace_end_from", "trace_end_run", "trace_end_max_cut"}
    if not s.ox_pair:
        off |= {"ox_pair", "ox_pair_fit_abs_m", "ox_pair_fit_ratio", "ox_pair_max_sep_m", "ox_pair_min_cols", "ox_pair_force", "ox_pair_swap", "ox_pair_tracked", "ox_pair_keep"}
    if not s.ox_pair_force:
        off.add("ox_pair_force")
    if not (s.ox_pair and s.ox_pair_swap):
        off.add("ox_pair_swap")
    if not (s.ox_pair and s.ox_pair_tracked):
        off.add("ox_pair_tracked")
    if not (s.ox_pair and s.ox_pair_keep):
        off.add("ox_pair_keep")
    if not s.ox_switch_cost:
        off |= {"ox_switch_cost", "ox_switch_cells"}
    if not s.peak_stop:
        off |= {"peak_stop", "peak_stop_snr_db", "peak_stop_penalty", "peak_stop_near_m"}
    if not s.cusp_end:
        off |= {"cusp_end", "cusp_end_window", "cusp_end_min_window", "cusp_end_rms_m", "cusp_end_fc_margin", "cusp_end_rise_m", "cusp_end_min_keep"}
    if not s.start_support:
        off |= {"start_support", "start_support_columns", "start_support_floor"}
    if not s.ring_zero:
        off |= {"ring_zero", "ring_zero_m", "ring_zero_fraction"}
    if not (s.ring_zero and s.ring_partner):
        off.add("ring_partner")
    if s.start_support_floor:
        off.add("start_support_floor")
    if not s.start_agree:
        off |= {"start_agree", "start_agree_columns"}
    if not s.ox_gap:
        off |= {"ox_gap", "ox_gap_hop_m", "ox_gap_gate_frac", "ox_gap_min_cols"}
    if not (s.ox_gap and s.ox_gap_bridge):
        off.add("ox_gap_bridge")
    if not s.no_echo_reject:
        off |= {"no_echo_reject", "no_echo_run", "no_echo_snr_db", "no_echo_near_m"}
    return {k: getattr(s, k) for k in s.__dataclass_fields__
            if k not in off and (on or k not in LOW_START_TRACKER) and (s.uh_start or k not in START_FIX_TRACKER)}


@dataclass(frozen=True)
class TrackResult:
    """Labelled traces.  Arrays are (n_freq, 2), column 0 the O mode, 1 the X mode."""

    freq_hz: np.ndarray
    range_m: np.ndarray
    snr_db: np.ndarray
    sigma_m: np.ndarray
    confidence: np.ndarray
    quality: np.ndarray
    info: dict[str, Any] = field(default_factory=dict)


# -- the image ------------------------------------------------------------------------


def column_image(spectra: Sequence[Any], floors_db: Sequence[float], grid_m: float,
                 max_range_m: float) -> np.ndarray:
    """SNR in dB over each column's noise floor, max-pooled onto a common range grid."""
    n_r = int(math.floor(max_range_m / grid_m)) + 1
    img = np.full((len(spectra), n_r), -np.inf)
    for i, (sp, fl) in enumerate(zip(spectra, floors_db, strict=True)):
        rng = np.asarray(sp.range_m, dtype=float)
        p = np.asarray(sp.power_db, dtype=float)[0] - float(fl)
        ok = (rng >= 0.0) & (rng <= max_range_m) & np.isfinite(p)
        idx = np.floor(rng[ok] / grid_m).astype(int)
        np.maximum.at(img[i], idx, p[ok])
    return img


def _flatten_background(img_db: np.ndarray, streak: np.ndarray) -> np.ndarray:
    """Divide out the range dependence of the noise background.

    Each column is already referred to its own noise floor (the negative-beat
    half), but the floor is not flat in range: the receiver's anti-alias skirt
    and the leakage pedestal shape it, by a decibel or two at the far end, and
    the track search, which sums evidence over many columns, turns a small bias
    into a path through noise.  Echoes occupy few columns at any one range, so
    the median over columns at each range cell is the background there; for a
    unit exponential the median is ``ln 2``, which sets the reference.
    """
    keep = ~np.asarray(streak, dtype=bool)
    if np.count_nonzero(keep) < 8:
        return img_db
    z = 10.0 ** (img_db[keep] / 10.0)
    med = np.nanmedian(np.where(np.isfinite(z), z, np.nan), axis=0)
    good = np.isfinite(med) & (med > 0)
    corr = np.zeros(med.shape)
    corr[good] = 10.0 * np.log10(med[good] / math.log(2.0))
    corr = np.clip(corr, -6.0, 6.0)
    return img_db - corr[None, :]


def _shadow_suppress(img_db: np.ndarray, grid_m: float, s: TrackerSettings) -> np.ndarray:
    """Cells far below a stronger cell just nearer in the same column are noise to the tracker.

    Spread F trails an echo by tens of kilometres at well under its level (in
    the clutter model, 12 rows 17 dB below it), and a window's sidelobes do the
    same at 31 dB.  A cell more than ``shadow_db`` below the strongest cell in
    the ``shadow_m`` nearer than it (beyond the main lobe) is set to the mean
    noise level.  An O echo beside an X echo of comparable strength is kept.
    """
    from scipy.ndimage import maximum_filter1d

    w = max(int(round(s.shadow_m / grid_m)), 2)
    guard = 2
    filled = np.where(np.isfinite(img_db), img_db, -np.inf)
    # running maximum over [r - w, r - guard]
    prev = maximum_filter1d(filled, size=w - guard + 1, axis=1, origin=(w - guard) // 2, mode="constant",
                            cval=-np.inf)
    shifted = np.full_like(prev, -np.inf)
    shifted[:, guard:] = prev[:, :-guard]
    out = img_db.copy()
    out[np.isfinite(img_db) & (img_db < shifted - s.shadow_db)] = 0.0
    return out


def streak_columns(img_db: np.ndarray, grid_m: float, s: TrackerSettings) -> np.ndarray:
    """Columns rung through by a resonance or a broadcast carrier.

    A resonance rings from zero range outwards, so its column is hot over
    nearly all of the first ``streak_near_m``; a carrier, de-chirped, fills the
    whole column.  A trace column with spread F behind its echoes is hot in
    patches that do not start at zero range.
    """
    hot = img_db > s.streak_snr_db
    near = max(int(s.streak_near_m / grid_m), 1)
    return (np.mean(hot[:, :near], axis=1) >= s.streak_near_fraction) | (np.mean(hot, axis=1) > s.streak_fraction)


def ring_columns(img_db: np.ndarray, grid_m: float, s: TrackerSettings) -> np.ndarray:
    """Columns hot from zero range: at least ``ring_zero_fraction`` of the first ``ring_zero_m`` is over ``streak_snr_db``.

    A resonance rings outward from the first range cell, so its column is hot there.  The first columns of an O trace above the
    cut-off are hot too (the echo and its spread F), but from the echo's range, not from zero.
    """
    n = max(int(round(s.ring_zero_m / grid_m)), 1)
    return np.mean(img_db[:, :n] > s.streak_snr_db, axis=1) >= s.ring_zero_fraction


def step_halfwidths(freq_hz: np.ndarray) -> np.ndarray:
    """Half the sweep step at each frequency: half the gap to each neighbour, averaged inside the sweep."""
    f = np.asarray(freq_hz, dtype=float)
    if f.size < 2:
        return np.full(f.size, 0.025 * float(f[0]) if f.size else 0.0)
    d = np.diff(f)
    return 0.5 * np.concatenate([[d[0]], 0.5 * (d[:-1] + d[1:]), [d[-1]]])


def onboard_priors(freq_hz: np.ndarray, img_db: np.ndarray, streak: np.ndarray, f_h_hz: float,
                   grid_m: float, s: TrackerSettings, ring: np.ndarray | None = None) -> dict[str, Any]:
    """Local plasma frequency from the resonances or the trace start; f_x from it and f_H.

    ``ring`` (:func:`ring_columns`) is used only with ``s.ring_zero``: a resonance reading then comes from a streak column that
    also rings from zero range.  The trace floor and the trace start still leave out every streak column.
    """
    f = np.asarray(freq_hz, dtype=float)
    streak_all = np.asarray(streak, dtype=bool)
    if s.ring_zero and ring is not None:
        streak = streak_all & np.asarray(ring, dtype=bool)
    else:
        streak = streak_all
    half = step_halfwidths(f)
    gyro = np.zeros(f.size, dtype=bool)
    gyro_wide = np.zeros(f.size, dtype=bool)
    for n in (1, 2, 3, 4):
        gyro |= np.abs(f - n * f_h_hz) <= half + 1.0
        # a harmonic can ring in the next column too: the field model's f_H
        # and the column centres differ by up to a step
        gyro_wide |= np.abs(f - n * f_h_hz) <= 2.0 * half + 1.0
    floor = float("nan")
    if s.fn_prior in ("trace_floor", "moving_trace"):     # the moving-trace start replaces the floor only where it finds a chain
        # The lowest column at which a persistent trace starts, at any range:
        # a strong cell, and strong cells in at least ``floor_persist`` of the
        # next three columns.  No echo returns below the local plasma
        # frequency, so f_N lies within a step below it (the first sample is
        # at most one step above the cut-off); its midpoint is the estimate.
        # Columns at or next to a gyroharmonic are left out: the resonance
        # there can ring in two or three adjacent columns and look like a
        # trace start.
        strong = np.any(img_db > s.design_snr_db + 2.0, axis=1) & ~streak_all & ~gyro_wide
        for i in range(f.size - 1):
            if strong[i] and np.count_nonzero(strong[i + 1: i + 4]) >= s.floor_persist:
                floor = float(f[i] - half[i])
                break
    cand = np.flatnonzero(streak & ~gyro)
    if np.isfinite(floor):
        # f_N is at or below the trace floor, and the O trace starts within a
        # step or two above it: the resonance is the highest candidate not
        # above the floor (a lower one is a harmonic missed by the tolerance,
        # or a carrier), stepped down to its partner when it is f_UH.
        k = int(np.searchsorted(f, floor))
        cand = cand[f[cand] <= floor + 2.0 * half[min(k, f.size - 1)]]
        cand = cand[::-1]
    method = None
    f_n = float("nan")
    if cand.size:
        c1 = f[cand[0]]
        f_n, method = float(c1), "resonance"
        if np.isfinite(floor):
            below = cand[1:]
            if s.ring_zero and s.ring_partner:
                below = np.flatnonzero(streak_all & ~gyro & (f < f[cand[0]]))[::-1]
            for c in below:
                if abs(c1 - math.sqrt(f[c] ** 2 + f_h_hz**2)) <= 2.0 * half[cand[0]]:
                    f_n, method = float(f[c]), "resonance_pair"
                    break
        elif cand.size > 1:
            c2 = f[cand[1]]
            if abs(c2 - math.sqrt(c1**2 + f_h_hz**2)) <= 2.0 * half[cand[1]]:
                method = "resonance_pair"
        if s.ring_zero and s.ring_partner and not np.isfinite(floor) and method == "resonance":
            for c in np.flatnonzero(streak_all & ~gyro & (f < c1))[::-1]:
                if abs(c1 - math.sqrt(f[c] ** 2 + f_h_hz**2)) <= 2.0 * half[cand[0]]:
                    f_n, method = float(f[c]), "resonance_pair"
                    break
    if not np.isfinite(f_n):
        # The lowest column with a strong near-range echo that a trace follows
        # (any echo in the next three columns): near f_N the trace rises
        # steeply, so the next point may already be far out.
        near = max(int(s.start_max_m / grid_m), 1)
        hit_near = np.any(img_db[:, :near] > s.design_snr_db + 2.0, axis=1) & ~streak_all
        hit_any = np.any(img_db > s.design_snr_db, axis=1) & ~streak_all
        for i in range(f.size - 1):
            if hit_near[i] and np.any(hit_any[i + 1: i + 4]):
                f_n, method = float(f[i] - half[i]), "trace_start"
                break
    near_rule = f_n
    if np.isfinite(floor) and (not np.isfinite(f_n) or floor < f_n - half[min(np.searchsorted(f, f_n), f.size - 1)]):
        f_n, method = floor, "trace_floor"
    if s.uh_start and method != "resonance_pair":
        reading = uh_reading(f, streak, gyro, f_h_hz, floor, partner_streak=streak_all)
        if reading is not None:
            f_n, method = reading, "resonance_uh"
    if s.fn_prior == "moving_trace":
        i = moving_start_index(img_db, ~streak_all & ~gyro_wide, grid_m, s)
        if i is not None:
            f_n, method = float(f[i] - half[i]), "moving_trace"
    f_x = float(0.5 * f_h_hz + math.sqrt(0.25 * f_h_hz**2 + f_n**2)) if np.isfinite(f_n) else float("nan")
    return {"f_n_hz": f_n, "f_h_hz": float(f_h_hz), "f_x_hz": f_x, "f_n_method": method,
            "f_n_near_rule_hz": near_rule, "trace_floor_hz": floor,
            "gyro_columns": [float(v) for v in f[gyro & streak_all]],
            "streak_columns": [float(v) for v in f[streak_all]]}


def moving_start_index(img_db: np.ndarray, ok_col: np.ndarray, grid_m: float, s: TrackerSettings) -> int | None:
    """The first column of the lowest chain of ``start_steps`` rising steps through narrow hot cells, or ``None``.

    The group delay of the O echo grows with frequency from the plasma frequency up to the cusp, so its virtual range rises from
    one scan line to the next; a fixed-range spur does not rise, a ringing bar fills a column, and scattered cells seldom line up.
    A step runs from a hot cell to a hot cell of the next usable column (``ok_col``) that is at least one cell farther and no
    farther than the search's own rise limit (``up_max_m``, ``rise_frac`` of the range, ``up_cap_m``).  A hot cell is one over
    ``design_snr_db + 2`` dB whose run of hot cells in its column is no longer than ``start_max_m`` (the width of a near-range
    start cell).  Every constant is the tracker's own; none is fitted.
    """
    n_c, n_r = img_db.shape
    max_run = max(int(s.start_max_m / grid_m), 1)
    hot = img_db > s.design_snr_db + 2.0
    for i in np.flatnonzero(np.count_nonzero(hot, axis=1) > max_run):
        d = np.diff(np.concatenate([[0], hot[i].astype(np.int8), [0]]))
        for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True):
            if b - a > max_run:
                hot[i, a:b] = False
    up = np.minimum(np.maximum(s.up_max_m, s.rise_frac * np.arange(n_r) * grid_m), s.up_cap_m)
    up_cells = np.round(up / grid_m).astype(int)
    prev_len = np.zeros(n_r, dtype=int)
    prev_start = np.full(n_r, -1)
    prev_hot = np.zeros(n_r, dtype=bool)
    for i in range(n_c):
        if not ok_col[i]:
            continue
        cur_len = np.zeros(n_r, dtype=int)
        cur_start = np.full(n_r, -1)
        before = np.flatnonzero(prev_hot)
        for r in np.flatnonzero(hot[i]):
            best, start = 0, i
            for rp in before:
                if 1 <= r - rp <= up_cells[rp] and prev_len[rp] + 1 > best:
                    best, start = prev_len[rp] + 1, prev_start[rp]
            cur_len[r], cur_start[r] = best, (start if best else i)
            if best >= s.start_steps:
                return int(cur_start[r])
        prev_len, prev_start, prev_hot = cur_len, cur_start, hot[i].copy()
    return None


def uh_reading(freq_hz: np.ndarray, streak: np.ndarray, gyro: np.ndarray, f_h_hz: float,
               floor_hz: float, partner_streak: np.ndarray | None = None) -> float | None:
    """f_N read from the lowest resonance line taken as the upper hybrid, or ``None``.

    The upper hybrid rings at ``sqrt(f_N^2 + f_H^2)``, and the resonance at f_N
    itself is not always seen (it can lie below the sweep, in a column the
    gyroharmonics mask, or be too weak).  The lowest line ``f`` above the
    gyrofrequency is read as the upper hybrid, ``f_N = sqrt(f^2 - f_H^2)``,
    unless the pattern leaves it open that ``f`` is f_N itself:

    * a line, or a gyro column, within two steps of ``sqrt(f^2 + f_H^2)``, where
      the upper hybrid would then be.  A line the column quantisation or the
      field model puts in the next column cannot be told from it;
    * a line within two steps of 2, 3 or 4 f_H is a harmonic the mask missed
      (the same width :func:`onboard_priors` uses for the trace floor), not a
      resonance of the plasma.

    A reading above the trace floor is refused (no echo returns below f_N).
    Only the instrument's own measurements are used.  ``partner_streak`` (default ``streak``) is the set of columns the partner check
    looks at; with ``ring_zero`` the lines that may be read are the zero-range rings, but any streak column near where the upper
    hybrid would be leaves the reading open.
    """
    f = np.asarray(freq_hz, dtype=float)
    if not np.isfinite(f_h_hz):
        return None
    half = step_halfwidths(f)
    gyro = np.asarray(gyro, dtype=bool)
    wide = np.zeros(f.size, dtype=bool)
    for n in (2, 3, 4):
        wide |= np.abs(f - n * f_h_hz) <= 2.0 * half + 1.0
    line = np.asarray(streak, dtype=bool) & ~gyro
    partner_line = (line if partner_streak is None else np.asarray(partner_streak, dtype=bool) & ~gyro)
    lines = np.flatnonzero(line & ~wide)
    if lines.size == 0:
        return None
    c = int(lines[0])
    if f[c] - half[c] <= f_h_hz:
        return None
    f_n = math.sqrt(f[c] ** 2 - f_h_hz**2)
    if np.isfinite(floor_hz) and f_n > floor_hz + half[c]:
        return None
    partner = math.hypot(f[c], f_h_hz)
    if partner <= f[-1] + half[-1]:
        k = int(np.argmin(np.abs(f - partner)))
        if np.any((gyro | wide | partner_line) & (np.abs(f - partner) <= 2.0 * half[k])):
            return None
    return float(f_n)


# -- the Viterbi search ---------------------------------------------------------------


def _llr(snr_db: np.ndarray, s: TrackerSettings) -> np.ndarray:
    """Per-cell track evidence ``min(z, z_clip) - tbd_bias``, ``z`` the SNR as a power ratio.

    The search takes, in effect, the best of the few tens of cells its slope
    limit allows in each column, and the largest of K unit exponentials is
    about ``ln K + 0.58``; the bias of 6 (7.8 dB) makes a path through noise
    lose score and one along a 10 dB echo gain 4 per column.  The clip keeps a
    single strong cell from carrying a path.
    """
    z = 10.0 ** (np.minimum(snr_db, s.score_clip_db) / 10.0)
    out = z - s.tbd_bias
    return np.where(np.isfinite(snr_db), out, -np.inf)


def viterbi_path(score: np.ndarray, allowed: np.ndarray, start_cost: np.ndarray, grid_m: float,
                 s: TrackerSettings, up_cap_cols: np.ndarray | None = None,
                 ledges: bool = False, ledge_ok: np.ndarray | None = None,
                 free_cols: np.ndarray | None = None) -> tuple[np.ndarray, float]:
    """Best monotone path through ``score`` (columns in frequency order).

    The range of consecutive path points may fall by at most ``down_tol_m`` and
    rise by at most ``max(up_max_m, up_frac * r)`` (capped at ``up_cap_m``; see ``rise_relaxed`` and
    ``rise_per_gap`` in :class:`TrackerSettings`);
    up to ``max_gap`` columns may be skipped at ``gap_cost`` each.  A path may
    start at a cell at ``start_cost`` (``inf`` where it may not).  Returns the
    range index per column (-1 where the path has no point) and the score.
    ``up_cap_cols`` replaces ``up_cap_m`` column by column (cusp tracking).
    With ``ledges`` a fall of up to ``ledge_down_m`` is also allowed, at
    ``ledge_cost``: past a ledge in the topside the virtual range of the O echo
    drops by tens of kilometres from one step to the next.  A fall may only land
    on a cell where ``ledge_ok`` (the X trace lies below the O trace, and a fall
    onto it is not a ledge).  ``free_cols`` (``streak_bridge``): columns that cost no ``gap_cost`` and do not count against
    ``max_gap`` when a path skips them.
    """
    n_c, n_r = score.shape
    sc = np.where(allowed, score, -np.inf)
    d = int(round(s.down_tol_m / grid_m))
    d_ledge = max(int(round(s.ledge_down_m / grid_m)), d) if ledges else d
    rr = np.arange(n_r)
    up_base = np.maximum(s.up_max_m, s.rise_frac * rr * grid_m)
    caps = (np.full(n_c, s.up_cap_m) if up_cap_cols is None
            else np.asarray(up_cap_cols, dtype=float))
    up_cells_c = np.round(np.minimum(up_base[None, :], caps[:, None]) / grid_m).astype(int)
    u_max = int(up_cells_c.max()) if n_r and n_c else 0
    v = np.full((n_c, n_r), -np.inf)
    back_c = np.full((n_c, n_r), -1, dtype=np.int32)
    back_r = np.full((n_c, n_r), -1, dtype=np.int32)
    carry = np.full(n_r, -np.inf)
    carry_c = np.full(n_r, -1, dtype=np.int32)
    carry_gap = np.zeros(n_r, dtype=np.int32)
    carry_free = np.zeros(n_r, dtype=np.int32)      # ringing columns crossed since the path's last point (``free_cols``)
    for i in range(n_c):
        up_cells = up_cells_c[i]
        best = -np.inf * np.ones(n_r)
        bc = np.full(n_r, -1, dtype=np.int32)
        br = np.full(n_r, -1, dtype=np.int32)
        if np.any(np.isfinite(carry)):
            k_top = u_max
            if s.rise_per_gap or free_cols is not None:
                k_top = min(u_max * (int(s.rise_times(1 + int(carry_gap[np.isfinite(carry)].max())))
                                     + int(carry_free[np.isfinite(carry)].max())), n_r - 1)
            for k in range(-min(d_ledge, n_r - 1), k_top + 1):
                # previous range rp = r - k: k > 0 is a rise, k < 0 a fall
                if k >= 0:
                    src = np.concatenate([np.full(k, -np.inf), carry[: n_r - k]]) if k else carry
                    src_r = rr - k
                else:
                    src = np.concatenate([carry[-k:], np.full(-k, -np.inf)])
                    src_r = rr - k
                    if k < -d:
                        src = src - s.ledge_cost
                        if ledge_ok is not None:
                            src = np.where(ledge_ok[i], src, -np.inf)
                if s.ox_switch_cost and k > s.ox_switch_cells:
                    # a hop over several cells, with no skipped column behind it, is a change of echo and not a gap in one
                    srcs = np.clip(src_r, 0, n_r - 1)
                    src = src - np.where((carry_gap[srcs] == 0) & (carry_free[srcs] == 0), s.ox_switch_cost, 0.0)
                limit = up_cells
                if s.rise_per_gap or free_cols is not None:
                    # carry_gap is the number of columns without a point between the path's end and this one; a ringing
                    # column crossed (``free_cols``) lets the trace rise as a sounding would, though it is not a gap
                    srcg = np.clip(src_r, 0, n_r - 1)
                    limit = up_cells * (s.rise_times(1 + carry_gap[srcg]) + carry_free[srcg])
                ok = (k <= limit) & (src > best)
                if np.any(ok):
                    best = np.where(ok, src, best)
                    srcc = np.clip(src_r, 0, n_r - 1)
                    bc = np.where(ok, carry_c[srcc], bc)
                    br = np.where(ok, srcc, br)
        st = -np.asarray(start_cost[i], dtype=float)
        use_start = st > best
        base = np.where(use_start, st, best)
        v[i] = sc[i] + base
        back_c[i] = np.where(use_start, -1, bc)
        back_r[i] = np.where(use_start, -1, br)
        # carry: the best path ending at each range in the last max_gap + 1 columns
        free = free_cols is not None and bool(free_cols[i])
        decayed = carry if free else carry - s.gap_cost
        gap = carry_gap if free else carry_gap + 1
        take = (v[i] >= decayed) | (gap > s.max_gap)
        carry = np.where(take, v[i], decayed)
        carry_c = np.where(take, i, carry_c).astype(np.int32)
        carry_gap = np.where(take, 0, gap).astype(np.int32)
        if free_cols is not None:
            carry_free = np.where(take, 0, carry_free + (1 if free else 0)).astype(np.int32)
    path = np.full(n_c, -1, dtype=int)
    if not np.any(np.isfinite(v)):
        return path, float("-inf")
    i, r = np.unravel_index(int(np.argmax(np.where(np.isfinite(v), v, -np.inf))), v.shape)
    while i >= 0 and r >= 0:
        path[i] = r
        i, r = int(back_c[i, r]), int(back_r[i, r])
    return _trim(path, sc, s, ledges=d_ledge > d, free_cols=free_cols)


def _trim(path: np.ndarray, sc: np.ndarray, s: TrackerSettings, ledges: bool = False,
          free_cols: np.ndarray | None = None) -> tuple[np.ndarray, float]:
    """Keep the run of path points with the largest summed evidence (gaps cost ``gap_cost``).

    The search's end points are free, so a path can carry a tail through noise
    that a few strong cells pay for; the maximum-sum run drops it.
    """
    cols = np.flatnonzero(path >= 0)
    if cols.size == 0:
        return path, float("-inf")
    vals = np.array([sc[c, path[c]] for c in cols], dtype=float)
    skipped = np.concatenate([[0], np.diff(cols) - 1])
    if free_cols is not None:
        skipped = np.concatenate([[0], [int(np.count_nonzero(~free_cols[a + 1: b])) for a, b in zip(cols[:-1], cols[1:], strict=True)]])
    gaps = skipped * s.gap_cost
    if ledges:
        gaps = gaps + np.concatenate([[False], np.diff(path[cols]) * s.grid_m < -s.down_tol_m - 1e-6]) * s.ledge_cost
    best, best_lo, best_hi = -np.inf, 0, 0
    run, lo = 0.0, 0
    for k in range(cols.size):
        add = vals[k] - (gaps[k] if k > lo else 0.0)
        if run <= 0.0 or k == lo:
            if run <= 0.0:
                run, lo = vals[k], k
            else:
                run += add
        else:
            run += add
        if run > best:
            best, best_lo, best_hi = run, lo, k
    out = np.full(path.size, -1, dtype=int)
    keep = cols[best_lo: best_hi + 1]
    if ledges:
        # A ledge fall holds only if the trace goes on: an end of the path that
        # is cut off by one and has fewer than ``ledge_min_columns`` points is dropped.
        falls = np.flatnonzero(np.diff(path[keep]) * s.grid_m < -s.down_tol_m - 1e-6) + 1
        parts = np.split(keep, falls)
        while len(parts) > 1 and parts[-1].size < s.ledge_min_columns:
            best -= float(np.sum(sc[parts[-1], path[parts[-1]]])) - s.ledge_cost
            parts.pop()
        while len(parts) > 1 and parts[0].size < s.ledge_min_columns:
            best -= float(np.sum(sc[parts[0], path[parts[0]]])) - s.ledge_cost
            parts.pop(0)
        keep = np.concatenate(parts)
    out[keep] = path[keep]
    return out, float(best)


def merge_ledges(path: np.ndarray, ledge_path: np.ndarray, grid_m: float, s: TrackerSettings) -> np.ndarray:
    """``path`` with what a search with ledge falls (``ledge_path``) adds to it.

    A search with ledge falls can also leave the trace for a stronger return and
    fall back to it, so it does not replace ``path``.  The two must join (agree
    within twice ``down_tol_m`` in two columns running); then the columns where
    ``path`` has no point are taken from ``ledge_path``, and, if ``ledge_path``
    starts lower, so is everything below the first join (a start through noise).
    A point of ``path`` above that join is never moved or dropped.
    """
    a, b = np.flatnonzero(path >= 0), np.flatnonzero(ledge_path >= 0)
    if a.size == 0 or b.size == 0:
        return path
    both = a[ledge_path[a] >= 0]
    near = np.abs(path[both] - ledge_path[both]) * grid_m <= 2.0 * s.down_tol_m
    joins = both[:-1][near[:-1] & near[1:]]
    if joins.size == 0:
        return path
    out = np.array(path, copy=True)
    if b[0] < a[0]:
        out[: joins[0]] = ledge_path[: joins[0]]
    fill = (out < 0) & (ledge_path >= 0)
    fill[: joins[0]] &= b[0] < a[0]
    out[fill] = ledge_path[fill]
    return out


def extend_low(path: np.ndarray, img_db: np.ndarray, allowed: np.ndarray, grid_m: float,
               s: TrackerSettings) -> np.ndarray:
    """``path`` carried on from its lowest-frequency point toward the start of the band.

    The O search starts at the onboard start and pays to start late, so a trace
    whose low end lies below that start, behind a ledge or behind a masked
    column can be left short.  Here the search runs from the first point of the
    path toward lower frequencies, with the same steps read backwards (a ledge
    fall at ``ledge_cost``, up to ``max_gap`` columns skipped), the evidence
    ``min(z, z_clip) - z_ext`` with ``z_ext`` from ``extend_db``, and no cost
    or credit for where it ends: the extension is the part with the largest sum,
    kept if it passes ``min_track_score`` and ``ledge_min_columns``.
    """
    out = np.array(path, copy=True)
    cols = np.flatnonzero(out >= 0)
    if cols.size == 0 or cols[0] == 0:
        return out
    i0, r0 = int(cols[0]), int(out[cols[0]])
    n_r = img_db.shape[1]
    z = 10.0 ** (np.minimum(img_db[:i0], s.score_clip_db) / 10.0)
    sc = np.where(allowed[:i0] & np.isfinite(img_db[:i0]), z - 10.0 ** (s.extend_db / 10.0), -np.inf)
    r_m = np.arange(n_r) * grid_m
    v = np.full((i0 + 1, n_r), -np.inf)
    v[i0, r0] = 0.0
    back_c = np.full((i0 + 1, n_r), -1, dtype=np.int32)
    back_r = np.full((i0 + 1, n_r), -1, dtype=np.int32)
    d = int(round(s.down_tol_m / grid_m))
    d_ledge = max(int(round(s.ledge_down_m / grid_m)), d)
    up = np.round(np.minimum(np.maximum(s.up_max_m, s.rise_frac * r_m), s.up_cap_m) / grid_m).astype(int)
    for c in range(i0 - 1, -1, -1):
        live = np.flatnonzero(np.isfinite(sc[c]))
        best = np.full(n_r, -np.inf)
        for c1 in range(c + 1, min(c + s.max_gap + 2, i0 + 1)):
            if not np.any(np.isfinite(v[c1])):
                continue
            src = v[c1] - s.gap_cost * (c1 - c - 1)
            for r in live:
                # the step upward in frequency, r -> r1: a rise within the slope limit or a fall
                rise = up[r] * int(s.rise_times(c1 - c))
                lo, hi = max(r - d_ledge, 0), min(r + rise, n_r - 1) + 1
                cand = src[lo:hi] - np.where(np.arange(lo, hi) < r - d, s.ledge_cost, 0.0)
                k = int(np.argmax(cand))
                if cand[k] > best[r]:
                    best[r], back_c[c, r], back_r[c, r] = cand[k], c1, lo + k
        v[c] = sc[c] + best
    head = v[:i0]
    if not np.any(np.isfinite(head)):
        return out
    c, r = np.unravel_index(int(np.argmax(np.where(np.isfinite(head), head, -np.inf))), head.shape)
    if head[c, r] < s.min_track_score:
        return out
    add = []
    c, r = int(c), int(r)
    while c < i0 and c >= 0:
        add.append((c, r))
        c, r = int(back_c[c, r]), int(back_r[c, r])
    if len(add) >= s.ledge_min_columns:
        for c, r in add:
            out[c] = r
    return out


# -- the magnetoionic forward model for X from an O inversion ----------------------------


def _profile_from_o(freq_hz: np.ndarray, range_m: np.ndarray, f_start_hz: float, h_sat_m: float,
                    fld: FieldModel) -> tuple[np.ndarray, np.ndarray] | None:
    from tss.l1_propagation.lamination import lamina_thicknesses_magnetoionic_m

    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    ok = np.isfinite(f) & np.isfinite(r) & (f > f_start_hz)
    if np.count_nonzero(ok) < 2:
        return None
    order = np.argsort(f[ok])
    f, r = f[ok][order], np.maximum.accumulate(np.maximum(r[ok][order], 0.0))
    try:
        t = lamina_thicknesses_magnetoionic_m(r, f, float(f_start_hz), float(h_sat_m), fld)
    except (ValueError, FloatingPointError):
        return None
    t = np.where(np.isfinite(t), np.maximum(t, 0.0), 0.0)
    h = float(h_sat_m) - np.concatenate([[0.0], np.cumsum(t)])
    fp = np.concatenate([[float(f_start_hz)], f])
    return h, fp


def predict_x_range_m(freq_o_hz: np.ndarray, range_o_m: np.ndarray, f_start_hz: float, h_sat_m: float,
                      fld: FieldModel, f_query_hz: np.ndarray, *, n_quad: int = 48) -> np.ndarray:
    """X-mode virtual range implied by an O trace, at ``f_query_hz``.

    The O trace is inverted by the magnetoionic lamination (plasma frequency
    linear in height in each lamina).  For each query frequency the X
    reflection height solves ``f_p(h)^2 = f (f - f_H(h))`` and the virtual
    range is the integral of the X group index (Budden 12.8, through
    :func:`tss.l1_propagation.magnetoionic.group_index`) from there to the
    spacecraft, with ``h = h_r + s^2`` taking out the square-root singularity
    at reflection.  NaN where the X wave reflects outside the inverted part
    of the profile.
    """
    from tss.l1_propagation.magnetoionic import group_index

    fq = np.atleast_1d(np.asarray(f_query_hz, dtype=float))
    out = np.full(fq.shape, np.nan)
    prof = _profile_from_o(freq_o_hz, range_o_m, f_start_hz, h_sat_m, fld)
    if prof is None:
        return out
    h_e, fp_e = prof
    h_asc, fp_asc = h_e[::-1], fp_e[::-1]
    lo, hi = float(h_e[-1]), float(h_sat_m)
    xg, wg = np.polynomial.legendre.leggauss(int(n_quad))
    for k, f in enumerate(fq):
        if not np.isfinite(f) or f <= 0:
            continue

        def g(h: np.ndarray, f: float = float(f)) -> np.ndarray:
            fp = np.interp(h, h_asc, fp_asc)
            return fp**2 - f * (f - fld(np.atleast_1d(h))[0])

        if g(np.array([hi]))[0] >= 0.0 or g(np.array([lo]))[0] < 0.0:
            continue
        a, b = lo, hi
        for _ in range(48):
            m = 0.5 * (a + b)
            if g(np.array([m]))[0] >= 0.0:
                a = m
            else:
                b = m
        h_r = b
        smax = math.sqrt(max(hi - h_r, 0.0))
        if smax <= 0.0:
            out[k] = 0.0
            continue
        sv = 0.5 * smax * (xg + 1.0)
        hv = h_r + sv**2
        fp = np.interp(hv, h_asc, fp_asc)
        f_h, th = fld(hv)
        mu = group_index((fp / f) ** 2, np.asarray(f_h) / f, np.asarray(th), mode="X")
        val = np.where(np.isfinite(mu), mu, 0.0) * 2.0 * sv
        out[k] = float(0.5 * smax * np.sum(wg * val))
    return out


def drop_gap_x(p_o: np.ndarray, p_x: np.ndarray, r_grid_m: np.ndarray, freq_hz: np.ndarray, *, f_start_hz: float,
               h_sat_m: float, fld: FieldModel, s: TrackerSettings) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    """The O path without the runs that follow a gap onto the X echo the earlier O samples imply (``ox_gap``).

    A run is the O samples between two breaks, a break being a column without a sample or a rise of more than ``ox_gap_hop_m``
    from one sample to the next.  For each run after the first, with ``kept`` the O
    samples already accepted: if the run begins more than ``ox_gap_hop_m`` beyond the last of them and ``kept`` holds at least
    ``ox_gap_min_cols`` samples, the X range implied by ``kept`` (:func:`predict_x_range_m`) is found at the run's frequencies; where
    it exists for at least ``ox_gap_min_cols`` columns and the first ``ox_gap_min_cols`` of those are all within ``ox_gap_gate_frac``
    of the range (``x_gate_m`` at least) of the predicted X range, the run began on the X echo, and all of it leaves the O path (the
    prediction reaches only as far up the profile as the O samples before the run do, so the later columns of a long run have
    none).  A run that begins with a hop and has too few predicted columns is left as it is and waits: the next run that also
    begins with a hop over the same kept samples joins it, and they are judged together.  The samples that leave go to ``p_x``
    where that has none.  Returns the two paths and a record.
    """
    p_o = np.asarray(p_o, dtype=int).copy()
    p_x = np.asarray(p_x, dtype=int).copy()
    info: dict[str, Any] = {"dropped_segments": 0, "dropped_columns": 0}
    cols = np.flatnonzero(p_o >= 0)
    if cols.size < 2:
        return p_o, p_x, info
    rise = np.diff(r_grid_m[p_o[cols]])
    runs = np.split(cols, np.flatnonzero((np.diff(cols) > 1) | (rise > s.ox_gap_hop_m)) + 1)
    kept: list[int] = [int(c) for c in runs[0]]
    pending: np.ndarray | None = None       # runs that began with a hop and that the prediction could not yet judge
    for i_run, run in enumerate(runs[1:], start=1):
        hop = float(r_grid_m[p_o[run[0]]] - r_grid_m[p_o[kept[-1]]])
        if hop > s.ox_gap_hop_m and len(kept) >= s.ox_gap_min_cols:
            if pending is not None:
                run = np.concatenate([pending, run])
            pending = None
            k = np.asarray(kept)
            pred = predict_x_range_m(freq_hz[k], r_grid_m[p_o[k]], min(f_start_hz, 0.999 * float(freq_hz[k[0]])), h_sat_m, fld,
                                     freq_hz[run])
            seen = np.isfinite(pred)
            if np.count_nonzero(seen) < s.ox_gap_min_cols:
                pending = run                          # not enough of the profile to say; it stays on the O path for now
                continue
            gate = np.maximum(s.x_gate_m, s.ox_gap_gate_frac * np.where(seen, pred, 0.0))
            near = seen & (np.abs(r_grid_m[p_o[run]] - np.where(seen, pred, 0.0)) <= gate)
            bridged = (s.ox_gap_bridge and i_run + 1 < len(runs)
                       and abs(float(r_grid_m[p_o[runs[i_run + 1][0]]] - r_grid_m[p_o[run[-1]]])) <= s.ox_gap_hop_m)
            if np.all(near[np.flatnonzero(seen)[: s.ox_gap_min_cols]]) and not bridged:
                free = p_x[run] < 0
                p_x[run[free]] = p_o[run[free]]
                p_o[run] = -1
                info["dropped_segments"] += 1
                info["dropped_columns"] += int(run.size)
                continue
        elif pending is not None:
            pending = None
        kept.extend(int(c) for c in run)
    return p_o, p_x, info


# -- the cusp model ---------------------------------------------------------------------


def _cusp_shape(x: np.ndarray) -> np.ndarray:
    x = np.clip(x, 0.0, 1.0 - 1e-9)
    return 0.5 * x * np.log((1.0 + x) / (1.0 - x))


def cusp_fit(freq_hz: np.ndarray, range_m: np.ndarray, *, fo_hint_hz: float | None = None,
             n_top: int = 8, max_trim: int = 3) -> dict[str, Any] | None:
    """Fit the cusp, dropping up to ``max_trim`` trailing points that do not belong to it.

    An O trace rises without bound into foF2; points at the top end that
    flatten instead (an X sample, a ground-echo cell, spread) cannot be on it.
    The fit with ``k`` trailing points left out is preferred to the one with
    ``k - 1`` when its residual is under half as large.  ``n_dropped`` says
    how many were left out.
    """
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    ok = np.isfinite(f) & np.isfinite(r)
    order = np.argsort(f[ok])
    f, r = f[ok][order], r[ok][order]
    best = None
    for k in range(0, max_trim + 1):
        if f.size - k < 4:
            break
        fit = _cusp_fit_once(f[: f.size - k], r[: r.size - k], fo_hint_hz=fo_hint_hz, n_top=n_top)
        if fit is None:
            continue
        fit["n_dropped"] = k
        # a trailing point is dropped only when the residual it causes is
        # material (over a kilometre) and halves without it
        if best is None or (best["rms_m"] > 1.0e3 and fit["rms_m"] < 0.5 * best["rms_m"]):
            best = fit
    return best


def _cusp_fit_once(freq_hz: np.ndarray, range_m: np.ndarray, *, fo_hint_hz: float | None,
                   n_top: int) -> dict[str, Any] | None:
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    ok = np.isfinite(f) & np.isfinite(r)
    f, r = f[ok], r[ok]
    if f.size < 4:
        return None
    order = np.argsort(f)
    f, r = f[order][-n_top:], r[order][-n_top:]
    fmax = float(f[-1])
    lo = fmax * 1.0005
    hi = fmax * 1.25 if fo_hint_hz is None or not np.isfinite(fo_hint_hz) else max(float(fo_hint_hz) * 1.02, lo * 1.001)
    best = None
    for fc in np.linspace(lo, hi, 200):
        gx = _cusp_shape(f / fc)
        a_mat = np.column_stack([np.ones_like(gx), gx])
        coef, *_ = np.linalg.lstsq(a_mat, r, rcond=None)
        if coef[1] <= 0:
            continue
        res = r - a_mat @ coef
        sse = float(np.sum(res**2))
        if best is None or sse < best[0]:
            best = (sse, fc, coef, res)
    if best is None:
        return None
    sse, fc, coef, res = best
    dof = max(f.size - 3, 1)
    return {"fo_hz": float(fc), "a_m": float(coef[0]), "b_m": float(coef[1]),
            "rms_m": float(math.sqrt(sse / dof)), "n": int(f.size)}


def _cusp_eval(fit: dict[str, Any], f: np.ndarray) -> np.ndarray:
    return fit["a_m"] + fit["b_m"] * _cusp_shape(np.asarray(f, dtype=float) / fit["fo_hz"])


# -- samples ---------------------------------------------------------------------------------


def _runs(mask: np.ndarray) -> list[tuple[int, int]]:
    m = np.concatenate([[False], np.asarray(mask, dtype=bool), [False]])
    d = np.diff(m.astype(int))
    return list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1), strict=True))


def echo_range_m(rng: np.ndarray, pw: np.ndarray, start: int, k: int, stop: int, policy: str, *,
                 edge_drop_db: float = 15.0, centroid_db: float = 6.0) -> float:
    """The range an echo reports: cells ``start`` to ``stop - 1`` of a column, its peak at ``k``.

    ``leading_edge`` is the first cell from ``start`` within ``edge_drop_db``
    of the peak (P4).  It sits on the near skirt of the window's main lobe,
    so it reads short of the echo by most of a lobe half-width, and by half the
    range the echo moves over the dwell where the rate search has not taken
    that out.  ``half_power`` is the same at 3 dB.  ``peak`` is the vertex of
    a parabola through the three cells about the peak, in dB: the window is
    symmetric, so a point echo's peak is at its range.  ``centroid`` is the
    power-weighted range of the contiguous cells within ``centroid_db`` of
    the peak; spread F trails an echo at 17 dB down and stays out of it.
    """
    r = np.asarray(rng, dtype=float)
    p = np.asarray(pw, dtype=float)
    if policy in ("leading_edge", "half_power"):
        drop = edge_drop_db if policy == "leading_edge" else 3.0
        e = int(start)
        while e < k and p[e] < p[k] - drop:
            e += 1
        return float(r[e])
    if policy == "peak":
        if 0 < k < r.size - 1 and np.all(np.isfinite(p[k - 1: k + 2])):
            a, b, c = float(p[k - 1]), float(p[k]), float(p[k + 1])
            den = a - 2.0 * b + c
            d = 0.5 * (a - c) / den if den < 0.0 else 0.0
            d = min(max(d, -0.5), 0.5)
            step = float(r[k + 1] - r[k]) if d >= 0.0 else float(r[k] - r[k - 1])
            return float(r[k] + d * step)
        return float(r[k])
    if policy == "centroid":
        lo = hi = int(k)
        while lo - 1 >= start and np.isfinite(p[lo - 1]) and p[lo - 1] >= p[k] - centroid_db:
            lo -= 1
        while hi + 1 < stop and np.isfinite(p[hi + 1]) and p[hi + 1] >= p[k] - centroid_db:
            hi += 1
        w = 10.0 ** ((p[lo: hi + 1] - p[k]) / 10.0)
        return float(np.sum(w * r[lo: hi + 1]) / np.sum(w))
    raise ValueError(f"unknown edge_policy {policy!r}; expected one of {', '.join(EDGE_POLICIES)}")


def dwell_of(sp: Any) -> tuple[float, float]:
    """The sweep rate ``K_f`` (Hz/s) and the coherent block length ``T`` (s) of a range spectrum.

    Both from the spectrum's own axes: ``R = c f_b / (2 K_f)`` gives ``K_f``,
    and the bin spacing ``1 / (pad T)`` gives ``T``.  NaN when the axes cannot say.
    """
    from tss.l3_signal.detect import spectrum_pad_factor

    beat = np.asarray(sp.beat_hz, dtype=float)
    rng = np.asarray(sp.range_m, dtype=float)
    if beat.size < 2 or not (rng[1] > 0.0 and beat[1] > 0.0):
        return float("nan"), float("nan")
    k_f = C_LIGHT * float(beat[1]) / (2.0 * float(rng[1]))
    t_s = 1.0 / (spectrum_pad_factor(sp) * float(beat[1] - beat[0]))
    return float(k_f), float(t_s)


def echo_lag_m(slope_m_per_hz: float, k_f_hz_per_s: float, range_m: float) -> float:
    """How far short (signed) a sample reads because its echo left at a lower frequency, metres.

    The echo the receiver holds at the centre of a block was transmitted a
    group delay ``2R/c`` earlier, when the sweep was ``K_f 2R/c`` lower than
    the block's centre frequency, which is what the column is filed under.  It
    therefore carries the virtual range of that lower frequency, short of
    ``R(f_c)`` by ``dR/df K_f 2R/c`` (about 0.4 range cells in the middle of a
    Chapman trace and a cell or more near the cusp).  Every input is onboard:
    the slope from the trace's own samples, the rate from the spectrum, the
    range the sample itself.
    """
    vals = (slope_m_per_hz, k_f_hz_per_s, range_m)
    if not all(np.isfinite(v) for v in vals) or k_f_hz_per_s <= 0.0 or range_m <= 0.0:
        return 0.0
    return float(slope_m_per_hz) * float(k_f_hz_per_s) * 2.0 * float(range_m) / C_LIGHT


#: How far an edge moves towards the near end of a linearly smeared echo, as a
#: fraction of the range it moves over the block, against that range in range
#: cells; Hann window, zero-padded by 8 (the tests' ``_column`` echo).  The
#: window weights the ends of the block down, so the edge never reaches the
#: near end (half the move): at 15 dB it tends to about 0.36, at 3 dB to about 0.2.
EDGE_SMEAR_FRACTION: dict[str, tuple[tuple[float, ...], tuple[float, ...]]] = {
    "leading_edge": ((0.0, 0.5, 1.0, 2.0, 4.0, 6.0, 10.0, 20.0, 1.0e3),
                     (0.0, 0.0, 0.083, 0.125, 0.208, 0.25, 0.283, 0.312, 0.36)),
    "half_power": ((0.0, 1.0, 2.0, 4.0, 6.0, 10.0, 20.0, 1.0e3),
                   (0.0, 0.0, 0.042, 0.062, 0.097, 0.133, 0.158, 0.2)),
}


def smear_correction_m(slope_m_per_hz: float, k_f_hz_per_s: float, dwell_s: float,
                       rate_hz_per_s2: float = 0.0, *, cell_m: float, policy: str = "leading_edge",
                       window: str = "hann", cap_m: float = 10.0e3) -> float:
    """How far short an edge reads for the smear the rate search left in, metres (>= 0).

    The group range moves by ``dR/df`` times the swept band ``K_f T`` over the
    block.  The rate search de-chirps at a beat rate ``gamma``, which takes out
    ``dR/df = gamma c / (2 K_f^2)``; what is left smears the echo about its
    step-centre range, and the edge moves towards the near end by the fraction
    :data:`EDGE_SMEAR_FRACTION` of that move.  Every input is onboard: the
    slope from the trace's own samples, the rate and the dwell from the
    spectrum.  Zero for a window other than Hann (no table) and for the
    ``peak`` and ``centroid`` policies, which a linear smear does not move.
    """
    vals = (slope_m_per_hz, k_f_hz_per_s, dwell_s, rate_hz_per_s2, cell_m)
    if (policy not in EDGE_SMEAR_FRACTION or str(window).lower() != "hann" or not all(np.isfinite(v) for v in vals)
            or k_f_hz_per_s <= 0.0 or dwell_s <= 0.0 or cell_m <= 0.0):
        return 0.0
    taken = float(rate_hz_per_s2) * C_LIGHT / (2.0 * float(k_f_hz_per_s) ** 2)
    moved = abs(float(slope_m_per_hz) - taken) * float(k_f_hz_per_s) * float(dwell_s)
    xs, fr = EDGE_SMEAR_FRACTION[policy]
    return float(min(float(np.interp(moved / float(cell_m), xs, fr)) * moved, cap_m))


def check_start(pri: dict[str, Any], freq_hz: np.ndarray, range_o_m: np.ndarray,
                s: TrackerSettings) -> dict[str, Any]:
    """The onboard start checked against the trace (``f0_check``); a new priors dict.

    No echo returns below the local plasma frequency, so the lowest O sample
    and the trace floor are upper bounds on f_N.  Two rules:

    * a start at or above the lowest O sample (which the inversion would refuse,
      falling back to that sample, 0.65 steps high in the median on the
      development sample) becomes the lowest O sample less ``f0_offset_steps``
      of its step;
    * a start from a single resonance or the near-range trace start that lies
      more than ``f0_check_steps`` steps below the upper bound (the lower of
      the trace floor and the lowest O sample) is refused and replaced the same
      way, or by the trace floor when there is one.  A resonance pair, a lone
      line read as the upper hybrid (``resonance_uh``, :func:`uh_reading`) and the
      trace floor itself are not refused for being low: on the development
      sample they were right at up to 39 steps below the lowest O sample, where
      the O trace starts late.

    The thresholds were chosen on the WP4 P6 development sample (``wp6_baseline``,
    860 runs; 2026-12-03) and are measured by the study ``wp6_f0_threshold``
    (``data/reference/trk_f0_threshold``): 0.65 steps is the median by which the
    lowest O sample lies above the true plasma frequency where the inversion fell
    back on it (136 runs, 0.647).  The single resonances and trace starts that were
    right lay up to 9.62 steps below the lowest O sample and the two gross errors
    (-64 and -157 steps) 17.83 and 19.95 steps below it; any threshold from 9.7 to
    17.8 steps refuses the two and keeps every good one, and 12 is inside.

    The start the search used stays in ``f_n_unchecked_hz`` and its method in
    ``f_n_unchecked_method``.
    """
    out = dict(pri)
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_o_m, dtype=float)
    ok = np.flatnonzero(np.isfinite(r) & np.isfinite(f))
    out["f0_check"] = "kept"
    if ok.size == 0:
        return out
    half = step_halfwidths(f)
    j = int(ok[np.argmin(f[ok])])
    f_lo, step = float(f[j]), float(2.0 * half[j])
    f_n = float(pri.get("f_n_hz", float("nan")) if pri.get("f_n_hz") is not None else float("nan"))
    method = pri.get("f_n_method")
    floor = float(pri.get("trace_floor_hz", float("nan")) or float("nan"))
    bound = f_lo
    if np.isfinite(floor):
        k = int(np.argmin(np.abs(f - floor)))
        bound = min(bound, float(floor + half[k]))
    replace_with = None
    supported = False
    if s.start_support and np.isfinite(f_n) and f_n >= f_lo and np.isfinite(floor) and floor > f_lo \
            and method in (("resonance", "resonance_pair", "trace_floor") if s.start_support_floor else ("resonance", "resonance_pair")):
        # the columns between the lowest O sample and the floor, and between the floor and the start
        below_floor = int(np.count_nonzero((f > f_lo) & (f <= floor + half[int(np.argmin(np.abs(f - floor)))])))
        above_floor = int(np.count_nonzero((f > floor) & (f <= f_n)))
        supported = below_floor > s.start_support_columns and above_floor <= 2
    if supported:
        out["start_support_lowest_o_hz"] = f_lo
        out["f0_check"] = "kept_floor_supported"
        return out
    if s.start_agree and np.isfinite(f_n) and f_n >= f_lo and np.isfinite(floor) and floor > f_lo \
            and method in ("resonance", "resonance_pair", "resonance_uh"):
        k = int(np.argmin(np.abs(f - floor)))
        below_floor = int(np.count_nonzero((f > f_lo) & (f <= floor + half[k])))
        above_floor = int(np.count_nonzero((f > floor) & (f <= f_n)))
        under_floor = int(np.count_nonzero((f > f_n) & (f <= floor)))
        if below_floor > s.start_agree_columns and above_floor <= 2 and under_floor <= 2:
            out["start_support_lowest_o_hz"] = f_lo
            out["f0_check"] = "kept_floor_agreed"
            return out
    if not np.isfinite(f_n) or f_n >= f_lo:
        replace_with, why = f_lo - s.f0_offset_steps * step, "above_lowest_o"
    elif method in ("resonance", "trace_start") and (bound - f_n) / step > s.f0_check_steps:
        if np.isfinite(floor) and floor < f_lo:
            replace_with, why = floor, "far_below_floor"
        else:
            replace_with, why = f_lo - s.f0_offset_steps * step, "far_below_lowest_o"
    if replace_with is None:
        return out
    out.update({"f_n_unchecked_hz": f_n, "f_n_unchecked_method": method, "f_n_hz": float(replace_with),
                "f_n_method": "trace_floor" if why == "far_below_floor" else "lowest_o_offset", "f0_check": why})
    f_h = float(pri.get("f_h_hz", float("nan")))
    if np.isfinite(f_h):
        out["f_x_hz"] = float(0.5 * f_h + math.sqrt(0.25 * f_h**2 + float(replace_with) ** 2))
    return out


def _refine(sp: Any, cfar: Any, r_dp: float, s: TrackerSettings, span_rate: float | None,
            exclude: tuple[float, float] | None = None) -> dict[str, Any]:
    """Leading edge of the detector run at the path range, or a track-only sample."""
    rng = np.asarray(sp.range_m, dtype=float)
    pw = np.asarray(sp.power_db, dtype=float)[0]
    floor = float(cfar.noise_floor_db)
    cell = float(sp.range_resolution_m)
    lo, hi = r_dp - s.edge_window_m, r_dp + s.grid_m + s.edge_window_m
    q = 0
    chosen = None
    for a, b in _runs(np.asarray(cfar.mask, dtype=bool)):
        if b - a < 2:
            continue
        if rng[b - 1] >= lo and rng[a] <= hi:
            if exclude is not None and exclude[0] <= rng[a] <= exclude[1]:
                continue
            chosen = (a, b)
            break
    if chosen is not None:
        a, b = chosen
        # the peak nearest the path range within the run, not the run's maximum:
        # a run can hold the other mode's echo and the spread between them
        near = np.flatnonzero((rng[a:b] >= lo) & (rng[a:b] <= hi)) + a
        k = int(near[np.argmax(pw[near])]) if near.size else a + int(np.argmax(pw[a:b]))
        # If the run is held below threshold from a nearer echo (the other
        # mode's, or the spread trailing it), the edge is just after the valley
        # in front of this echo's peak, when there is a real one (6 dB).
        valley = int(a + np.argmin(pw[a:k + 1]))
        start = a
        if valley > a and pw[k] - pw[valley] >= 6.0:
            start = valley + 1
            q |= Q_BLENDED
        # The leading edge is the first cell from there that is within
        # edge_drop_db of this echo's peak: for an echo under about 25 dB SNR
        # that is the detector's first cell, as before; spread trailing a nearer
        # echo, 17 dB down, no longer extends it.  The other policies: echo_range_m.
        edge = echo_range_m(rng, pw, start, k, b, s.edge_policy, edge_drop_db=s.edge_drop_db,
                            centroid_db=s.centroid_db)
        snr = float(pw[k] - floor)
        n_cells = (rng[b - 1] - rng[a]) / max(cell, 1.0) + 1.0
        if n_cells > s.spread_cells:
            q |= Q_SPREAD
    else:
        win = (rng >= lo) & (rng <= hi)
        if not np.any(win):
            return {"range_m": float(r_dp), "snr_db": float("nan"), "q": Q_TRACK_ONLY, "cell_m": cell, "bin": -1}
        idx = np.flatnonzero(win)
        k = int(idx[np.argmax(pw[idx])])
        half = pw[k] - 6.0
        a = k
        while a - 1 >= idx[0] and pw[a - 1] > half:
            a -= 1
        edge = (float(rng[a]) if s.edge_policy == "leading_edge"
                else echo_range_m(rng, pw, a, k, int(idx[-1]) + 1, s.edge_policy, centroid_db=s.centroid_db))
        snr = float(pw[k] - floor)
        q |= Q_TRACK_ONLY
    rate = getattr(sp, "rate_hz_per_s2", None)
    if rate is not None and span_rate is not None and np.size(rate) == rng.size:
        if abs(float(np.asarray(rate)[k])) >= span_rate * (1.0 - 1e-9):
            q |= Q_OVER_SPAN
    return {"range_m": edge, "snr_db": snr, "q": q, "cell_m": cell, "bin": k}


def _dispersion_corrections(spectra: Sequence[Any], freq: np.ndarray, rng: np.ndarray, bins: np.ndarray,
                            s: TrackerSettings, direction: int = 1) -> np.ndarray:
    """Per sample, :func:`echo_lag_m` plus, for an edge policy, :func:`smear_correction_m`; capped.

    The slope is the mode's own, from its neighbouring samples.  ``direction``
    is the sweep's: on a down sweep the held echo left at a higher frequency, so
    its lag has the other sign (WP5 Phase 5).
    """
    out = np.zeros(rng.shape)
    for m in range(rng.shape[1]):
        idx = np.flatnonzero(np.isfinite(rng[:, m]))
        if idx.size < 2:
            continue
        idx = idx[np.argsort(freq[idx])]
        slope = np.gradient(rng[idx, m], freq[idx])
        for i, g in zip(idx, slope, strict=True):
            k_f, t_s = dwell_of(spectra[i])
            rate = getattr(spectra[i], "rate_hz_per_s2", None)
            gam = float(np.asarray(rate)[bins[i, m]]) if rate is not None and bins[i, m] >= 0 else 0.0
            corr = direction * echo_lag_m(float(g), k_f, float(rng[i, m]))
            if s.edge_policy in EDGE_SMEAR_FRACTION:
                corr += smear_correction_m(float(g), k_f, t_s, gam, cell_m=float(spectra[i].range_resolution_m),
                                           policy=s.edge_policy, window=str(getattr(spectra[i], "window", "hann")),
                                           cap_m=s.dispersion_cap_m)
            out[i, m] = float(np.clip(corr, -s.dispersion_cap_m, s.dispersion_cap_m))
    return out


def _sigma(snr_db: float, cell_m: float) -> float:
    z = 10.0 ** (snr_db / 10.0) if np.isfinite(snr_db) else 1.0
    return float(math.sqrt((cell_m / (2.0 * math.sqrt(max(z, 1.0)))) ** 2 + cell_m**2 / 12.0))


def _separate(sp: Any, r_near: float, r_far: float, *, centres: bool = False) -> tuple[float, float] | None:
    """Two-echo least-squares fit to the column's power (after Paul 1983).

    Returns the two leading edges (half a cell before each fitted centre), or
    the centres themselves with ``centres`` (the ``peak`` and ``centroid`` policies).
    """
    rng = np.asarray(sp.range_m, dtype=float)
    p = 10.0 ** (np.asarray(sp.power_db, dtype=float)[0] / 10.0)
    cell = float(sp.range_resolution_m)
    win = (rng >= r_near - 3 * cell) & (rng <= r_far + 3 * cell)
    if np.count_nonzero(win) < 6:
        return None
    x, y = rng[win], p[win]

    def kern(c: float) -> np.ndarray:
        u = (x - c) / cell
        return np.where(np.abs(u) < 1.0, np.cos(0.5 * np.pi * u) ** 4, 0.0)

    best = None
    for c1 in np.linspace(r_near - cell, r_near + cell, 21):
        k1 = kern(c1)
        for c2 in np.linspace(r_far - cell, r_far + cell, 21):
            if c2 <= c1:
                continue
            a = np.column_stack([k1, kern(c2)])
            coef, *_ = np.linalg.lstsq(a, y, rcond=None)
            if np.any(coef <= 0):
                continue
            sse = float(np.sum((y - a @ coef) ** 2))
            if best is None or sse < best[0]:
                best = (sse, c1, c2)
    if best is None:
        return None
    half = 0.0 if centres else 0.5 * cell
    return best[1] - half, best[2] - half


# -- the tracker -----------------------------------------------------------------------------


def stop_at_loss(freq_hz: np.ndarray, range_m: np.ndarray, quality: np.ndarray, confidence: np.ndarray,
                 s: TrackerSettings) -> float:
    """The frequency from which the O trace is treated as lost; ``nan`` if it is not.

    Two signs, each judged on the samples in frequency order after the first
    three: a run of ``stop_run`` samples (or the rest of the trace, if shorter)
    whose labelling confidence is under 0.5, meaning they sit on the X trace
    the inverted O trace predicts, so the O path has moved onto X; and a tail
    of track-only samples (no cell over the detector threshold).  Samples
    from that frequency up are not inverted: the profile ends higher, which
    shows as coverage, rather than continuing on the wrong echo.
    """
    ok = np.isfinite(range_m) & ((quality & Q_REJECTED) == 0)
    idx = np.flatnonzero(ok)
    idx = idx[np.argsort(freq_hz[idx])]
    if idx.size < 4:
        return float("nan")
    low = np.asarray([np.isfinite(confidence[j]) and confidence[j] < 0.5 for j in idx])
    stop = None
    for k in range(3, idx.size):
        run = low[k: k + s.stop_run]
        if low[k] and np.all(run):
            stop = k
            break
    track_only = (quality[idx] & Q_TRACK_ONLY) != 0
    k = idx.size
    while k > 3 and track_only[k - 1]:
        k -= 1
    if k < idx.size and (stop is None or k < stop):
        stop = k
    return float(freq_hz[idx[stop]]) if stop is not None else float("nan")


def trace_end(freq_hz: np.ndarray, range_m: np.ndarray, quality: np.ndarray, s: TrackerSettings) -> float:
    """The frequency from which the O trace is treated as past penetration; ``nan`` if none.

    The first run of ``trace_end_run`` track-only samples (no cell over the
    detector threshold; a shorter run counts at the top of the trace) starting
    at or above the fraction ``trace_end_from`` of the trace's frequency span,
    after the first four samples.  A cut that would remove more than the
    fraction ``trace_end_max_cut`` of the trace is not made, and a later run is
    looked for.  Past the O penetration frequency the path has no
    O echo to follow, and samples taken there lift the cusp fit's foF2.
    Unlike :func:`stop_at_loss` it needs no unbroken tail and is applied
    before the cusp fit.
    """
    ok = np.isfinite(range_m) & ((quality & Q_REJECTED) == 0)
    idx = np.flatnonzero(ok)
    idx = idx[np.argsort(freq_hz[idx])]
    if idx.size < 5:
        return float("nan")
    f = freq_hz[idx]
    weak = (quality[idx] & Q_TRACK_ONLY) != 0
    lowest = f[0] + s.trace_end_from * (f[-1] - f[0])
    for k in range(4, idx.size):
        if f[k] >= lowest and weak[k] and np.all(weak[k: k + s.trace_end_run]) and idx.size - k <= s.trace_end_max_cut * idx.size:
            return float(f[k])
    return float("nan")


def _cusp_fit_window(freq_hz: np.ndarray, range_m: np.ndarray, *, fo_hint_hz: float | None, n_grid: int = 200) -> dict[str, Any] | None:
    """The cusp model fitted to all the given points at once (the same model and grid as :func:`_cusp_fit_once`, vectorised over foF2).

    ``at_low`` says the best foF2 is the lowest allowed (just over the highest frequency), ``at_high`` the highest.
    """
    f = np.asarray(freq_hz, dtype=float)
    r = np.asarray(range_m, dtype=float)
    fmax = float(f.max())
    lo = fmax * 1.0005
    hi = fmax * 1.25 if fo_hint_hz is None or not np.isfinite(fo_hint_hz) else max(float(fo_hint_hz) * 1.02, lo * 1.001)
    fc = np.linspace(lo, hi, n_grid)
    g = _cusp_shape(f[None, :] / fc[:, None])
    gc = g - g.mean(axis=1, keepdims=True)
    rc = r - r.mean()
    sgg = np.sum(gc**2, axis=1)
    b = np.where(sgg > 0.0, np.sum(gc * rc, axis=1) / np.maximum(sgg, 1e-300), 0.0)
    a = r.mean() - b * g.mean(axis=1)
    sse = np.sum((r[None, :] - (a[:, None] + b[:, None] * g)) ** 2, axis=1)
    sse = np.where(b > 0.0, sse, np.inf)
    k = int(np.argmin(sse))
    if not np.isfinite(sse[k]):
        return None
    return {"fo_hz": float(fc[k]), "a_m": float(a[k]), "b_m": float(b[k]), "rms_m": float(math.sqrt(sse[k] / max(f.size - 3, 1))),
            "at_low": k == 0, "at_high": k == n_grid - 1}


def cusp_end(freq_hz: np.ndarray, range_m: np.ndarray, quality: np.ndarray, s: TrackerSettings, *,
             fo_hint_hz: float | None = None) -> float:
    """The frequency from which the O trace has left the cusp curve; ``nan`` if it has not.

    Past the O penetration frequency the tracked path runs on over echoes that are not the O echo (above all the ground return, flat
    and strong near the spacecraft altitude).  The O trace rises into foF2 along the cusp curve; these samples do not lie on it.  In
    frequency order, for each candidate end ``e`` from the top, the cusp model is fitted to the samples from ``e - cusp_end_window + 1``
    to ``e`` (at least ``cusp_end_min_window`` of them).  The window fits when its rms is at most ``cusp_end_rms_m``, its critical
    frequency is at most the fraction ``cusp_end_fc_margin`` above the frequency of sample ``e`` and not at the fit's lower bound
    (a flat or falling run has no cusp), and the range rises: by at least ``cusp_end_rise_m`` from the first sample of the window to
    sample ``e``, without falling over its last three steps.  The trace is ended after the highest ``e`` (at least
    ``cusp_end_min_keep`` samples in) whose window fits; the frequency of the next sample is returned.  ``nan`` also when the
    highest sample itself fits, when no window fits (the trace is left as it is) or there are too few samples.  Applied after
    :func:`trace_end`, before the cusp fit, which then fits what is left.
    """
    ok = np.isfinite(range_m) & ((quality & Q_REJECTED) == 0)
    idx = np.flatnonzero(ok)
    idx = idx[np.argsort(freq_hz[idx])]
    n = idx.size
    if n < max(s.cusp_end_min_keep, s.cusp_end_min_window) + 1:
        return float("nan")
    f = freq_hz[idx].astype(float)
    r = range_m[idx].astype(float)
    for e in range(n - 1, s.cusp_end_min_keep - 1, -1):
        lo = max(0, e - s.cusp_end_window + 1)
        if e - lo + 1 < s.cusp_end_min_window:
            continue
        fit = _cusp_fit_window(f[lo: e + 1], r[lo: e + 1], fo_hint_hz=fo_hint_hz)
        if fit is None or fit["at_low"] or fit["rms_m"] > s.cusp_end_rms_m or fit["fo_hz"] > f[e] * (1.0 + s.cusp_end_fc_margin):
            continue
        if r[e] - r[lo] < s.cusp_end_rise_m or r[e] - r[max(e - 3, lo)] < 0.0:
            continue
        return float(f[e + 1]) if e + 1 < n else float("nan")
    return float("nan")


def peak_stop(freq_hz: np.ndarray, range_m: np.ndarray, snr_db: np.ndarray, quality: np.ndarray,
              s: TrackerSettings) -> float:
    """The frequency from which the O echo is treated as lost; ``nan`` if nothing is cut.

    Past the O penetration frequency the path has no echo to follow and its
    detector SNR falls to near the noise.  In frequency order each sample
    scores +1 if it is strong (SNR at least ``peak_stop_snr_db`` and range
    beyond ``peak_stop_near_m``, which leaves out the resonances at near-zero
    range) and ``-peak_stop_penalty`` if not.  The trace is cut after the end
    of the contiguous stretch with the largest total, so a short weak gap
    inside the trace, or a lone strong sample in the noise above it, does not
    move the cut.  Everything below that stretch is kept.  With no strong
    sample at all nothing is cut.
    """
    ok = np.isfinite(range_m) & ((quality & Q_REJECTED) == 0)
    idx = np.flatnonzero(ok)
    idx = idx[np.argsort(freq_hz[idx])]
    with np.errstate(invalid="ignore"):
        strong = (snr_db[idx] >= s.peak_stop_snr_db) & (range_m[idx] > s.peak_stop_near_m)
    best = total = 0.0
    end = None
    for k, good in enumerate(strong):
        total = max(total, 0.0) + (1.0 if good else -s.peak_stop_penalty)
        if total > best:
            best, end = total, k
    if end is None or end + 1 >= idx.size:
        return float("nan")
    return float(freq_hz[idx[end + 1]])


def longest_echo_run(freq_hz: np.ndarray, range_m: np.ndarray, snr_db: np.ndarray, quality: np.ndarray,
                     s: TrackerSettings) -> int:
    """The most O samples in a row, in frequency order, that lie on a strong echo.

    A sample counts where its SNR is at least ``no_echo_snr_db`` and its range is beyond ``no_echo_near_m``, which
    leaves out the resonances at near-zero range.  Columns without a sample are passed over, so they do not end a
    run, and a weak or near sample does.  The search returns a path through any image, echo or not; on noise the
    path picks up strong cells only singly, so a short longest run means that there is no echo under it.
    """
    ok = np.isfinite(range_m) & ((quality & Q_REJECTED) == 0)
    idx = np.flatnonzero(ok)
    idx = idx[np.argsort(freq_hz[idx])]
    with np.errstate(invalid="ignore"):
        strong = (snr_db[idx] >= s.no_echo_snr_db) & (range_m[idx] > s.no_echo_near_m)
    longest = run = 0
    for good in strong:
        run = run + 1 if good else 0
        longest = max(longest, run)
    return longest


def track_traces(spectra: Sequence[Any], cfars: Sequence[Any], *, h_sat_m: float, fld: FieldModel,
                 settings: TrackerSettings | None = None, span_rate_hz_per_s2: Sequence[float] | None = None,
                 sweep_direction: int = 1) -> TrackResult:
    """Labelled O and X traces from a stack of range spectra (module docstring)."""
    s = settings or TrackerSettings()
    n = len(spectra)
    freq = np.array([float(sp.centre_frequency_hz) for sp in spectra])
    floors = [float(c.noise_floor_db) for c in cfars]
    img = column_image(spectra, floors, s.grid_m, s.max_range_m)
    n_r = img.shape[1]
    r_grid = (np.arange(n_r) + 0.5) * s.grid_m
    streak = streak_columns(img, s.grid_m, s)
    ring = ring_columns(img, s.grid_m, s) if s.ring_zero else None
    img = _flatten_background(img, streak)
    f_h_sat = float(np.asarray(fld(np.array([h_sat_m]))[0])[0])
    pri = onboard_priors(freq, img, streak, f_h_sat, s.grid_m, s, ring=ring)
    shadowed = _shadow_suppress(img, s.grid_m, s)
    score = _llr(shadowed, s)
    half = step_halfwidths(freq)
    base = np.ones_like(img, dtype=bool)
    base[streak] = False

    # The ground echo: from the top of the band down its range rises towards foF2.
    ground_path = np.full(n, -1, dtype=int)
    ground_mask = np.zeros_like(base)
    ground_branches = []
    g_allowed = base & (r_grid[None, :] >= s.ground_min_frac_hsat * h_sat_m)
    top = freq >= np.quantile(freq, 0.75) if n else np.zeros(0, dtype=bool)
    for _ in range(2):
        st = np.where(top[:, None], 0.0, np.inf) * np.ones((1, n_r))
        p_rev, tot = viterbi_path(score[::-1], g_allowed[::-1], st[::-1], s.grid_m, s)
        p = p_rev[::-1]
        cols = np.flatnonzero(p >= 0)
        if cols.size < s.ground_min_columns or tot < s.min_track_score:
            break
        # A ground echo runs to the top of the band, mostly over the detector
        # threshold; a path that does not is not one.
        det = img[cols, p[cols]] > s.design_snr_db
        if freq[cols[-1]] < np.quantile(freq, 0.85) or np.mean(det) < 0.5:
            break
        # The branch starts where its contiguous run from the top of the band
        # starts (gaps of one column allowed, streak columns not counted); a
        # gappy tail below that is not
        # the ground echo, and would put foF2 too low.
        k = cols.size - 1
        while k > 0 and np.count_nonzero(~streak[cols[k - 1] + 1: cols[k]]) <= s.max_gap:
            k -= 1
        cols = cols[k:]
        strong = img[cols, p[cols]] > s.design_snr_db
        k = 0
        while k < cols.size and not (strong[k] and np.mean(strong[k: k + 5]) >= 0.8):
            k += 1
        cols = cols[k:]
        if cols.size < s.ground_min_columns:
            break
        ground_branches.append({"f_start_hz": float(freq[cols[0]]), "n": int(cols.size), "score": tot,
                                "range_top_m": float(r_grid[p[cols[-1]]])})
        marg = int(round(s.ground_margin_m / s.grid_m))
        # fill the gaps and mask at and beyond the echo in every column of the run
        span_cols = np.arange(cols[0], n)
        r_fill = np.interp(span_cols, cols, p[cols].astype(float))
        for i, rf in zip(span_cols, r_fill, strict=True):
            lo = max(int(round(rf)) - marg, 0)
            g_allowed[i, lo: int(round(rf)) + marg + 1] = False
            ground_mask[i, lo:] = True
            if ground_path[i] < 0 or rf < ground_path[i]:
                ground_path[i] = int(round(rf))
    gcols = np.flatnonzero(ground_path >= 0)
    fo_ground = float(min(b["f_start_hz"] for b in ground_branches)) if ground_branches else float("nan")
    allowed = base & ~ground_mask

    f_n, f_x = pri["f_n_hz"], pri["f_x_hz"]
    if not np.isfinite(f_n):
        f_n = float(freq[0]) if n else float("nan")
        f_x = float(0.5 * f_h_sat + math.sqrt(0.25 * f_h_sat**2 + f_n**2)) if np.isfinite(f_n) else f_n
    near_start = r_grid <= s.start_max_m

    def start_cost(f0: float, far: bool = False, lo_hz: float | None = None) -> np.ndarray:
        # ``far``: a far-range start in the first columns above the prior costs
        # ``far_start_cost`` (the O trace under a shallow gradient; X starts
        # near range).  ``lo_hz``: the lowest column a path may start in.
        out = np.full((n, n_r), np.inf)
        ok_col = freq >= (f0 if lo_hz is None else lo_hz) - 1.5 * half
        early = (freq >= f0 - 1.5 * half) & (freq <= f0 * (1.0 + 0.05 * s.start_steps) + half)
        out[ok_col] = s.late_start_cost
        if far:
            out[early] = min(s.far_start_cost, s.late_start_cost)
        out[np.ix_(early, near_start)] = 0.0
        return out

    # Above its penetration frequency a mode has no trace: the ground echo
    # branches give foF2 (the lower) and fxF2 (the higher) when they are seen.
    starts = sorted(b["f_start_hz"] for b in ground_branches)
    cap_o = starts[0] + 1.5 * float(np.max(half)) if starts else np.inf
    # fxF2 - foF2 is about half the gyrofrequency at the peak; with one branch
    # seen, the X cap is set that far above foF2 (f_H at the spacecraft is a
    # lower bound for the peak's, so 0.75 f_H leaves room).
    if len(starts) > 1:
        cap_x = starts[1] + 1.5 * float(np.max(half))
    elif starts:
        cap_x = starts[0] + 0.75 * f_h_sat + 1.5 * float(np.max(half))
    else:
        cap_x = np.inf
    # The trace floor is an upper bound on f_N (a weak start below it may have
    # been missed), so with that prior the O search is not cut off below it.
    o_lo = float(freq[0]) if pri["f_n_method"] == "trace_floor" and n else f_n
    region_o = ((freq >= o_lo - 1.5 * half) & (freq <= cap_o))[:, None] & np.ones((1, n_r), dtype=bool)
    region_x = ((freq >= f_x - 1.5 * half) & (freq <= cap_x))[:, None] & np.ones((1, n_r), dtype=bool)
    sc_o = start_cost(f_n, far=pri["f_n_method"] == "trace_floor", lo_hz=o_lo)
    sc_x = start_cost(f_x)
    sep = int(round(s.order_sep_m / s.grid_m))

    def order_mask(other: np.ndarray, nearer: bool) -> np.ndarray:
        m = np.ones((n, n_r), dtype=bool)
        if s.xo_order == "predicted":
            for i in np.flatnonzero(other >= 0):
                m[i, max(other[i] - sep, 0): other[i] + sep + 1] = False
            return m
        for i in np.flatnonzero(other >= 0):
            if nearer:
                m[i, : other[i] + sep + 1] = False
            else:
                m[i, max(other[i] - sep, 0):] = False
        return m

    def gates(pred: np.ndarray) -> np.ndarray:
        # The prediction is good to a few kilometres along the trace and lags
        # near the cusp, where the trace is steep: the gate is a floor, a
        # fraction of the range, and half the predicted change per column.
        g = np.maximum(s.x_gate_m, s.x_gate_frac * np.nan_to_num(pred))
        slope = np.full(n, 0.0)
        fin = np.isfinite(pred)
        if np.count_nonzero(fin) >= 2:
            dp = np.abs(np.gradient(np.where(fin, pred, np.interp(np.arange(n), np.flatnonzero(fin), pred[fin]))))
            slope = np.where(fin, dp, 0.0)
        return g + s.x_gate_slope * slope

    def gate_mask(pred: np.ndarray, inside: bool) -> np.ndarray:
        m = np.ones((n, n_r), dtype=bool)
        g = gates(pred)
        for i in np.flatnonzero(np.isfinite(pred)):
            near = np.abs(r_grid - pred[i]) <= g[i]
            m[i] = near if inside else ~near
        return m

    free = streak if s.streak_bridge else None      # ringing columns a path may cross
    p_x, tot_x = viterbi_path(score, allowed & region_x, sc_x, s.grid_m, s, free_cols=free)
    if s.xo_order == "predicted":
        # An X path found first, with nothing to tell it from O, may follow the O trace; O is searched first instead,
        # and the X path is then taken on the trace that O implies.
        p_x = np.full(n, -1, dtype=int)
    p_o = np.full(n, -1, dtype=int)
    tot_o = float("-inf")
    x_pred = np.full(n, np.nan)
    history = []
    for it in range(max(int(s.iterations), 1)):
        am = allowed & region_o & order_mask(p_x, nearer=True)
        if np.any(np.isfinite(x_pred)):
            # Where the X path has a point the ordering already keeps O beyond
            # it; the predicted X trace is kept out of O only where X was not
            # found.  Excluding it everywhere fed a prediction error back: a
            # prediction a few km long excluded the true O, O moved onto the
            # spread behind it, and the inversion moved the prediction further.
            no_x = np.where(p_x >= 0, np.nan, x_pred)
            am &= gate_mask(no_x, inside=False)
        caps = None
        if s.cusp_up_cap_m > s.up_cap_m:
            # The O trace rises steeply at both ends: into the cusp below foF2,
            # and, under a shallow topside gradient, just above f_N, where the
            # group retardation grows from zero within a step or two.
            prev = np.flatnonzero(p_o >= 0)
            f_top = cap_o if np.isfinite(cap_o) else (1.1 * float(freq[prev[-1]]) if prev.size else np.nan)
            steep = np.zeros(n, dtype=bool)
            if np.isfinite(f_top) and np.isfinite(f_n):
                steep |= freq >= f_top - s.cusp_band * (f_top - f_n)
            if np.isfinite(f_n):
                steep |= (freq >= o_lo - 1.5 * half) & (freq <= f_n * (1.0 + 0.1 * s.start_steps) + half)
            caps = np.where(steep, s.cusp_up_cap_m, s.up_cap_m)
        p_o, tot_o = viterbi_path(score, am, sc_o, s.grid_m, s, up_cap_cols=caps, free_cols=free)
        cols_o = np.flatnonzero(p_o >= 0)
        if cols_o.size >= 2:
            x_pred = predict_x_range_m(freq[cols_o], r_grid[p_o[cols_o]], min(f_n, float(freq[cols_o[0]]) * 0.999),
                                       h_sat_m, fld, freq)
        ax = allowed & region_x & order_mask(p_o, nearer=False)
        if np.any(np.isfinite(x_pred)):
            ax &= gate_mask(x_pred, inside=True) | ~np.isfinite(x_pred)[:, None]
        p_x_new, tot_x = viterbi_path(score, ax, sc_x, s.grid_m, s, free_cols=free)
        history.append({"iteration": it, "o_points": int(cols_o.size),
                        "x_points": int(np.count_nonzero(p_x_new >= 0)), "o_score": tot_o, "x_score": tot_x})
        if np.array_equal(p_x_new, p_x):
            p_x = p_x_new
            break
        p_x = p_x_new

    def accept(p: np.ndarray, tot: float) -> np.ndarray:
        if np.count_nonzero(p >= 0) < s.min_track_columns or not np.isfinite(tot) or tot < s.min_track_score:
            return np.full(n, -1, dtype=int)
        return p

    p_o, p_x = accept(p_o, tot_o), accept(p_x, tot_x)
    # The low end (preset ``low_start``): what a second O search with ledge falls adds, and the extension.
    # Both act on the finished paths, so the X path is unchanged and so is the O path above where they join.
    if s.ledge_down_m > 0.0 and np.any(p_o >= 0):
        ledge_ok = gate_mask(x_pred, inside=False)  # a ledge may not land on the X trace, found or predicted
        for i in np.flatnonzero(p_x >= 0):
            ledge_ok[i] &= np.abs(r_grid - r_grid[p_x[i]]) > s.x_gate_m
        p_led, _ = viterbi_path(score, am, sc_o, s.grid_m, s, up_cap_cols=caps, ledges=True, ledge_ok=ledge_ok, free_cols=free)
        p_o = merge_ledges(p_o, p_led, s.grid_m, s)
    if s.extend_low and np.any(p_o >= 0):
        # Below the search region: the same masks and order, without the onboard start.
        below = allowed & order_mask(p_x, nearer=True)
        if np.any(np.isfinite(x_pred)):
            below &= gate_mask(np.where(p_x >= 0, np.nan, x_pred), inside=False)
        p_o = extend_low(p_o, shadowed, below, s.grid_m, s)

    gap_info = None
    if s.ox_gap and np.any(p_o >= 0):
        f_first = float(freq[np.flatnonzero(p_o >= 0)[0]])
        p_o, p_x, gap_info = drop_gap_x(p_o, p_x, r_grid, freq, f_start_hz=min(f_n, 0.999 * f_first), h_sat_m=h_sat_m, fld=fld, s=s)
        if gap_info["dropped_columns"]:
            cols_o = np.flatnonzero(p_o >= 0)
            x_pred = np.full(n, np.nan)
            if cols_o.size >= 2:
                x_pred = predict_x_range_m(freq[cols_o], r_grid[p_o[cols_o]], min(f_n, float(freq[cols_o[0]]) * 0.999),
                                           h_sat_m, fld, freq)

    pair_info = None
    if s.ox_pair and np.any(p_o >= 0):
        from tss.l3_signal.ox_pair import pair_paths

        f_first = float(freq[np.flatnonzero(p_o >= 0)[0]])
        p_o, p_x, pair_info = pair_paths(
            img, r_grid, freq, p_o, p_x, h_sat_m=h_sat_m, fld=fld, f_start_hz=min(f_n, 0.999 * f_first), grid_m=s.grid_m,
            snr_db=s.design_snr_db, max_sep_m=s.ox_pair_max_sep_m, fit_abs_m=s.ox_pair_fit_abs_m,
            fit_ratio=s.ox_pair_fit_ratio, min_cols=s.ox_pair_min_cols,
            force_o_lower={"lower": True, "upper": False}.get(s.ox_pair_force), swap=s.ox_pair_swap,
            tracked_only=s.ox_pair_tracked, keep_unreached=s.ox_pair_keep)
        cols_o = np.flatnonzero(p_o >= 0)
        x_pred = np.full(n, np.nan)
        if cols_o.size >= 2:
            x_pred = predict_x_range_m(freq[cols_o], r_grid[p_o[cols_o]], min(f_n, float(freq[cols_o[0]]) * 0.999),
                                       h_sat_m, fld, freq)

    # samples
    rng_out = np.full((n, 2), np.nan)
    snr_out = np.full((n, 2), np.nan)
    sig_out = np.full((n, 2), np.nan)
    conf = np.full((n, 2), np.nan)
    qual = np.zeros((n, 2), dtype=int)
    bins = np.full((n, 2), -1, dtype=int)
    spans = list(span_rate_hz_per_s2) if span_rate_hz_per_s2 is not None else [None] * n
    for m, p in ((0, p_o), (1, p_x)):
        for i in np.flatnonzero(p >= 0):
            smp = _refine(spectra[i], cfars[i], float(r_grid[p[i]] - 0.5 * s.grid_m), s, spans[i])
            rng_out[i, m] = smp["range_m"]
            snr_out[i, m] = smp["snr_db"]
            sig_out[i, m] = _sigma(smp["snr_db"], smp["cell_m"])
            qual[i, m] = smp["q"]
            bins[i, m] = smp["bin"]
    disp = np.zeros((n, 2))
    if s.dispersion_correction:
        disp = _dispersion_corrections(spectra, freq, rng_out, bins, s,
                                       direction=1 if int(sweep_direction) >= 0 else -1)
        rng_out = rng_out + disp
    # labelling confidence from the predicted X trace
    g_all = gates(x_pred)
    for i in range(n):
        pred = x_pred[i]
        g = g_all[i]
        if np.isfinite(rng_out[i, 0]):
            if freq[i] < f_x - half[i]:
                conf[i, 0] = 1.0
            elif np.isfinite(pred):
                conf[i, 0] = float(1.0 - math.exp(-0.5 * ((rng_out[i, 0] - pred) / g) ** 2))
            else:
                conf[i, 0] = 0.75
        if np.isfinite(rng_out[i, 1]):
            if np.isfinite(pred):
                conf[i, 1] = float(math.exp(-0.5 * ((rng_out[i, 1] - pred) / g) ** 2))
            else:
                conf[i, 1] = 0.5
        for m in (0, 1):
            if np.isfinite(conf[i, m]) and conf[i, m] < 0.5:
                qual[i, m] |= Q_LOW_CONFIDENCE
    # consistency statistic
    both = np.isfinite(rng_out[:, 1]) & np.isfinite(x_pred)
    resid = rng_out[both, 1] - x_pred[both]
    consistency = {"n": int(both.sum()),
                   "median_abs_m": float(np.median(np.abs(resid))) if resid.size else float("nan"),
                   "rms_m": float(np.sqrt(np.mean(resid**2))) if resid.size else float("nan")}

    # G4: blended samples
    for i in range(n):
        if not (np.isfinite(rng_out[i, 0]) and np.isfinite(rng_out[i, 1])):
            continue
        cell = float(spectra[i].range_resolution_m)
        sep_m = rng_out[i, 0] - rng_out[i, 1]
        if s.xo_order == "predicted":
            sep_m = abs(sep_m)          # X may be the farther trace: a negative separation is not a blend
        if sep_m >= s.blend_cells * cell:
            continue
        qual[i, 0] |= Q_BLENDED
        qual[i, 1] |= Q_BLENDED
        if s.blend_policy == "reject":
            qual[i, 0] |= Q_REJECTED
        elif s.blend_policy == "inflate":
            sig_out[i, 0] = float(math.hypot(sig_out[i, 0], max(cell - max(sep_m, 0.0), 0.5 * cell)))
        else:
            fit = _separate(spectra[i], rng_out[i, 1], max(rng_out[i, 0], rng_out[i, 1] + 0.5 * cell),
                            centres=s.edge_policy in ("peak", "centroid"))
            if fit is None:
                qual[i, 0] |= Q_REJECTED
            else:
                rng_out[i, 1], rng_out[i, 0] = fit

    # cusp model on the O trace
    cusp = None
    echo_run = None
    if s.no_echo_reject:
        # judged on the path as the search made it, before any cut
        echo_run = longest_echo_run(freq, rng_out[:, 0], snr_out[:, 0], qual[:, 0], s)
        if echo_run < s.no_echo_run:
            # no echo under the O path: neither trace is reported, so nothing is fitted
            qual[np.isfinite(rng_out)] |= Q_STOPPED | Q_REJECTED
    if s.trace_end:
        f_end = trace_end(freq, rng_out[:, 0], qual[:, 0], s)
        if np.isfinite(f_end):
            beyond = np.isfinite(rng_out[:, 0]) & (freq >= f_end)
            qual[beyond, 0] |= Q_STOPPED | Q_REJECTED
    f_cusp_end = float("nan")
    if s.cusp_end:
        f_cusp_end = cusp_end(freq, rng_out[:, 0], qual[:, 0], s, fo_hint_hz=fo_ground)
        if np.isfinite(f_cusp_end):
            beyond = np.isfinite(rng_out[:, 0]) & (freq >= f_cusp_end)
            qual[beyond, 0] |= Q_STOPPED | Q_REJECTED
    if s.peak_stop:
        f_peak = peak_stop(freq, rng_out[:, 0], snr_out[:, 0], qual[:, 0], s)
        if np.isfinite(f_peak):
            beyond = np.isfinite(rng_out[:, 0]) & (freq >= f_peak)
            qual[beyond, 0] |= Q_STOPPED | Q_REJECTED
    ok_o = np.isfinite(rng_out[:, 0]) & ((qual[:, 0] & Q_REJECTED) == 0)
    if np.count_nonzero(ok_o) >= s.cusp_min_samples:
        cusp = cusp_fit(freq[ok_o], rng_out[ok_o, 0], fo_hint_hz=fo_ground)
        if cusp is not None:
            idx = np.flatnonzero(ok_o)
            idx = idx[np.argsort(freq[idx])]
            # O cannot reflect at or above foF2: points the fit left out, or
            # beyond its critical frequency, are removed.
            for j in idx:
                if freq[j] >= cusp["fo_hz"] or j in idx[idx.size - cusp["n_dropped"]:]:
                    qual[j, 0] |= Q_CUSP | Q_REJECTED
            idx = idx[: idx.size - cusp["n_dropped"]]
            top_idx = idx[-cusp["n"]:]
            model = _cusp_eval(cusp, freq[top_idx])
            tol = s.cusp_sigma_factor * np.maximum(sig_out[top_idx, 0], cusp["rms_m"])
            bad = np.abs(rng_out[top_idx, 0] - model) > tol
            over = (qual[top_idx, 0] & Q_OVER_SPAN) != 0
            for j, b, o, mv in zip(top_idx, bad, over, model, strict=True):
                if b or o:
                    qual[j, 0] |= Q_CUSP
                    if s.cusp_policy == "replace":
                        rng_out[j, 0] = float(mv)
                        sig_out[j, 0] = float(max(sig_out[j, 0], cusp["rms_m"]))

    f_stop = float("nan")
    if s.stop_at_loss:
        f_stop = stop_at_loss(freq, rng_out[:, 0], qual[:, 0], conf[:, 0], s)
        if np.isfinite(f_stop):
            beyond = np.isfinite(rng_out[:, 0]) & (freq >= f_stop)
            qual[beyond, 0] |= Q_STOPPED | Q_REJECTED

    out_rng = rng_out.copy()
    rej = (qual & Q_REJECTED) != 0
    out_rng[rej] = np.nan
    if s.f0_check:
        pri = check_start(pri, freq, out_rng[:, 0], s)
        if pri.get("f0_check") in ("kept_floor_supported", "kept_floor_agreed"):
            # the start was kept against the lowest O sample: the samples under it are not echoes of the profile, and the
            # inversion would take the lowest of them as its start (it falls back on the lowest O sample), so they go
            under = np.isfinite(out_rng[:, 0]) & (freq < float(pri["f_n_hz"]))
            qual[under, 0] |= Q_BELOW_START | Q_REJECTED
            out_rng[under, 0] = np.nan
            pri["start_support_dropped"] = int(np.count_nonzero(under))
    info = {
        "priors": pri,
        "ground": {"branches": ground_branches, "fo_from_ground_hz": fo_ground,
                   "n_columns": int(gcols.size)},
        "x_consistency": consistency,
        "x_pred_km": [round(float(v) / 1e3, 1) if np.isfinite(v) else None for v in x_pred],
        "iterations": history,
        "cusp": cusp,
        "stop_hz": f_stop,
        **({"cusp_end_hz": f_cusp_end} if s.cusp_end else {}),
        "n_o": int(np.count_nonzero(np.isfinite(out_rng[:, 0]))),
        "n_x": int(np.count_nonzero(np.isfinite(out_rng[:, 1]))),
        "settings": settings_record(s),
    }
    if echo_run is not None:
        info["echo_run"] = echo_run
        info["no_echo"] = bool(echo_run < s.no_echo_run)
    if gap_info is not None:
        info["ox_gap"] = gap_info
    if pair_info is not None:
        info["ox_pair"] = pair_info
        # two echoes in the ionogram and no profile decides which is O: flag it, the O trace may be the X trace
        info["ox_ambiguous"] = bool(pair_info["decision"] == "kept_undecided")
    info["sample_bin"] = bins.tolist()
    if s.dispersion_correction:
        info["dispersion_m"] = [[round(float(v), 1) for v in row] for row in disp]
    return TrackResult(freq_hz=freq, range_m=out_rng, snr_db=snr_out, sigma_m=sig_out, confidence=conf,
                       quality=qual, info=info)


def settings_from(**kw: Any) -> TrackerSettings:
    """TrackerSettings with unknown keys refused.

    Built through the constructor, so that a preset resolves the fields that depend on it (``rise_relaxed`` is on
    only with ``current``).  ``replace`` on a default instance carried the resolved default over and a preset could
    not turn it off (code review B-M01).
    """
    unknown = sorted(set(kw) - set(TrackerSettings.__dataclass_fields__))
    if unknown:
        raise TypeError(f"unknown tracker setting(s): {', '.join(unknown)}")
    return TrackerSettings(**kw)
