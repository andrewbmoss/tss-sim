"""Fetch electron-density profiles from Madrigal for the files listed under <root>/experiments/files.

One isprint request per file, whole file, parameters below.  Identity comes from the TSS_MADRIGAL_*
environment variables, never from a file.  Usage: fetch_radar_profiles.py <root> <kindat,kindat> [max_files] [files_sub]
"""
from __future__ import annotations

import sys
import time
from pathlib import Path

from tss.data import madrigal as m

PARMS = ["YEAR", "MONTH", "DAY", "HOUR", "MIN", "SEC", "GDALT", "GDLAT", "GLON", "AZM", "ELM", "NE", "DNE"]


def main(root: str, kindats: str, max_files: str = "0", files_sub: str = "experiments/files") -> None:
    root_p = Path(root)
    want = {int(k) for k in kindats.split(",")}
    n = 0
    for f in sorted((root_p / files_sub).glob("files_*.txt")):
        for line in f.read_text(encoding="utf8").splitlines():
            parts = line.split(",")
            if len(parts) < 7 or not parts[1].strip().isdigit() or int(parts[1]) not in want:
                continue
            ef = m.ExperimentFile(name=parts[0], kindat=int(parts[1]), description=parts[2],
                                  category=int(parts[3] or 0), status=parts[4], permission=int(parts[5] or 0),
                                  doi=parts[6])
            t = time.time()
            try:
                table, path = m.isprint(ef, PARMS)
                print(f.stem, ef.basename, "rows", len(table.times) if table.times is not None else "?",
                      round(time.time() - t, 1), "s", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f.stem, ef.basename, "ERR", str(e)[:200].replace("\n", " "), flush=True)
            n += 1
            if int(max_files) and n >= int(max_files):
                return
            time.sleep(2)


if __name__ == "__main__":
    main(*sys.argv[1:])
