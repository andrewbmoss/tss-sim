"""Build the occultation-radar pairs of docs/ro-radar-pairing-protocol.md (sections 2 and 3).

Step A only: this script applies the windows and the screens that use one profile at a time and
writes the pairs and their counts.  It computes no occultation-minus-radar difference.  Step B
(score_pairs.py) reads the pairs file.

Usage: build_pairs.py <root> <radar> <site_lat> <site_lon> <window: tight|primary|wide>
where <root> holds experiments/files, cosmic/<mission>/<year>/ion_<year>_<doy>.tar.gz and the
Madrigal isprint cache (<root>/../madrigal).
"""
from __future__ import annotations

import pickle
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from ro_cosmic import extract_day, great_circle_km  # noqa: E402
from ro_metrics import peak  # noqa: E402

WINDOWS = {"tight": (250.0, 15.0), "primary": (500.0, 30.0), "wide": (1000.0, 60.0)}
GRID = np.arange(100.0, 1300.0 + 1e-6, 5.0)


def load_radar(root: Path, kindats=(1800, 1801, 1802), files_sub="experiments/files", madrigal_sub=None):
    """Radar integrations as a list of dicts (file, time, alt, ne, dne), from the isprint cache."""
    mad = root.parent / "madrigal"
    recs = []
    for f in sorted((root / files_sub).glob("files_*.txt")):
        chosen = {}
        for line in f.read_text(encoding="utf8").splitlines():
            p = line.split(",")
            if len(p) < 7 or not p[1].strip().isdigit() or int(p[1]) not in kindats:
                continue
            m = re.match(r"(.*?)\.(\d+)\.hdf5$", Path(p[0]).name)
            key = (m.group(1) if m else Path(p[0]).name, int(p[1]))
            ver = int(m.group(2)) if m else 0
            rank = (p[3].strip() == "1", ver)  # deviation 7: the default (category 1), highest version of a file
            if key not in chosen or rank > chosen[key][0]:
                chosen[key] = (rank, p)
        for _, p in chosen.values():
            base = Path(p[0]).name
            # the cache also holds other parameter sets of the same file (for example the F10.7 and Kp request
            # of fetch_indices.py, 8 columns), so take the one that has the 13 columns of PARMS in fetch_radar_profiles.py
            hits = [h for h in sorted(mad.glob(f"{base}-parms-YEAR-*.txt"))
                    if len((h.open().readline() or "").split()) == 13]
            if not hits:
                continue
            rows = []
            for ln in hits[0].read_text().splitlines():
                s = ln.split()
                if len(s) == 13:
                    rows.append([np.nan if x in ("nan", "missing", "assumed", "knownbad") else float(x) for x in s])
            a = np.array(rows)
            if a.size == 0:
                continue
            stamp = a[:, :6].astype(int)
            keys = np.unique(stamp, axis=0)
            for k in keys:
                m = (stamp == k).all(axis=1)
                t = datetime(*[int(x) for x in k], tzinfo=timezone.utc)
                o = np.argsort(a[m, 6])
                recs.append({"file": base, "time": t, "alt": a[m, 6][o], "ne": a[m, 11][o], "dne": a[m, 12][o],
                             "elm": float(np.nanmedian(a[m, 10]))})
    return recs


def average_radar(items):
    """Mean density on the common 5 km grid over the integrations, with the propagated error."""
    ne = np.full((len(items), len(GRID)), np.nan)
    de = np.full_like(ne, np.nan)
    for i, r in enumerate(items):
        # Deviation 3 of the protocol: gates below 150 km are not used (the RO screen uses 150 km too)
        ok = np.isfinite(r["ne"]) & (r["ne"] > 0) & (r["alt"] >= 150.0)
        if ok.sum() < 3:
            continue
        ne[i] = np.interp(GRID, r["alt"][ok], r["ne"][ok], left=np.nan, right=np.nan)
        okd = ok & np.isfinite(r["dne"])
        if okd.sum() >= 3:
            de[i] = np.interp(GRID, r["alt"][okd], r["dne"][okd], left=np.nan, right=np.nan)
    n_valid = np.isfinite(ne).sum(axis=0)
    mean = np.where(n_valid > 0, np.nanmean(np.where(np.isfinite(ne), ne, np.nan), axis=0), np.nan) if len(items) else np.full(len(GRID), np.nan)
    err = np.sqrt(np.nansum(np.where(np.isfinite(de), de, 0.0) ** 2, axis=0)) / np.maximum(n_valid, 1)
    err[n_valid == 0] = np.nan
    return mean, err, n_valid


