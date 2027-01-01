"""Shared loader for the hmF2-miss diagnosis (exploratory, 1 January 2027).

Joins the pinned runs of ``wp7_p3_sweep_defaults2`` (10 m antenna, 500 and 700 km, in-band scenes) with the stored scene sets
(true profile, position, epoch, IRI extras).  Read-only on pinned data.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
PIN = ROOT / "data" / "reference" / "wp7_p3_sweep_defaults2"


def load(antenna_m: int = 10, alts=(500, 700)) -> pd.DataFrame:
    runs = pd.read_csv(PIN / "trade_space_runs.csv", low_memory=False)
    rows = []
    for alt in alts:
        for orb in ("o1", "o2"):
            for sol in ("min", "max"):
                cfg = f"wp7_a1_{alt}km_{antenna_m}m_{orb}_{sol}"
                r = runs[runs.configuration == cfg].copy()
                z = np.load(PIN / "scene_sets" / f"{orb}_{alt}km_{sol}.npz", allow_pickle=True)
                idx = r["index"].astype(int).to_numpy()
                ex = z["extra"]
                cols = [str(c) for c in z["extra_columns"]]
                for j, c in enumerate(cols):
                    r[c] = ex[idx, j]
                r["alt_km"] = alt
                r["orbit"] = orb
                r["solar"] = sol
                r["cell"] = cfg
                r["scene_lon"] = z["lon_deg"][idx]
                r["scene_lat"] = z["lat_deg"][idx]
                r["scene_fn_sat"] = z["fn_sat_hz"][idx]
                r["ne_true"] = list(z["ne"][idx])
                r["alt_grid_m"] = [z["alt_grid_m"]] * len(r)
                rows.append(r)
    d = pd.concat(rows, ignore_index=True)
    t = pd.to_datetime(d["epoch"].str.replace("Z", ""), utc=True)
    d["lt_h"] = (t.dt.hour + t.dt.minute / 60 + d["scene_lon"] / 15.0) % 24
    d["month"] = t.dt.month
    d["hm_err_km"] = d["hmf2_error_m"] / 1000.0
    d["hm_true_km"] = d["hmf2_true_m"] / 1000.0
    d["fof2_true_mhz"] = d["fo_true_hz"] / 1e6
    d["fn_sat_mhz"] = d["scene_fn_sat"] / 1e6
    d["fof2_err_frac"] = np.sqrt(1 + d["nmf2_error_fractional"]) - 1
    d["lowest_km"] = d["lowest_retrieved_alt_m"] / 1000.0
    d["true_gap_km"] = d["lowest_km"] - d["hm_true_km"]
    d["est_gap_km"] = d["gap_m"] / 1000.0
    d["sig_km"] = d["hmf2_sigma_m"] / 1000.0
    d["ok"] = d["peak_estimate_delivered"].astype(str).eq("True") & d["hm_err_km"].notna() & (d["scene_band"] >= 1)
    d["abs_err_km"] = d["hm_err_km"].abs()
    return d


def wrms(x, w):
    x = np.asarray(x, float)
    w = np.asarray(w, float)
    return float(np.sqrt(np.sum(w * x * x) / np.sum(w)))


def add_levels(d: pd.DataFrame, L: pd.DataFrame) -> pd.DataFrame:
    """Add what the stored levels say about the trace: levels above the true foF2 (no truth height), its top frequency, a cause class.

    ``L`` is the level table of ``trade_space_levels.csv.gz`` (the 10 m cells).  A level whose true height is missing lies above the
    true foF2 (the true profile has no such density): it is not an ionospheric echo.  The classes (first match):

    * ``ghost``: the retrieved profile has levels above the true foF2 and its top frequency is over 1.02 times the true foF2;
    * ``short``: its top frequency is under 0.9 times the true foF2 (the trace ends before the cusp);
    * ``near``: the trace ends within 0.9 to 1.02 times the true foF2.
    """
    L = L.copy()
    for c in ("alt_m", "plasma_freq_hz", "truth_alt_m", "height_error_m"):
        L[c] = pd.to_numeric(L[c], errors="coerce")
    L["ghost"] = L.truth_alt_m.isna()
    a = L.groupby(["cell", "run_id"]).agg(n_ghost=("ghost", "sum"), f_top=("plasma_freq_hz", "max"), alt_low=("alt_m", "min")).reset_index()
    v = L[L.truth_alt_m.notna()]
    b = v.groupby(["cell", "run_id"]).agg(valid_med_abs_herr_m=("height_error_m", lambda x: float(np.nanmedian(np.abs(x)))),
                                          f_top_valid=("plasma_freq_hz", "max"), low_valid_alt_m=("alt_m", "min")).reset_index()
    d = d.merge(a, on=["cell", "run_id"], how="left").merge(b, on=["cell", "run_id"], how="left")
    d["ftop_ratio"] = d.f_top / d.fo_true_hz
    d["valid_gap_km"] = d.low_valid_alt_m / 1e3 - d.hm_true_km
    d["cause"] = np.where((d.n_ghost > 0) & (d.ftop_ratio > 1.02), "ghost", np.where(d.ftop_ratio < 0.9, "short", "near"))
    return d
