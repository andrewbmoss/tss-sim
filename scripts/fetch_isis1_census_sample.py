"""Fetch the ISIS-1 ionograms of the WP12 noise-band census (about 8 MB, serial, 3 s apart).

The ionograms are chosen from the station-year listings and the local ISIS-1 profile file
(``Dissertation/ISISValidation/isis1_ne.asc`` or ``TSS_ISIS_NE``) by position, before any ionogram is read: an
ionogram of the listing is a candidate when a profile of the file lies within 45 s of it and the profile's
satellite altitude is between 900 and 1400 km.  Per region (the invariant latitude of the profile) the candidates are
sorted by time and ``count`` of them are taken evenly down the list.  The header of the file then gives the altitude,
latitude and local time that the census uses; this selection only decides what to fetch.

    python scripts/fetch_isis1_census_sample.py --auroral 13 --mid 9 --equatorial 4 [--dry-run]

Listings are the cached ones (``tss.data.spdf_isis1_os2.fetch_listing``); nothing here asks for a name or an address.
"""

from __future__ import annotations

import argparse
import json

import numpy as np

from tss.data import cache
from tss.data import spdf_isis as si
from tss.data import spdf_isis1_os2 as m
from tss.studies.wp12_isis_noise_bands import invariant_latitude_deg, region

STATION_YEARS = (("OTT_45N_284E", 1969), ("QUI_01S_281E", 1969))
WINDOW_KM = (900.0, 1400.0)
TOLERANCE_S = 45.0


def candidates() -> dict[str, list[tuple[str, int, str]]]:
    profiles = [p for p in si.iter_profiles() if p.epoch]
    times = np.array([p.epoch.timestamp() for p in profiles])
    order = np.argsort(times)
    times = times[order]
    profiles = [profiles[i] for i in order]
    out: dict[str, list[tuple[str, int, str]]] = {"auroral": [], "mid-latitude": [], "equatorial": []}
    for station, year in STATION_YEARS:
        for e in m.fetch_listing(station, year).entries:
            t = e.time.timestamp()
            i = int(np.searchsorted(times, t))
            best = None
            for j in (i - 1, i):
                if 0 <= j < len(times) and abs(times[j] - t) <= TOLERANCE_S and (best is None or abs(times[j] - t) < abs(times[best] - t)):
                    best = j
            if best is None:
                continue
            p = profiles[best]
            if not WINDOW_KM[0] <= p.sat_alt_km <= WINDOW_KM[1]:
                continue
            ell = p.extra.get("L")
            inv = float(np.degrees(np.arccos(np.sqrt(1.0 / ell)))) if ell and ell >= 1.0 else invariant_latitude_deg(p.lat_deg, p.lon_deg, p.sat_alt_km)
            out[region(inv)].append((station, year, e.name))
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--auroral", type=int, default=13)
    ap.add_argument("--mid", type=int, default=9)
    ap.add_argument("--equatorial", type=int, default=4)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cand = candidates()
    chosen: list[tuple[str, int, str]] = []
    for reg, n in (("auroral", a.auroral), ("mid-latitude", a.mid), ("equatorial", a.equatorial)):
        pool = sorted(cand[reg], key=lambda c: c[2])
        idx = np.unique(np.linspace(0, len(pool) - 1, n).round().astype(int)) if pool else []
        chosen += [pool[i] for i in idx]
        print(reg, len(pool), "candidates,", len(idx), "chosen")
    (cache.source_dir(m.SOURCE) / "census_sample.json").write_text(json.dumps(chosen), encoding="utf-8")
    if a.dry_run:
        return
    for station, year, name in chosen:
        m.fetch_ionogram(station, year, name)
    print(len(chosen), "ionograms fetched")


if __name__ == "__main__":
    main()
