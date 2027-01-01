"""Download CDAAC ionPrf daily tarballs for a list of days (one ISO date per line).

Open access, no login.  One file at a time with a short pause.  Files go under
<cache>/ro_pairing/cosmic/<mission>/<year>/ and are not committed.
"""
from __future__ import annotations

import sys
import time
import urllib.request
from datetime import date
from pathlib import Path

BASE = "https://data.cosmic.ucar.edu/gnss-ro/"
URLS = {
    "cosmic1": BASE + "cosmic1/repro2021/level2/{y}/{j:03d}/ionPrf_repro2021_{y}_{j:03d}.tar.gz",
    "cosmic2": BASE + "cosmic2/provisional/spaceWeather/level2/{y}/{j:03d}/ionPrf_prov1_{y}_{j:03d}.tar.gz",
}
LIMITS = {"cosmic1": (date(2006, 4, 22), date(2020, 5, 31)), "cosmic2": (date(2019, 10, 1), date(2100, 1, 1))}


def main(mission: str, days_file: str, out_root: str) -> None:
    out = Path(out_root) / mission
    lo, hi = LIMITS[mission]
    days = [date.fromisoformat(s.strip()) for s in open(days_file) if s.strip()]
    days = [d for d in days if lo <= d <= hi]
    total = 0
    for d in days:
        y, j = d.year, d.timetuple().tm_yday
        dest = out / str(y) / f"ion_{y}_{j:03d}.tar.gz"
        if dest.exists() and dest.stat().st_size > 0:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        url = URLS[mission].format(y=y, j=j)
        for attempt in range(3):
            try:
                with urllib.request.urlopen(url, timeout=120) as r, open(str(dest) + ".part", "wb") as f:
                    while chunk := r.read(1 << 20):
                        f.write(chunk)
                Path(str(dest) + ".part").replace(dest)
                total += dest.stat().st_size
                print(d, "ok", dest.stat().st_size, flush=True)
                break
            except Exception as e:  # noqa: BLE001
                print(d, "retry", attempt, str(e)[:80], flush=True)
                time.sleep(5)
        else:
            print(d, "FAILED", flush=True)
        time.sleep(1)
    print("done", len(days), "days", round(total / 1e6), "MB new")


if __name__ == "__main__":
    main(*sys.argv[1:4])
