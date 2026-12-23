"""Coverage of the propagated sigma for two lamina laws, and where the points beyond three sigma are.

    python scripts/lamina_law_calibration_report.py coverage  --default <wp6_coverage run> --jackson <run> [--jackson-before <run>]
    python scripts/lamina_law_calibration_report.py diagnose  --default <run> --jackson <run>

Reads the ``wp6_coverage`` outputs (``wp6_campaign_runs.csv`` and ``wp6_campaign_levels.csv.gz``), recombines the
sigma of each retrieved point the way ``wp6_coverage`` does (range term, the starting-value term of the
``quad_half_step`` treatment, and every bias term in quadrature) and prints markdown tables.  Nothing here changes a
sigma or a table: ``diagnose`` states what a point's sigma would have been under a stated change, to say what the
change would explain, never to choose one.
"""

from __future__ import annotations

import argparse
import csv
import gzip
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval.error_budget import BIAS_TERMS
from tss.studies import wp6_coverage as cov

VARIANT = "quad_half_step"
RATIO_BINS = (("below 1.05", 0.0, 1.05), ("1.05 to 1.15", 1.05, 1.15), ("1.15 and over", 1.15, 1e9))
TERM_NAMES = ("range", "starting_value", *BIAS_TERMS)


def load(folder: Path) -> dict[str, Any]:
    """Every point of a run as arrays, with the run's labels repeated per point."""
    runs = {r["run_id"]: r for r in csv.DictReader(open(folder / "wp6_campaign_runs.csv", encoding="utf-8", newline=""))}
    cols: dict[str, list[Any]] = {}
    with gzip.open(folder / "wp6_campaign_levels.csv.gz", "rt", encoding="utf-8", newline="") as fh:
        for row in csv.DictReader(fh):
            for k, v in row.items():
                cols.setdefault(k, []).append(v)
    n = len(cols["run_id"])
    out: dict[str, Any] = {"n": n}
    for k, v in cols.items():
        if k == "run_id":
            out[k] = np.array(v)
        else:
            out[k] = np.array([float(x) if x not in ("", None) else math.nan for x in v])
    out["set"] = np.array([runs[r]["set"] for r in out["run_id"]])
    out["clutter"] = np.array([runs[r]["clutter"] for r in out["run_id"]])
    out["case"] = np.array([runs[r]["case"] for r in out["run_id"]])
    out["f0_hz"] = np.array([float(runs[r]["f0_hz"] or "nan") for r in out["run_id"]])
    out["key"] = np.array([f"{r}|{int(lv)}" for r, lv in zip(out["run_id"], out["level"], strict=True)])
    # f1 / f0: the lowest plasma frequency above the starting value, of the run's levels
    ratio = np.full(n, math.nan)
    ids = out["run_id"]
    pf = out["plasma_freq_hz"]
    for rid in np.unique(ids):
        m = ids == rid
        f0 = out["f0_hz"][m][0]
        above = pf[m][np.isfinite(pf[m]) & (pf[m] > f0 * (1.0 + 1e-6))]
        ratio[m] = above.min() / f0 if above.size and f0 > 0 else math.nan
    out["ratio"] = ratio
    # the sigma terms of each point (the covariance diagonal's terms), and the total
    sig = {"range": out["sigma_range_m"], "starting_value": out[f"sigma_f0__{VARIANT}_m"]}
    for t in BIAS_TERMS:
        sig[t] = np.nan_to_num(np.abs(out[f"bias_{t}_m"]), nan=0.0)
    out["terms"] = sig
    lv = {k: out[k] for k in out if isinstance(out[k], np.ndarray)}
    lv["height_error_m"] = out["height_error_m"]
    out["total"] = cov.total_sigma(lv, VARIANT)
    out["z"] = out["height_error_m"] / out["total"]
    out["ok"] = np.isfinite(out["z"]) & (out["total"] > 0.0)
    return out


def shares(z: np.ndarray) -> tuple[float, float, float]:
    a = np.abs(z)
    return float(np.mean(a <= 1.0)), float(np.mean(a <= 2.0)), float(np.mean(a > 3.0))


def pct(x: float) -> str:
    return f"{100.0 * x:.1f} %"


def cells(d: dict[str, Any]) -> list[tuple[str, np.ndarray]]:
    ok = d["ok"]
    out = []
    for s in ("chapman", "isis1"):
        for c in ("on", "off"):
            out.append((f"{s}/{c}", ok & (d["set"] == s) & (d["clutter"] == c)))
    out.append(("all", ok.copy()))
    return out


