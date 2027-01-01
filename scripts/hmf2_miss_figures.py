"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

The figures of ``docs/hmf2-misses.md`` (1 January 2027), drawn from the stored runs and the exploratory files of ``data/exploratory/hmf2_misses``.

    python scripts/hmf2_miss_figures.py --levels <level table of the 10 m cells, pickle> --out docs/figures

``--levels`` is the 10 m part of ``trade_space_levels.csv.gz`` of the pin (``hmf2_miss_tables.py`` writes it to ``levels10.pkl`` beside the other
files when given the path of the pin); without it the cause classes are not drawn.  Figures: ``hmf2_misses_where``, ``hmf2_misses_anatomy``,
``hmf2_misses_causes``, ``hmf2_misses_flags``, ``hmf2_misses_fix``.  Each is drawn only when its input exists.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import add_levels, load, wrms  # noqa: E402

EXP = Path("data/exploratory/hmf2_misses")
CAUSE_COLOUR = {"ghost": "#eb6834", "short": "#2a78d6", "near": "#8a8983"}
CAUSE_LABEL = {"ghost": "trace beyond the cusp", "short": "trace ends before the cusp", "near": "trace ends at the cusp"}


def _style():
    from tss.figures import style

    style.use()
    return style


def fig_where(d: pd.DataFrame, out: Path) -> None:
    st = _style()
    import matplotlib.pyplot as plt

    fig, ax = plt.subplots(1, 3, figsize=(15, 4.6), gridspec_kw={"width_ratios": [1, 1, 0.9]})
    for a, alt in zip(ax[:2], (500, 700), strict=False):
        s = d[d.alt_km == alt]
        for c in ("near", "short", "ghost"):
            t = s[s.cause == c]
            a.scatter(t.fof2_true_mhz, t.hm_err_km, s=14, c=CAUSE_COLOUR[c], alpha=0.8, label=f"{CAUSE_LABEL[c]} ({len(t)})", zorder=3)
        a.axhline(0, c="k", lw=0.6)
        for y in (-50, 50):
            a.axhline(y, c="k", lw=0.5, ls=":")
        a.set_xscale("log")
        a.set_xticks([1.5, 2, 3, 5, 8, 12, 15])
        a.set_xticklabels(["1.5", "2", "3", "5", "8", "12", "15"])
        a.set_xlabel("true foF2 (MHz)")
        a.set_ylabel("hmF2 error, estimate minus truth (km)")
        a.set_title(f"{alt} km, 10 m antenna: {len(s)} in-band scenes\nRMS {wrms(s.hm_err_km, s.scene_weight):.0f} km, median |error| {s.abs_err_km.median():.1f} km", fontsize=10)
        st.grid(a)
        a.legend(fontsize=8, loc="lower left")
    a = ax[2]
    bins = [0, 3, 6, 10, 30]
    labels = ["< 3", "3 to 6", "6 to 10", "> 10"]
    x = np.arange(len(labels))
    for k, (alt, col) in enumerate(((500, "#2a78d6"), (700, "#eb6834"))):
        s = d[d.alt_km == alt].copy()
        s["b"] = pd.cut(s.fof2_true_mhz, bins, labels=labels)
        share = s.groupby("b", observed=False).apply(lambda t: 100 * (t.scene_weight * (t.abs_err_km > 50)).sum() / t.scene_weight.sum() if len(t) else 0.0, include_groups=False)
        n = s.groupby("b", observed=False).size()
        a.bar(x + (k - 0.5) * 0.38, share.values, 0.36, color=col, label=f"{alt} km", zorder=3)
        for xi, v, ni in zip(x + (k - 0.5) * 0.38, share.values, n.values, strict=False):
            a.text(xi, v + 0.8, f"n={ni}", ha="center", fontsize=7, color="#52514e")
    a.set_xticks(x)
    a.set_xticklabels(labels)
    a.set_xlabel("true foF2 (MHz)")
    a.set_ylabel("share of scenes with |hmF2 error| > 50 km (%)")
    a.set_title("Where the misses are", fontsize=10)
    a.legend(fontsize=8)
    st.grid(a, "y")
    fig.tight_layout()
    st.savefig(fig, out / "hmf2_misses_where.png")


