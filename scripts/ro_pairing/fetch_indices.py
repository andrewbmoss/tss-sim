"""Fetch F10.7 and Kp for the days of each radar file through Madrigal's derived geophysical parameters.

One small isprint request per file (altitude filter to a single gate).  Writes <root>/indices.csv
with date, F10.7 (sfu, Madrigal's value) and the largest Kp in the 3 h before each record.
Identity from the TSS_MADRIGAL_* environment variables.  Usage: fetch_indices.py <root> [max_files] [files_sub] [kindats]
Existing rows of <root>/indices.csv are kept, so that several radars can be added in turn.
"""
from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

from tss.data import madrigal as m


def main(root: str, max_files: str = "0", files_sub: str = "experiments/files", kindats: str = "1800,1801,1802") -> None:
    root_p = Path(root)
    rows = {}
    want = {int(k) for k in kindats.split(",")}
    old = root_p / "indices.csv"
    if old.exists():
        for r in csv.DictReader(open(old)):
            rows[(int(r["year"]), int(r["month"]), int(r["day"]), int(r["hour"]))] = (float(r["f107"]), float(r["kp"]))
    n = 0
    for f in sorted((root_p / files_sub).glob("files_*.txt")):
        for line in f.read_text(encoding="utf8").splitlines():
            p = line.split(",")
            if len(p) < 7 or not p[1].strip().isdigit() or int(p[1]) not in want:
                continue
            ef = m.ExperimentFile(name=p[0], kindat=int(p[1]), description=p[2], category=int(p[3] or 0),
                                  status=p[4], permission=int(p[5] or 0), doi=p[6])
            try:
                table, _ = m.isprint(ef, ["YEAR", "MONTH", "DAY", "HOUR", "MIN", "SEC", "F10.7", "KP"],
                                     extra_filters="filter=gdalt,300,320")
            except Exception as e:  # noqa: BLE001
                print(ef.basename, "ERR", str(e)[:160].replace("\n", " "), flush=True)
                continue
            d = table.data
            for i in range(len(table)):
                key = (int(d["YEAR"][i]), int(d["MONTH"][i]), int(d["DAY"][i]), int(d["HOUR"][i]))
                rows[key] = (float(d["F10.7"][i]), float(d["KP"][i]))
            print(ef.basename, len(table), flush=True)
            n += 1
            if int(max_files) and n >= int(max_files):
                break
            time.sleep(2)
    with open(root_p / "indices.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["year", "month", "day", "hour", "f107", "kp"])
        for k in sorted(rows):
            w.writerow([*k, *rows[k]])
    print("hours", len(rows))


if __name__ == "__main__":
    main(*sys.argv[1:5])
