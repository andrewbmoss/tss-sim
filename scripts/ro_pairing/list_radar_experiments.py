"""List Madrigal ISR experiments per radar and year (no identity needed, no data taken).

Writes data/external/ro_pairing/experiments.csv under the data cache root.
"""
from __future__ import annotations

import csv
import sys
from datetime import datetime, timezone
from pathlib import Path

from tss.data import madrigal as m
from tss.data.cache import cache_root

RADARS = {"millstone_zenith": 32, "millstone_steerable": 31, "millstone_is": 30,
          "jicamarca": 10, "arecibo_line": 20, "arecibo_greg": 21,
          "poker_flat": 61, "resolute_n": 91, "resolute_s": 92, "sondrestrom": 80}

def main(y0: int = 2006, y1: int = 2026) -> None:
    out_dir = cache_root() / "ro_pairing"
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    # One request per radar and five-year span: the server takes about 30 s a request.
    spans = [(y, min(y + 5, y1 + 1)) for y in range(y0, y1 + 1, 5)]
    for name, code in RADARS.items():
        for a, b in spans:
            try:
                exps = m.list_experiments(code, datetime(a, 1, 1), datetime(b, 1, 1))
            except Exception as e:  # report and continue
                print(name, a, b, "ERR", str(e)[:80], flush=True)
                continue
            for e in exps:
                rows.append([name, code, e.start.year, e.id, e.start.isoformat(), e.end.isoformat(),
                             round((e.end - e.start).total_seconds() / 3600, 2), e.name, e.is_local, e.path])
            print(name, a, b, len(exps), flush=True)
    with open(out_dir / "experiments.csv", "w", newline="", encoding="utf8") as f:
        w = csv.writer(f)
        w.writerow(["radar", "code", "year", "exp_id", "start", "end", "hours", "name", "is_local", "path"])
        w.writerows(rows)
    print("rows", len(rows))

if __name__ == "__main__":
    main()
