"""Layer: scripts
WP: WP6
Claims: C3
Status: implemented
Requirements: SCI-23

Bootstrap intervals of the depletion-walls verdict from the rows of a ``wp6_*_walls_exit`` pin.

Equatorial evening, rigid pairs, trace configuration, change-point rule.  The drift scatter is the sample standard deviation (ddof 1) of the pair
shifts divided by ``60 dt`` (m/s); the 95 per cent interval is the percentile interval of 5,000 resamples of the pairs, ``numpy.random.default_rng
(20261217)``.  ``entry`` is the entry edge over the pairs in which it was found, ``mean`` the mean of both edges' shifts over the pairs in which
both were found.  The pairs come from the study's own :func:`pass_edges` and :func:`pair_shifts`, so the point values equal the pin's pair table.

Usage: python scripts/walls_bootstrap.py PIN_FOLDER_NAME   (e.g. wp6_startdefaults_walls_exit; read from ``data/reference``).
The method reproduces the Technical Volume's 45 to 81, 30 to 45 and 26 to 39 m/s on ``wp6_p6c_walls_exit`` and ``wp6_p6b_walls_exit``.
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

SEED = 20261217
RESAMPLES = 5000
DTS_MIN = (4.4, 8.7, 10.0)


def interval(u, *, resamples: int = RESAMPLES, seed: int = SEED):
    """The 95 per cent percentile interval of the standard deviation (ddof 1) of ``u`` over ``resamples`` resamples."""
    import numpy as np

    rng = np.random.default_rng(seed)
    n = len(u)
    sd = np.empty(resamples)
    for b in range(resamples):
        sd[b] = np.std(u[rng.integers(0, n, n)], ddof=1)
    return np.percentile(sd, [2.5, 97.5])


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    import numpy as np
    import pandas as pd

    from tss.studies import wp5_route_two_walls as walls
    from tss.studies import wp5_route_two_walls_exit as exit_study

    base = Path(__file__).resolve().parents[1] / "data" / "reference" / argv[0]
    info = json.loads((base / "wp5_route_two_walls_exit.json").read_text(encoding="utf-8"))
    fields = walls.Settings.__dataclass_fields__
    s = walls.Settings(**{k: (tuple(v) if isinstance(v, list) else v) for k, v in info["settings"].items() if k in fields})
    rows = pd.read_csv(base / "wp5_route_two_walls_exit_rows.csv").to_dict("records")
    for r in rows:
        for k in ("flag_trace", "flag_second", "entry", "exit"):
            r[k] = False if isinstance(r[k], float) and math.isnan(r[k]) else bool(r[k])
    pairs = exit_study.pair_shifts(exit_study.pass_edges(rows, info["spacing_m"], s), s)
    pairs = [p for p in pairs if p["profile"] == "eq_evening_max" and p["config"] == "trace" and p["kind"] == "rigid" and abs(p["evolve"]) < 1e-9]
    print(f"{argv[0]}: {len(pairs)} rigid pairs")
    for estimator in ("entry", "mean"):
        d = np.array([p[f"{estimator}_m"] for p in pairs])
        for dt in DTS_MIN:
            u = d / (60.0 * dt)
            u = u[np.isfinite(u)]
            lo, hi = interval(u)
            print(f"{estimator:6s} {dt:4.1f} min  n={u.size:3d}  std {np.std(u, ddof=1):6.1f} m/s  95 % {lo:5.1f} to {hi:5.1f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
