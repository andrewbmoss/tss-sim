"""Study 3, second round, of the Jackson lamina law: can the points beyond three sigma be flagged once the tracker's own
quantities are known?  Exploratory, not citable.

    python scripts/lamina_law_flag_study2.py --cal-default <run> --cal-jackson <run> --fresh-default <run> --fresh-jackson <run> \
        [--chk-default <run> --chk-jackson <run>]

The runs are ``wp6_coverage`` runs made with ``wp6_coverage.tracker_levels=true``, which adds the tracker's SNR, label
confidence, range sigma, quality, range jumps, O/X state changes, distances to the trace end and the tracker's counts to every
retrieved point (``tss.studies.wp6_coverage.extra_levels_tracker``).

Fixed before any fit (the first round's choices, so that the rounds are comparable): a Gini tree of depth 4 with at least 200 points
in a leaf, fitted ONLY on the calibration records, both laws pooled; leaves flagged from the highest beyond-3-sigma rate down while at
most 25 % of the calibration points are flagged; the pass marks are recall >= 60 %, flagged <= 25 % and a beyond-3-sigma share of
the unflagged points below 5 %.  The features are the first round's (all onboard) plus the tracker's.  ``true_end_dist`` (the
distance to the last sample with a true O echo) is a simulation quantity, so it is NOT a feature of the rule; a second tree that
may use it says how much more a perfect tracker's knowledge of where the trace ends would give.  Sensitivity trees (other depths
and leaf sizes) are reported but never chosen from the fresh records.  The test is the FRESH records (drawn after the rule was
fixed); the old check set is a second look at records already used once.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lamina_law_flag_study as fs  # noqa: E402

NEW = ["trk_snr_db", "trk_conf", "trk_sigma_m", "trk_quality", "trk_step_ratio", "trk_jump", "trk_jump_dist", "trk_ox_dist",
       "trk_end_dist", "trk_gap_x_o", "ox_switches", "ox_blended", "trk_n_o", "trk_n_x", "trk_x_cons_n", "trk_x_cons_median_m",
       "trk_x_cons_rms_m", "trk_iterations", "trk_cusp_rms_m"]
ORACLE = ["true_end_dist"]
OLD = list(fs.FEATURES)
ONBOARD = OLD + NEW
WITH_ORACLE = ONBOARD + ORACLE
BUDGET = 0.25
MARKS = (0.60, 0.25, 0.05)


class Tree(fs.Tree):
    names: list[str] = ONBOARD

    def describe(self, leaf: int) -> str:
        path: list[str] = []

        def walk(k: int, acc: list[str]) -> bool:
            if k == leaf:
                path.extend(acc)
                return True
            nd = self.nodes[k]
            if "feature" not in nd:
                return False
            name = self.names[nd["feature"]]
            return (walk(nd["left"], [*acc, f"{name} <= {nd['threshold']:.4g}"])
                    or walk(nd["right"], [*acc, f"{name} > {nd['threshold']:.4g}"]))

        walk(0, [])
        return " and ".join(path) if path else "(all points)"


def load(folder: Path) -> dict[str, Any]:
    d = fs.load_with_prior(folder)
    d["X_old"] = fs.features(d)
    for k in NEW + ORACLE:
        if k not in d:
            raise SystemExit(f"{folder}: no column {k}; run with wp6_coverage.tracker_levels=true")
    d["X_new"] = np.column_stack([np.where(np.isfinite(d[k]), d[k], -1.0) for k in NEW])
    d["X_or"] = np.where(np.isfinite(d["true_end_dist"]), d["true_end_dist"], -1.0)[:, None]
    d["X"] = np.hstack([d["X_old"], d["X_new"]])
    d["Xo"] = np.hstack([d["X"], d["X_or"]])
    d["far"] = np.abs(d["z"]) > 3.0
    d["group"] = np.array([r.rsplit(":", 1)[0] for r in d["run_id"]])
    return d


def pick(d: dict[str, Any], key: str) -> tuple[np.ndarray, np.ndarray]:
    ok = d["ok"]
    return d[key][ok], d["far"][ok]


def pooled(runs: dict[str, dict[str, Any]], key: str) -> tuple[np.ndarray, np.ndarray]:
    xs, ys = zip(*(pick(runs[law], key) for law in ("default", "jackson")), strict=True)
    return np.vstack(xs), np.concatenate(ys)


def choose(tree: Tree, X: np.ndarray, y: np.ndarray, budget: float = BUDGET) -> list[int]:
    lf = tree.leaf(X)
    stat = sorted(((float(y[lf == i].mean()), int((lf == i).sum()), int(i)) for i in np.unique(lf)), reverse=True)
    out, tot = [], 0
    for rate, cnt, i in stat:
        if tot + cnt > budget * len(X):
            continue
        if rate <= y.mean():
            break
        out.append(i)
        tot += cnt
    return out


def stats(flag: np.ndarray, far: np.ndarray, z: np.ndarray) -> dict[str, float]:
    unf = ~flag
    return {"n": int(far.size), "far": int(far.sum()), "recall": float(far[flag].sum() / far.sum()) if far.sum() else float("nan"),
            "flagged": float(flag.mean()), "unf_far": float(far[unf].mean()) if unf.any() else float("nan"),
            "unf_w1": float(np.mean(np.abs(z[unf]) <= 1.0)) if unf.any() else float("nan"),
            "unf_w2": float(np.mean(np.abs(z[unf]) <= 2.0)) if unf.any() else float("nan"),
            "all_w1": float(np.mean(np.abs(z) <= 1.0))}


def passes(s: dict[str, float]) -> bool:
    return s["recall"] >= MARKS[0] and s["flagged"] <= MARKS[1] and s["unf_far"] < MARKS[2]


def auc(x: np.ndarray, y: np.ndarray) -> float:
    """Probability that a beyond-3-sigma point has a larger value than another point (ties half), by ranks."""
    if y.sum() == 0 or y.all():
        return float("nan")
    order = np.argsort(x, kind="mergesort")
    r = np.empty(x.size)
    xs = x[order]
    i = 0
    ranks = np.arange(1, x.size + 1, dtype=float)
    while i < x.size:
        j = i
        while j + 1 < x.size and xs[j + 1] == xs[i]:
            j += 1
        ranks[i:j + 1] = ranks[i:j + 1].mean()
        i = j + 1
    r[order] = ranks
    n1, n0 = int(y.sum()), int((~y).sum())
    return float((r[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def cv_pick(runs: dict[str, dict[str, Any]], depths: tuple[int, ...], leaves: tuple[int, ...]) -> tuple[int, int, list[str]]:
    """The depth and leaf size with the best cross-validated recall at the budget, grouped by run (a record and a seed), calibration only."""
    X, y = pooled(runs, "X")
    g = np.concatenate([runs[law]["group"][runs[law]["ok"]] for law in ("default", "jackson")])
    ug = np.unique(g)
    rng = np.random.default_rng(1)
    fold = dict(zip(ug, rng.integers(0, 5, ug.size), strict=True))
    f = np.array([fold[v] for v in g])
    rows, best = [], (-1.0, 4, 200)
    for dep in depths:
        for lf in leaves:
            hit = tot = 0
            for k in range(5):
                tr, te = f != k, f == k
                t = Tree(dep, lf).fit(X[tr], y[tr])
                flag = np.isin(t.leaf(X[te]), choose(t, X[tr], y[tr]))
                hit += int(y[te][flag].sum())
                tot += int(y[te].sum())
            rec = hit / max(tot, 1)
            rows.append(f"depth {dep}, leaf {lf}: cross-validated recall {100 * rec:.0f} %")
            if rec > best[0]:
                best = (rec, dep, lf)
    return best[1], best[2], rows


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    for k in ("cal", "fresh", "chk"):
        for law in ("default", "jackson"):
            ap.add_argument(f"--{k}-{law}", type=Path, required=(k != "chk"))
    a = ap.parse_args(argv)
    sets: dict[str, dict[str, dict[str, Any]]] = {"cal": {}, "fresh": {}}
    for k in ("cal", "fresh", "chk"):
        if getattr(a, f"{k}_default") is None:
            continue
        sets[k] = {law: load(getattr(a, f"{k}_{law}")) for law in ("default", "jackson")}
    cal = sets["cal"]

    print("## Points and beyond-3-sigma shares\n")
    print("| Set | Law | points | beyond 3 sigma | within 1 sigma | ISIS-1 points | ISIS-1 beyond 3 sigma |\n|---|---|---|---|---|---|---|")
    for s, runs in sets.items():
        for law, d in runs.items():
            ok = d["ok"]
            isis = ok & (d["set"] == "isis1")
            print(f"| {s} | {law} | {int(ok.sum())} | {100 * d['far'][ok].mean():.1f} % ({int(d['far'][ok].sum())}) | "
                  f"{100 * np.mean(np.abs(d['z'][ok]) <= 1):.1f} % | {int(isis.sum())} | {100 * d['far'][isis].mean():.1f} % |")

    print("\n## Which single quantities separate the beyond-3-sigma points (AUC; 0.5 = nothing), both laws pooled\n")
    print("| Quantity | AUC cal | AUC fresh | onboard? |\n|---|---|---|---|")
    rows = []
    for i, name in enumerate(WITH_ORACLE):
        xc, yc = pooled(cal, "Xo")
        xf, yf = pooled(sets["fresh"], "Xo")
        rows.append((abs(auc(xc[:, i], yc) - 0.5), name, auc(xc[:, i], yc), auc(xf[:, i], yf)))
    for _, name, ac, af in sorted(rows, reverse=True)[:14]:
        print(f"| {name} | {ac:.3f} | {af:.3f} | {'no (simulation)' if name in ORACLE else 'yes'} |")

    fitted = {"old quantities only (the first round's rule, refitted)": ("X_old", OLD, 4, 200),
              "old + tracker quantities (THE RULE, depth 4, leaf 200, fixed in advance)": ("X", ONBOARD, 4, 200),
              "old + tracker + true trace end (simulation quantity, an upper bound)": ("Xo", WITH_ORACLE, 4, 200)}
    depth, leaf, cvrows = cv_pick(cal, (3, 4, 6), (100, 200, 500))
    fitted[f"old + tracker, depth {depth} leaf {leaf} (cross-validation on the calibration records)"] = ("X", ONBOARD, depth, leaf)
    models: dict[str, tuple[Tree, list[int], str]] = {}
    for name, (key, names, dep, lf) in fitted.items():
        t = Tree(dep, lf)
        t.names = names
        X, y = pooled(cal, key)
        t.fit(X, y)
        models[name] = (t, choose(t, X, y), key)

    print("\n## Cross-validation on the calibration records (used only to choose the sensitivity tree)\n")
    for r in cvrows:
        print(f"* {r}")

    def table(title: str, runs: dict[str, dict[str, Any]], only_isis: bool = False) -> None:
        print(f"\n## {title}\n")
        print("| Rule | Law | points | beyond 3 sigma | recall | flagged | unflagged beyond 3 sigma | unflagged within 1 / 2 sigma | all points within 1 sigma | pass |")
        print("|---|---|---|---|---|---|---|---|---|---|")
        for name, (t, ch, key) in models.items():
            for law in ("default", "jackson"):
                d = runs[law]
                ok = d["ok"] & ((d["set"] == "isis1") if only_isis else True)
                flag = np.isin(t.leaf(d[key][ok]), ch)
                s = stats(flag, d["far"][ok], d["z"][ok])
                verdict = "yes" if passes(s) else "NO"
                print(f"| {name} | {law} | {s['n']} | {s['far']} | {100 * s['recall']:.0f} % | {100 * s['flagged']:.0f} % | "
                      f"{100 * s['unf_far']:.1f} % | {100 * s['unf_w1']:.0f} % / {100 * s['unf_w2']:.0f} % | {100 * s['all_w1']:.0f} % | {verdict} |")

    table("FRESH records (the test): 200 new ISIS-1 records and Chapman seeds 11 to 15", sets["fresh"])
    table("FRESH records, ISIS-1 only", sets["fresh"], only_isis=True)
    table("Calibration records (where the rules were fitted)", cal)
    if "chk" in sets and sets["chk"]:
        table("OLD CHECK records: a second look at the same set, not the test (used once before)", sets["chk"])

    print("\n## The flagged leaves of the rule (calibration), and how they did on the fresh records\n")
    name = "old + tracker quantities (THE RULE, depth 4, leaf 200, fixed in advance)"
    t, ch, key = models[name]
    Xc, yc = pooled(cal, key)
    Xf, yf = pooled(sets["fresh"], key)
    lc, lfr = t.leaf(Xc), t.leaf(Xf)
    print("| Leaf | Rule | cal points | cal rate | fresh points | fresh rate | flagged |\n|---|---|---|---|---|---|---|")
    for i in np.unique(lc):
        fr = f"{100 * yf[lfr == i].mean():.1f} %" if (lfr == i).any() else "n/a"
        print(f"| {i} | {t.describe(int(i))} | {int((lc == i).sum())} | {100 * yc[lc == i].mean():.1f} % | {int((lfr == i).sum())} | {fr} | {'yes' if i in ch else ''} |")

    print("\n## Are the large errors the same points under both laws?\n")
    print("| Set | points in both laws | beyond 3 sigma under both | only default | only jackson | share of jackson's that are also default's | "
          "jackson's points whose DEFAULT error is beyond 3 jackson-sigma | ... beyond 2 |\n|---|---|---|---|---|---|---|---|")
    for s, runs in sets.items():
        if not runs:
            continue
        d, j = runs["default"], runs["jackson"]
        kd = {k: i for i, k in enumerate(d["key"])}
        pairs = [(kd[k], i) for i, k in enumerate(j["key"]) if k in kd]
        idd, ij = np.array([p[0] for p in pairs]), np.array([p[1] for p in pairs])
        both = d["ok"][idd] & j["ok"][ij]
        idd, ij = idd[both], ij[both]
        fd, fj = d["far"][idd], j["far"][ij]
        e3 = np.abs(d["height_error_m"][idd]) > 3 * j["total"][ij]
        e2 = np.abs(d["height_error_m"][idd]) > 2 * j["total"][ij]
        print(f"| {s} | {len(idd)} | {int((fd & fj).sum())} | {int((fd & ~fj).sum())} | {int((~fd & fj).sum())} | "
              f"{100 * (fd & fj).sum() / max(fj.sum(), 1):.0f} % | {100 * (fj & e3).sum() / max(fj.sum(), 1):.0f} % | {100 * (fj & e2).sum() / max(fj.sum(), 1):.0f} % |")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