def coverage(argv: list[str]) -> str:
    ap = argparse.ArgumentParser()
    ap.add_argument("--default", type=Path, required=True)
    ap.add_argument("--jackson", type=Path, required=True)
    ap.add_argument("--jackson-before", type=Path, default=None)
    a = ap.parse_args(argv)
    runs = {"default": load(a.default), "jackson": load(a.jackson)}
    if a.jackson_before:
        runs["jackson before"] = load(a.jackson_before)
    names = list(runs)
    head = " / ".join(names)
    lines = [f"Starting-value treatment `{VARIANT}`.  Each cell: {head}.", "",
             f"| Set / clutter | Points ({head}) | Within 1 sigma | Within 2 sigma | Beyond 3 sigma |", "|---|---|---|---|---|"]
    for name, _ in cells(runs["default"]):
        row = {k: dict(cells(d))[name] for k, d in runs.items()}
        sh = {k: shares(runs[k]["z"][row[k]]) if row[k].any() else (math.nan,) * 3 for k in names}
        lines.append(f"| {name} | " + " / ".join(str(int(row[k].sum())) for k in names) + " | "
                     + " / ".join(pct(sh[k][0]) for k in names) + " | " + " / ".join(pct(sh[k][1]) for k in names) + " | "
                     + " / ".join(pct(sh[k][2]) for k in names) + " |")
    lines += ["", "Median total sigma (m) and median error (m) of the points:", "", f"| Set / clutter | Median total sigma ({head}) | Median error ({head}) |", "|---|---|---|"]
    for name, _ in cells(runs["default"]):
        row = {k: dict(cells(d))[name] for k, d in runs.items()}
        lines.append(f"| {name} | " + " / ".join(f"{np.median(runs[k]['total'][row[k]]):.0f}" for k in names) + " | "
                     + " / ".join(f"{np.median(runs[k]['height_error_m'][row[k]]):.0f}" for k in names) + " |")
    return "\n".join(lines)


