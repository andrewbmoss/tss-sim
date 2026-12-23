"""The sample split of the lamina-law calibration: which records calibrate and which only check.

    python scripts/lamina_law_calibration_split.py --out results/lamina_law_calibration_split.json

Written before any record-based calibration is run, and never changed after.  The two sets share no record and no seed:

* **calibration**: the half of the 400-record development sample (seed 20261105, sorted, every second index from the
  second) that the reduced coverage run did not use, and the Chapman noise seeds 6 to 10.
* **check**: 200 records drawn (``numpy.random.default_rng(20261226)``, sorted) from the 800 held-out records of
  ``results/lamina_law_heldout_indices.json``, and the Chapman noise seeds 1 to 5.  The held-out records were used for the
  SCI-05 and SCI-07 test of the lamina law but for no sigma and no table, so they are acceptable for a coverage check.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np

from tss.studies import wp6_campaign as wc
from tss.studies.isis1_retrieval import select_records

CHECK_SEED = 20261226
N_CHECK = 200


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--heldout", type=Path, default=Path("results/lamina_law_heldout_indices.json"))
    a = ap.parse_args(argv)
    n = len(select_records([4, 5, 6, 7, 8, 9]))
    dev = wc.isis_sample_indices(n, wc.ISIS_SAMPLE, wc.ISIS_SAMPLE_SEED)
    held = [int(i) for i in json.loads(a.heldout.read_text(encoding="utf-8"))["indices"]]
    check = sorted(int(i) for i in np.random.default_rng(CHECK_SEED).choice(held, N_CHECK, replace=False))
    out = {
        "n_records_in_selection": n,
        "calibration": {"isis1_indices": dev[1::2], "chapman_seeds": [6, 7, 8, 9, 10],
                        "rule": "dev sample (seed 20261105) sorted, indices 1, 3, 5, ...: the half the reduced coverage run (indices 0, 2, 4, ...) did not use"},
        "check": {"isis1_indices": check, "chapman_seeds": [1, 2, 3, 4, 5], "draw_seed": CHECK_SEED,
                  "rule": f"{N_CHECK} of the 800 held-out indices, numpy default_rng({CHECK_SEED}).choice without replacement, sorted"},
        "overlap_isis1": sorted(set(dev[1::2]) & set(check)),
        "overlap_with_reduced_run_half": sorted(set(dev[0::2]) & set(check)),
    }
    assert not out["overlap_isis1"] and not out["overlap_with_reduced_run_half"], "the sets must not share a record"
    a.out.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(out, indent=1) + "\n"
    a.out.write_text(text, encoding="utf-8")
    print(f"wrote {a.out}: calibration {len(dev[1::2])} records, check {len(check)}; sha256 {hashlib.sha256(text.encode()).hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
