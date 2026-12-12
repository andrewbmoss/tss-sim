"""Layer: L3
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-09

A second reading of the trace, used only by the depletion screen.

WHY
---
The tracker (:mod:`tss.l3_signal.tracker`) is built to give the inversion a clean trace, and it leaves many soundings
under a depletion unread.  On true echo ranges the screen of :mod:`tss.l4_retrieval.depletion` detects nearly every
crossing; on the tracker's trace about two in three (``docs/depletion.md``).  This module reads the soundings again for
the screen alone.  It changes nothing the tracker reads and nothing the inversion uses.

WHAT IT DOES
------------
1. Each sounding's candidates: the local peaks of its range spectrum at least 10 dB above the column's median
   (:func:`column_candidates`).
2. Each candidate is scored by a small network on local clues: its strength, the detector's decision, where it lies
   among the other strong returns (the X echo lies nearer than the O echo), and how far it is from the tracker's two
   traces and their interpolation (:func:`column_features`).
3. A path through the soundings takes one candidate or none from each, preferring continuity but with no limit on the
   size of a step, since a depletion makes steps (:func:`best_path`).

The network's weights, the path's settings and the signature thresholds used on this reading are in
``config/depletion/reader.json``, written by ``scripts/fit_depletion_reader.py`` from the chain's own synthetic cases.
So the reader is **empirical**: it knows the echoes this simulator makes, and it has not been tried on recorded
ionograms.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np

__all__ = [
    "FEATURES",
    "Candidate",
    "best_path",
    "column_candidates",
    "column_features",
    "load_model",
    "read_trace",
    "second_reading",
]

MIN_DB = 10.0
"""A candidate stands at least this far above the median of its column, dB."""
MIN_RANGE_M, MAX_RANGE_M = 1.0e4, 1.05e6
SEPARATION_M = 5.0e3
MAX_CANDIDATES = 24
STRONG_DB = 10.0
"""A return within this of the column's best is "strong"."""

FEATURES = (
    "bias", "snr", "below_top", "cfar", "width", "farthest_strong", "n_farther", "n_nearer", "has_tracker",
    "near_tracker", "near_tracker_x", "near_predicted_x", "near_interp", "far_interp", "f_over_f0", "range",
    "near_interp_tight", "near_interp_wide", "near_line_below", "near_line_above", "is_tracker", "before_trace",
    "after_trace",
)


@dataclass(frozen=True)
class Candidate:
    """One local peak of one sounding's range spectrum."""

    range_m: float
    snr_db: float
    centroid_m: float
    in_cfar: bool
    width_m: float


def column_candidates(range_m: np.ndarray, power_db: np.ndarray, cfar_mask: np.ndarray) -> list[Candidate]:
    """The candidates of one sounding, strongest first."""
    rng = np.asarray(range_m, dtype=float)
    pw = np.asarray(power_db, dtype=float)
    mask = np.asarray(cfar_mask, dtype=bool)
    med = float(np.median(pw))
    idx = np.flatnonzero((rng > MIN_RANGE_M) & (rng < MAX_RANGE_M) & (pw > med + MIN_DB))
    out: list[Candidate] = []
    for j in idx[np.argsort(pw[idx])[::-1]]:
        if not (0 < j < pw.size - 1 and pw[j] >= pw[j - 1] and pw[j] >= pw[j + 1]):
            continue
        if any(abs(rng[j] - c.range_m) <= SEPARATION_M for c in out):
            continue
        lo = hi = int(j)
        while lo - 1 >= 0 and pw[lo - 1] >= pw[j] - 6.0:
            lo -= 1
        while hi + 1 < pw.size and pw[hi + 1] >= pw[j] - 6.0:
            hi += 1
        wt = 10.0 ** (pw[lo : hi + 1] / 10.0)
        out.append(Candidate(float(rng[j]), float(pw[j] - med), float(np.sum(rng[lo : hi + 1] * wt) / np.sum(wt)),
                             bool(mask[j]), float(rng[hi] - rng[lo])))
        if len(out) == MAX_CANDIDATES:
            break
    return out


def _near(value: float, x: float, scale: float) -> float:
    return float(np.exp(-abs(x - value) / scale)) if np.isfinite(value) else 0.0


