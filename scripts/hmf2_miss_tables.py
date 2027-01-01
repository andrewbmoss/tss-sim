"""Layer: scripts
WP: WP7
Claims: C2
Status: exploratory
Requirements: SCI-01

The tables of ``docs/hmf2-misses.md`` (1 January 2027), as text, from the stored runs and the exploratory files.

    python scripts/hmf2_miss_tables.py --pin-levels data/reference/wp7_p3_sweep_defaults2/trade_space_levels.csv.gz --out data/exploratory/hmf2_misses

Writes ``tables.md`` and ``levels10.pkl`` (the level rows of the 10 m cells at 500 and 700 km, which the other scripts read with ``--levels``).
Everything is a weighted share over the orbit classes (the scene weights of the pin) unless it says a count.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from hmf2_miss_common import PIN, add_levels, load, wrms  # noqa: E402


def share(s: pd.DataFrame, cond: pd.Series) -> float:
    return 100.0 * float((s.scene_weight * cond).sum() / s.scene_weight.sum())


def md(df: pd.DataFrame, floatfmt: str = ".1f") -> str:
    cols = list(df.columns)
    lines = ["| " + " | ".join(str(c) for c in cols) + " |", "|" + "|".join("---" for _ in cols) + "|"]
    for _, r in df.iterrows():
        lines.append("| " + " | ".join(format(v, floatfmt) if isinstance(v, float) else str(v) for v in r.to_list()) + " |")
    return "\n".join(lines)


def describe(d: pd.DataFrame, by: list[str]) -> pd.DataFrame:
    rows = []
    for key, s in d.groupby(by, observed=True):
        key = key if isinstance(key, tuple) else (key,)
        rows.append({**dict(zip(by, key, strict=True)), "scenes": len(s), "RMS (km)": wrms(s.hm_err_km, s.scene_weight), "median |error| (km)": float(s.abs_err_km.median()),
                     "over 50 km (%)": share(s, s.abs_err_km > 50), "over 100 km (%)": share(s, s.abs_err_km > 100), "misses (n > 50 km)": int((s.abs_err_km > 50).sum())})
    return pd.DataFrame(rows)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--pin-levels", type=Path, default=PIN / "trade_space_levels.csv.gz")
    ap.add_argument("--out", type=Path, default=Path("data/exploratory/hmf2_misses"))
    a = ap.parse_args(argv)
    a.out.mkdir(parents=True, exist_ok=True)
    lv_path = a.out / "levels10.pkl"
    if lv_path.exists():
        L = pd.read_pickle(lv_path)
    else:
        L = pd.read_csv(a.pin_levels, low_memory=False)
        L = L[L.cell.str.match(r"wp7_a1_(500|700)km_10m_o[12]_(min|max)$")]
        L.to_pickle(lv_path)
    d = load()
    d = d[d.ok].reset_index(drop=True)
    d = add_levels(d, L)
    d["local time"] = np.where((d.lt_h >= 6) & (d.lt_h < 18), "day (06 to 18 h)", "night")
    d["|latitude| (deg)"] = pd.cut(d.scene_lat.abs(), [0, 20, 45, 65, 91], labels=["0 to 20", "20 to 45", "45 to 65", "65 to 90"], right=False)
    d["true foF2 (MHz)"] = pd.cut(d.fof2_true_mhz, [0, 3, 6, 10, 30], labels=["under 3", "3 to 6", "6 to 10", "over 10"])
    d["f_N at spacecraft band"] = d.scene_band.astype(int).map({1: "0.33 to 1.5 MHz", 2: "1.5 to 2.5", 3: "2.5 to 4", 4: "4 MHz or more"})
    d["sweep top / foF2"] = pd.cut(20.0 / d.fof2_true_mhz, [0, 1.6, 2.5, 100], labels=["under 1.6", "1.6 to 2.5", "over 2.5"])
    d["solar level"] = d.solar
    d["orbit class"] = d.orbit.map({"o1": "O1 (80 deg)", "o2": "O2 (30 deg)"})
    out: list[str] = []
    out.append("## Overall\n")
    rows = []
    for alt, s in d.groupby("alt_km"):
        rows.append({"altitude (km)": alt, "in-band scenes": len(s), "RMS (km)": wrms(s.hm_err_km, s.scene_weight), "median |error| (km)": float(s.abs_err_km.median()),
                     "over 30 km (%)": share(s, s.abs_err_km > 30), "over 50 km (%)": share(s, s.abs_err_km > 50), "over 100 km (%)": share(s, s.abs_err_km > 100),
                     "over 150 km (%)": share(s, s.abs_err_km > 150), "underestimates among misses over 50 km (%)": 100 * float((s[s.abs_err_km > 50].hm_err_km < 0).mean())})
    out.append(md(pd.DataFrame(rows)))
    for title, by in (("Solar level", ["solar level"]), ("Orbit class", ["orbit class"]), ("Local time", ["local time"]), ("Latitude", ["|latitude| (deg)"]),
                      ("True foF2", ["true foF2 (MHz)"]), ("Plasma frequency at the spacecraft", ["f_N at spacecraft band"]), ("Sweep top over foF2", ["sweep top / foF2"]),
                      ("Solar level and local time", ["solar level", "local time"])):
        out.append(f"\n## By {title.lower()}\n")
        t = describe(d, ["alt_km"] + by).rename(columns={"alt_km": "altitude (km)"})
        out.append(md(t))
    out.append("\n## Cause class (from the stored levels)\n")
    rows = []
    for (alt, c), s in d.groupby(["alt_km", "cause"]):
        rows.append({"altitude (km)": alt, "class": c, "scenes": len(s), "over 50 km": int((s.abs_err_km > 50).sum()), "over 100 km": int((s.abs_err_km > 100).sum()),
                     "median |error| (km)": float(s.abs_err_km.median()), "median error of the valid levels (km)": float(s.valid_med_abs_herr_m.median() / 1e3),
                     "median gap, lowest valid level over true peak (km)": float(s.valid_gap_km.median())})
    out.append(md(pd.DataFrame(rows)))
    out.append("\nRMS if the ghost class were exact: " + ", ".join(f"{alt} km {wrms(np.where(s.cause == 'ghost', 0.0, s.hm_err_km), s.scene_weight):.1f} km (now {wrms(s.hm_err_km, s.scene_weight):.1f})" for alt, s in d.groupby("alt_km")))
    from scipy.stats import spearmanr

    d["start_dev"] = d.f0_hz / d.fn_sat_true_hz - 1
    out.append("\n## Other checks\n")
    out.append(f"* Starting value: f0 over the true f_N is {d.start_dev.min() + 1:.3f} to {d.start_dev.max() + 1:.3f} (standard deviation {d.start_dev.std():.3f}); no scene has a start outside 0.8 to 1.1; "
               f"Spearman correlation of the start error with the hmF2 error {spearmanr(d.start_dev, d.hm_err_km)[0]:.2f}.")
    near = d[d.cause == "near"]
    out.append(f"* hmF2 error against foF2 error (scenes whose trace ends at the cusp, n = {len(near)}): slope {np.polyfit(100 * near.fof2_err_frac, near.hm_err_km, 1)[0]:.1f} km per per cent; "
               f"all scenes, Pearson correlation {np.corrcoef(d.fof2_err_frac, d.hm_err_km)[0, 1]:.2f}.")
    runs = pd.read_csv(PIN / "trade_space_runs.csv", low_memory=False)
    r = runs[runs.configuration.str.match(r"wp7_a1_(500|700)km_(5|10|20|40)m_o[12]_(min|max)$")].copy()
    m = r.configuration.str.extract(r"wp7_a1_(\d+)km_(\d+)m_(o\d)_(min|max)$")
    r["alt"], r["ant"], r["orb"], r["sol"] = m[0].astype(int), m[1].astype(int), m[2], m[3]
    r = r[(r.scene_band >= 1) & (r.peak_estimate_delivered.astype(str) == "True")]
    r["err"] = r.hmf2_error_m.abs() / 1e3
    piv = r.pivot_table(index=["alt", "orb", "sol", "index"], columns="ant", values="err")
    rows = []
    for alt in (500, 700):
        p = piv.loc[alt].dropna()
        row = {"altitude (km)": alt, "scenes": len(p)}
        for ant in (5, 10, 20, 40):
            row[f"{ant} m: RMS (km)"] = float(np.sqrt((p[ant] ** 2).mean()))
            row[f"{ant} m: over 50 km"] = int((p[ant] > 50).sum())
        for ant in (5, 20, 40):
            row[f"10 m misses also over 50 km at {ant} m"] = int(((p[10] > 50) & (p[ant] > 50)).sum())
        rows.append(row)
    out.append("\n## Same scenes, other antennas (unweighted)\n")
    out.append(md(pd.DataFrame(rows)))
    # experiments
    e_path = a.out / "experiments.csv"
    if e_path.exists():
        e = pd.read_csv(e_path)
        out.append("\n## One-change experiments (miss = pinned |error| over 50 km; controls = 100 scenes of the rest)\n")
        base = e[e.exp == "base"].set_index(["cell", "index"])
        miss = base[(base.role == "miss") & (base.hmf2_error_m.abs() > 50e3)].index
        ctrl = base[base.role == "control"].index
        rows = []
        for key in ["base", "cut", "fo", "cutfo", "nopr", "ground", "nfit12", "rgate", "rgate100"]:
            t = e[e.exp == key].set_index(["cell", "index"])
            tm, tc = t.loc[miss], t.loc[ctrl]
            bc = base.loc[ctrl]
            rows.append({"experiment": key, "misses: median |error| (km)": float(tm.hmf2_error_m.abs().median() / 1e3), "misses: RMS (km)": float(np.sqrt((tm.hmf2_error_m ** 2).mean()) / 1e3),
                         "misses under 20 km": int((tm.hmf2_error_m.abs() < 20e3).sum()), "misses under 50 km": int((tm.hmf2_error_m.abs() < 50e3).sum()), "of": len(miss),
                         "controls: median |error| (km)": float(tc.hmf2_error_m.abs().median() / 1e3),
                         "controls worse by over 10 km": int(((tc.hmf2_error_m.abs() - bc.hmf2_error_m.abs()) > 10e3).sum()),
                         "controls better by over 10 km": int(((bc.hmf2_error_m.abs() - tc.hmf2_error_m.abs()) > 10e3).sum())})
        out.append(md(pd.DataFrame(rows)))
    (a.out / "tables.md").write_text("\n".join(out) + "\n", encoding="utf-8")
    print("\n".join(out))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
