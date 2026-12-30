"""Layer: L3
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-05, SCI-07

The WP4 trace tracker on a digitised ISIS-2 ionogram (the scaled-F2 test, Stage B).

The tracker of :mod:`tss.l3_signal.tracker` was written for the FMCW sounder: it reads a stack of range spectra
(one per sounding frequency, with a CFAR report) and refines each sample from its spectrum, corrects it for the
dispersion of the swept echo, and searches a chirp rate per detection.  An ISIS-2 ionogram is a different thing: a
pulse sounder's (scan line, range bin) image of 8-bit amplitudes in 15 km cells at geometrically spaced
frequencies.  What is the same is the middle of the tracker: the column image, the resonance and carrier mask, the
onboard priors (f_N from the resonances or the trace floor), the track-before-detect Viterbi search, the O and X
labelling by self-consistency through the magnetoionic forward model, and the cusp fit.  Those are used as they are.

WHAT IS ADAPTED, AND WHAT IS SWITCHED OFF
-----------------------------------------
* Each scan line is made into a ``ColumnSpectrum`` and a ``ColumnDetector`` (the objects the tracker reads).  The
  amplitude counts are turned into decibels over the column's noise floor with a scale **per column**:
  decibels per count, chosen so that the robust spread of the noise (the lower half of the column, scaled by
  1.4826 times the median absolute deviation, not below a quarter of the median over the columns) is 5.57 dB, the
  standard deviation of ten times the log of an exponential variable, which is what the tracker's score assumes
  of noise.  A column with interference thereby has its excess spread read as noise.  The floor is the column's median plus 1.6 dB (the median of an
  exponential variable is 1.6 dB under its mean).  Both are assumptions of this adapter: the transfer curve of
  the film digitisation is not known.  The range cells that are hot in every column (the transmitter pulse at the
  near end, a timing stripe) are taken out by subtracting each range cell's median over the columns.
* The detector report is every cell more than ``detect_db`` (10 dB, the tracker's design SNR) over the floor.
* Switched off: the dispersion and smear corrections (``dispersion_correction=False``; they model the lag of a
  swept echo, and a pulse has none) and the rate search (no ``rate_hz_per_s2``, so no over-span flag).  Left on:
  the start check (``f0_check``).  Also off: ``trace_end``, the tracker's default cut of the O trace before the cusp
  fit.  It was chosen on simulated FMCW scenes, and on the synthetic ionogram of the O and X order test it removes
  correct O trace.
* Retuned to the cell: ``grid_m`` is 15 km (the cell), ``max_range_m`` covers the image, and the settings that are
  distances of a few kilometres (the fall allowed per column, the O-over-X ordering margin, the X gate, the echo
  window) are one cell.  The rest of the tracker's settings are its defaults.  :data:`ISIS_SETTINGS` is the list.

The tracker's output is a trace of apparent range, as it is for the FMCW sounder, and goes to the same L4 inversion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

import numpy as np

__all__ = ["ISIS_SETTINGS", "ColumnDetector", "ColumnSpectrum", "columns_from_ionogram", "track_ionogram"]

CELL_M = 15.0e3
F_MIN_MHZ = 0.5
"""The lowest frequency given to the tracker: below it ISIS-2 scan lines are the receiver's noise and the ringing of the
lowest plasma resonances, and no pass in the sample has a plasma frequency at the satellite under it."""
DETECT_DB = 10.0
NOISE_SIGMA_DB = 10.0 * math.log10(math.e) * math.pi / math.sqrt(6.0)
"""Standard deviation of ten times the log10 of a unit exponential variable, 5.57 dB."""
MEDIAN_TO_MEAN_DB = -10.0 * math.log10(math.log(2.0))
"""The mean of an exponential variable is this many dB over its median (1.6 dB)."""

#: The tracker settings this adapter changes from the defaults (everything else is the tracker's own).
ISIS_SETTINGS: dict[str, Any] = {
    "grid_m": CELL_M,
    "max_range_m": 3.4e6,
    "down_tol_m": CELL_M,
    "order_sep_m": CELL_M,
    "x_gate_m": CELL_M,
    "edge_window_m": CELL_M,
    "dispersion_correction": False,
    "trace_end": False,
    # the start support of 27 December 2026 was designed and tested on simulated scenes only (no ISIS data); the real-data
    # results keep the earlier start check
    "start_support": False,
    # the start rules of 29 December 2026 are the same: designed and tested on simulated scenes only
    "ring_zero": False,
    "start_agree": False,
    "start_support_floor": True,
    "ox_gap": False,
}


@dataclass(frozen=True)
class ColumnSpectrum:
    """What the tracker reads of one column: its frequency, its range bins and its power in decibels (1, n)."""

    centre_frequency_hz: float
    range_m: np.ndarray
    power_db: np.ndarray
    range_resolution_m: float = CELL_M


@dataclass(frozen=True)
class ColumnDetector:
    noise_floor_db: float
    mask: np.ndarray


def columns_from_ionogram(ion: Any, *, detect_db: float = DETECT_DB, f_min_mhz: float = F_MIN_MHZ
                          ) -> tuple[list[ColumnSpectrum], list[ColumnDetector], dict[str, float]]:
    """The swept scan lines of an :class:`~tss.data.isis_os2.Os2Ionogram` from ``f_min_mhz`` up as tracker columns,
    and the scale used."""
    a = np.asarray(ion.amplitude[ion.swept], dtype=float)
    freq_hz = np.asarray(ion.freq_mhz[ion.swept], dtype=float) * 1e6
    keep = freq_hz >= f_min_mhz * 1e6
    a, freq_hz = a[keep], freq_hz[keep]
    rng_m = np.asarray(ion.range_km, dtype=float) * 1e3
    # the cells hot in every column (the pulse, a timing stripe) are the receiver's, not an echo's
    a = a - (np.median(a, axis=0) - np.median(a))[None, :]
    med = np.median(a, axis=1)
    low = np.array([np.median(np.abs(row[row <= m] - m)) for row, m in zip(a, med, strict=True)]) * 1.4826
    floor_counts = max(float(np.median(low[low > 0.0])) if np.any(low > 0.0) else 1.0, 1.0)
    sigma_counts = np.maximum(low, 0.25 * floor_counts)
    spectra, cfars = [], []
    for i in range(a.shape[0]):
        db_per_count = NOISE_SIGMA_DB / sigma_counts[i]
        p = a[i] * db_per_count
        floor = med[i] * db_per_count + MEDIAN_TO_MEAN_DB
        spectra.append(ColumnSpectrum(float(freq_hz[i]), rng_m, p[None, :]))
        cfars.append(ColumnDetector(float(floor), (p - floor) > detect_db))
    return spectra, cfars, {"noise_sigma_counts_median": floor_counts, "db_per_count_median": NOISE_SIGMA_DB / floor_counts}


def track_ionogram(ion: Any, field: Any, *, f_min_mhz: float = F_MIN_MHZ, **settings: Any) -> Any:
    """Track the O and X traces of an ISIS-2 ionogram: a :class:`~tss.l3_signal.tracker.TrackResult`.

    ``field`` is the callable from altitude to gyro-frequency and angle (the onboard field); the tracker settings
    are :data:`ISIS_SETTINGS` and then ``settings``.  ``result.info["adapter"]`` carries the decibel scale.
    """
    from tss.l3_signal.tracker import settings_from, track_traces

    spectra, cfars, scale = columns_from_ionogram(ion, f_min_mhz=f_min_mhz)
    s = settings_from(**{**ISIS_SETTINGS, **settings})
    res = track_traces(spectra, cfars, h_sat_m=float(ion.alt_km) * 1e3, fld=field, settings=s)
    res.info["adapter"] = {**scale, "detect_db": DETECT_DB, "f_min_mhz": f_min_mhz, "changed_settings": {**ISIS_SETTINGS, **settings}}
    return res
