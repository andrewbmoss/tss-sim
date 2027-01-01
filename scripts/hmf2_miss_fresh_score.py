"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

Score the fixed hmF2-miss flag rules on a fresh scene draw, and say what the flag keeps (1 January 2027).

    python scripts/hmf2_miss_fresh_score.py --fresh results/hmf2_fresh_draw --out data/exploratory/hmf2_misses

The rules are those of ``hmf2_miss_freeze.py`` (``flag_rules_frozen.json``), fitted on the pinned sweep before the fresh scenes existed.  The
fresh draw is a ``trade_space`` run of the eight 10 m cells at 500 and 700 km with ``sample_seed`` 2027 (the pin used 17) and 200 scenes per
cell, so orbit samples, scene choice and noise are new.  For each rule and budget and each altitude: the share of the misses (|hmF2 error|
over 50 and over 100 km) that the flag catches, the share of the good scenes it throws away, the share of the scenes kept, and the RMS and
median of the hmF2 and foF2 errors of the kept profiles beside those of all profiles.  Scene weights throughout (the band probabilities);
the interval is a 95 % bootstrap over scenes.  ``fresh_scenes.csv`` lists each scene's errors and flags (read by the link re-scoring).
The same table is written for the pinned scenes (``pinned_scenes.csv``), where the rules were fitted, so the two can be read side by side.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import wrms  # noqa: E402
from hmf2_miss_flags import features  # noqa: E402
from hmf2_miss_freeze import apply_rules  # noqa: E402

RULES = ["bound", "cusp_rms@10", "cusp_rms@20", "combined@10", "combined@20"]


def wmed(x: np.ndarray, w: np.ndarray) -> float:
    o = np.argsort(x)
    c = np.cumsum(w[o]) / w.sum()
    return float(x[o][min(np.searchsorted(c, 0.5), x.size - 1)])


def flagged_table(runs: pd.DataFrame, L: pd.DataFrame, rules: dict) -> pd.DataFrame:
    """The in-band scenes of 10 m cells with a delivered peak, their errors and the flags."""
    d = runs[runs.configuration.str.contains("_10m_") & ~runs.configuration.str.contains("_p\\d")].copy()
    d["cell"] = d.configuration
    d["alt_km"] = d.cell.str.extract(r"_(\d+)km_")[0].astype(int)
    d = d[d.alt_km.isin([500, 700])]
    d["ok"] = d.peak_estimate_delivered.astype(str).eq("True") & pd.to_numeric(d.hmf2_error_m, errors="coerce").notna() & (d.scene_band >= 1)
    d = d[d.ok].reset_index(drop=True)
    d["hm_err_km"] = d.hmf2_error_m.astype(float) / 1e3
    d["fo_err_frac"] = np.sqrt(1 + d.nmf2_error_fractional.astype(float)) - 1
    L = L.copy()
    L["plasma_freq_hz"] = pd.to_numeric(L.plasma_freq_hz, errors="coerce")
    F = features(d, L, cusp_fill_km=rules["cusp_fill_km"])
    fl = apply_rules(F, rules)
    for c in fl.columns:
        d[c] = fl[c].to_numpy()
    d["w"] = d.scene_weight.astype(float)
    return d


def _shares(ww: np.ndarray, f: np.ndarray, m: np.ndarray) -> tuple[float, float, float]:
    """Weighted share of the misses caught, of the good scenes thrown away, and of all scenes kept."""
    return (ww[f & m].sum() / max(ww[m].sum(), 1e-12), ww[f & ~m].sum() / max(ww[~m].sum(), 1e-12), ww[~f].sum() / ww.sum())


