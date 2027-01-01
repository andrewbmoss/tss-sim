"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

How well quantities the instrument already reports flag an hmF2 miss, scored on scenes held out from the choice of threshold (1 January 2027).

    python scripts/hmf2_miss_flags.py --out data/exploratory/hmf2_misses

From the stored runs of ``wp7_p3_sweep_defaults2`` (10 m, 500 and 700 km, in-band scenes, no chain is run).  A *miss* is a scene whose hmF2
error is over 50 km in magnitude (also 100 km); a *good* scene is any other.  A flag is a quantity the instrument reports, with a direction
(a larger value flags, or a smaller one); the direction and the threshold are chosen on a random half of the scenes (stratified by
altitude) as the value that throws away a stated share of the good scenes of that half, and are scored on the other half: the share of the
misses it catches, the share of the good scenes it throws away, and the RMS hmF2 error of what is kept.  200 random splits; the table gives
the mean and the 5th to 95th percentile of the scores on the held-out half.  The same is done choosing at one altitude and scoring at the
other.  A combined score (a logistic regression on the standardised quantities, fitted on the chosen half) is scored the same way.
Nothing the instrument does not have (the truth, the oracle cut) enters a flag.
"""

from __future__ import annotations

import argparse
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import add_levels, load, wrms  # noqa: E402

SWEEP_TOP_HZ = 20.0e6
warnings.filterwarnings("ignore", message="Mean of empty slice")


def features(d: pd.DataFrame, L: pd.DataFrame | None, cusp_fill_km: float | None = None) -> pd.DataFrame:
    """The instrument-side quantities of each run (no truth).  ``cusp_fill_km`` is the value for a run with no cusp fit (default: the table's largest)."""
    f = pd.DataFrame(index=d.index)
    f["hmf2_sigma_km"] = d.hmf2_sigma_m / 1e3
    f["fit_sigma_km"] = d.fit_sigma_hmf2_m / 1e3
    f["model_spread_km"] = d.model_spread_hmf2_m / 1e3
    f["chi2_per_dof"] = d.chi2_per_dof
    f["gap_scale_heights"] = d.gap_scale_heights
    f["gap_km"] = d.gap_m / 1e3
    f["fit_at_bound"] = d.fit_at_bound.astype(str).eq("True").astype(float)
    f["fo_disagree_flag"] = d.fo_disagree.astype(str).eq("True").astype(float)
    fo_c, fo_g = d.fo_cusp_hz, d.fo_ground_hz
    f["fo_cusp_vs_ground"] = ((fo_c - fo_g).abs() / fo_c).fillna(1.0)
    f["cusp_rms_km"] = (d.cusp_rms_m / 1e3).fillna(d.cusp_rms_m.max() / 1e3 if cusp_fill_km is None else cusp_fill_km)
    f["cusp_n_dropped"] = d.cusp_n_dropped.fillna(4)
    f["lowest_retrieved_km"] = d.lowest_retrieved_alt_m / 1e3
    f["hmf2_est_km"] = d.hmf2_est_m / 1e3
    f["nmf2_rel_sigma"] = d.nmf2_sigma / d.nmf2_est
    f["fo_rel_sigma"] = (d.fo_sigma_hz / d.fo_used_hz).fillna(1.0)
    f["scale_height_km"] = d.scale_height_m / 1e3
    f["fo_used_mhz"] = d.fo_used_hz / 1e6
    f["start_mhz"] = d.f0_hz / 1e6
    f["n_traced"] = d.n_traced
    if L is not None:
        top = L.groupby(["cell", "run_id"]).plasma_freq_hz.max().rename("f_top_hz").reset_index()
        m = d[["cell", "run_id"]].merge(top, on=["cell", "run_id"], how="left")
        f["f_top_over_sweep_top"] = (m.f_top_hz / SWEEP_TOP_HZ).to_numpy()
        f["fo_extrapolation"] = ((d.fo_used_hz - m.f_top_hz) / m.f_top_hz).to_numpy()
    return f


def _auc(x: np.ndarray, y: np.ndarray) -> float:
    """Probability that a random miss (y true) has a larger x than a random good scene (ties half)."""
    ok = np.isfinite(x)
    x, y = x[ok], y[ok]
    if y.sum() == 0 or (~y).sum() == 0:
        return float("nan")
    r = pd.Series(x).rank().to_numpy()
    n1, n0 = y.sum(), (~y).sum()
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def _wq(x: np.ndarray, w: np.ndarray, q: float) -> float:
    o = np.argsort(x)
    c = np.cumsum(w[o]) / w.sum()
    return float(x[o][min(np.searchsorted(c, q), x.size - 1)])


def _irls(Z: np.ndarray, y: np.ndarray, w: np.ndarray, ridge: float) -> np.ndarray:
    """Weighted ridge logistic regression by Newton steps; the first coefficient is the intercept (not penalised)."""
    A = np.hstack([np.ones((len(Z), 1)), Z])
    beta = np.zeros(A.shape[1])
    pen = ridge * np.eye(A.shape[1])
    pen[0, 0] = 0.0
    for _ in range(50):
        p = 1.0 / (1.0 + np.exp(-np.clip(A @ beta, -30, 30)))
        g = A.T @ (w * (p - y)) + pen @ beta
        h = (A * (w * p * (1 - p))[:, None]).T @ A + pen + 1e-8 * np.eye(A.shape[1])
        step = np.linalg.solve(h, g)
        beta -= step
        if np.max(np.abs(step)) < 1e-8:
            break
    return beta


def choose(x: np.ndarray, miss: np.ndarray, w: np.ndarray, budget: float) -> tuple[float, float]:
    """The direction (+1: larger flags) and the threshold that throw away ``budget`` of the good scenes' weight."""
    if set(np.unique(x[np.isfinite(x)])) <= {0.0, 1.0}:       # a flag the instrument raises or not: no threshold to choose
        return 1.0, 0.5
    sgn = 1.0 if _auc(x, miss) >= 0.5 else -1.0
    z = sgn * x
    good = ~miss & np.isfinite(z)
    thr = _wq(z[good], w[good], 1.0 - budget)          # flag z > thr
    return sgn, thr


def score(x: np.ndarray, sgn: float, thr: float, miss: np.ndarray, w: np.ndarray, err: np.ndarray, cause: np.ndarray | None = None) -> dict[str, float]:
    z = sgn * x
    flag = np.isfinite(z) & (z > thr)
    good = ~miss
    keep = ~flag
    out = {"caught": float(w[flag & miss].sum() / max(w[miss].sum(), 1e-12)),
            "caught_n": float((flag & miss).sum() / max(miss.sum(), 1)),
            "discarded": float(w[flag & good].sum() / max(w[good].sum(), 1e-12)),
            "kept_share": float(w[keep].sum() / w.sum()),
            "rms_kept": wrms(err[keep], w[keep]) if keep.any() else float("nan")}
    if cause is not None:
        for c in ("ghost", "short", "near"):
            sel = miss & (cause == c)
            out[f"caught_{c}"] = float(w[flag & sel].sum() / w[sel].sum()) if sel.any() else float("nan")
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    ap.add_argument("--splits", type=int, default=200)
    ap.add_argument("--seed", type=int, default=20270101)
    ap.add_argument("--levels", type=Path, default=None, help="pickle of the level table of the 10 m cells (optional; adds two features)")
    a = ap.parse_args(argv)
    d = load()
    d = d[d.ok].reset_index(drop=True)
    L = pd.read_pickle(a.levels) if a.levels else None
    if L is not None:
        L["plasma_freq_hz"] = pd.to_numeric(L.plasma_freq_hz, errors="coerce")
        d = add_levels(d, L)
    F = features(d, L)
    w = d.scene_weight.to_numpy()
    err = d.hm_err_km.to_numpy()
    alt = d.alt_km.to_numpy()
    cause = d.cause.to_numpy() if "cause" in d else np.full(len(d), "")
    rng = np.random.default_rng(a.seed)
    a.out.mkdir(parents=True, exist_ok=True)
    rows = []
    for miss_km in (50.0, 100.0):
        miss = np.abs(err) > miss_km
        for budget in (0.10, 0.20, 0.30):
            res: dict[str, list[dict[str, float]]] = {c: [] for c in F.columns}
            res["combined (logistic)"] = []
            auc_test: dict[str, list[float]] = {c: [] for c in F.columns}
            for _ in range(a.splits):
                dev = np.zeros(len(d), bool)
                for v in (500, 700):
                    idx = np.flatnonzero(alt == v)
                    dev[rng.choice(idx, size=idx.size // 2, replace=False)] = True
                te = ~dev
                for c in F.columns:
                    x = F[c].to_numpy(float)
                    sgn, thr = choose(x[dev], miss[dev], w[dev], budget)
                    res[c].append(score(x[te], sgn, thr, miss[te], w[te], err[te], cause[te]))
                    auc_test[c].append(_auc(sgn * x[te], miss[te]))
                # combined: logistic regression (ridge) on standardised, winsorised features, fitted on dev
                X = F.to_numpy(float)
                X = np.where(np.isfinite(X), X, np.nanmedian(X, axis=0))
                lo, hi = np.percentile(X[dev], 1, axis=0), np.percentile(X[dev], 99, axis=0)
                X = np.clip(X, lo, hi)
                mu, sd = X[dev].mean(0), X[dev].std(0) + 1e-9
                Z = (X - mu) / sd
                beta = _irls(Z[dev], miss[dev].astype(float), w[dev] / w[dev].mean(), ridge=1.0)
                s = np.hstack([np.ones((len(Z), 1)), Z]) @ beta
                sgn, thr = choose(s[dev], miss[dev], w[dev], budget)
                res["combined (logistic)"].append(score(s[te], sgn, thr, miss[te], w[te], err[te], cause[te]))
            for c, lst in res.items():
                t = pd.DataFrame(lst)
                rows.append({"miss_km": miss_km, "budget": budget, "flag": c,
                             "caught_mean": t.caught.mean(), "caught_p05": t.caught.quantile(0.05), "caught_p95": t.caught.quantile(0.95),
                             "discarded_mean": t.discarded.mean(), "kept_share": t.kept_share.mean(), "rms_kept": t.rms_kept.mean(),
                             "auc_test": float(np.nanmean(auc_test[c])) if c in auc_test else float("nan"),
                             **{f"caught_{k}": float(np.nanmean(t[f"caught_{k}"])) for k in ("ghost", "short", "near") if f"caught_{k}" in t}})
    # a transparent rule: flag a scene when any of four reported quantities is past its threshold; each threshold is the value that throws away
    # ``per_flag`` of the good scenes of the chosen half (the 7 % default makes the union about a fifth); scored on the other half, by altitude too
    rule = ["cusp_rms_km", "gap_scale_heights", "hmf2_est_km", "fit_at_bound"]
    rows_r = []
    miss50 = np.abs(err) > 50.0
    for per_flag in (0.04, 0.07, 0.10):
        acc = []
        for _ in range(a.splits):
            dev = np.zeros(len(d), bool)
            for v in (500, 700):
                idx = np.flatnonzero(alt == v)
                dev[rng.choice(idx, size=idx.size // 2, replace=False)] = True
            te = ~dev
            flag = np.zeros(len(d), bool)
            for c in rule:
                x = F[c].to_numpy(float)
                sgn, thr = choose(x[dev], miss50[dev], w[dev], per_flag)
                z = sgn * x
                flag |= np.isfinite(z) & (z > thr)
            for v in (500, 700, 0):
                sel = te & ((alt == v) if v else np.ones(len(d), bool))
                keep = sel & ~flag
                acc.append({"alt": v, "caught": w[sel & flag & miss50].sum() / w[sel & miss50].sum(), "discarded": w[sel & flag & ~miss50].sum() / w[sel & ~miss50].sum(),
                            "kept_share": w[keep].sum() / w[sel].sum(), "rms_all": wrms(err[sel], w[sel]), "rms_kept": wrms(err[keep], w[keep])})
        t = pd.DataFrame(acc).groupby("alt").mean().reset_index()
        t.insert(0, "per_flag_budget", per_flag)
        rows_r.append(t)
    rr = pd.concat(rows_r)
    rr.to_csv(a.out / "flag_rule.csv", index=False)
    print("\nOR of " + ", ".join(rule) + " (held-out half, mean of the splits; alt 0 = both altitudes)")
    print(rr.round(3).to_string(index=False))
    out = pd.DataFrame(rows)
    out.to_csv(a.out / "flag_scores.csv", index=False)
    for km in (50.0, 100.0):
        t = out[(out.miss_km == km) & (out.budget == 0.20)].sort_values("caught_mean", ascending=False)
        print(f"\nmiss > {km:.0f} km, budget 20 % of good scenes, held-out half (mean of {a.splits} splits)")
        print(t[["flag", "auc_test", "caught_mean", "caught_p05", "caught_p95", "discarded_mean", "rms_kept"] + [c for c in t.columns if c.startswith("caught_") and c not in ("caught_mean", "caught_p05", "caught_p95")]].round(3).to_string(index=False))
    # the whole-sample rms for reference
    for v in (500, 700):
        s = alt == v
        print(f"{v} km: rms {wrms(err[s], w[s]):.1f} km, misses>50 {int((np.abs(err[s]) > 50).sum())}, >100 {int((np.abs(err[s]) > 100).sum())} of {int(s.sum())}")
    # choose at one altitude, score at the other
    print("\ncross-altitude (threshold chosen at one altitude, scored at the other), miss > 50 km, budget 20 %")
    miss = np.abs(err) > 50.0
    rows2 = []
    for c in F.columns:
        x = F[c].to_numpy(float)
        for a_, b_ in ((500, 700), (700, 500)):
            dv, te = alt == a_, alt == b_
            sgn, thr = choose(x[dv], miss[dv], w[dv], 0.2)
            rows2.append({"flag": c, "chosen_at": a_, "scored_at": b_, **score(x[te], sgn, thr, miss[te], w[te], err[te])})
    t2 = pd.DataFrame(rows2)
    t2.to_csv(a.out / "flag_scores_cross_altitude.csv", index=False)
    print(t2.sort_values("caught", ascending=False).head(14).round(3).to_string(index=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
