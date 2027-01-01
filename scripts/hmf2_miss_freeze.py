"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Fix the hmF2-miss flag rules from the pinned sweep, before any fresh scene is looked at (1 January 2027).

    python scripts/hmf2_miss_freeze.py --levels data/exploratory/hmf2_misses/levels10.pkl --out data/exploratory/hmf2_misses/flag_rules_frozen.json

Fitted on all in-band scenes of ``wp7_p3_sweep_defaults2`` (10 m antenna, 500 and 700 km, both altitudes pooled, scene weights), with a miss
defined as |hmF2 error| over 50 km.  Three rules, each with two budgets (the share of the good scenes it throws away: 10 and 20 %):

* ``bound``      the peak fit sits at its bound (no budget);
* ``cusp_rms``   the rms of the tracker's cusp fit is over a threshold (a missing cusp fit flags, at the pinned table's largest value);
* ``combined``   a ridge logistic score (ridge 1) on 21 standardised, winsorised quantities the retrieval reports, a flag when over a threshold.

The JSON holds everything needed to apply the rules to another run table (medians for missing values, winsorising limits, means, scales,
coefficients, thresholds); ``hmf2_miss_fresh_score.py`` applies it to scenes that none of these choices have seen.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import add_levels, load  # noqa: E402
from hmf2_miss_flags import _auc, _irls, _wq, features  # noqa: E402

BUDGETS = (0.10, 0.20)
RIDGE = 1.0


def apply_rules(F: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """Boolean flag columns (``bound``, ``cusp_rms@10``, ``cusp_rms@20``, ``combined@10``, ``combined@20``) for a feature table."""
    out = pd.DataFrame(index=F.index)
    out["bound"] = F["fit_at_bound"].to_numpy(float) > 0.5
    cols = rules["combined"]["features"]
    X = F[cols].to_numpy(float)
    X = np.where(np.isfinite(X), X, np.array(rules["combined"]["median"]))
    X = np.clip(X, np.array(rules["combined"]["lo"]), np.array(rules["combined"]["hi"]))
    Z = (X - np.array(rules["combined"]["mu"])) / np.array(rules["combined"]["sd"])
    s = np.hstack([np.ones((len(Z), 1)), Z]) @ np.array(rules["combined"]["beta"])
    x = F["cusp_rms_km"].to_numpy(float)
    for b in BUDGETS:
        k = f"{int(round(b * 100))}"
        out[f"cusp_rms@{k}"] = np.isfinite(x) & (rules["cusp_rms"]["sign"] * x > rules["cusp_rms"]["threshold"][k])
        out[f"combined@{k}"] = rules["combined"]["sign"] * s > rules["combined"]["threshold"][k]
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses/flag_rules_frozen.json"))
    a = ap.parse_args(argv)
    d = load()
    d = d[d.ok].reset_index(drop=True)
    L = pd.read_pickle(a.levels)
    L["plasma_freq_hz"] = pd.to_numeric(L.plasma_freq_hz, errors="coerce")
    d = add_levels(d, L)
    fill = float(d.cusp_rms_m.max() / 1e3)
    F = features(d, L, cusp_fill_km=fill)
    w = d.scene_weight.to_numpy(float)
    miss = (d.hm_err_km.abs() > 50.0).to_numpy()
    good = ~miss
    rules: dict = {"note": "fitted on all in-band scenes of wp7_p3_sweep_defaults2, 10 m, 500 and 700 km; miss = |hmF2 error| over 50 km",
                   "n_scenes": int(len(d)), "n_misses": int(miss.sum()), "budgets": list(BUDGETS), "cusp_fill_km": fill}
    x = F["cusp_rms_km"].to_numpy(float)
    sgn = 1.0 if _auc(x, miss) >= 0.5 else -1.0
    rules["cusp_rms"] = {"sign": sgn, "threshold": {f"{int(round(b * 100))}": _wq((sgn * x)[good], w[good], 1.0 - b) for b in BUDGETS}}
    cols = list(F.columns)
    X = F.to_numpy(float)
    med = np.nanmedian(X, axis=0)
    X = np.where(np.isfinite(X), X, med)
    lo, hi = np.percentile(X, 1, axis=0), np.percentile(X, 99, axis=0)
    X = np.clip(X, lo, hi)
    mu, sd = X.mean(0), X.std(0) + 1e-9
    Z = (X - mu) / sd
    beta = _irls(Z, miss.astype(float), w / w.mean(), ridge=RIDGE)
    s = np.hstack([np.ones((len(Z), 1)), Z]) @ beta
    sg = 1.0 if _auc(s, miss) >= 0.5 else -1.0
    rules["combined"] = {"features": cols, "median": med.tolist(), "lo": lo.tolist(), "hi": hi.tolist(), "mu": mu.tolist(), "sd": sd.tolist(), "beta": beta.tolist(),
                         "ridge": RIDGE, "sign": sg, "threshold": {f"{int(round(b * 100))}": _wq((sg * s)[good], w[good], 1.0 - b) for b in BUDGETS}}
    fl = apply_rules(F, rules)
    rules["in_sample"] = {c: {"caught": float(w[fl[c] & miss].sum() / w[miss].sum()), "discarded": float(w[fl[c] & good].sum() / w[good].sum())} for c in fl.columns}
    a.out.write_text(json.dumps(rules, indent=1), encoding="utf-8")
    print(json.dumps({k: rules[k] for k in ("n_scenes", "n_misses", "cusp_fill_km", "in_sample")}, indent=1))
    print("cusp_rms", rules["cusp_rms"])
    print("combined threshold", rules["combined"]["threshold"], "n features", len(cols))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
