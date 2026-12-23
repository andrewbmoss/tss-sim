"""Study 3 of the Jackson lamina law: can the points beyond three sigma be flagged from onboard quantities?  Exploratory.

    python scripts/lamina_law_flag_study.py --cal-default <run> --cal-jackson <run> --chk-default <run> --chk-jackson <run>

A flag is a rule over quantities the instrument has when it makes the profile (depth of the level, levels to the end of the
trace, the first-lamina ratio f1/f0, the clutter state, the mislabel and trace-quality terms, the disagreement of f0 with
its prior, the number of non-positive laminae, the distance in levels to a range jump or a gap, the budget terms), NOT the
truth.  The rule is a small decision tree fitted ONLY on the calibration records (``cal_*``) and applied unchanged to the
check records (``chk_*``).  The leaves are flagged from the highest beyond-3-sigma rate down while at most 25 % of the
calibration points are flagged.  Fixed before any fit: tree depth 4, at least 200 points in a leaf, Gini split.  The terms
that depend on the lamina law (its own floor, the first-lamina term) and the total sigma are NOT features, so one rule can
serve both laws.  Reports recall (share of the beyond-3-sigma points that are flagged), the share flagged and the
beyond-3-sigma share of the unflagged points, for both laws, and whether the large errors are the same points under both laws.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from lamina_law_calibration_report import load  # noqa: E402

FEATURES = ["level", "from_end", "ratio", "clutter_on", "mislabel_m", "trace_quality_m", "prior_disagree", "n_nonpositive",
            "jump_dist", "gap_dist", "range_sigma_m", "start_sigma_m", "leading_edge_m", "doppler_m", "lateral_m", "field_m",
            "smear_m", "starting_value_m", "n_levels"]
DEPTH, MIN_LEAF, BUDGET = 4, 200, 0.25


def load_with_prior(folder: Path) -> dict[str, Any]:
    import csv

    d = load(folder)
    runs = {r["run_id"]: r for r in csv.DictReader(open(folder / "wp6_campaign_runs.csv", encoding="utf-8", newline=""))}
    d["f0_prior_hz"] = np.array([float(runs[r]["f0_prior_hz"] or "nan") for r in d["run_id"]])
    return d


def features(d: dict[str, Any]) -> np.ndarray:
    n = d["n"]
    ids = d["run_id"]
    lev = d["level"]
    out = {k: np.full(n, np.nan) for k in FEATURES}
    out["level"] = lev.copy()
    out["ratio"] = d["ratio"].copy()
    out["clutter_on"] = (d["clutter"] == "on").astype(float)
    out["mislabel_m"] = np.abs(np.nan_to_num(d["bias_mislabelling_m"]))
    out["trace_quality_m"] = np.abs(np.nan_to_num(d["bias_trace_quality_m"]))
    out["range_sigma_m"] = d["sigma_range_m"]
    out["start_sigma_m"] = d["sigma_f0__quad_half_step_m"]
    out["leading_edge_m"] = np.abs(np.nan_to_num(d["bias_leading_edge_m"]))
    out["doppler_m"] = np.abs(np.nan_to_num(d["bias_uncorrected_doppler_m"]))
    out["lateral_m"] = np.abs(np.nan_to_num(d["bias_lateral_gradient_m"]))
    out["field_m"] = np.abs(np.nan_to_num(d["bias_field_model_m"]))
    out["smear_m"] = np.abs(np.nan_to_num(d["bias_dispersion_smear_m"]))
    out["starting_value_m"] = np.abs(np.nan_to_num(d["bias_starting_value_m"]))
    f0 = d["f0_hz"]
    prior = d.get("f0_prior_hz")
    out["prior_disagree"] = np.abs(np.log(np.maximum(f0, 1.0) / np.maximum(prior, 1.0))) if prior is not None else np.zeros(n)
    for rid in np.unique(ids):
        m = np.where(ids == rid)[0]
        o = m[np.argsort(lev[m])]
        k = len(o)
        out["n_levels"][o] = k
        out["from_end"][o] = np.arange(k)[::-1]
        alt = d["alt_m"][o]
        pf = d["plasma_freq_hz"][o]
        da = np.diff(alt)
        pos = da[da > 0]
        med = float(np.median(pos)) if pos.size else 1.0
        jump = np.zeros(k, bool)
        jump[1:] |= (da <= 0) | (da > 4.0 * med)                     # a step back, or a step 4 times the usual one
        dp = np.abs(np.diff(pf))
        mp = float(np.median(dp)) if dp.size else 1.0
        gap = np.zeros(k, bool)
        gap[1:] |= dp > 1.5 * mp                                       # a frequency step of more than 1.5 the usual
        nonpos = int(np.sum(da <= 0))
        idx = np.arange(k)

        def dist(flag: np.ndarray, idx: np.ndarray = idx) -> np.ndarray:
            w = np.where(flag)[0]
            if not w.size:
                return np.full(idx.size, 50.0)
            return np.minimum(np.min(np.abs(idx[:, None] - w[None, :]), axis=1), 50).astype(float)

        out["jump_dist"][o] = dist(jump)
        out["gap_dist"][o] = dist(gap)
        out["n_nonpositive"][o] = nonpos
    X = np.column_stack([out[k] for k in FEATURES])
    return np.where(np.isfinite(X), X, -1.0)


class Tree:
    """A small greedy Gini tree on a numeric matrix; leaves carry their points' rate of the positive class."""

    def __init__(self, depth: int, min_leaf: int) -> None:
        self.depth, self.min_leaf, self.nodes = depth, min_leaf, []

    def fit(self, X: np.ndarray, y: np.ndarray) -> Tree:
        self.nodes = []
        self._grow(X, y.astype(float), np.arange(len(y)), 0)
        return self

    def _grow(self, X: np.ndarray, y: np.ndarray, rows: np.ndarray, level: int) -> int:
        me = len(self.nodes)
        self.nodes.append({"rate": float(y[rows].mean()), "n": int(rows.size)})
        if level >= self.depth or rows.size < 2 * self.min_leaf or y[rows].min() == y[rows].max():
            return me
        best, g0 = None, self._gini(y[rows])
        for j in range(X.shape[1]):
            col = X[rows, j]
            cand = np.unique(np.percentile(col, np.arange(5, 100, 5)))
            for t in cand:
                left = col <= t
                nl = int(left.sum())
                if nl < self.min_leaf or rows.size - nl < self.min_leaf:
                    continue
                g = (nl * self._gini(y[rows][left]) + (rows.size - nl) * self._gini(y[rows][~left])) / rows.size
                if best is None or g < best[0]:
                    best = (g, j, float(t))
        if best is None or best[0] >= g0 - 1e-9:
            return me
        _, j, t = best
        left = X[rows, j] <= t
        self.nodes[me].update(feature=j, threshold=t)
        self.nodes[me]["left"] = self._grow(X, y, rows[left], level + 1)
        self.nodes[me]["right"] = self._grow(X, y, rows[~left], level + 1)
        return me

    @staticmethod
    def _gini(y: np.ndarray) -> float:
        p = float(y.mean())
        return 2.0 * p * (1.0 - p)

    def leaf(self, X: np.ndarray) -> np.ndarray:
        out = np.zeros(len(X), dtype=int)
        for i in range(len(X)):
            k = 0
            while "feature" in self.nodes[k]:
                nd = self.nodes[k]
                k = nd["left"] if X[i, nd["feature"]] <= nd["threshold"] else nd["right"]
            out[i] = k
        return out

    def describe(self, leaf: int) -> str:
        path: list[str] = []

        def walk(k: int, acc: list[str]) -> bool:
            if k == leaf:
                path.extend(acc)
                return True
            nd = self.nodes[k]
            if "feature" not in nd:
                return False
            name = FEATURES[nd["feature"]]
            return (walk(nd["left"], [*acc, f"{name} <= {nd['threshold']:.4g}"])
                    or walk(nd["right"], [*acc, f"{name} > {nd['threshold']:.4g}"]))

        walk(0, [])
        return " and ".join(path) if path else "(all points)"