def score_table(d: pd.DataFrame, n_boot: int = 1000, seed: int = 7) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for alt in (500, 700, 0):
        s = d if alt == 0 else d[d.alt_km == alt]
        w = s.w.to_numpy()
        eh = s.hm_err_km.to_numpy()
        ef = 100 * s.fo_err_frac.to_numpy()
        for rule in RULES:
            fl = s[rule].to_numpy(bool)
            for miss_km in (50.0, 100.0):
                miss = np.abs(eh) > miss_km

                c, g, k = _shares(w, fl, miss)
                boot = np.array([_shares(w[ix], fl[ix], miss[ix]) for ix in (rng.integers(0, len(s), len(s)) for _ in range(n_boot))])
                keep = ~fl
                row = {"alt_km": alt or "both", "rule": rule, "miss_km": miss_km, "n_scenes": len(s), "n_misses": int(miss.sum()),
                       "caught": c, "caught_lo": np.percentile(boot[:, 0], 2.5), "caught_hi": np.percentile(boot[:, 0], 97.5),
                       "discarded": g, "discarded_lo": np.percentile(boot[:, 1], 2.5), "discarded_hi": np.percentile(boot[:, 1], 97.5),
                       "kept_share": k}
                if miss_km == 50.0:
                    row.update({"hm_rms_all": wrms(eh, w), "hm_med_all": wmed(np.abs(eh), w), "hm_rms_kept": wrms(eh[keep], w[keep]) if keep.any() else np.nan,
                                "hm_med_kept": wmed(np.abs(eh[keep]), w[keep]) if keep.any() else np.nan,
                                "fo_rms_all": wrms(ef, w), "fo_med_all": wmed(np.abs(ef), w), "fo_rms_kept": wrms(ef[keep], w[keep]) if keep.any() else np.nan,
                                "fo_med_kept": wmed(np.abs(ef[keep]), w[keep]) if keep.any() else np.nan})
                rows.append(row)
    return pd.DataFrame(rows)


def md(t: pd.DataFrame, cols: list[str]) -> str:
    t = t[cols]
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, r in t.iterrows():
        out.append("| " + " | ".join(f"{v:.3g}" if isinstance(v, float) else str(v) for v in r) + " |")
    return "\n".join(out)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--fresh", type=Path, default=Path("results/hmf2_fresh_draw"))
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--rules", type=Path, default=Path("data/exploratory/hmf2_misses/flag_rules_frozen.json"))
    ap.add_argument("--pin", type=Path, default=Path("data/reference/wp7_p3_sweep_defaults2"))
    a = ap.parse_args(argv)
    rules = json.loads(a.rules.read_text(encoding="utf-8"))
    res: dict[str, pd.DataFrame] = {}
    for tag, folder in (("fresh", a.fresh), ("pinned", a.pin)):
        runs = pd.read_csv(folder / "trade_space_runs.csv", low_memory=False)
        L = pd.read_csv(folder / "trade_space_levels.csv.gz", usecols=["cell", "run_id", "plasma_freq_hz"], low_memory=False) \
            if (folder / "trade_space_levels.csv.gz").exists() else None
        d = flagged_table(runs, L, rules)
        d.drop(columns=[c for c in d.columns if c in ("ne_true",)]).to_csv(a.out / f"{tag}_scenes.csv", index=False,
                                                                           columns=["cell", "index", "alt_km", "w", "hm_err_km", "fo_err_frac", "hmf2_sigma_m", *RULES])
        res[tag] = score_table(d)
        res[tag].to_csv(a.out / f"{tag}_score.csv", index=False)
    cols = ["alt_km", "rule", "n_scenes", "n_misses", "caught", "caught_lo", "caught_hi", "discarded", "discarded_lo", "discarded_hi", "kept_share"]
    cols_e = ["alt_km", "rule", "kept_share", "hm_rms_all", "hm_rms_kept", "hm_med_all", "hm_med_kept", "fo_rms_all", "fo_rms_kept", "fo_med_all", "fo_med_kept"]
    text = []
    for tag in ("fresh", "pinned"):
        t = res[tag]
        text.append(f"## {tag}: catches and costs (miss over 50 km)\n\n" + md(t[t.miss_km == 50.0], cols))
        text.append(f"\n## {tag}: catches and costs (miss over 100 km)\n\n" + md(t[t.miss_km == 100.0], cols))
        text.append(f"\n## {tag}: errors of the kept profiles (hmF2 in km, foF2 in per cent)\n\n" + md(t[t.miss_km == 50.0], cols_e))
    (a.out / "fresh_score.md").write_text("\n\n".join(text) + "\n", encoding="utf-8")
    print("\n\n".join(text))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
