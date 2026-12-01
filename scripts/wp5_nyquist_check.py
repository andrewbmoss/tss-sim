#!/usr/bin/env python3
"""Where the drift tier stops reading a tilted facet: the noise-free Nyquist limit of the tilt map.

    python scripts/wp5_nyquist_check.py OUT_DIR [--strict]

Report only (WP5 P4 step A1).  ``wp5_tilt_map`` flags a tilt as aliased above the Nyquist tilt of
``route_one_tilt_map.nyquist_tilt_deg``, which takes the facet's index as the satellite's and adds the
sweep's Doppler slope over the whole window.  The drift tier follows each sweep's beat, so what has to
stay inside the 22.5 Hz Nyquist limit of the 45 Hz drift mode is, to first order, the facet's own
Doppler ``2 f mu_f v_s sin(a) / c``.  This script reads tilted plasma facets noise free (L1, the bare
receiver and the drift tier, no noise, oscillator or leakage) at tilts across that limit, for the three
estimators, and tabulates the read over the straight-track bias law next to the facet's Doppler.

OUTPUT
------
``nyquist_check.csv``, ``summary.md`` and ``manifest.json``.  About two minutes on one process.
"""

from __future__ import annotations

import argparse
import csv
import math
from pathlib import Path

import numpy as np

from tss.constants import C_LIGHT

# (frequency MHz, mu_f, tilts deg): the points of the tilt map that sit above or near its Nyquist tilt,
# and one clear case on each side.
POINTS: tuple[tuple[float, float, tuple[float, ...]], ...] = (
    (3.0, 0.8, (1.0, 3.0, 5.0)),
    (10.0, 0.8, (1.0, 2.0, 3.0, 3.1, 3.2, 3.5, 4.0, 5.0)),
    (10.0, 0.5, (3.0, 4.0, 4.5, 5.0, 6.0)),
    (10.0, 0.25, (3.0, 5.0, 6.0, 8.0)),
    (20.0, 0.8, (0.3, 0.5, 0.8, 1.0, 1.5, 2.0, 3.0)),
    (20.0, 0.5, (0.3, 0.5, 1.0, 3.0)),
)
ESTIMATORS = ("pinned", "joint", "joint_fading")
NYQUIST_HZ = 22.5  # half the 45 Hz repetition


def read_noise_free(f_mhz: float, mu_f: float, tilt_deg: float, estimator: str) -> dict[str, float]:
    """The drift error of one noise-free tilted plasma facet, and the bias law for it."""
    from tss.l3_signal.drift import DriftProcessing
    from tss.studies import wp5_route_one as W
    from tss.studies import wp5_tilt_map as T

    setup = W.scene_setup(T.scene(f_mhz, mu_f, tilt_deg))
    got = W._straight(setup)
    prod = DriftProcessing(prior=W._prior("plasma"), estimator=estimator).process_sequence(got["base"])
    err = math.nan
    if len(prod.echo_id):
        j = int(np.argmax(prod.flags["detection"]["excess_db"]))
        err = float(prod.products["drift_mps"][j]) - float(setup.truth_mps)
    return {"bias_mps": float(setup.bias_mps), "err_mps": err,
            "tilt_doppler_hz": 2.0 * f_mhz * 1e6 * mu_f * W.V_S * math.sin(math.radians(tilt_deg)) / C_LIGHT}


def main(argv: list[str] | None = None) -> None:
    from tss.provenance import Manifest, check_clean

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("out", type=Path)
    ap.add_argument("--strict", action="store_true", help="refuse a dirty working tree")
    a = ap.parse_args(argv)
    check_clean(strict=a.strict)
    manifest = Manifest(study="wp5_nyquist_check", config={"points": [list(p[:2]) + [list(p[2])] for p in POINTS]},
                        seed=0)
    a.out.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, object]] = []
    for f_mhz, mu_f, tilts in POINTS:
        for tilt in tilts:
            row: dict[str, object] = {"f_mhz": f_mhz, "mu_f": mu_f, "tilt_deg": tilt}
            for est in ESTIMATORS:
                got = read_noise_free(f_mhz, mu_f, tilt, est)
                row.update({"bias_mps": got["bias_mps"], "tilt_doppler_hz": got["tilt_doppler_hz"],
                            f"err_{est}_mps": got["err_mps"],
                            f"read_over_bias_{est}": got["err_mps"] / got["bias_mps"] if got["bias_mps"] else math.nan})
            row["inside_nyquist"] = bool(row["tilt_doppler_hz"] < NYQUIST_HZ)
            rows.append(row)
            print(f"{f_mhz:g} MHz mu_f {mu_f:g} tilt {tilt:g}: {row['tilt_doppler_hz']:.1f} Hz, "
                  f"joint_fading {row['read_over_bias_joint_fading']:.3f}", flush=True)
    path = a.out / "nyquist_check.csv"
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    cols = ["f_mhz", "mu_f", "tilt_deg", "tilt_doppler_hz", "bias_mps",
            *[f"read_over_bias_{e}" for e in ESTIMATORS]]
    lines = ["# wp5_nyquist_check: the noise-free read of a tilted facet across the Nyquist limit", "",
             "Read over bias: 1 is the straight-track bias law; empty is no echo formed or declined.  The "
             "facet Doppler is `2 f mu_f v_s sin(tilt) / c`; the Nyquist limit is 22.5 Hz.", "",
             "| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows:
        lines.append("| " + " | ".join("-" if isinstance(r[c], float) and math.isnan(r[c]) else
                                       (f"{r[c]:.4g}" if isinstance(r[c], float) else str(r[c])) for c in cols) + " |")
    summary = a.out / "summary.md"
    summary.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    manifest.outputs = [str(path), str(summary)]
    manifest.write(a.out)
    print(f"written to {a.out}")


if __name__ == "__main__":
    main()
