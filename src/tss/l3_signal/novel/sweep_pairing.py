"""Layer: L3
WP: WP5
Claims: C3
Status: implemented
Requirements: INS-09

The INS-09 bias check: one up sweep and one down sweep, half-sum and half-difference.

This is not the principal contribution.  Claim C3 is that spacecraft motion
separates plasma drift from platform motion, by the three routes of Proposal
Rev E and TV Chapter 8; up and down pairing is textbook triangular FM-CW and
Poole (1985) already separated range from velocity on one antenna.  It is kept as
the ionogram-mode bias check of INS-09 (TV section 5.4 and ``tab:c3methods``;
WP5 decision D1, 2026-11-14).  The correction L3 applies without a second sweep
is in :mod:`tss.l3_signal.ionogram` (``ionogram_doppler``).

The arithmetic
--------------
On a sweep of direction ``d`` (+1 up, -1 down) a reflector closing on the
platform reads at (:mod:`tss.l1_propagation.doppler`)

    R_app(d) = R + d dd,     dd = mu_sat Rdot f / K_f,     Rdot = -v_close

so for one up sweep and one down sweep

    R  = (R_up + R_down) / 2
    dd = (R_up - R_down) / 2       and     Rdot = dd K_f / (mu_sat f)

``K_f`` is the rate of the step that sounds ``f``, the same in both directions,
and the ranges cancel exactly only while ``Rdot``, ``f`` and ``K_f`` are the same
for the two visits.

What is left
------------
* **The velocity changes between the visits.**  A frequency is visited early in
  one sweep and late in the other.  For an up sweep followed by a down sweep the
  visits are between zero (top of the band, where the sweeps meet) and two sweep
  periods (bottom) apart: :func:`visit_separation_s`.  With a line-of-sight
  acceleration ``a`` the half-sum keeps ``mu_sat (a dt / 2) f / K_f``
  (:func:`tss.l1_propagation.doppler.residual_bias_second_order_m`), reported as
  ``residual_m``.  The acceleration is an input, from the ephemeris; a layer that
  accelerates is not known to the instrument.
* **The range changes between the visits.**  The layer evolves and the
  spacecraft moves several kilometres along track.  The half-sum is then the
  mean of two ranges.  It is not modelled here.
* **The velocity returned is a sum.**  A vertical plasma drift, a tilt seen from
  a moving platform and a radial platform motion enter one line of sight alike.

Association
-----------
The two traces are matched column by column (the same sounding frequency) and
mode by mode.  A pair whose half-difference is larger than the bias of 1 km/s of
closing speed plus two range cells is taken to be two different echoes and left
unpaired.  1 km/s is the unambiguous velocity of the Doppler-mode part of INS-09.

``flagged`` marks the columns where the measured bias ``|dd|`` is more than one
cell of one dwell, which is what says that a single sweep read there does not
meet INS-09 without the pairing.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from tss import sweep_law
from tss.constants import C_LIGHT as _C_LIGHT
from tss.interfaces import Ionogram, SweepSchedule

__all__ = [
    "SweepPair",
    "pair_sweeps",
    "unbiased_range_m",
    "range_rate_from_pair_mps",
    "associate_traces",
    "residual_bias_cells",
    "visit_separation_s",
]

#: Closing speed beyond which a half-difference is read as two different echoes, m/s.
_MAX_CLOSING_MPS = 1000.0
_GATE_CELLS = 2.0


@dataclass(frozen=True)
class SweepPair:
    """One up sweep and one down sweep, associated frequency by frequency.

    Columns are those of the up sweep.  Arrays by column and mode are NaN where
    the two sweeps hold no echo that can be the same one.
    """

    freq_hz: np.ndarray
    modes: tuple[str, ...]
    range_up_m: np.ndarray            # (n_freq, n_modes)
    range_down_m: np.ndarray          # (n_freq, n_modes), in the up sweep's columns
    range_m: np.ndarray               # the half-sum
    half_difference_m: np.ndarray     # (up - down) / 2, the bias of the up sweep
    range_rate_mps: np.ndarray        # positive opening
    separation_s: np.ndarray          # (n_freq,), between the two visits
    residual_m: np.ndarray            # second-order bias left in the half-sum, (n_freq, n_modes)
    cell_m: np.ndarray                # (n_freq,), the range cell of one dwell
    flagged: np.ndarray               # |half_difference_m| > one cell


def _rate_hz_per_s(sweep: SweepSchedule, freq_hz: np.ndarray) -> np.ndarray:
    if sweep_law.is_stepped(sweep):
        return np.abs(np.asarray(
            sweep_law.rate_hz_per_s(sweep, sweep_law.time_at_frequency_s(sweep, freq_hz)), dtype=float))
    return np.full(np.shape(freq_hz), abs(float(sweep.k_f_hz_per_s)))


def _time_in_sweep_s(sweep: SweepSchedule, freq_hz: np.ndarray) -> np.ndarray:
    if sweep_law.is_stepped(sweep):
        return np.asarray(sweep_law.time_at_frequency_s(sweep, freq_hz), dtype=float)
    start = sweep.f_start_hz if int(sweep.direction) >= 0 else sweep.f_stop_hz
    return np.abs(np.asarray(freq_hz, dtype=float) - float(start)) / abs(float(sweep.k_f_hz_per_s))


def visit_separation_s(
    freq_hz: np.ndarray,
    sweep_up: SweepSchedule,
    sweep_down: SweepSchedule,
    *,
    t_down_s: float | None = None,
) -> np.ndarray:
    """Time between the up and the down visit of each frequency, s.

    ``t_down_s`` is the start of the down sweep after the start of the up sweep,
    one up-sweep period by default.
    """
    f = np.asarray(freq_hz, dtype=float)
    start = float(sweep_up.sweep_period_s) if t_down_s is None else float(t_down_s)
    return np.abs(start + _time_in_sweep_s(sweep_down, f) - _time_in_sweep_s(sweep_up, f))


def _columns(ionogram: Ionogram) -> np.ndarray:
    r = np.asarray(ionogram.virtual_range_m, dtype=float)
    return r[:, None] if r.ndim == 1 else r


def associate_traces(up: Ionogram, down: Ionogram, *, max_offset_m: np.ndarray | float | None = None) -> np.ndarray:
    """For each column and mode of ``up``, the column of ``down`` holding the same echo, or -1.

    Returns an integer array of shape ``(n_freq, n_modes)``.  The same echo is the
    same frequency and the same mode name, both traced, and, with ``max_offset_m``
    (a number or one per column of ``up``), a half-difference no larger than it.
    """
    f_up, f_down = np.asarray(up.freq_hz, dtype=float), np.asarray(down.freq_hz, dtype=float)
    r_up, r_down = _columns(up), _columns(down)
    modes_down = [str(m) for m in down.modes]
    gate = None if max_offset_m is None else np.broadcast_to(np.asarray(max_offset_m, dtype=float), f_up.shape)
    out = np.full(r_up.shape, -1, dtype=int)
    for i, f in enumerate(f_up):
        here = np.flatnonzero(np.isclose(f_down, f, rtol=1.0e-6, atol=1.0))
        if here.size == 0:
            continue
        j = int(here[0])
        for m, mode in enumerate(str(x) for x in up.modes):
            if mode not in modes_down:
                continue
            a, b = r_up[i, m], r_down[j, modes_down.index(mode)]
            if not (np.isfinite(a) and np.isfinite(b)):
                continue
            if gate is not None and abs(a - b) / 2.0 > gate[i]:
                continue
            out[i, m] = j
    return out


def unbiased_range_m(range_up_m: np.ndarray, range_down_m: np.ndarray) -> np.ndarray:
    """``(R_up + R_down) / 2``, for ranges already associated."""
    return (np.asarray(range_up_m, dtype=float) + np.asarray(range_down_m, dtype=float)) / 2.0


def range_rate_from_pair_mps(
    range_up_m: np.ndarray,
    range_down_m: np.ndarray,
    freq_hz: np.ndarray,
    k_f_hz_per_s: np.ndarray | float,
    *,
    mu_sat: float = 1.0,
) -> np.ndarray:
    """``Rdot = (R_up - R_down) K_f / (2 mu_sat f)``, positive opening.

    The closing speed is its negative.  It is the sum of the platform's radial
    motion and the reflector's; one line of sight does not separate them.
    """
    half = (np.asarray(range_up_m, dtype=float) - np.asarray(range_down_m, dtype=float)) / 2.0
    return half * np.abs(np.asarray(k_f_hz_per_s, dtype=float)) / (float(mu_sat) * np.asarray(freq_hz, dtype=float))


def residual_bias_cells(pair: SweepPair, range_resolution_m: np.ndarray | float) -> np.ndarray:
    """``|residual_m|`` in range cells, by column and mode."""
    res = np.asarray(range_resolution_m, dtype=float)
    if res.ndim == 1:
        res = res[:, None]
    return np.abs(pair.residual_m) / res


def _cell_m(ionogram: Ionogram, sweep: SweepSchedule, k: np.ndarray) -> np.ndarray:
    given = (ionogram.flags or {}).get("residual_range_bias_cell_m")
    if given is not None and len(given) == k.size:
        return np.asarray(given, dtype=float)
    if sweep_law.is_stepped(sweep):
        return _C_LIGHT / (2.0 * k * float(sweep.step_dwell_s))
    res = (ionogram.flags or {}).get("range_resolution_m")
    if not res:
        raise ValueError("a uniform sweep needs the ionogram's range_resolution_m to know its cell")
    return np.full(k.shape, float(res))


def pair_sweeps(
    up: Ionogram,
    down: Ionogram,
    *,
    sweep_up: SweepSchedule,
    sweep_down: SweepSchedule,
    t_down_s: float | None = None,
    acceleration_mps2: float = 0.0,
    mu_sat: float = 1.0,
    max_offset_m: np.ndarray | float | None = None,
) -> SweepPair:
    """Separate range from Doppler with one up and one down sweep.  Inputs are not modified.

    ``t_down_s`` is the start of the down sweep after the start of the up sweep
    (one up-sweep period by default).  ``acceleration_mps2`` is the rate of
    change of the closing speed, from the ephemeris, and sets ``residual_m``.
    ``max_offset_m`` overrides the association gate of the module docstring.
    """
    if int(sweep_up.direction) < 0 or int(sweep_down.direction) >= 0:
        raise ValueError("pair_sweeps needs one up sweep and one down sweep, in that order")
    f = np.asarray(up.freq_hz, dtype=float)
    k = _rate_hz_per_s(sweep_up, f)
    cell = _cell_m(up, sweep_up, k)
    if max_offset_m is None:
        max_offset_m = float(mu_sat) * _MAX_CLOSING_MPS * f / k + _GATE_CELLS * cell
    match = associate_traces(up, down, max_offset_m=max_offset_m)
    modes = tuple(str(m) for m in up.modes)
    modes_down = [str(m) for m in down.modes]
    r_up, r_down_all = _columns(up), _columns(down)
    r_down = np.full(r_up.shape, np.nan)
    for i, m in zip(*np.nonzero(match >= 0), strict=True):
        r_down[i, m] = r_down_all[match[i, m], modes_down.index(modes[m])]
    paired_up = np.where(match >= 0, r_up, np.nan)
    half = (paired_up - r_down) / 2.0
    separation = visit_separation_s(f, sweep_up, sweep_down, t_down_s=t_down_s)
    residual = float(mu_sat) * (float(acceleration_mps2) * separation / 2.0) * f / k
    return SweepPair(
        freq_hz=f.copy(),
        modes=modes,
        range_up_m=paired_up,
        range_down_m=r_down,
        range_m=unbiased_range_m(paired_up, r_down),
        half_difference_m=half,
        range_rate_mps=range_rate_from_pair_mps(paired_up, r_down, f[:, None], k[:, None], mu_sat=mu_sat),
        separation_s=separation,
        residual_m=np.where(match >= 0, residual[:, None], np.nan),
        cell_m=cell,
        flagged=np.abs(half) > cell[:, None],
    )
