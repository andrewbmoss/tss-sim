"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-05, SCI-07

F4 diagnosis (Stage B of the scaled-F2 test): the WP4 tracker, through the ISIS-2 adapter, on every OS2 ionogram on disk,
scored against TOPIST's O trace, with one block of numbers for each of the four blockers named in
``docs/tracker.md`` (start rule for resonance ringing, stop without a ground echo, O and X ordering, amplitude scale).

    python scripts/wp6_f4_diagnose.py --out results/wp6_f4_stage_b [--workers 6]

Exploratory: the tracker is unchanged, the output is not citable, and nothing here is pinned.  The passes are the 46
that ``wp6_scaled_f2`` selects (a TOPIST profile with at least ``min_o_points`` O points, quality 2 or better) whose OS2
ionogram is in ``data/external/spdf_topist/os2``.  The scores use the cell of the adapter (15 km).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

CELL_KM = 15.0
RESONANT_COLUMN_SHARE = 0.25
"""A column with more than this share of its range cells over the detection threshold is counted as ringing."""


def _selected_passes() -> list[Path]:
    from tss.data import cache
    from tss.data import spdf_topist as tp
    from tss.studies import wp6_scaled_f2 as sf

    d = cache.source_dir("spdf_topist")
    root = Path(sf.DEFAULTS.get("data_dir") or d)
    import csv as _csv

    sel_path = Path("data/reference/wp5_rebaseline_scaled_f2/wp6_scaled_f2_selection.csv")
    with sel_path.open(newline="", encoding="utf-8") as fh:
        names = [r["file"] for r in _csv.DictReader(fh) if r["decision"] == "selected"]
    files = []
    for n in names:
        hits = list(root.rglob(n))
        if hits:
            files.append(hits[0])
    _ = tp
    return sorted(files)


VARIANTS: dict[str, dict[str, Any]] = {
    "as_built": {},
    "near_start": {"fn_prior": "near_start"},
    "stop_at_loss": {"stop_at_loss": True},
    "oracle_fn": {"_oracle_fn": True},
    "oracle_fn_stop": {"_oracle_fn": True, "stop_at_loss": True},
    "xo_predicted": {"xo_order": "predicted"},
    "xo_predicted_near_start": {"xo_order": "predicted", "fn_prior": "near_start"},
    "xo_predicted_stop": {"xo_order": "predicted", "stop_at_loss": True},
    "xo_predicted_oracle_fn": {"xo_order": "predicted", "_oracle_fn": True},
    # the late start (F4, blocker 1): one candidate at a time, with the O and X order switch on.  ``_fmin_topist``: the first
    # column given to the tracker is 0.97 of TOPIST's first O frequency (an oracle for where the trace begins).
    "xo_late_free": {"xo_order": "predicted", "late_start_cost": 0.0},
    "xo_late_2": {"xo_order": "predicted", "late_start_cost": 2.0},
    "xo_far_free": {"xo_order": "predicted", "far_start_cost": 0.0},
    "xo_startmax_800": {"xo_order": "predicted", "start_max_m": 800.0e3},
    "xo_fmin_topist": {"xo_order": "predicted", "_fmin_topist": True},
    "xo_fmin_topist_startmax_800": {"xo_order": "predicted", "_fmin_topist": True, "start_max_m": 800.0e3},
    "xo_fmin_topist_late_free": {"xo_order": "predicted", "_fmin_topist": True, "late_start_cost": 0.0},
    "xo_rise_1": {"xo_order": "predicted", "up_frac_relaxed": 1.0},
    # ringing columns (streak) are cut out of the search, and a path may skip only ``max_gap`` columns: a run of ringing columns
    # longer than that ends the path, so the O trace starts after the last long run
    "xo_gap_6": {"xo_order": "predicted", "max_gap": 6},
    "xo_gap_12": {"xo_order": "predicted", "max_gap": 12},
    "xo_gap_30": {"xo_order": "predicted", "max_gap": 30},
    "gap_12": {"max_gap": 12},
    "bridge": {"streak_bridge": True},
    "xo_bridge": {"xo_order": "predicted", "streak_bridge": True},
    "xo_bridge_near_start": {"xo_order": "predicted", "streak_bridge": True, "fn_prior": "near_start"},
    "xo_bridge_oracle_fn": {"xo_order": "predicted", "streak_bridge": True, "_oracle_fn": True},
    "xo_bridge_stop": {"xo_order": "predicted", "streak_bridge": True, "stop_at_loss": True},
    "xo_bridge_gap_12": {"xo_order": "predicted", "streak_bridge": True, "max_gap": 12},
    "xo_bridge_gap_6": {"xo_order": "predicted", "streak_bridge": True, "max_gap": 6},
    # the f_N prior from a chain of rising narrow cells (F4, blocker 1): a sensitivity to the chain length, not a choice
    "xo_bridge_move_4": {"xo_order": "predicted", "streak_bridge": True, "_moving_steps": 4},
    "xo_bridge_move_6": {"xo_order": "predicted", "streak_bridge": True, "_moving_steps": 6},
    "xo_bridge_move_8": {"xo_order": "predicted", "streak_bridge": True, "_moving_steps": 8},
    "xo_bridge_move_12": {"xo_order": "predicted", "streak_bridge": True, "_moving_steps": 12},
    # the switch as built in the tracker (``fn_prior="moving_trace"``, chain length ``start_steps``, the tracker's own 4)
    "xo_bridge_moving": {"xo_order": "predicted", "streak_bridge": True, "fn_prior": "moving_trace"},
    "moving": {"fn_prior": "moving_trace"},
    "xo_fmin_topist_oracle_fn": {"xo_order": "predicted", "_fmin_topist": True, "_oracle_fn": True},
}
"""One-at-a-time probes through options the tracker already has, and one oracle (TOPIST's own f_N handed to the tracker as its
onboard prior, by wrapping ``onboard_priors`` here and not in the tracker) to say how much of the miss the start accounts for.
Nothing in ``src`` changes."""


