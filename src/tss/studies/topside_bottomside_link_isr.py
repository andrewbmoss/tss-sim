"""Layer: studies
WP: WP2, WP6, WP7
Claims: C2
Status: partial
Requirements: SCI-01

The topside-to-bottomside link against measured incoherent scatter radar profiles.

What the model study cannot say
-------------------------------
``topside_bottomside_link`` draws its truth from IRI with different bottomside parameters.  A real ionosphere is not an IRI
profile with other parameters, so that study cannot show that the F2 peak carries most of the oblique-HF error of a real
climatological model.  Radar profiles can.  An incoherent scatter radar measures the density on both sides of the peak, at one
place and one time, with no model in between.

What is done
------------
For each radar profile that spans the peak (a log-quadratic peak inside the binned profile, the method of
``scripts/wif_topist_radar.py``), a **truth** profile is built from the radar: the binned median density through the peak, the
IRI shape scaled to meet it below the lowest bin, and an exponential decay above the highest.  The **reference** is IRI-2020 at the
radar's site and time (epoch indices, ``tss_link_profiles``).  The **updates** are the reference with only foF2 and hmF2 replaced:

``radar_peak``   the radar's own peak, the oracle: the most any peak update could do;
``topist``       the peak of the ISIS-2 TOPIST profile scaled from the coincident topside ionogram (the ionograms of the 57
                 ISIS-2 coincidences, within 500 km of the radar), a real topside sounding inverted by the standard method;
``layered``      the peak of ``tss.l4_retrieval`` run on the same scaled trace (``wp6_scaled_f2.run_pass``), which is the
                 instrument's own retrieval but on a scaled trace, not on the tracker's.

The observables are those of ``topside_bottomside_link`` (MUF, registration with and without elevation, pointing, skip distance), from
one stratified profile standing for the whole path.

What it can and cannot show
---------------------------
The radar is up to 500 km from the satellite, and it is 15 minutes of data from one place.  The IRI reference, the truth and the
updates are all single vertical profiles, so horizontal gradients are not in any of them.  The ISIS-2 ionograms are 1973-1979, at
solar cycle 21; the 57 ionograms are 7 passes, so the independent number of cases is nearer 7 than 57.  The ISIS-1 radar
coincidences carry no TOPIST profile and appear in the oracle comparison only.  Nothing here is a verification of SCI-01.

``tss study topside_bottomside_link_isr --out results/topside_bottomside_link_isr --set topside_bottomside_link_isr.generate=true``
"""

from __future__ import annotations

import collections
import datetime as dt
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyInputMissing, StudyResult, register_study
from tss.studies.topside_bottomside_link import (
    METRICS,
    PAIRS,
    correlation,
    make_profile,
    model_scores,
    read_mat,
    run_matlab,
    score_row,
    shape_metrics,
    stat_block,
    truth_operating_points,
    write_cases,
    write_rows,
)

NAMES = "YEAR MONTH DAY HOUR MIN SEC GDALT GDLAT GLON NE NEL DNE EL1 AZ1".split()
DEFAULTS: dict[str, Any] = {
    "storage_dir": "C:/Users/Andrew/mcp_code_executor/storage", "ranges_km": [1000.0, 2000.0, 3000.0], "f_frac": 0.85,
    "bin_km": 25.0, "min_bins": 4, "max_lowest_km": 320.0, "window_s": 900.0, "generate": False, "bridge_dir": None,
}


def _num(x: str) -> float | None:
    try:
        v = float(x)
    except ValueError:
        return None
    return v if math.isfinite(v) else None


