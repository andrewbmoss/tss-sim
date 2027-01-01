"""Geometric coincidences between COSMIC profiles and radar experiment windows, before any radar profile is read.

Usage: find_coincidences.py <root> <out_dir>

For each site (Millstone Hill, Arecibo) this reads the yearly Madrigal experiment listings
(<root>/experiments/yearly/exp_<code>_<year>.txt), keeps experiments hosted on cedar.openmadrigal.org
(nine-digit ids) that are not calibration, USRP, plasma-line-only or development runs, extracts the COSMIC
ionPrf profiles near both sites from every downloaded tarball (cached in <root>/ro_extract as
<mission>_<day>_mlhao.pkl), applies the occultation screen of the protocol (Section 3, RO side only), and keeps
an experiment when an RO profile with its peak within the primary distance of the site lies within the
experiment window plus the primary time window.  No radar density is read, so the selection uses geometry and
time only (protocol deviation 5).  Output: <out_dir>/coincident_<site>.txt (experiment list, `id|name|start|end|n_ro`)
and a counts table on stdout.
"""
from __future__ import annotations

import glob
import pickle
import re
import sys
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_pairs import ro_screen  # noqa: E402
from ro_cosmic import extract_day, great_circle_km  # noqa: E402

SITES = {"mlh": (42.62, -71.49, ("30",)), "ao": (18.35, -66.75, ("20", "21"))}
DIST_KM, DT_MIN = 500.0, 30.0
BAD = re.compile(r"USRP|Calibration|Plasma|Peak Density|Development", re.I)
GOOD = re.compile(r"Zenith|Long Duration|ISWD|Storm|LTCS|Strat|World Day|Synoptic|Line ?feed|Gregorian|Vertical|Regional|Azimuth", re.I)
TAG = "_mlhao"


def experiments(root: Path, codes):
    seen = {}
    for code in codes:
        for f in sorted(glob.glob(str(root / "experiments" / "yearly" / f"exp_{code}_*.txt"))):
            for line in open(f, encoding="utf8", errors="ignore"):
                p = line.rstrip("\n").split(",")
                if len(p) < 19 or not p[0].isdigit() or len(p[0]) < 9:
                    continue
                if BAD.search(p[2]) or not GOOD.search(p[2]):
                    continue
                try:
                    s = datetime(int(p[7]), int(p[8]), int(p[9]), int(p[10]), int(p[11]), tzinfo=timezone.utc)
                    e = datetime(int(p[13]), int(p[14]), int(p[15]), int(p[16]), int(p[17]), tzinfo=timezone.utc)
                except ValueError:
                    continue
                seen[p[0]] = (p[2], s, e)
    return seen


def main(root: str, out_dir: str) -> None:
    root_p = Path(root)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    cache_dir = root_p / "ro_extract"
    cache_dir.mkdir(exist_ok=True)
    sites = {k: (v[0], v[1]) for k, v in SITES.items()}
    profs_by_day: dict[tuple[str, date], list] = {}
    for mission in ("cosmic1", "cosmic2"):
        for tar in sorted(glob.glob(str(root_p / "cosmic" / mission / "*" / "ion_*.tar.gz"))):
            y, j = Path(tar).name[4:-7].split("_")
            day = date(int(y), 1, 1) + timedelta(int(j) - 1)
            pk = cache_dir / f"{mission}_{day.isoformat()}{TAG}.pkl"
            if pk.exists():
                profs = pickle.loads(pk.read_bytes())
            else:
                profs = extract_day(Path(tar), mission, sites, keep_km=1500.0)
                pk.write_bytes(pickle.dumps(profs))
            profs_by_day[(mission, day)] = profs
    print("tarball days read:", Counter(m for m, _ in profs_by_day))
    for site, (lat, lon, codes) in SITES.items():
        exps = experiments(root_p, codes)
        hits = defaultdict(int)
        ro_days = defaultdict(set)
        n_ro = Counter()
        for (mission, day), profs in profs_by_day.items():
            for p in profs:
                if great_circle_km(p.edmax_lat, p.edmax_lon, lat, lon) > DIST_KM:
                    continue
                ok, _ = ro_screen(p)
                if not ok:
                    continue
                for eid, (name, s, e) in exps.items():
                    if s - timedelta(minutes=DT_MIN) <= p.time <= e + timedelta(minutes=DT_MIN):
                        hits[eid] += 1
                        ro_days[mission].add(p.time.date())
                        n_ro[mission] += 1
        with open(out / f"coincident_{site}.txt", "w", encoding="utf8") as f:
            for eid, n in sorted(hits.items(), key=lambda kv: exps[kv[0]][1]):
                name, s, e = exps[eid]
                f.write(f"{eid}|{name}|{s:%Y-%m-%d}|{s:%H:%M}|{e:%Y-%m-%d %H:%M}|{n}\n")
        print(site, "candidate experiments", len(exps), "with a coincident RO profile", len(hits),
              "RO profile-experiment matches", dict(n_ro), "days", {m: len(d) for m, d in ro_days.items()})


if __name__ == "__main__":
    main(*sys.argv[1:3])
