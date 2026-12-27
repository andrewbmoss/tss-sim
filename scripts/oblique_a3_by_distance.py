"""Split the pinned oblique_a3_rates cases by wall distance and write the result to a derived folder.

Reads data/reference/oblique_a3_rates/oblique_a3_cases.csv (the pin is not changed) and writes
data/reference/oblique_a3_by_distance/{by_distance.json,summary.md}: contamination, flag detection and the median
height-error change for each wall distance and for the near walls (20 and 50 km) together, with Wilson and bootstrap
intervals.  No chain run is repeated.  Run from the repository root with the tss environment active.
"""

from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

from tss.studies.oblique_a3 import rates_by_distance

#: ``python scripts/oblique_a3_by_distance.py [pin_dir [out_dir]]``; the defaults are the 756-run pin and its by-distance folder.
PIN = Path(sys.argv[1] if len(sys.argv) > 1 else "data/reference/oblique_a3_rates")
OUT = Path(sys.argv[2] if len(sys.argv) > 2 else "data/reference/oblique_a3_by_distance")


def _load() -> list[dict]:
    rows = []
    for r in csv.DictReader(open(PIN / "oblique_a3_cases.csv", newline="")):
        r["flag"] = r["flag"] == "True"
        r["contaminated"] = r["contaminated"] == "True"
        r["error_change_m"] = float(r["error_change_m"])
        r["distance_km"] = float(r["distance_km"]) if r["distance_km"] else None
        rows.append(r)
    return rows


def _pc(d: dict) -> str:
    return f"{d['k']} of {d['n']}, {100 * d['rate']:.0f} % ({100 * d['lo']:.0f} to {100 * d['hi']:.0f} %)" if d["n"] else "n/a"


def main() -> None:
    res = rates_by_distance(_load())
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "by_distance.json").write_text(json.dumps(res, indent=1))
    man = json.loads((PIN / "manifest.json").read_text())
    lines = ["# oblique_a3_by_distance", "",
             f"Derived from the pinned cases of `{PIN.name}` ({len(_load())} runs, manifest commit "
             f"{man.get('git', {}).get('commit', man.get('commit', 'see manifest.json'))}).  No run is repeated.  "
             "Wilson 95 % intervals for the rates, a seeded bootstrap interval for the median.", "",
             "| Walls | contaminated | median height-error change, contaminated (km) | flagged, contaminated | flagged, other walls |",
             "|---|---|---|---|---|"]
    for k, v in res.items():
        m = v["median_error_change_contaminated_m"]
        med = f"{m['median'] / 1e3:.1f} ({m['lo'] / 1e3:.1f} to {m['hi'] / 1e3:.1f}), n = {m['n']}" if m["n"] else "n/a"
        lines.append(f"| {k} | {_pc(v['contaminated'])} | {med} | {_pc(v['detected_contaminated'])} | {_pc(v['flagged_other_walls'])} |")
    (OUT / "summary.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