def fig_anatomy(path: Path, out: Path) -> None:
    st = _style()
    import matplotlib.pyplot as plt

    ex = json.loads(path.read_text(encoding="utf-8"))
    n = len(ex)
    fig, ax = plt.subplots(2, n, figsize=(4.2 * n, 8.2))
    nan = lambda v: np.array([np.nan if x is None else x for x in v], float)  # noqa: E731
    for j, e in enumerate(ex):
        a = ax[0, j]
        f = nan(e["freq_hz"]) / 1e6
        rng = np.array([[np.nan if x is None else x for x in r] for r in e["range_m"]], float) / 1e3
        q = np.array([[0 if x is None else x for x in r] for r in e["quality"]], float).astype(int)
        em = np.array(e["echo_mode"])
        ef, er = nan(e["echo_freq_hz"]) / 1e6, nan(e["echo_range_m"]) / 1e3
        for m, c in (("O", "#2a78d6"), ("X", "#1baf7a")):
            s = em == m
            a.plot(ef[s], er[s], ".", c=c, ms=3, label=f"true {m} echo", zorder=2)
        a.plot(f, rng[:, 0], "o", mfc="none", mec="#e34948", ms=4.5, label="tracked O path", zorder=4)
        ts = (q[:, 0] & 1) > 0
        a.plot(f[ts], rng[ts, 0], "x", c="#0b0b0b", ms=4, label="no echo over the threshold", zorder=5)
        a.axvline(e["fo_true_hz"] / 1e6, c="k", ls="--", lw=0.9, label="true foF2")
        if e.get("cusp"):
            a.axvline(e["cusp"]["fo_hz"] / 1e6, c="#e34948", ls=":", lw=1.2, label="foF2 of the cusp fit")
        a.set_ylim(0, 1000)
        a.set_xlim(left=0)
        a.set_xlabel("frequency (MHz)")
        if j == 0:
            a.set_ylabel("virtual range (km)")
            a.legend(fontsize=6.5, loc="upper left")
        a.set_title(f"{e['cell'][7:12]}, scene {e['index']}: error {e['hmf2_error_m'] / 1e3:+.0f} km\n{e['title']}", fontsize=8)
        st.grid(a)
        b = ax[1, j]
        ta, tn = nan(e["truth_alt_m"]) / 1e3, nan(e["truth_ne"])
        ra, rn = nan(e["ret_alt_m"]) / 1e3, nan(e["ret_ne"])
        b.plot(tn, ta, c="#0b0b0b", lw=1.2, label="true profile")
        b.plot(rn, ra, "o-", c="#e34948", ms=3, lw=0.8, label="retrieved levels")
        b.axhline(e["hmf2_true_m"] / 1e3, c="k", ls="--", lw=0.8, label="true hmF2")
        b.axhline(e["hmf2_est_m"] / 1e3, c="#e34948", ls=":", lw=1.2, label="estimated hmF2")
        b.set_xscale("log")
        b.set_xlim(1e9, 3e12)
        b.set_ylim(80, 750)
        b.set_xlabel("electron density (m$^{-3}$)")
        if j == 0:
            b.set_ylabel("altitude (km)")
            b.legend(fontsize=7, loc="upper left")
        st.grid(b)
    fig.tight_layout()
    st.savefig(fig, out / "hmf2_misses_anatomy.png")


