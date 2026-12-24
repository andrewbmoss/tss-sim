"""Draw the held-out ISIS-1 records for the lamina-law test (protocol of 2026-12-23, written before any held-out run).

    python scripts/lamina_law_heldout_draw.py --out results/lamina_law_heldout_indices.json [--tss-main PATH] [--gpeak PATH]

Records: the quality 4 to 9 selection of ``isis1_retrieval`` (7790), less every record used for design or testing before:

* the 400-record development sample (``wp6_campaign``, ``sample_seed`` 20261105), which holds everything of ``wp6_start_fix``,
  ``wp6_late_start`` and ``wp6_low_start`` (checked: those sets are subsets of it);
* the two ``wp6_start_unseen`` draws (200 records each with an archive f_N under 1.2 MHz, seeds 20261211 and 20261212);
* the records of the trace-end work: the 182 ground-anchored runs, the 200-record design draw and the 400-record test draw
  (``trace_end_refine/indices.json``) and the 220 records of ``wp6_peak_ground440``;
* the peak-stop design and held-out tests use ISIS-2 ionograms and remove no ISIS-1 record.

800 are drawn from what is left: ``numpy.random.default_rng(20261224).choice(len(pool), 800, replace=False)``, sorted, indices
into the selection.  Prints the count each study removes (and how many are new beyond the earlier ones) and writes the draw.
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import numpy as np

SEED = 20261224
N = 800


def peak_csv_indices(path: Path) -> set[int]:
    with open(path, encoding="utf-8") as fh:
        return {int(r["index"]) for r in csv.DictReader(fh) if r["case"].startswith("isis_")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tss-main", type=Path, default=Path(r"C:\Users\Andrew\PhD\tss-sim"))
    ap.add_argument("--gpeak", type=Path, default=Path(r"C:\Users\Andrew\PhD\tss-sim-gpeak"))
    ns = ap.parse_args(argv)

    from tss.studies import isis1_retrieval as iso
    from tss.studies import wp6_campaign as wc
    from tss.studies import wp6_late_start as ls
    from tss.studies import wp6_start_unseen as su

    records = iso.select_records(list(su.QUALITIES))
    n_rec = len(records)
    fn = [float(r.plasma_freq_sat_mhz) for r in records]
    dev = set(wc.isis_sample_indices(n_rec, wc.ISIS_SAMPLE, wc.ISIS_SAMPLE_SEED))
    removed: dict[str, set[int]] = {"development sample (seed 20261105)": dev}

    root = Path.cwd()
    sets = ls.case_sets(ls.read_pinned(root / "data" / "reference" / ls.PINNED_RUNS))
    late = {i for k in ("exposed", "control") for i in sets[k]}
    removed["wp6_late_start / wp6_low_start / wp6_start_fix (exposed and controls)"] = late

    taken = set(dev)
    unseen = []
    for seed in (*su.EARLIER_SEEDS, su.SEED):
        d = set(su.unseen_indices(fn, sample=taken, below_mhz=su.BELOW_MHZ, n=su.N_RECORDS, seed=int(seed)))
        unseen.append(d)
        taken |= d
    removed["wp6_start_unseen draws (seeds 20261211, 20261212)"] = set().union(*unseen)

    gp = ns.gpeak / "results"
    removed["trace-end: 182 ground-anchored runs"] = peak_csv_indices(gp / "wp6_peak_ground_anchored" / "wp6_peak_runs.csv")
    ind = json.loads((gp / "trace_end_refine" / "indices.json").read_text(encoding="utf-8"))
    removed["trace-end: design draw (200)"] = {int(i) for i in ind["design"]}
    removed["trace-end: test draw (400)"] = {int(i) for i in ind["test"]}
    g440 = ns.tss_main / "results" / "wp6_peak_ground440" / "wp6_peak_runs.csv"
    removed["trace-end: wp6_peak_ground440"] = peak_csv_indices(g440)
    removed["peak-stop design and held-out tests (ISIS-2 ionograms)"] = set()

    used: set[int] = set()
    lines = []
    for name, s in removed.items():
        bad = sorted(i for i in s if not 0 <= i < n_rec)
        if bad:
            raise SystemExit(f"{name}: indices outside the selection: {bad[:5]}")
        new = len(s - used)
        lines.append({"study": name, "records": len(s), "new_beyond_earlier": new})
        used |= s
    pool = sorted(set(range(n_rec)) - used)
    pick = np.random.default_rng(SEED).choice(len(pool), size=N, replace=False)
    chosen = sorted(pool[int(k)] for k in pick)
    late_in_dev = late <= dev
    out = {"seed": SEED, "n": N, "selection_size": n_rec, "removed": lines, "removed_total": len(used), "pool": len(pool),
           "late_start_subset_of_dev": bool(late_in_dev), "indices": chosen}
    ns.out.parent.mkdir(parents=True, exist_ok=True)
    ns.out.write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(f"selection {n_rec}; removed {len(used)}; pool {len(pool)}; drew {len(chosen)}; late-start sets inside dev sample: {late_in_dev}")
    for ln in lines:
        print(f"  {ln['study']}: {ln['records']} (new {ln['new_beyond_earlier']})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
