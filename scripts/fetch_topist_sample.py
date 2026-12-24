"""Fetch the TOPIST sample of the scaled-F2 test (WP6) and, for chosen passes, their OS2 ionograms.

    python scripts/fetch_topist_sample.py listings        # the month listings of the four station-years
    python scripts/fetch_topist_sample.py candidates      # 40 TOPIST files a cell, evenly down the name-sorted listing
    python scripts/fetch_topist_sample.py candidates2     # second sample: 8 runs of 5 consecutive files a cell, not in the first
    python scripts/fetch_topist_sample.py os2 NAME ...    # the ionograms of the named TOPIST files (--max-mb caps it)

Everything goes through :func:`tss.data.cache.download`: one request at a time, at least 2 s apart, no retry
on a 4xx, a generic User-Agent, a sidecar with the URL, the retrieval date and the SHA-256.  The cache is
``data/external/spdf_topist/`` (git-ignored; the sidecars are kept).  The candidates are chosen from the
listing alone, by position, before any file is read, so nothing here looks at a scaled value.

The four cells are ISIS-2 profiles at three tape readout stations (Ottawa twice, Resolute Bay, Quito), so
that the passes reach the high, middle and low latitudes of the six Chapman classes of ``wp4_campaign``.
The readout station is where the telemetry was recorded, not where the satellite was; the latitude of a pass
is read from its file.  ``candidates.json`` records the choice.

Data: NASA SPDF, the TOPIST group (B. W. Reinisch, University of Massachusetts Lowell) and the GSFC
digitisation of the ISIS ionograms (R. F. Benson); public domain, with acknowledgement.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np

from tss.data import cache
from tss.data import spdf_topist as tp
from tss.data.base import FetchError

CELLS = (("OTT_45N_284E", 1976), ("OTT_45N_284E", 1979), ("RES_75N_265E", 1975), ("QUI_01S_281E", 1978))
PER_CELL = 40
RUNS_PER_CELL = 8       # second sample: runs of consecutive listing entries (22 s apart at Ottawa), for the pass-level test
RUN_LEN = 5


def _dir() -> Path:
    return cache.source_dir(tp.SOURCE)


def listings() -> None:
    d = _dir()
    for stn, y in CELLS:
        year = cache.download(f"{tp.TOPIST_URL}{stn}/isis2/{y}/", d / f"index_{stn}_isis2_{y}.html", source=tp.SOURCE, min_interval_s=2.0)
        for m in re.findall(r'href="(\d\d)/"', year.read_text()):
            p = cache.download(f"{tp.TOPIST_URL}{stn}/isis2/{y}/{m}/", d / f"index_{stn}_isis2_{y}_{m}.html", source=tp.SOURCE,
                               min_interval_s=2.0)
            print(stn, y, m, len(re.findall(r'href="\d{7}T\d{6}_', p.read_text())), "files,", p.stat().st_size, "bytes")


def candidates() -> None:
    d = _dir()
    cand: list[list] = []
    for stn, y in CELLS:
        files: list[tuple[str, str]] = []
        for p in sorted(d.glob(f"index_{stn}_isis2_{y}_??.html")):
            files += [(p.stem[-2:], f) for f in re.findall(r'href="(\d{7}T\d{6}_[^"]+)"', p.read_text())]
        files.sort(key=lambda t: t[1])
        idx = np.unique(np.round(np.linspace(0, len(files) - 1, PER_CELL)).astype(int))
        cand += [[stn, y, files[i][0], files[i][1]] for i in idx]
        print(stn, y, len(files), "listed,", len(idx), "taken")
    total = 0
    for stn, y, m, name in cand:
        total += tp.fetch_topist(stn, y, m, name).stat().st_size
    (d / "candidates.json").write_text(json.dumps(cand), encoding="utf-8")
    print(len(cand), "files,", total, "bytes")


def candidates2() -> None:
    """The second sample, for a test that was not used to design the O/X methods.

    Per cell, ``RUNS_PER_CELL`` runs of ``RUN_LEN`` consecutive listing entries, the run starts evenly spaced
    along the name-sorted listing and shifted half a step from the first sample.  A run that would contain a
    file of the first sample moves later until it does not.  Chosen from the listing alone, by position; the
    first sample's ``candidates.json`` is not touched, this one goes to ``candidates_b.json``.
    """
    d = _dir()
    first = {c[3] for c in json.loads((d / "candidates.json").read_text())}
    cand: list[list] = []
    for stn, y in CELLS:
        files: list[tuple[str, str]] = []
        for p in sorted(d.glob(f"index_{stn}_isis2_{y}_??.html")):
            files += [(p.stem[-2:], f) for f in re.findall(r'href="(\d{7}T\d{6}_[^"]+)"', p.read_text())]
        files.sort(key=lambda t: t[1])
        step = len(files) / RUNS_PER_CELL
        used: set[int] = set()
        for k in range(RUNS_PER_CELL):
            i = int(round((k + 0.5) * step)) - RUN_LEN // 2
            while i + RUN_LEN <= len(files) and (any(files[j][1] in first for j in range(i, i + RUN_LEN)) or used & set(range(i, i + RUN_LEN))):
                i += 1
            if i + RUN_LEN > len(files):
                continue
            used |= set(range(i, i + RUN_LEN))
            cand += [[stn, y, files[j][0], files[j][1]] for j in range(i, i + RUN_LEN)]
        print(stn, y, len(files), "listed,", sum(1 for c in cand if c[0] == stn and c[1] == y), "taken")
    (d / "candidates_b.json").write_text(json.dumps(cand), encoding="utf-8")
    total = 0
    for stn, y, m, name in cand:
        dest = d / "files_b" / name        # a folder of its own, so the studies on the first sample do not see these
        total += cache.download(f"{tp.TOPIST_URL}{stn}/isis2/{y}/{m}/{name}", dest, source=tp.SOURCE, min_interval_s=2.0).stat().st_size
    print(len(cand), "files,", total, "bytes")


def _fetch_os2(stn: str, y: int, ion: str, second: bool) -> Path:
    if not second:
        return tp.fetch_ionogram(stn, y, ion)
    return cache.download(f"{tp.IONOGRAM_URL}{stn}/isis2/{y}/{ion}", _dir() / "os2_b" / ion, source=tp.SOURCE, min_interval_s=2.0)


def os2(names: list[str], max_mb: float) -> None:
    cand = {c[3]: c for f in ("candidates.json", "candidates_b.json") if (_dir() / f).exists()
            for c in json.loads((_dir() / f).read_text())}
    second = {c[3] for c in json.loads((_dir() / "candidates_b.json").read_text())} if (_dir() / "candidates_b.json").exists() else set()
    total = 0.0
    for n in names:
        stn, y, _m, name = cand[n]
        sub = "os2_b" if name in second else "os2"
        have = [p for p in (_dir() / sub / v for v in tp.os2_names(name)) if p.exists()]
        if have:
            total += have[0].stat().st_size / 1e6
            continue
        if total > max_mb:
            print(f"stopping: {total:.1f} MB fetched, over the {max_mb} MB cap")
            return
        for ion in tp.os2_names(name):      # the station is in capitals in most names and in lower case in a few
            try:
                total += _fetch_os2(stn, y, ion, name in second).stat().st_size / 1e6
                break
            except FetchError as exc:
                print(f"{ion}: {str(exc)[:90]}")
        else:
            print(f"{name}: no ionogram under either name")
    print(f"{len(names)} ionograms, {total:.1f} MB in the cache")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("step", choices=("listings", "candidates", "candidates2", "os2"))
    ap.add_argument("names", nargs="*", help="TOPIST file names (step os2)")
    ap.add_argument("--max-mb", type=float, default=16.0, help="stop fetching ionograms past this total (default 16)")
    a = ap.parse_args(argv)
    {"listings": listings, "candidates": candidates, "candidates2": candidates2}.get(a.step, lambda: os2(a.names, a.max_mb))()
    return 0


if __name__ == "__main__":
    sys.exit(main())