def fig_causes(exp: pd.DataFrame, out: Path) -> None:
    st = _style()
    import matplotlib.pyplot as plt

    base = exp[exp.exp == "base"].set_index(["cell", "index"])
    miss_ids = base[(base.role == "miss") & (base.hmf2_error_m.abs() > 50e3)].index
    names = [("base", "as pinned"), ("cut", "trace cut\nat true foF2"), ("fo", "true foF2\nto peak step"), ("cutfo", "both"),
             ("nopr", "no foF2\nprior"), ("ground", "ground-echo\nfoF2 first"), ("nfit12", "12 points\nin peak fit")]
    fig, ax = plt.subplots(1, 2, figsize=(13, 4.8), gridspec_kw={"width_ratios": [1.5, 1]})
    a = ax[0]
    rng = np.random.default_rng(3)
    for k, (key, _lab) in enumerate(names):
        t = exp[(exp.exp == key)].set_index(["cell", "index"]).loc[miss_ids]
        e = (t.hmf2_error_m.abs() / 1e3).clip(lower=0.1)
        a.scatter(k + rng.uniform(-0.18, 0.18, len(e)), e, s=10, c="#2a78d6" if key != "base" else "#8a8983", alpha=0.75, zorder=3)
        a.plot([k - 0.3, k + 0.3], [e.median()] * 2, c="#e34948", lw=2, zorder=4)
    a.axhline(20, c="k", ls=":", lw=0.8)
    a.set_yscale("log")
    a.set_ylim(0.1, 400)
    a.set_yticks([0.1, 1, 2, 5, 10, 20, 50, 100, 200, 300])
    a.set_yticklabels(["0.1", "1", "2", "5", "10", "20", "50", "100", "200", "300"])
    a.set_xticks(range(len(names)))
    a.set_xticklabels([n[1] for n in names], fontsize=8)
    a.set_ylabel("|hmF2 error| (km), the scenes that miss by over 50 km")
    a.set_title(f"One change at a time: {len(miss_ids)} scenes with a pinned error over 50 km (red bar: median)", fontsize=10)
    st.grid(a, "y")
    a = ax[1]
    shares = []
    for key, _lab in names[1:]:
        t = exp[(exp.exp == key)].set_index(["cell", "index"]).loc[miss_ids]
        shares.append(100 * (t.hmf2_error_m.abs() < 20e3).mean())
    a.barh(range(len(shares)), shares, color="#2a78d6", zorder=3)
    a.set_yticks(range(len(shares)))
    a.set_yticklabels([n[1].replace("\n", " ") for n in names[1:]], fontsize=8)
    a.invert_yaxis()
    for i, v in enumerate(shares):
        a.text(v + 1, i, f"{v:.0f} %", va="center", fontsize=8)
    a.set_xlim(0, 110)
    a.set_xlabel("share of those scenes brought under 20 km (%)")
    st.grid(a, "x")
    fig.tight_layout()
    st.savefig(fig, out / "hmf2_misses_causes.png")


def fig_flags(d: pd.DataFrame, scores: pd.DataFrame, out: Path) -> None:
    st = _style()
    import matplotlib.pyplot as plt

    import hmf2_miss_flags as fl

    F = fl.features(d, None)
    w = d.scene_weight.to_numpy()
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 5))
    pick = ["cusp_rms_km", "gap_scale_heights", "hmf2_est_km", "fit_sigma_km", "hmf2_sigma_km", "fit_at_bound", "fo_disagree_flag"]
    cols = ["#eb6834", "#2a78d6", "#1baf7a", "#eda100", "#4a3aa7", "#e87ba4", "#8a8983"]
    for a, km in zip(ax, (50.0, 100.0), strict=False):
        miss = d.abs_err_km.to_numpy() > km
        for c, col in zip(pick, cols, strict=False):
            x = F[c].to_numpy(float)
            sgn = 1.0 if fl._auc(x, miss) >= 0.5 else -1.0
            z = sgn * x
            ok = np.isfinite(z)
            thr = np.unique(np.quantile(z[ok], np.linspace(0, 1, 400)))
            caught = [w[(z > t) & miss].sum() / w[miss].sum() for t in thr]
            disc = [w[(z > t) & ~miss].sum() / w[~miss].sum() for t in thr]
            a.plot(disc, caught, c=col, lw=1.4, label=c.replace("_", " "), zorder=3)
        sub = scores[(scores.miss_km == km) & (scores.flag == "combined (logistic)")]
        a.plot(sub.discarded_mean, sub.caught_mean, "s-", c="#0b0b0b", ms=6, lw=1.6, label="combined, held-out half", zorder=4)
        a.plot([0, 1], [0, 1], c="#8a8983", lw=0.6, ls=":")
        a.set_xlim(0, 0.6)
        a.set_ylim(0, 1.02)
        a.set_xlabel("good scenes thrown away (share)")
        a.set_ylabel(f"misses over {km:.0f} km caught (share)")
        a.set_title(f"A flag from the instrument's own report: miss = |error| > {km:.0f} km\n(curves: all scenes; squares: held-out half at 10, 20, 30 % budget)", fontsize=9)
        st.grid(a)
        if km == 50.0:
            a.legend(fontsize=7.5, loc="lower right")
    fig.tight_layout()
    st.savefig(fig, out / "hmf2_misses_flags.png")