def radar_screen(h, ne, err):
    """Protocol section 3, radar: screens on the averaged profile alone."""
    hm, nm, imax = peak(h, ne)
    if not np.isfinite(hm):
        return False, "no_peak"
    ok = np.isfinite(ne) & (ne > 0)
    idx = np.flatnonzero(ok)
    if imax == idx[0] or imax == idx[-1]:
        return False, "peak_at_edge"
    if ((np.abs(h - hm) <= 50.0) & ok).sum() < 3:
        return False, "few_gates_at_peak"
    if not (h[idx[-1]] >= hm + 100.0):
        return False, "short_topside"
    e = err[imax]
    if np.isfinite(e) and e / ne[imax] >= 0.30:
        return False, "error_over_30pct"
    return True, "ok"


def ro_screen(p):
    """Protocol section 3, occultation: screens on the occultation profile alone."""
    a = np.asarray(p.alt_km, float)
    n = np.asarray(p.ne_m3, float)
    ok = np.isfinite(a) & np.isfinite(n) & (n > 0)
    if ok.sum() < 10:
        return False, "not_retrieved"
    i = np.flatnonzero(ok)[np.argmax(n[ok])]
    hm = a[i]
    if not (150.0 <= hm <= 600.0):
        return False, "peak_outside_150_600"
    above = ok & (a > hm) & (a <= hm + 100.0)
    if above.sum() < 10:
        return False, "few_points_above_peak"
    return True, "ok"


def main(root, radar, lat, lon, window, files_sub="experiments/files", kindats="1800,1801,1802", cache_tag="", sites_spec=""):
    root = Path(root)
    dist_km, dt_min = WINDOWS[window]
    site = (float(lat), float(lon))
    rad = load_radar(root, tuple(int(k) for k in kindats.split(",")), files_sub)
    sites = {radar: site}
    for item in [x for x in sites_spec.split(",") if x]:
        nm, la, lo = item.split(":")
        sites[nm] = (float(la), float(lo))
    by_day = defaultdict(list)
    for r in rad:
        by_day[r["time"].date()].append(r)
    print("radar integrations", len(rad), "on", len(by_day), "days", "files", len({r['file'] for r in rad}))

    pairs, removed = [], defaultdict(int)
    n_ro_seen = n_ro_near = 0
    cache_dir = root / "ro_extract"
    cache_dir.mkdir(exist_ok=True)
    days_with_pairs = set()
    for mission in ("cosmic1", "cosmic2"):
        for day in sorted(by_day):
            tar = root / "cosmic" / mission / str(day.year) / f"ion_{day.year}_{day.timetuple().tm_yday:03d}.tar.gz"
            if not tar.exists():
                continue
            pk = cache_dir / (f"{mission}_{day.isoformat()}{cache_tag}.pkl")
            if pk.exists():
                profs = pickle.loads(pk.read_bytes())
            else:
                profs = extract_day(tar, mission, sites, keep_km=1500.0)
                pk.write_bytes(pickle.dumps(profs))
            for p in profs:
                n_ro_seen += 1
                d = float(great_circle_km(p.edmax_lat, p.edmax_lon, site[0], site[1]))
                if d > dist_km:
                    continue
                n_ro_near += 1
                okp, why = ro_screen(p)
                if not okp:
                    removed["ro_" + why] += 1
                    continue
                t0 = p.time
                items = [r for dd in (day - timedelta(1), day, day + timedelta(1)) for r in by_day.get(dd, [])
                         if abs((r["time"] - t0).total_seconds()) <= dt_min * 60.0]
                if not items:
                    removed["no_radar_in_window"] += 1
                    continue
                mean, err, nv = average_radar(items)
                okr, whyr = radar_screen(GRID, mean, err)
                if not okr:
                    removed["radar_" + whyr] += 1
                    continue
                pairs.append({"mission": mission, "radar": radar, "ro_file": p.file, "ro_time": t0,
                              "ro_lat": p.edmax_lat, "ro_lon": p.edmax_lon, "dist_km": d,
                              "n_int": len(items), "dt_min": float(np.mean([abs((r["time"] - t0).total_seconds()) for r in items]) / 60.0),
                              "radar_file": items[0]["file"], "azimuth_deg": p.azimuth_deg,
                              "ro_alt": np.asarray(p.alt_km, float), "ro_ne": np.asarray(p.ne_m3, float),
                              "rad_alt": GRID.copy(), "rad_ne": mean, "rad_err": err, "attrs": p.attrs})
                days_with_pairs.add(t0.date())
    out = root / f"pairs_{radar}_{window}.pkl"
    out.write_bytes(pickle.dumps(pairs))
    print(f"window {window}: {dist_km:.0f} km, {dt_min:.0f} min")
    print("RO profiles within 1500 km on radar days:", n_ro_seen, " within window distance:", n_ro_near)
    print("removed:", dict(removed))
    for mission in ("cosmic1", "cosmic2"):
        sub = [q for q in pairs if q["mission"] == mission]
        print(mission, "pairs", len(sub), "RO profiles", len({q['ro_file'] for q in sub}),
              "radar days", len({q['ro_time'].date() for q in sub}))
    print("total pairs", len(pairs), "days", len(days_with_pairs))


if __name__ == "__main__":
    main(*sys.argv[1:10])