def _with_oracle(f_n_hz: float) -> Any:
    from tss.l3_signal import tracker as trk

    orig = trk.onboard_priors

    def patched(freq_hz, img_db, streak, f_h_hz, grid_m, s):  # noqa: ANN001
        pri = dict(orig(freq_hz, img_db, streak, f_h_hz, grid_m, s))
        f_n = float(f_n_hz)
        pri.update(f_n_hz=f_n, f_x_hz=float(0.5 * f_h_hz + math.sqrt(0.25 * f_h_hz**2 + f_n**2)), f_n_method="oracle_topist")
        return pri

    trk.onboard_priors = patched
    return orig


def _with_moving_start(steps: int) -> Any:
    """The f_N prior from ``wp6_f4_moving_start.moving_start`` (a chain of ``steps`` rising steps through narrow cells) in place
    of the trace floor, by wrapping ``onboard_priors`` here and not in the tracker.  Exploratory."""
    from tss.l3_signal import tracker as trk
    from wp6_f4_moving_start import moving_start

    orig = trk.onboard_priors

    def patched(freq_hz, img_db, streak, f_h_hz, grid_m, s):  # noqa: ANN001
        pri = dict(orig(freq_hz, img_db, streak, f_h_hz, grid_m, s))
        f = np.asarray(freq_hz, dtype=float)
        half = trk.step_halfwidths(f)
        gyro = np.zeros(f.size, dtype=bool)
        for n in (1, 2, 3, 4):
            gyro |= np.abs(f - n * f_h_hz) <= 2.0 * half + 1.0
        i = moving_start(img_db, ~streak & ~gyro, s, steps=steps)
        if i is not None:
            f_n = float(f[i] - half[i])
            pri.update(f_n_hz=f_n, f_x_hz=float(0.5 * f_h_hz + math.sqrt(0.25 * f_h_hz**2 + f_n**2)), f_n_method="moving_trace")
        return pri

    trk.onboard_priors = patched
    return orig