def diagnose(argv: list[str]) -> str:
    ap = argparse.ArgumentParser()
    ap.add_argument("--default", type=Path, required=True)
    ap.add_argument("--jackson", type=Path, required=True)
    a = ap.parse_args(argv)
    d, j = load(a.default), load(a.jackson)
    lines: list[str] = []

    def row_set(x: dict[str, Any], mask: np.ndarray) -> str:
        if not mask.any():
            return "n/a"
        w1, w2, b3 = shares(x["z"][mask])
        return f"{pct(w1)} / {pct(w2)} / {pct(b3)}"

    lines += ["Within 1 / within 2 / beyond 3 sigma, default and jackson, by group of points (ratio = f1 / f0 of the run).", "",
              "| Group | Points | Default | Jackson |", "|---|---|---|---|"]
    ok_d, ok_j = d["ok"], j["ok"]
    for s in ("chapman", "isis1"):
        for c in ("on", "off"):
            for lab, lo, hi in RATIO_BINS:
                md = ok_d & (d["set"] == s) & (d["clutter"] == c) & (d["ratio"] >= lo) & (d["ratio"] < hi)
                mj = ok_j & (j["set"] == s) & (j["clutter"] == c) & (j["ratio"] >= lo) & (j["ratio"] < hi)
                if md.any() or mj.any():
                    lines.append(f"| {s}/{c}, ratio {lab} | {int(md.sum())} / {int(mj.sum())} | {row_set(d, md)} | {row_set(j, mj)} |")
    # the first levels
    for lab, lo, hi in (("levels 0 to 2", 0, 3), ("levels 3 to 9", 3, 10), ("levels 10 and deeper", 10, 10**6)):
        md = ok_d & (d["set"] == "isis1") & (d["level"] >= lo) & (d["level"] < hi)
        mj = ok_j & (j["set"] == "isis1") & (j["level"] >= lo) & (j["level"] < hi)
        lines.append(f"| isis1, {lab} | {int(md.sum())} / {int(mj.sum())} | {row_set(d, md)} | {row_set(j, mj)} |")

    # which term is largest
    lines += ["", "Which sigma term is largest at the point (share of points, and the share of those beyond three sigma), by law.", "",
              "| Term | Default: share of points | Default: beyond 3 sigma | Jackson: share of points | Jackson: beyond 3 sigma |", "|---|---|---|---|---|"]
    stats = {}
    for lab, x in (("default", d), ("jackson", j)):
        arr = np.vstack([x["terms"][t] for t in TERM_NAMES])
        top = np.argmax(arr, axis=0)
        stats[lab] = (top, x)
    for k, t in enumerate(TERM_NAMES):
        cells_row = []
        for lab in ("default", "jackson"):
            top, x = stats[lab]
            m = x["ok"] & (top == k)
            cells_row += [pct(m.sum() / x["ok"].sum()) if m.any() else "0", pct(shares(x["z"][m])[2]) if m.any() else "-"]
        if any(c not in ("0", "-") for c in cells_row):
            lines.append(f"| {t} | " + " | ".join(cells_row) + " |")

    # where are the points beyond three sigma
    def tags(x: dict[str, Any], m: np.ndarray) -> dict[str, int]:
        late = x["ratio"] >= 1.15
        first = x["level"] < 3
        mislabel = np.abs(np.nan_to_num(x["bias_mislabelling_m"])) > 0.0
        clutter = x["clutter"] == "on"
        return {"all beyond 3 sigma": int(m.sum()), "ISIS-1": int((m & (x["set"] == "isis1")).sum()),
                "Chapman": int((m & (x["set"] == "chapman")).sum()), "clutter on": int((m & clutter).sum()),
                "late start (f1/f0 >= 1.15)": int((m & late).sum()), "first three levels": int((m & first).sum()),
                "low-confidence or blended trace (mislabelling term > 0)": int((m & mislabel).sum()),
                "none of the above (ISIS-1, clutter off, ratio < 1.15, level >= 3, no mislabel term)":
                    int((m & ~(late | first | mislabel | clutter | (x["set"] == "chapman"))).sum())}

    td, tj = tags(d, ok_d & (np.abs(d["z"]) > 3.0)), tags(j, ok_j & (np.abs(j["z"]) > 3.0))
    lines += ["", "Points beyond three sigma, by where they are (a point can be in several rows).", "",
              "| Where | Default | Jackson |", "|---|---|---|"]
    for k in td:
        lines.append(f"| {k} | {td[k]} | {tj[k]} |")

    # the same point under both laws
    kd = {k: i for i, k in enumerate(d["key"])}
    idx_d, idx_j = [], []
    for i, k in enumerate(j["key"]):
        if k in kd:
            idx_d.append(kd[k])
            idx_j.append(i)
    idx_d, idx_j = np.array(idx_d), np.array(idx_j)
    both = d["ok"][idx_d] & j["ok"][idx_j]
    zd, zj = d["z"][idx_d][both], j["z"][idx_j][both]
    far_d, far_j = np.abs(zd) > 3.0, np.abs(zj) > 3.0
    lines += ["", f"The {int(both.sum())} points present in both runs (same run and level), by what each law did:", "",
              "| | Points |", "|---|---|",
              f"| beyond 3 sigma under both laws | {int((far_d & far_j).sum())} |",
              f"| beyond 3 sigma under default only | {int((far_d & ~far_j).sum())} |",
              f"| beyond 3 sigma under jackson only (new misses) | {int((~far_d & far_j).sum())} |",
              f"| within 3 sigma under both | {int((~far_d & ~far_j).sum())} |"]
    new = ~far_d & far_j
    if new.any():
        sj = {t: j["terms"][t][idx_j][both][new] for t in TERM_NAMES}
        sd_first = np.abs(np.nan_to_num(d["bias_first_lamina_m"][idx_d][both][new]))
        tot_j = j["total"][idx_j][both][new]
        err_j = np.abs(j["height_error_m"][idx_j][both][new])
        lam_j = sj["lamina_law"]
        lam_d = np.abs(np.nan_to_num(d["bias_lamina_law_m"][idx_d][both][new]))
        # what the sigma would have been with the default's lamina-law magnitude in place of jackson's
        tot_lam = np.sqrt(np.clip(tot_j**2 - lam_j**2 + lam_d**2, 0.0, None))
        tot_first = np.sqrt(tot_j**2 + sd_first**2)
        tot_both = np.sqrt(np.clip(tot_j**2 - lam_j**2 + lam_d**2 + sd_first**2, 0.0, None))
        lines += ["", f"Of the {int(new.sum())} new misses, how many would be within 3 sigma if the sigma of the jackson run had (diagnostic, not a proposal):", "",
                  "| Change to the jackson sigma | New misses that would be within 3 sigma | Share |", "|---|---|---|",
                  f"| the default law's lamina-law magnitude (about 964 m) in place of jackson's | {int((err_j <= 3 * tot_lam).sum())} | {pct((err_j <= 3 * tot_lam).mean())} |",
                  f"| the default run's first-lamina term at the same point added | {int((err_j <= 3 * tot_first).sum())} | {pct((err_j <= 3 * tot_first).mean())} |",
                  f"| both | {int((err_j <= 3 * tot_both).sum())} | {pct((err_j <= 3 * tot_both).mean())} |"]
        zd_new = np.abs(zd[new])
        lines += ["", f"Of the {int(new.sum())} new misses, the default law already had {pct(np.mean(zd_new > 2.0))} beyond 2 sigma and {pct(np.mean(zd_new > 1.0))} beyond 1 sigma "
                  f"(median |z| {np.median(zd_new):.2f}): they were near misses under the default."]
        err_s = j["height_error_m"][idx_j][both][new]
        err_d = d["height_error_m"][idx_d][both][new]
        lines += ["", f"Signs of the new misses: jackson error negative (levels too low) at {pct(np.mean(err_s < 0.0))}; default error at the same points "
                  f"median {np.median(err_d):.0f} m, negative at {pct(np.mean(err_d < 0.0))}; their ratio f1/f0 median {np.nanmedian(j['ratio'][idx_j][both][new]):.3f}; "
                  f"clutter on {pct(np.mean(j['clutter'][idx_j][both][new] == 'on'))}; ISIS-1 {pct(np.mean(j['set'][idx_j][both][new] == 'isis1'))}."]
        lines += ["", f"The new misses: median jackson sigma {np.median(tot_j):.0f} m, median error {np.median(err_j):.0f} m; "
                  f"median first-lamina term of the default run at the same points {np.median(sd_first):.0f} m."]
    ok_pts = int(np.sum(np.isfinite(j["height_error_m"])))
    lines += ["", f"Points with a sigma delivered: default {int(d['ok'].sum())} of {int(np.sum(np.isfinite(d['height_error_m'])))}, jackson {int(j['ok'].sum())} of {ok_pts}."]
    lines += ["", f"Signed error (m), jackson less default at the same point: median {np.median(j['height_error_m'][idx_j][both] - d['height_error_m'][idx_d][both]):.0f}; "
              f"jackson error closer to zero at {pct(np.mean(np.abs(j['height_error_m'][idx_j][both]) < np.abs(d['height_error_m'][idx_d][both])))} of the points."]
    return "\n".join(lines)