def column_features(i: int, cands: Sequence[Candidate], *, freq_hz: np.ndarray, o_range_m: np.ndarray,
                    x_range_m: np.ndarray, x_pred_m: np.ndarray, f0_hz: float) -> np.ndarray:
    """One row of :data:`FEATURES` per candidate of sounding ``i``.

    ``o_range_m`` and ``x_range_m`` are the tracker's traces, ``x_pred_m`` the X ranges its O trace implies.  The
    interpolation leaves sounding ``i``'s own tracker value out and starts from zero range at ``f0_hz``.
    """
    if not cands:
        return np.zeros((0, len(FEATURES)))
    f = np.asarray(freq_hz, dtype=float)
    a = np.asarray(o_range_m, dtype=float)
    top = max(c.snr_db for c in cands)
    strong = [c.centroid_m for c in cands if c.in_cfar and c.snr_db >= top - STRONG_DB]
    idx = np.flatnonzero(np.isfinite(a))
    idx = idx[idx != i]
    guess = float(np.interp(f[i], np.r_[float(f0_hz), f[idx]], np.r_[0.0, a[idx]])) if idx.size else float("nan")

    def line(sel: np.ndarray) -> float:
        return float(np.polyval(np.polyfit(f[sel], a[sel], 1), f[i])) if sel.size >= 2 else float("nan")

    below, above = line(idx[idx < i][-3:]), line(idx[idx > i][:3])
    rows = []
    for c in cands:
        r = c.centroid_m
        farther = sum(x > r + SEPARATION_M for x in strong)
        nearer = sum(x < r - SEPARATION_M for x in strong)
        rows.append([
            1.0, c.snr_db / 10.0, (top - c.snr_db) / 10.0, float(c.in_cfar), min(c.width_m, 3.0e4) / 1.0e4,
            float(c.in_cfar and c.snr_db >= top - STRONG_DB and farther == 0), min(farther, 3), min(nearer, 3),
            float(np.isfinite(a[i])), _near(a[i], r, 5.0e3), _near(x_range_m[i], r, 8.0e3),
            _near(x_pred_m[i], r, 8.0e3), _near(guess, r, 1.5e4),
            min(abs(r - guess) / 5.0e4, 3.0) if np.isfinite(guess) else 0.0,
            min(f[i] / float(f0_hz) - 1.0, 3.0), r / 3.0e5,
            _near(guess, r, 8.0e3), _near(guess, r, 3.0e4), _near(below, r, 1.2e4), _near(above, r, 1.2e4),
            float(np.isfinite(a[i]) and abs(r - a[i]) < 4.0e3),
            float(idx.size > 0 and i < idx[0]), float(idx.size > 0 and i > idx[-1]),
        ])
    return np.array(rows, dtype=float)


def best_path(scores: Sequence[np.ndarray], ranges: Sequence[np.ndarray], *, lam: float, scale_m: float, cap: float,
              none_cost: float, down: float) -> list[int | None]:
    """One candidate, or none, from each sounding: the largest total score less the cost of the steps.

    A step costs ``lam * min(|step| / scale_m, cap)``, a fall ``down`` times a rise.  Reading none costs
    ``none_cost`` and keeps the last range.
    """
    value, last = np.array([0.0]), np.array([0.0])
    back: list[np.ndarray] = []
    for z, rg in zip(scores, ranges, strict=True):
        rg = np.asarray(rg, dtype=float)
        step = rg[:, None] - last[None, :]
        total = value[None, :] - lam * np.minimum(np.where(step >= 0, step, -down * step) / scale_m, cap)
        keep = int(np.argmax(value))
        back.append(np.r_[total.argmax(1), keep])
        value = np.r_[total.max(1) + np.asarray(z, dtype=float), value[keep] - none_cost]
        last = np.r_[rg, last[keep]]
    out: list[int | None] = []
    j = int(value.argmax())
    for k in range(len(back) - 1, -1, -1):
        out.append(j if j < len(ranges[k]) else None)
        j = int(back[k][j])
    return out[::-1]


def model_path() -> Path:
    from tss.config import config_dir

    return config_dir() / "depletion" / "reader.json"


@lru_cache(maxsize=4)
def _load(path: str) -> dict[str, Any]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def load_model(path: str | Path | None = None) -> dict[str, Any]:
    """The installed network, path settings and signature thresholds."""
    return _load(str(path or model_path()))