def diagnose(args: tuple[str, str, str]) -> dict[str, Any]:
    topist_path, os2_path, variant = args
    from tss.data import isis_os2
    from tss.data import spdf_topist as tp
    from tss.l3_signal.isis_tracking import (
        DETECT_DB,
        ISIS_SETTINGS,
        columns_from_ionogram,
        track_ionogram,
    )
    from tss.studies import wp6_scaled_f2 as sf

    rec = tp.read_topist(topist_path)
    row: dict[str, Any] = {"file": Path(topist_path).name, "variant": variant, "ionogram": Path(os2_path).name, **sf.classify(rec), "quality": rec.quality,
                           "f_n_topist_mhz": rec.f_n_mhz, "fof2_topist_mhz": rec.fof2_mhz, "error": ""}
    try:
        ion = isis_os2.read_os2(os2_path)
        opts = dict(VARIANTS[variant])
        oracle = opts.pop("_oracle_fn", False)
        if opts.pop("_fmin_topist", False):
            opts["f_min_mhz"] = 0.97 * float(rec.o_trace_mhz_km[0].min())
        moving = opts.pop("_moving_steps", 0)
        orig = _with_oracle(rec.f_n_mhz * 1e6) if oracle else (_with_moving_start(moving) if moving else None)
        try:
            res = track_ionogram(ion, ion.dipole_field, **{**sf.TRACKER_SETTINGS, **opts})
        finally:
            if orig is not None:
                from tss.l3_signal import tracker as trk

                trk.onboard_priors = orig
        spectra, cfars, scale = columns_from_ionogram(ion, **({"f_min_mhz": opts["f_min_mhz"]} if "f_min_mhz" in opts else {}))
    except Exception as exc:  # noqa: BLE001 - a pass the tracker cannot take is a result
        row["error"] = f"{type(exc).__name__}: {str(exc)[:160]}"
        return row
    freq = np.asarray(res.freq_hz, dtype=float)
    tr = np.asarray(res.range_m, dtype=float)
    f_t, r_t = rec.o_trace_mhz_km
    n_t = int(f_t.size)
    row["n_topist_o"] = n_t
    idx = sf.nearest_line(freq, f_t * 1e6)
    have = idx >= 0
    row["n_on_grid"] = int(have.sum())
    d_o = np.where(have, tr[np.maximum(idx, 0), 0] / 1e3 - r_t, np.nan)
    d_x = np.where(have, tr[np.maximum(idx, 0), 1] / 1e3 - r_t, np.nan)
    for cells in (1, 3):
        c = cells * CELL_KM
        wo = np.isfinite(d_o) & (np.abs(d_o) <= c)
        wx = np.isfinite(d_x) & (np.abs(d_x) <= c)
        row[f"found_o_{cells}cell"] = float(wo.sum() / n_t)
        row[f"found_either_{cells}cell"] = float((wo | wx).sum() / n_t)
        row[f"found_x_only_{cells}cell"] = float((wx & ~wo).sum() / n_t)
    # ---- blocker 1: the start rule and resonance ringing
    pri = res.info["priors"]
    f_n_trk = float(pri["f_n_hz"]) / 1e6
    row["f_n_tracker_mhz"] = f_n_trk
    row["f_n_method"] = str(pri.get("f_n_method"))
    row["f_n_ratio"] = f_n_trk / rec.f_n_mhz if rec.f_n_mhz > 0 else float("nan")
    row["f_n_is_first_column"] = bool(f_n_trk <= 1.02 * freq[0] / 1e6)
    row["f_n_within_10pct"] = bool(abs(row["f_n_ratio"] - 1.0) <= 0.10)
    o_ok = np.isfinite(tr[:, 0])
    row["n_tracked_o"] = int(o_ok.sum())
    row["n_tracked_x"] = int(np.isfinite(tr[:, 1]).sum())
    row["tracker_first_o_mhz"] = float(freq[o_ok].min() / 1e6) if o_ok.any() else float("nan")
    row["topist_first_o_mhz"] = float(f_t.min())
    row["first_o_ratio"] = row["tracker_first_o_mhz"] / row["topist_first_o_mhz"]
    share = np.array([float(np.mean(c.mask)) for c in cfars])
    ring = share > RESONANT_COLUMN_SHARE
    row["n_columns"] = int(freq.size)
    row["ringing_columns"] = int(ring.sum())
    row["ringing_columns_below_topist_first_o"] = int((ring & (freq / 1e6 < f_t.min())).sum())
    row["ringing_columns_above_topist_first_o"] = int((ring & (freq / 1e6 >= f_t.min())).sum())
    row["detected_cells_per_column_median"] = float(np.median([c.mask.sum() for c in cfars]))
    # ---- blocker 2: where it stops
    cusp = res.info.get("cusp") or {}
    row["fof2_cusp_mhz"] = cusp.get("fo_hz", float("nan")) / 1e6
    row["fof2_cusp_ratio"] = row["fof2_cusp_mhz"] / rec.fof2_mhz if rec.fof2_mhz > 0 else float("nan")
    row["tracked_o_over_topist_o"] = row["n_tracked_o"] / n_t
    top_trk = float(freq[o_ok].max() / 1e6) if o_ok.any() else float("nan")
    row["tracker_top_o_mhz"] = top_trk
    row["topist_top_o_mhz"] = float(f_t.max())
    row["top_o_ratio"] = top_trk / float(f_t.max())
    beyond = o_ok & (freq / 1e6 > f_t.max() * 1.02)
    row["tracked_o_beyond_topist_top_share"] = float(beyond.sum() / max(o_ok.sum(), 1))
    # ---- blocker 3: O and X order
    both = np.isfinite(tr[:, 0]) & np.isfinite(tr[:, 1])
    hi = both & (freq / 1e6 > 2.4)
    row["n_both_above_2p4mhz"] = int(hi.sum())
    row["x_not_beyond_o_above_2p4mhz"] = float(np.mean(tr[hi, 1] <= tr[hi, 0] + 1.0)) if hi.any() else float("nan")
    # ---- blocker 4: the amplitude scale
    exc = []
    spec_f = np.array([s.centre_frequency_hz for s in spectra])
    rng_km = np.asarray(spectra[0].range_m) / 1e3
    bright, brightest_km = [], []
    for k in range(n_t):
        j = int(np.argmin(np.abs(spec_f - f_t[k] * 1e6)))
        if abs(spec_f[j] - f_t[k] * 1e6) > 1e-3 * f_t[k] * 1e6:
            continue
        c = int(np.argmin(np.abs(rng_km - r_t[k])))
        lo, hi_ = max(c - 1, 0), min(c + 2, rng_km.size)
        exc.append(float(np.max(spectra[j].power_db[0, lo:hi_]) - cfars[j].noise_floor_db))
        col = spectra[j].power_db[0]
        top = int(np.argmax(col))
        bright.append(bool(abs(rng_km[top] - r_t[k]) <= 1.5 * CELL_KM or col[top] - np.max(col[lo:hi_]) < 3.0))
        brightest_km.append(float(rng_km[top] - r_t[k]))
    exc_a = np.asarray(exc, dtype=float)
    row["topist_samples_with_column"] = int(exc_a.size)
    row["topist_o_excess_db_median"] = float(np.median(exc_a)) if exc_a.size else float("nan")
    row["topist_o_detectable_share"] = float(np.mean(exc_a >= DETECT_DB)) if exc_a.size else float("nan")
    row["topist_o_detectable_6db_share"] = float(np.mean(exc_a >= 6.0)) if exc_a.size else float("nan")
    row["topist_o_is_brightest_share"] = float(np.mean(bright)) if bright else float("nan")
    row["brightest_minus_topist_km_median"] = float(np.median(brightest_km)) if brightest_km else float("nan")
    row["db_per_count_median"] = float(scale["db_per_count_median"])
    row["noise_sigma_counts_median"] = float(scale["noise_sigma_counts_median"])
    row["_cell_km"] = ISIS_SETTINGS["grid_m"] / 1e3
    return row


