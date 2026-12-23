#!/usr/bin/env python3
"""How often the stated sigma of the fading fit covers the error: read from a pinned route-one study.

    python scripts/wp5_sigma_coverage.py [OUT_DIR] [--pin data/reference/wp5_route_one_follow]

Report only (code review B-M05, ``docs/drift-tier.md`` section 26).  No study is run and nothing under
``data/reference`` is written.  The script reads the per-echo table of a pinned ``wp5_route_one`` study
and, for the echoes the ``joint_fading`` estimator formed, with fading on, in the Monte Carlo block, counts
how many errors against the truth fall within 1 and within 2 of the echo's own ``drift_sigma_mps``.  The
cells are the SNR per sweep (10 and 20 dB) and the scene group.  Only untilted groups are read: a tilted
facet carries a bias that the stated sigma is not meant to cover.

A calibrated Gaussian sigma gives 0.683 within 1 sigma and 0.954 within 2.  The binomial standard error of
a share ``p`` over ``n`` echoes is ``sqrt(p (1 - p) / n)``.  Echoes of one cell are not all independent
(several scenes share a group), so the standard error is a lower bound on the scatter between cells.

OUTPUT
------
``sigma_coverage.csv`` and ``summary.md`` in OUT_DIR (default ``results/wp5_sigma_coverage``, not tracked).
A few seconds on one process.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import math
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_PIN = ROOT / "data" / "reference" / "wp5_route_one_follow"
LEVELS = ("10.0", "20.0")
GROUPS = ("A_untilted", "E_budget")
EXPECT_1, EXPECT_2 = 0.6827, 0.9545
FIELDS = ("level_db", "group", "n", "within_1", "se_1", "within_2", "se_2", "sigma_median_mps", "rms_error_mps")


def _se(p: float, n: int) -> float:
    return math.sqrt(p * (1.0 - p) / n) if n else float("nan")


def read_rows(pin: Path) -> list[dict[str, str]]:
    """The per-echo table of a pinned route-one study."""
    files = sorted(pin.glob("*echoes.csv.gz"))
    if not files:
        raise FileNotFoundError(f"no *echoes.csv.gz in {pin}")
    with gzip.open(files[0], "rt", newline="") as fh:
        return list(csv.DictReader(fh))


def coverage(rows: list[dict[str, str]], levels=LEVELS, groups=GROUPS) -> list[dict[str, float | str]]:
    """Coverage of ``drift_sigma_mps`` by cell: formed ``joint_fading`` echoes, fading on, Monte Carlo block."""
    cells: dict[tuple[str, str], list[tuple[float, float]]] = defaultdict(list)
    for r in rows:
        if r["estimator"] != "joint_fading" or r["block"] != "monte_carlo":
            continue
        if r["formed"] not in ("True", "1", "true") or r["tau_c_s"] == "nan":
            continue
        if r["level_db"] not in levels or r["group"] not in groups:
            continue
        try:
            err, sig = float(r["err_mps"]), float(r["drift_sigma_mps"])
        except ValueError:
            continue
        if math.isfinite(err) and math.isfinite(sig) and sig > 0.0:
            cells[(r["level_db"], r["group"])].append((err, sig))
    out = []
    for (level, group), v in sorted(cells.items()):
        n = len(v)
        p1 = sum(abs(e) <= s for e, s in v) / n
        p2 = sum(abs(e) <= 2.0 * s for e, s in v) / n
        sig = sorted(s for _, s in v)
        out.append({"level_db": level, "group": group, "n": n,
                    "within_1": p1, "se_1": _se(p1, n), "within_2": p2, "se_2": _se(p2, n),
                    "sigma_median_mps": sig[n // 2] if n % 2 else 0.5 * (sig[n // 2 - 1] + sig[n // 2]),
                    "rms_error_mps": math.sqrt(sum(e * e for e, _ in v) / n)})
    return out


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", nargs="?", default=str(ROOT / "results" / "wp5_sigma_coverage"))
    ap.add_argument("--pin", default=str(DEFAULT_PIN))
    a = ap.parse_args(argv)
    pin, out = Path(a.pin), Path(a.out)
    table = coverage(read_rows(pin))
    out.mkdir(parents=True, exist_ok=True)
    with open(out / "sigma_coverage.csv", "w", newline="") as fh:
        w = csv.DictWriter(fh, FIELDS)
        w.writeheader()
        w.writerows({k: (f"{v:.4g}" if isinstance(v, float) else v) for k, v in row.items()} for row in table)
    lines = [f"# Coverage of the stated sigma, read from `{pin.name}`", "",
             f"A calibrated sigma gives {EXPECT_1:.3f} within 1 sigma and {EXPECT_2:.3f} within 2.", "",
             "| SNR per sweep, dB | Group | n | Within 1 sigma | Within 2 sigma | Median stated sigma, m/s | RMS error, m/s |",
             "|---|---|---|---|---|---|---|"]
    for r in table:
        lines.append(f"| {float(r['level_db']):.0f} | {r['group']} | {r['n']} | {r['within_1']:.2f} +/- {r['se_1']:.2f} "
                     f"| {r['within_2']:.2f} +/- {r['se_2']:.2f} | {r['sigma_median_mps']:.1f} | {r['rms_error_mps']:.1f} |")
    (out / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