def network_scores(features: np.ndarray, model: Mapping[str, Any]) -> np.ndarray:
    """The score of each candidate against reading none, which is zero."""
    x = (np.asarray(features, dtype=float) - np.asarray(model["mu"])) / np.asarray(model["sd"])
    return np.tanh(x @ np.asarray(model["w1"]) + np.asarray(model["b1"])) @ np.asarray(model["w2"]) - float(model["none"])


def sounding_span(freq_hz: np.ndarray, o_range_m: np.ndarray, f0_hz: float | None) -> list[int]:
    """The soundings read: above the start and up to two past the end of the tracker's trace."""
    f, a = np.asarray(freq_hz, dtype=float), np.asarray(o_range_m, dtype=float)
    idx = np.flatnonzero(np.isfinite(a))
    if f0_hz is None or not idx.size:
        return []
    return [i for i in range(f.size) if f[i] > float(f0_hz) * 1.005 and i <= idx[-1] + 2]


def read_trace(columns: Sequence[tuple[np.ndarray, np.ndarray, np.ndarray]], *, freq_hz: np.ndarray,
               o_range_m: np.ndarray, x_range_m: np.ndarray, x_pred_m: np.ndarray, f0_hz: float | None,
               model: Mapping[str, Any] | None = None) -> np.ndarray:
    """The second reading: one range per sounding, NaN where none is read.

    ``columns`` holds ``(range_m, power_db, cfar_mask)`` of each sounding, in the order of ``freq_hz``.
    """
    out = np.full(np.shape(freq_hz), np.nan)
    span = sounding_span(freq_hz, o_range_m, f0_hz)
    if not span:
        return out
    m = model or load_model()
    used, ranges, scores = [], [], []
    for i in span:
        cands = column_candidates(*columns[i])
        if not cands:
            continue
        F = column_features(i, cands, freq_hz=freq_hz, o_range_m=o_range_m, x_range_m=x_range_m, x_pred_m=x_pred_m,
                            f0_hz=float(f0_hz))
        used.append(i)
        ranges.append(np.array([c.centroid_m for c in cands]))
        scores.append(network_scores(F, m))
    for i, rg, j in zip(used, ranges, best_path(scores, ranges, **m["path"]), strict=True):
        if j is not None:
            out[i] = rg[j]
    return out


def tracker_inputs(l3: Any, signal: Any, platform: Any, ionogram: Any, f0_hz: float | None) -> dict[str, Any]:
    """Everything :func:`read_trace` needs, from a formed ionogram and its record.  Reads; changes nothing."""
    from tss.l1_propagation.lamination import geomagnetic_field_model
    from tss.l3_signal.detect import cfar_detect
    from tss.l3_signal.tracker import predict_x_range_m

    freq = np.asarray(ionogram.freq_hz, dtype=float)
    r = np.asarray(ionogram.virtual_range_m, dtype=float)
    r = r if r.ndim == 2 else r[:, None]
    o = r[:, 0]
    x = r[:, 1] if r.shape[1] > 1 else np.full(freq.shape, np.nan)
    x_pred = np.full(freq.shape, np.nan)
    if f0_hz is not None and np.isfinite(o).any():
        fld, _ = geomagnetic_field_model(float(platform.lat_deg), float(platform.lon_deg),
                                         platform.epoch or "2026-01-01T00:00:00Z", float(platform.alt_m) + 2.0e4)
        x_pred = predict_x_range_m(freq, o, float(f0_hz), float(platform.alt_m), fld, freq)
    settings = l3.detector_settings()
    columns = [(np.asarray(sp.range_m, dtype=float), np.asarray(sp.power_db, dtype=float)[0],
                np.asarray(cfar_detect(sp, **settings).mask, dtype=bool)) for sp in l3.spectra(signal)][: freq.size]
    return {"columns": columns, "freq_hz": freq, "o_range_m": o, "x_range_m": x, "x_pred_m": x_pred}


def second_reading(l3: Any, signal: Any, platform: Any, ionogram: Any, *, f0_hz: float | None,
                   model: Mapping[str, Any] | None = None) -> np.ndarray:
    """:func:`read_trace` on a record the L3 tier has already formed into ``ionogram``."""
    got = tracker_inputs(l3, signal, platform, ionogram, f0_hz)
    return read_trace(got.pop("columns"), f0_hz=f0_hz, model=model, **got)