def radar_points(storage: Path) -> dict[str, list[tuple[dt.datetime, float, float, float, float]]]:
    """Valid radar points by radar: (time, geodetic altitude km, density m^-3, latitude, longitude).  The filter of wif_topist_radar."""
    pts: dict[str, set] = collections.defaultdict(set)
    for e in json.load(open(storage / "isr_data_index2.json")):
        for line in open(storage / "isr_data" / e["out"], encoding="utf-8"):
            p = line.split()
            if len(p) != len(NAMES):
                continue
            d = dict(zip(NAMES, (_num(x) for x in p), strict=True))
            ne = d["NE"] if d["NE"] and d["NE"] > 0 else (10 ** d["NEL"] if d["NEL"] and 7 < d["NEL"] < 14 else None)
            if ne is None or d["GDALT"] is None:
                continue
            if d["EL1"] is not None and d["EL1"] < 45:
                continue
            if d["DNE"] is not None and d["DNE"] >= 0.5 * ne:
                continue
            t = dt.datetime(int(d["YEAR"]), int(d["MONTH"]), int(d["DAY"]), int(d["HOUR"]), int(d["MIN"]), int(d["SEC"]))
            pts[e["radar"]].add((t, d["GDALT"], ne, d["GDLAT"], d["GLON"]))
    return {k: sorted(v) for k, v in pts.items()}