def fig_fix(trials: dict[str, pd.DataFrame], base: pd.DataFrame, d: pd.DataFrame, out: Path) -> None:
    st = _style()
    import matplotlib.pyplot as plt

    names = list(trials)
    fig, ax = plt.subplots(1, 2, figsize=(11, 4.4), sharey=False)
    for a, alt in zip(ax, (500, 700), strict=False):
        vals = []
        for nm in ["pinned"] + names:
            vals.append(_pop_rms(trials.get(nm), base, d, alt))
        a.bar(range(len(vals)), vals, color=["#8a8983"] + ["#2a78d6"] * len(names), zorder=3)
        for i, v in enumerate(vals):
            a.text(i, v + 0.5, f"{v:.1f}", ha="center", fontsize=8)
        a.set_xticks(range(len(vals)))
        a.set_xticklabels(["pinned"] + [n.replace("_", "\n") for n in names], fontsize=8)
        a.set_ylabel("hmF2 error RMS over the in-band scenes (km)")
        a.set_title(f"{alt} km, 10 m antenna", fontsize=10)
        st.grid(a, "y")
    fig.tight_layout()
    st.savefig(fig, out / "hmf2_misses_fix.png")


def _pop_rms(trial: pd.DataFrame | None, base: pd.DataFrame, d: pd.DataFrame, alt: int) -> float:
    """RMS over all in-band scenes of an altitude: the run misses as run, the rest from the matched controls (weights scaled)."""
    s = d[d.alt_km == alt].set_index(["cell", "index"])
    if trial is None:
        return wrms(s.hm_err_km, s.scene_weight)
    t = trial.set_index(["cell", "index"])
    run = s.index.isin(t.index)
    e2 = 0.0
    w_all = s.scene_weight.sum()
    miss = t[t.role == "miss"]
    ctrl = t[t.role == "control"]
    ctrl_in = ctrl[ctrl.index.isin(s.index)]
    sm = s.loc[miss.index[miss.index.isin(s.index)]]
    e2 += float((sm.scene_weight * (miss.loc[sm.index].hmf2_error_m / 1e3) ** 2).sum())
    w_rest = s.scene_weight[~run].sum()
    sc = s.loc[ctrl_in.index]
    e2 += float(w_rest / sc.scene_weight.sum() * (sc.scene_weight * (ctrl_in.loc[sc.index].hmf2_error_m / 1e3) ** 2).sum())
    return float(np.sqrt(e2 / w_all))


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--levels", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=Path("docs/figures"))
    ap.add_argument("--data", type=Path, default=EXP)
    a = ap.parse_args(argv)
    d = load()
    d = d[d.ok].reset_index(drop=True)
    d = add_levels(d, pd.read_pickle(a.levels))
    a.out.mkdir(parents=True, exist_ok=True)
    fig_where(d, a.out)
    if (a.data / "examples.json").exists():
        fig_anatomy(a.data / "examples.json", a.out)
    if (a.data / "experiments.csv").exists():
        fig_causes(pd.read_csv(a.data / "experiments.csv"), a.out)
    if (a.data / "flag_scores.csv").exists():
        fig_flags(d, pd.read_csv(a.data / "flag_scores.csv"), a.out)
    trials = {p.stem[len("trial_"):]: pd.read_csv(p) for p in sorted(a.data.glob("trial_*.csv"))}
    if trials:
        fig_fix(trials, None, d, a.out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
