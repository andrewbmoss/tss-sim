"""Radar noise floor of the topside comparison, a check added after scoring (protocol deviation 9).

For every primary-window pair that build_pairs.py keeps, the radar integrations inside the 30 min window are read
again and two estimates of the random error of the radar mean profile (in ln Ne, over the same heights as the
topside RMS of the protocol) are made:

1. split-half: the integrations of the main product are time-ordered and assigned alternately to two halves.  For
   independent equal-variance integrations var(ln mean of all) = var(difference of the half means) * n1 n2 / N^2, which
   is 1/4 for equal halves.  Real ionospheric change inside the window inflates it, so it is an upper bound on the noise.
2. smooth topside: the scatter of the mean ln Ne about a second-order polynomial in height over the comparison heights
   (degrees of freedom corrected).  Structure that is not quadratic inflates it, so it is also an upper bound.

The quoted statistical error of the radar (Madrigal DNE, propagated as in build_pairs.py) is reported beside them.
Usage: radar_noise_floor.py <root> <radar> <lat> <lon> <files_sub> <kindats> <cache_tag> <sites_spec> <out_csv>
It does not change any pair, metric or selection.
"""
from __future__ import annotations

import csv
import pickle
import sys
from collections import defaultdict
from datetime import timedelta
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from build_pairs import GRID, WINDOWS, average_radar, load_radar, radar_screen, ro_screen  # noqa: E402
from ro_cosmic import extract_day, great_circle_km  # noqa: E402
from ro_metrics import _interp_log, peak, topside_ln_ratio  # noqa: E402


def noise_split_half(items, grid_h):
    """Return (sigma_ln, n_used) of the mean ln Ne over grid_h from alternate halves, or (nan, n)."""
    files = defaultdict(list)
    for r in items:
        files[r["file"]].append(r)
    main = max(files.values(), key=len)
    main = sorted(main, key=lambda r: r["time"])
    if len(main) < 2:
        return np.nan, len(main)
    prof = []
    for r in main:
        ok = np.isfinite(r["ne"]) & (r["ne"] > 0) & (r["alt"] >= 150.0)
        prof.append(_interp_log(r["alt"][ok], r["ne"][ok], grid_h) if ok.sum() >= 3 else np.full(len(grid_h), np.nan))
    prof = np.array(prof)
    a, b = prof[0::2], prof[1::2]

    def half_mean(x):
        return np.log(np.nanmean(np.where(np.isfinite(x), np.exp(x), np.nan), axis=0))

    with np.errstate(all="ignore"):
        d = half_mean(a) - half_mean(b)
    d = d[np.isfinite(d)]
    if len(d) < 3:
        return np.nan, len(main)
    n1, n2, n = len(a), len(b), len(main)
    return float(np.sqrt(np.mean(d ** 2) * n1 * n2 / n ** 2)), n


def noise_smooth(grid_h, mean_ln):
    ok = np.isfinite(mean_ln)
    if ok.sum() < 7:
        return np.nan
    x, y = grid_h[ok], mean_ln[ok]
    c = np.polyfit(x - x.mean(), y, 2)
    res = y - np.polyval(c, x - x.mean())
    return float(np.sqrt(np.sum(res ** 2) / (len(y) - 3)))


def main(root, radar, lat, lon, files_sub, kindats, cache_tag, sites_spec, out_csv):
    root = Path(root)
    dist_km, dt_min = WINDOWS["primary"]
    site = (float(lat), float(lon))
    sites = {radar: site}
    for item in [x for x in sites_spec.split(",") if x]:
        nm, la, lo = item.split(":")
        sites[nm] = (float(la), float(lo))
    rad = load_radar(root, tuple(int(k) for k in kindats.split(",")), files_sub)
    by_day = defaultdict(list)
    for r in rad:
        by_day[r["time"].date()].append(r)
    expected = pickle.loads((root / f"pairs_{radar}_primary.pkl").read_bytes())
    want = {(q["mission"], q["ro_file"]) for q in expected}
    rows, seen = [], set()
    for mission in ("cosmic1", "cosmic2"):
        for day in sorted(by_day):
            tar = root / "cosmic" / mission / str(day.year) / f"ion_{day.year}_{day.timetuple().tm_yday:03d}.tar.gz"
            if not tar.exists():
                continue
            pk = root / "ro_extract" / f"{mission}_{day.isoformat()}{cache_tag}.pkl"
            profs = pickle.loads(pk.read_bytes()) if pk.exists() else extract_day(tar, mission, sites, keep_km=1500.0)
            for p in profs:
                if (mission, p.file) not in want or (mission, p.file) in seen:
                    continue
                if great_circle_km(p.edmax_lat, p.edmax_lon, site[0], site[1]) > dist_km or not ro_screen(p)[0]:
                    continue
                t0 = p.time
                items = [r for dd in (day - timedelta(1), day, day + timedelta(1)) for r in by_day.get(dd, [])
                         if abs((r["time"] - t0).total_seconds()) <= dt_min * 60.0]
                if not items:
                    continue
                mean, err, _ = average_radar(items)
                if not radar_screen(GRID, mean, err)[0]:
                    continue
                seen.add((mission, p.file))
                ok = np.isfinite(mean)
                hm_rad = peak(GRID[ok], mean[ok])[0]
                hm_ro = peak(np.asarray(p.alt_km, float), np.asarray(p.ne_m3, float))[0]
                g, lr = topside_ln_ratio(np.asarray(p.alt_km, float), np.asarray(p.ne_m3, float), GRID[ok], mean[ok], hm_ro, hm_rad)
                if len(lr) < 3:
                    continue
                s_half, n_main = noise_split_half(items, g)
                mean_ln = _interp_log(GRID[ok], mean[ok], g)
                s_smooth = noise_smooth(g, mean_ln)
                rel_q = np.nanmedian(np.interp(g, GRID, err / mean)) if np.isfinite(err).any() else np.nan
                lt = (t0.hour + t0.minute / 60.0 + p.edmax_lon / 15.0) % 24.0
                rows.append({"radar": radar, "mission": mission, "ro_file": p.file, "day": t0.date().isoformat(),
                             "lt_h": lt, "n_int": len(items), "n_main": n_main,
                             "rms_ln": float(np.sqrt(np.mean(lr ** 2))), "n_common": len(lr),
                             "sigma_split": s_half, "sigma_smooth": s_smooth, "sigma_quoted": float(rel_q),
                             "median_ne_topside": float(np.exp(np.nanmedian(mean_ln)))})
    with open(out_csv, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(radar, "pairs reproduced", len(rows), "of", len(expected))


if __name__ == "__main__":
    main(*sys.argv[1:10])