def _pass_list(os2_dir: Path) -> list[tuple[str, str]]:
    from tss.data import spdf_topist as tp

    out = []
    for p in _selected_passes():
        have = [os2_dir / n for n in tp.os2_names(p.name) if (os2_dir / n).exists()]
        if have:
            out.append((str(p), str(have[0])))
    return out


def _med(rows: list[dict[str, Any]], key: str) -> float:
    v = np.array([r[key] for r in rows if key in r and isinstance(r[key], (int, float)) and math.isfinite(float(r[key]))], dtype=float)
    return float(np.median(v)) if v.size else float("nan")


def _share(rows: list[dict[str, Any]], key: str) -> str:
    v = [bool(r[key]) for r in rows if key in r and r[key] != ""]
    return f"{sum(v)} of {len(v)}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", default="results/wp6_f4_stage_b")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--limit", type=int, default=0, help="only the first N passes (a trial)")
    ap.add_argument("--variants", default="", help="comma-separated names of VARIANTS (default: all)")
    a = ap.parse_args(argv)
    from tss.data import cache

    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    passes = _pass_list(cache.source_dir("spdf_topist") / "os2")
    if a.limit:
        passes = passes[: a.limit]
    names = [v for v in VARIANTS if not a.variants or v in a.variants.split(",")]
    jobs = [(t, o, v) for v in names for t, o in passes]
    with ProcessPoolExecutor(max_workers=max(1, min(a.workers, len(jobs)))) as ex:
        rows = list(ex.map(diagnose, jobs, chunksize=1))
    cols = sorted({k for r in rows for k in r}, key=lambda k: (k != "file", k))
    with (out / "wp6_f4_passes.csv").open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=cols)
        wr.writeheader()
        wr.writerows(rows)
    ok = [r for r in rows if not r["error"]]
    summary = {"passes": len(rows), "failed": len(rows) - len(ok), "files_on_disk": len(list((cache.source_dir("spdf_topist") / "os2").glob("*.os2bin")))}
    (out / "wp6_f4_summary.json").write_text(json.dumps(summary), encoding="utf-8")
    print(json.dumps(summary))
    print("workers", a.workers, "cpus", os.cpu_count())
    return 0


if __name__ == "__main__":
    sys.exit(main())