def binned_profile(points: list, t: dt.datetime, opts: dict[str, Any]) -> dict[str, Any] | None:
    """The radar profile of the window about ``t``: binned medians, the log-quadratic peak, the site."""
    w = float(opts["window_s"])
    bk = float(opts["bin_km"])
    s = [(a, n, la, lo) for (tt, a, n, la, lo) in points if abs((tt - t).total_seconds()) <= w and 100.0 <= a <= 700.0]
    b: dict[int, list[float]] = collections.defaultdict(list)
    for a, n, _la, _lo in s:
        b[int(a // bk)].append(n)
    keys = sorted(b)
    if len(keys) < int(opts["min_bins"]):
        return None
    z = np.array([k * bk + bk / 2 for k in keys])
    lg = np.array([math.log(float(np.median(b[k]))) for k in keys])
    i = int(np.argmax(lg))
    if i == 0 or i == len(lg) - 1 or z[0] > float(opts["max_lowest_km"]):
        return None
    a2, b2, c2 = np.polyfit(z[i - 1:i + 2], lg[i - 1:i + 2], 2)
    if not a2 < 0:
        return None
    h = float(min(max(-b2 / (2 * a2), z[i - 1]), z[i + 1]))
    npk = float(math.exp(a2 * h * h + b2 * h + c2))
    return {"alt_km": z, "ln_ne": lg, "hmf2_km": h, "nmf2": npk, "lat": float(np.median([x[2] for x in s])),
            "lon": float(((np.median([x[3] for x in s]) + 180.0) % 360.0) - 180.0), "n_points": len(s)}


def truth_profile(radar: dict[str, Any], iri_ne: np.ndarray, alt: np.ndarray) -> np.ndarray:
    """Radar profile on ``alt``: PCHIP through the bin medians and the fitted peak; IRI scaled to meet it below; decay above."""
    from scipy.interpolate import PchipInterpolator

    z, lg = radar["alt_km"], radar["ln_ne"]
    hp, npk = radar["hmf2_km"], radar["nmf2"]
    keep = np.abs(z - hp) > 0.6 * (z[1] - z[0])
    zz = np.append(z[keep], hp)
    ll = np.append(lg[keep], math.log(npk))
    o = np.argsort(zz)
    zz, ll = zz[o], ll[o]
    f = PchipInterpolator(zz, ll)
    ne = np.empty_like(alt, dtype=float)
    inside = (alt >= zz[0]) & (alt <= zz[-1])
    ne[inside] = np.exp(f(alt[inside]))
    below = alt < zz[0]
    iri_lo = float(np.interp(zz[0], alt, iri_ne))
    scale = math.exp(ll[0]) / iri_lo if iri_lo > 0 else 1.0
    ne[below] = iri_ne[below] * scale
    above = alt > zz[-1]
    ne[above] = math.exp(ll[-1]) * np.exp(-(alt[above] - zz[-1]) / 80.0)
    return ne


def _valid_peak(fof2_mhz: float, hmf2_km: float) -> bool:
    """A peak IRI can take as an override: finite, foF2 above 1.5 MHz, hmF2 between 180 and 650 km."""
    return bool(np.isfinite(fof2_mhz) and np.isfinite(hmf2_km) and 1.5 < fof2_mhz < 30.0 and 180.0 < hmf2_km < 650.0)


def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = {**DEFAULTS, **dict(config.get("topside_bottomside_link_isr", {}) or {})}
    if not isinstance(opts["ranges_km"], list):
        opts["ranges_km"] = [opts["ranges_km"]]
    storage = Path(opts["storage_dir"])
    if not (storage / "isr_data_index2.json").is_file():
        raise StudyInputMissing(f"{storage / 'isr_data_index2.json'} is not on this machine: the radar profiles of the ISIS coincidences "
                                "(Plans/retrieval_test_datasets_2026-12-21.md in the Dissertation repository) are kept there.")
    root = repo_root()
    bridge = Path(opts["bridge_dir"] or root / "data" / "bridge")
    py, mt = bridge / "python", bridge / "matlab"
    py.mkdir(parents=True, exist_ok=True)
    mt.mkdir(parents=True, exist_ok=True)
    out_dir.mkdir(parents=True, exist_ok=True)
    generate = str(opts["generate"]).lower() in ("1", "true", "yes")
    t0 = time.time()
    pts = radar_points(storage)

    # radar windows: every entry of the index, deduplicated by radar and half hour
    entries = json.load(open(storage / "isr_data_index2.json"))
    cases: list[dict[str, Any]] = []
    seen: set[tuple[str, str]] = set()
    for e in entries:
        t = dt.datetime.fromisoformat(e["start"]) + 0.5 * (dt.datetime.fromisoformat(e["end"]) - dt.datetime.fromisoformat(e["start"]))
        key = (e["radar"], t.strftime("%Y%m%d%H") + str(t.minute // 30))
        if key in seen:
            continue
        rp = binned_profile(pts.get(e["radar"], []), t, opts)
        if rp is None:
            continue
        seen.add(key)
        cases.append({"entry": e, "t": t, "radar": rp})
    # TOPIST ionograms: one case per ionogram, with the radar window of its own time
    from tss.data import spdf_topist as tp
    from tss.studies import wp6_scaled_f2 as w

    tcases: list[dict[str, Any]] = []
    for h in json.load(open(storage / "topist_isr_index.json")):
        t = dt.datetime.fromisoformat(h["time_utc"][:19])
        rp = binned_profile(pts.get(h["radar"], []), t, opts)
        if rp is not None and w.selectable(tp.read_topist(str(storage / "topist_isr" / h["topist"])))[0]:
            tcases.append({"topist": h, "t": t, "radar": rp, "entry": {"radar": h["radar"], "sat": h["sat"]}})
    if not cases or not tcases:
        raise RuntimeError("no radar profile spans the peak under the options given")

    # peaks of the retrievals on the TOPIST ionograms
    peaks: dict[str, dict[str, float]] = {}
    cache = py / f"tbl_isr_peaks_{len(tcases)}.json"
    if cache.is_file():
        peaks = json.loads(cache.read_text(encoding="utf-8"))
    for c in tcases:
        name = c["topist"]["topist"]
        if name in peaks:
            continue
        rec = tp.read_topist(str(storage / "topist_isr" / name))
        pk = {"topist_fof2_mhz": float(rec.fof2_mhz), "topist_hmf2_km": float(rec.hmf2_km), "layered_fof2_mhz": float("nan"),
              "layered_hmf2_km": float("nan")}
        try:
            row = w.run_pass(storage / "topist_isr" / name, variant="as_scaled")
            if not row["error"] and math.isfinite(row["nmf2_ours"]):
                pk["layered_fof2_mhz"] = math.sqrt(80.6 * row["nmf2_ours"]) / 1e6
                pk["layered_hmf2_km"] = float(row["hmf2_ours_km"])
        except Exception as exc:  # a pass the inversion cannot take has no layered peak
            pk["layered_error"] = str(exc)[:80]
        peaks[name] = pk
    cache.write_text(json.dumps(peaks, indent=1), encoding="utf-8")

    # stage A: IRI at each radar window; stage B: the updates
    tag = f"tbl_isr_{len(cases)}_{len(tcases)}"
    allc = [(f"oth{i}", c) for i, c in enumerate(cases)] + [(f"top{i}", c) for i, c in enumerate(tcases)]
    rows_a = []
    for i, (_k, c) in enumerate(allc):
        t = c["t"]
        b = {"when": t, "lat": c["radar"]["lat"], "lon": c["radar"]["lon"], "r12": -1.0}
        rows_a.append(score_row(i + 1, b))
    write_cases(py / f"{tag}_refs.csv", rows_a)
    run_matlab(py / f"{tag}_refs.csv", mt / f"{tag}_refs.mat", generate=generate, root=root)
    refs = read_mat(mt / f"{tag}_refs.mat")
    if np.any(refs["extra"][:, 5] == 1):
        raise RuntimeError("IRI failed for some radar window")
    shape_rows: list[dict[str, Any]] = []
    for i, (k, c) in enumerate(allc):
        if not k.startswith("oth"):
            continue
        iri_ne = np.nan_to_num(refs["ne"][i], nan=0.0)
        z = c["radar"]["alt_km"]
        rad = shape_metrics(refs["alt"], truth_profile(c["radar"], iri_ne, refs["alt"]), lo_km=float(z[0]) - 0.5 * float(opts["bin_km"]),
                            hi_km=float(z[-1]) + 0.5 * float(opts["bin_km"]))
        iri = shape_metrics(refs["alt"], iri_ne)
        shape_rows.append({"case": k, "radar": c["entry"]["radar"], "sat": c["entry"].get("sat", ""), "time": c["t"].isoformat(),
                           "lat": c["radar"]["lat"], "lon": c["radar"]["lon"],
                           **{f"radar_{a}": v for a, v in rad.items()}, **{f"iri_{a}": v for a, v in iri.items()}})
    rows_b = []
    spec: list[tuple[int, str]] = []
    for i, (k, c) in enumerate(allc):
        b = {"when": c["t"], "lat": c["radar"]["lat"], "lon": c["radar"]["lon"], "r12": -1.0}
        fo_r = math.sqrt(80.6 * c["radar"]["nmf2"]) / 1e6
        rows_b.append(score_row(len(rows_b) + 1, b, fof2=fo_r, hmf2=c["radar"]["hmf2_km"]))
        spec.append((i, "radar_peak"))
        if k.startswith("top"):
            pk = peaks[c["topist"]["topist"]]
            if _valid_peak(pk["topist_fof2_mhz"], pk["topist_hmf2_km"]):
                rows_b.append(score_row(len(rows_b) + 1, b, fof2=pk["topist_fof2_mhz"], hmf2=pk["topist_hmf2_km"]))
                spec.append((i, "topist"))
            if _valid_peak(pk["layered_fof2_mhz"], pk["layered_hmf2_km"]):
                rows_b.append(score_row(len(rows_b) + 1, b, fof2=pk["layered_fof2_mhz"], hmf2=pk["layered_hmf2_km"]))
                spec.append((i, "layered"))
    write_cases(py / f"{tag}_cases.csv", rows_b)
    run_matlab(py / f"{tag}_cases.csv", mt / f"{tag}_cases.mat", generate=generate, root=root)
    upd = read_mat(mt / f"{tag}_cases.mat")
    if np.any(upd["extra"][:, 5] == 1):
        raise RuntimeError("IRI failed for some update")
    alt = refs["alt"]
    ranges = [float(x) for x in opts["ranges_km"]]

    rows: list[dict[str, Any]] = []
    ups: dict[int, dict[str, np.ndarray]] = collections.defaultdict(dict)
    for (i, name), ne in zip(spec, upd["ne"], strict=True):
        ups[i][name] = ne
    pass_of: dict[int, int] = {}
    tt_sorted = sorted({c["t"] for _k, c in allc})
    pid, last, n = {}, None, 0
    for t in tt_sorted:
        if last is None or (t - last).total_seconds() > 1200:
            n += 1
        pid[t] = n
        last = t
    for i, (k, c) in enumerate(allc):
        pass_of[i] = pid[c["t"]]
        iri_ne = np.nan_to_num(refs["ne"][i], nan=0.0)
        truth = make_profile(alt, truth_profile(c["radar"], iri_ne, alt))
        ops = truth_operating_points(truth, ranges, float(opts["f_frac"]))
        models = {"reference": iri_ne, **{n_: np.nan_to_num(v, nan=0.0) for n_, v in ups[i].items()}}
        meta = {"case": k, "radar": c["entry"]["radar"], "sat": c["entry"].get("sat", ""), "time": c["t"].isoformat(), "pass": pass_of[i],
                "lat": c["radar"]["lat"], "lon": c["radar"]["lon"], "radar_fof2_mhz": math.sqrt(80.6 * c["radar"]["nmf2"]) / 1e6,
                "radar_hmf2_km": c["radar"]["hmf2_km"], "iri_fof2_mhz": float(refs["extra"][i, 4]), "iri_hmf2_km": float(refs["extra"][i, 1]),
                "iri_b0_km": float(refs["extra"][i, 2])}
        if k.startswith("top"):
            meta.update(peaks[c["topist"]["topist"]])
        for name, ne in models.items():
            sc = model_scores(truth, make_profile(alt, ne), ops)
            for o, s, d in zip(ops, sc, ranges, strict=True):
                if o is None:
                    continue
                rows.append({**meta, "scenario": name, "range_km": d, "f_mhz": o["f_mhz"], "muf_truth_mhz": o["muf_mhz"], **s})
    if not rows:
        raise RuntimeError("no case has an F-region operating point")
    cols = list(dict.fromkeys(k for r in rows for k in r))
    for r in rows:
        for c_ in cols:
            r.setdefault(c_, float("nan"))
    p_rows = out_dir / "isr_link_rows.csv"
    write_rows(p_rows, rows, cols)
    summ = summarise(rows, ranges)
    summ["shape_correlation"] = shape_correlation(shape_rows)
    p_shape = out_dir / "isr_shape_rows.csv"
    write_rows(p_shape, shape_rows, list(shape_rows[0]))
    p_json = out_dir / "topside_bottomside_link_isr.json"
    p_json.write_text(json.dumps({"options": {k: opts[k] for k in opts if k not in ("bridge_dir",)}, "summary": summ,
                                  "n_other_windows": len(cases), "n_topist_cases": len(tcases),
                                  "timing_s": time.time() - t0}, indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[p_rows, p_shape, p_json], summary=_text(summ, ranges),
                       metrics={"n_windows": summ["n_windows"], "n_topist_cases": summ["n_topist_cases"]})


def shape_correlation(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Correlations between the bottomside and topside quantities of the radar windows, and of IRI at the same windows."""
    out: dict[str, Any] = {"n_windows": len(rows), "pairs": {}}
    for a, b in PAIRS:
        out["pairs"][f"{a} vs {b}"] = {src: correlation(np.array([r[f"{src}_{a}"] for r in rows], dtype=float),
                                                  np.array([r[f"{src}_{b}"] for r in rows], dtype=float)) for src in ("radar", "iri")}
    for q in ("bot_half_km", "top_half_km"):
        d = np.array([r[f"iri_{q}"] - r[f"radar_{q}"] for r in rows], dtype=float)
        out[f"iri_minus_radar_{q}"] = stat_block(d)
    return out


def _pooled(rows: list[dict[str, Any]], scen: str, rng: float, key: str, subset) -> np.ndarray:
    return np.array([r[key] for r in rows if r["scenario"] == scen and r["range_km"] == rng and subset(r)], dtype=float)


def summarise(rows: list[dict[str, Any]], ranges: list[float]) -> dict[str, Any]:
    scen = sorted({r["scenario"] for r in rows})
    is_top = lambda r: str(r["case"]).startswith("top")  # noqa: E731
    out: dict[str, Any] = {"all_windows": {}, "topist_cases": {}, "peak_removal": {}, "paired_topist": {}}
    out["n_windows"] = len({(r["case"]) for r in rows if not is_top(r)})
    out["n_topist_cases"] = len({(r["case"]) for r in rows if is_top(r)})
    out["n_passes_topist"] = len({r["pass"] for r in rows if is_top(r)})
    for sub, label in ((lambda r: True, "all_windows"), (is_top, "topist_cases")):
        for s in scen:
            for d in ranges:
                out[label].setdefault(s, {})[f"{d:g}"] = {k: stat_block(_pooled(rows, s, d, k, sub)) for k in METRICS}
    for d in ranges:
        for k in METRICS:
            a = out["all_windows"].get("reference", {}).get(f"{d:g}", {}).get(k, {}).get("rms", float("nan"))
            b = out["all_windows"].get("radar_peak", {}).get(f"{d:g}", {}).get(k, {}).get("rms", float("nan"))
            out["peak_removal"].setdefault(f"{d:g}", {})[k] = {"reference_rms": a, "oracle_rms": b,
                                                              "removed_share_of_variance": float(1 - (b / a) ** 2) if a and a > 0 else float("nan")}
    # the same cases for every scenario: the cases that have all of reference, radar_peak, topist and layered
    need = {"reference", "radar_peak", "topist", "layered"}
    byc: dict[tuple, set] = collections.defaultdict(set)
    for r in rows:
        byc[(r["case"], r["range_km"])].add(r["scenario"])
    full = {k for k, v in byc.items() if need <= v}
    out["paired_cases_with_all_four"] = len({k[0] for k in full})
    for d in ranges:
        for s in ("reference", "radar_peak", "topist", "layered"):
            out["paired_topist"].setdefault(s, {})[f"{d:g}"] = {k: stat_block(np.array(
                [r[k] for r in rows if r["scenario"] == s and r["range_km"] == d and (r["case"], d) in full], dtype=float)) for k in METRICS}
    return out


def _text(s: dict[str, Any], ranges: list[float]) -> str:
    lines = ["Exploratory, not strict, not citable until pinned.  Radar profiles of the ISIS-1 and ISIS-2 coincidences as truth; IRI-2020 as reference.", "",
             f"{s['n_windows']} radar windows (ISIS-1 and ISIS-2) and {s['n_topist_cases']} ISIS-2 ionograms in {s['n_passes_topist']} passes with a radar peak.", "",
             "Share of the IRI reference's squared error removed by the radar's own peak (the oracle), all windows:", "",
             "| range km | MUF % | registration with elevation | registration from delay | pointing | skip |", "|---|---|---|---|---|---|"]
    for d in ranges:
        p = s["peak_removal"][f"{d:g}"]
        lines.append(f"| {d:g} | " + " | ".join(f"{100 * p[k]['removed_share_of_variance']:.0f} %" for k in
                                                ("muf_pct", "reg_el_km", "reg_delay_km", "plan_km", "skip_km")) + " |")
    lines += ["", f"The {s['paired_cases_with_all_four']} ISIS-2 cases with all four profiles (reference, radar peak, TOPIST peak, layered peak): RMS error, km (MUF in %):", ""]
    for d in ranges:
        for sc in ("reference", "radar_peak", "topist", "layered"):
            q = s["paired_topist"].get(sc, {}).get(f"{d:g}", {})
            if q:
                lines.append(f"* {d:g} km, {sc}: " + "; ".join(f"{k} {q[k]['rms']:.1f}" for k in METRICS))
    return "\n".join(lines) + "\n"


register_study(
    "topside_bottomside_link_isr",
    description="The topside-to-bottomside link against measured ISR profiles: IRI reference, radar peak, TOPIST peak and layered peak",
    work_packages=["WP2", "WP6", "WP7"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)(run)