def choose_leaves(tree: Tree, X: np.ndarray, y: np.ndarray) -> list[int]:
    lf = tree.leaf(X)
    ids = np.unique(lf)
    stat = sorted(((float(y[lf == i].mean()), int((lf == i).sum()), int(i)) for i in ids), reverse=True)
    chosen, tot = [], 0
    for rate, cnt, i in stat:
        if tot + cnt > BUDGET * len(X):
            continue
        if rate <= y.mean():
            break
        chosen.append(i)
        tot += cnt
    return chosen


def evaluate(flag: np.ndarray, far: np.ndarray) -> tuple[float, float, float, int, int]:
    rec = float(far[flag].sum() / far.sum()) if far.sum() else float("nan")
    share = float(flag.mean())
    unf = float(far[~flag].mean()) if (~flag).any() else float("nan")
    return rec, share, unf, int(far.sum()), int(flag.sum())


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    for k in ("cal-default", "cal-jackson", "chk-default", "chk-jackson"):
        ap.add_argument(f"--{k}", type=Path, required=True)
    ap.add_argument("--depth", type=int, default=DEPTH, help="tree depth (4 is the one fixed in advance)")
    ap.add_argument("--min-leaf", type=int, default=MIN_LEAF, help="smallest leaf (200 is the one fixed in advance)")
    a = ap.parse_args(argv)
    run = {"cal": {"default": load_with_prior(a.cal_default), "jackson": load_with_prior(a.cal_jackson)},
           "chk": {"default": load_with_prior(a.chk_default), "jackson": load_with_prior(a.chk_jackson)}}
    Xs, ys, oks = {}, {}, {}
    for s in run:
        for law, d in run[s].items():
            Xs[(s, law)] = features(d)
            oks[(s, law)] = d["ok"]
            ys[(s, law)] = np.abs(d["z"]) > 3.0
    print("Points and beyond-3-sigma shares (all points of the run set, ok points only):\n")
    print("| Set | Law | points | beyond 3 sigma |\n|---|---|---|---|")
    for s, law in Xs:
        ok = oks[(s, law)]
        print(f"| {s} | {law} | {int(ok.sum())} | {100 * ys[(s, law)][ok].mean():.1f} % ({int(ys[(s, law)][ok].sum())}) |")

    def pooled(s: str) -> tuple[np.ndarray, np.ndarray]:
        return (np.vstack([Xs[(s, law)][oks[(s, law)]] for law in ("default", "jackson")]),
                np.concatenate([ys[(s, law)][oks[(s, law)]] for law in ("default", "jackson")]))

    models = {"pooled (fitted on both laws' calibration points)": Tree(a.depth, a.min_leaf).fit(*pooled("cal")),
              "default's own": Tree(a.depth, a.min_leaf).fit(Xs[("cal", "default")][oks[("cal", "default")]], ys[("cal", "default")][oks[("cal", "default")]]),
              "jackson's own": Tree(a.depth, a.min_leaf).fit(Xs[("cal", "jackson")][oks[("cal", "jackson")]], ys[("cal", "jackson")][oks[("cal", "jackson")]])}
    simple = {"late start (f1/f0 >= 1.15)": lambda X: X[:, FEATURES.index("ratio")] >= 1.15,
              "late start or mislabel term or clutter on": lambda X: (X[:, FEATURES.index("ratio")] >= 1.15)
              | (X[:, FEATURES.index("mislabel_m")] > 0) | (X[:, FEATURES.index("clutter_on")] > 0),
              "first three levels": lambda X: X[:, FEATURES.index("level")] < 3}
    print("\n## Rules: recall / share flagged / beyond-3-sigma share of the unflagged, CALIBRATION set (where the rule was fitted) and CHECK set\n")
    print("| Rule | Law | Cal: recall | Cal: flagged | Cal: unflagged beyond 3 sigma | Check: recall | Check: flagged | Check: unflagged beyond 3 sigma | Check: beyond-3-sigma points | flaggable (>= 60 %, <= 25 %, < 5 %) |")
    print("|---|---|---|---|---|---|---|---|---|---|")
    verdicts = {}
    for name, tree in models.items():
        chosen = choose_leaves(tree, *pooled("cal")) if name.startswith("pooled") else None
        for law in ("default", "jackson"):
            if not name.startswith("pooled") and not name.startswith(law):
                continue
            if chosen is None:
                chosen_l = choose_leaves(tree, Xs[("cal", law)][oks[("cal", law)]], ys[("cal", law)][oks[("cal", law)]])
            else:
                chosen_l = chosen
            res = {}
            for s in ("cal", "chk"):
                ok = oks[(s, law)]
                flag = np.isin(tree.leaf(Xs[(s, law)][ok]), chosen_l)
                res[s] = evaluate(flag, ys[(s, law)][ok])
            c, k = res["cal"], res["chk"]
            ok_ = k[0] >= 0.6 and k[1] <= 0.25 and k[2] < 0.05
            verdicts[(name, law)] = (k, ok_)
            print(f"| {name} | {law} | {100 * c[0]:.0f} % | {100 * c[1]:.0f} % | {100 * c[2]:.1f} % | {100 * k[0]:.0f} % | {100 * k[1]:.0f} % | "
                  f"{100 * k[2]:.1f} % | {k[3]} | {'yes' if ok_ else 'NO'} |")
    for name, f in simple.items():
        for law in ("default", "jackson"):
            res = {}
            for s in ("cal", "chk"):
                ok = oks[(s, law)]
                res[s] = evaluate(f(Xs[(s, law)][ok]), ys[(s, law)][ok])
            c, k = res["cal"], res["chk"]
            print(f"| {name} (a simple rule, not fitted) | {law} | {100 * c[0]:.0f} % | {100 * c[1]:.0f} % | {100 * c[2]:.1f} % | {100 * k[0]:.0f} % | {100 * k[1]:.0f} % | "
                  f"{100 * k[2]:.1f} % | {k[3]} | {'yes' if k[0] >= .6 and k[1] <= .25 and k[2] < .05 else 'NO'} |")

    print("\n## The pooled rule's flagged leaves (from the calibration set)\n")
    tree = models["pooled (fitted on both laws' calibration points)"]
    chosen = choose_leaves(tree, *pooled("cal"))
    Xc, yc = pooled("cal")
    lf = tree.leaf(Xc)
    for i in chosen:
        print(f"* {tree.describe(i)}: {int((lf == i).sum())} calibration points, beyond-3-sigma rate {100 * yc[lf == i].mean():.1f} %")
    print(f"* overall calibration rate {100 * yc.mean():.1f} %; {len(chosen)} of {len(np.unique(lf))} leaves flagged")

    print("\n## The leaves of the pooled tree (rate on calibration and on check, both laws pooled)\n")
    Xk, yk = pooled("chk")
    lk = tree.leaf(Xk)
    print("| Leaf | Rule | cal points | cal rate | check points | check rate | flagged |")
    print("|---|---|---|---|---|---|---|")
    for i in np.unique(lf):
        print(f"| {i} | {tree.describe(i)} | {int((lf == i).sum())} | {100 * yc[lf == i].mean():.1f} % | {int((lk == i).sum())} | "
              f"{100 * yk[lk == i].mean() if (lk == i).any() else float('nan'):.1f} % | {'yes' if i in chosen else ''} |")

    print("\n## Are the large errors the same points under both laws?\n")
    print("Points present under both laws (same run, same level), by the z of each law with its own sigma, and the error alone:\n")
    print("| Set | points in both | beyond 3 sigma under both | only default | only jackson | share of jackson's that are also default's | "
          "jackson's beyond-3-sigma points whose DEFAULT error is also beyond 3 jackson-sigma | ... beyond 2 jackson-sigma |")
    print("|---|---|---|---|---|---|---|---|")
    for s in ("cal", "chk"):
        d, j = run[s]["default"], run[s]["jackson"]
        kd = {k: i for i, k in enumerate(d["key"])}
        pairs = [(kd[k], i) for i, k in enumerate(j["key"]) if k in kd]
        idd = np.array([p[0] for p in pairs])
        ij = np.array([p[1] for p in pairs])
        both = d["ok"][idd] & j["ok"][ij]
        idd, ij = idd[both], ij[both]
        fd = np.abs(d["z"][idd]) > 3
        fj = np.abs(j["z"][ij]) > 3
        err_d_in_j_sigma = np.abs(d["height_error_m"][idd]) > 3 * j["total"][ij]
        err_d_2 = np.abs(d["height_error_m"][idd]) > 2 * j["total"][ij]
        print(f"| {s} | {len(idd)} | {int((fd & fj).sum())} | {int((fd & ~fj).sum())} | {int((~fd & fj).sum())} | "
              f"{100 * (fd & fj).sum() / max(fj.sum(), 1):.0f} % | {100 * (fj & err_d_in_j_sigma).sum() / max(fj.sum(), 1):.0f} % | "
              f"{100 * (fj & err_d_2).sum() / max(fj.sum(), 1):.0f} % |")

    print("\n## How far beyond three sigma, and where (check set)\n")
    print("| Law | Set / clutter | points | beyond 3 sigma | of those: 3 to 4 sigma | 4 to 6 | over 6 | median |error| of them (m) | median sigma of them (m) |")
    print("|---|---|---|---|---|---|---|---|---|")
    for law in ("default", "jackson"):
        d = run["chk"][law]
        for lab, m in (("all", d["ok"]), *((f"{st}/{cl}", d["ok"] & (d["set"] == st) & (d["clutter"] == cl)) for st in ("isis1", "chapman") for cl in ("on", "off"))):
            z = np.abs(d["z"][m])
            far = z > 3
            if not far.any():
                print(f"| {law} | {lab} | {int(m.sum())} | 0 | | | | | |")
                continue
            print(f"| {law} | {lab} | {int(m.sum())} | {100 * far.mean():.1f} % ({int(far.sum())}) | {100 * np.mean(z[far] <= 4):.0f} % | "
                  f"{100 * np.mean((z[far] > 4) & (z[far] <= 6)):.0f} % | {100 * np.mean(z[far] > 6):.0f} % | "
                  f"{np.median(np.abs(d['height_error_m'][m][far])):.0f} | {np.median(d['total'][m][far]):.0f} |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