def with_magnitude(x: dict[str, Any], magnitude_m: float) -> np.ndarray:
    """The z-scores of a run's points with the lamina-law term replaced by ``magnitude_m`` (a what-if, nothing is written)."""
    lam = x["terms"]["lamina_law"]
    total = np.sqrt(np.clip(x["total"] ** 2 - lam**2 + magnitude_m**2, 0.0, None))
    return x["height_error_m"] / total


def whatif(argv: list[str]) -> str:
    """What lamina-law magnitude would give jackson the default's share beyond three sigma on the calibration records,
    and what that does on the check records.  The magnitude is found on the calibration set only; it is not adopted."""
    ap = argparse.ArgumentParser()
    ap.add_argument("--cal-default", type=Path, required=True)
    ap.add_argument("--cal-jackson", type=Path, required=True)
    ap.add_argument("--chk-default", type=Path, required=True)
    ap.add_argument("--chk-jackson", type=Path, required=True)
    a = ap.parse_args(argv)
    cd, cj, kd, kj = load(a.cal_default), load(a.cal_jackson), load(a.chk_default), load(a.chk_jackson)
    target = shares(cd["z"][cd["ok"]])[2]
    lo, hi = 0.0, 20000.0
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        z = with_magnitude(cj, mid)[cj["ok"]]
        if shares(z)[2] > target:
            lo = mid
        else:
            hi = mid
    m = 0.5 * (lo + hi)
    lines = [f"Beyond-3-sigma share of the default law on the calibration records: {pct(target)}.  The lamina-law magnitude that gives jackson the same share "
             f"on the same records is {m:.0f} m (jackson's table says {float(np.nanmax(cj['terms']['lamina_law'])):.0f} m, the default's 964 m).", "",
             "| Records | Law | Within 1 sigma | Within 2 sigma | Beyond 3 sigma |", "|---|---|---|---|---|"]
    for lab, dflt, jk in (("calibration (the magnitude was found here)", cd, cj), ("check (not used to find it)", kd, kj)):
        lines.append(f"| {lab} | default | " + " | ".join(pct(v) for v in shares(dflt["z"][dflt["ok"]])) + " |")
        lines.append(f"| {lab} | jackson, table magnitude | " + " | ".join(pct(v) for v in shares(jk["z"][jk["ok"]])) + " |")
        z = with_magnitude(jk, m)[jk["ok"]]
        lines.append(f"| {lab} | jackson, magnitude {m:.0f} m | " + " | ".join(pct(v) for v in shares(z)) + " |")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("what", choices=("coverage", "diagnose", "whatif"))
    ns, rest = ap.parse_known_args(argv)
    print({"coverage": coverage, "diagnose": diagnose, "whatif": whatif}[ns.what](rest))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
