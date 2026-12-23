"""Layer: data
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01

Download the ISIS OS2 ionograms of ``config/studies/isr_echo_census_cases.csv`` from the NASA SPDF.

``python scripts/fetch_isis_os2_cases.py [--out FOLDER]``; files already there are left alone.  The default folder is
the one ``tss study isr_echo_census`` reads.
"""

from __future__ import annotations

import argparse
import csv
import time
import urllib.request
from pathlib import Path

from tss.config import repo_root
from tss.data import cache
from tss.provenance import file_digest

BASE = "https://spdf.gsfc.nasa.gov/pub/data/isis/topside_sounder/ionogram_os2bin"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[1])
    ap.add_argument("--out", type=Path, default=cache.source_dir("spdf_isis_os2") / "files")
    args = ap.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    with (repo_root() / "config" / "studies" / "isr_echo_census_cases.csv").open(newline="", encoding="utf-8") as fh:
        cases = list(csv.DictReader(fh))
    bad = 0
    for case in cases:
        target = args.out / case["file"]
        if not target.exists():
            url = f"{BASE}/{case['station_dir']}/{case['satellite']}/{case['year']}/{case['file']}"
            request = urllib.request.Request(url, headers={"User-Agent": "tss-sim-research/1.0 (academic)"})
            with urllib.request.urlopen(request, timeout=90) as response:  # noqa: S310 - a fixed https host
                target.write_bytes(response.read())
            time.sleep(0.5)
        if file_digest(target) != case["sha256"]:
            print(f"{case['file']}: sha256 differs from the case list")
            bad += 1
    print(f"{len(cases)} cases in {args.out}, {bad} differ")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
