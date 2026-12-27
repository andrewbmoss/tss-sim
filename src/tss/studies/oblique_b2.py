"""Layer: studies
WP: WP2, WP5, WP7
Claims: C3, C5
Status: implemented
Requirements: MIS-06, SCI-28

Oblique echoes, case B, phase B2: which oblique links between spacecraft close, and for how large a share of a constellation.

Closure test
------------
:mod:`tss.l1_propagation.oblique_links` decides whether two spacecraft at the same radius are joined by a reflected ray at a
frequency, in a spherically stratified ionosphere, from the central angle of the pair and the reflected branch of that
frequency.  The branch is computed once per frequency, so a constellation costs one table and a comparison per pair.  That is
exact for a spherically symmetric ionosphere with no field and it is not a ray trace, which is why this study first checks it
against two independent results for the two-satellite case of Chartier (2022), Fig. 2 (two spacecraft at 890 km, 26 N, 80 W
and 70 W, 2 to 20 MHz in 0.2 MHz steps):

* the Chapman reproduction of the ``nisc-verify`` ray tracer (read only, 27 December 2026): oblique link closed at 21
  frequencies from 7.8 to 11.8 MHz;
* the authors' own script through PHaRLAP and IRI-2020 (``data/reference/chartier2022_b1``): 28 frequencies from 5.0 to 10.4 MHz.

The first is the same ionosphere, so agreement tests the closure test.  The second has a horizontal gradient, so the stratified
result using a profile from IRI (``iri_profile_dir``, three tables at the two spacecraft and their midpoint) shows how much the
symmetric assumption costs.

Constellation
-------------
A Walker delta pattern of ``n_sat`` spacecraft on ``n_planes`` planes at each of ``altitudes_km`` (and for each of ``sizes``), sampled at ``n_snapshots`` times over one
orbit, with a global profile of each of five WP4 profile classes (a single Chapman layer from foF2, hmF2 and scale height).
For each class and snapshot the study reports how many pairs close at one or more frequencies of the scan, the share of
(pair, frequency) combinations that close, the share of spacecraft with at least one partner, and the same by frequency band.
A single global profile ignores local time and latitude within a snapshot, so a class describes a uniform ionosphere and a
snapshot only varies the geometry.

RUNNING
-------
``tss study oblique_b2 --out results/oblique_b2``.  About a minute: the branch of each of 91 frequencies is computed for each
of five profiles at each of three altitudes, plus the check.  No randomness.
"""

from __future__ import annotations

import csv
import json
import math
import time
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

R_EARTH_M = 6371.0e3
CHARTIER_SATS = ((26.0, -80.0), (26.0, -70.0))
CHARTIER_ALT_M = 890e3
NISC = {"vertical_sat1": (39, 2.6, 10.2), "oblique": (21, 7.8, 11.8), "vertical_sat2": (40, 2.8, 10.6), "total": 100}
PAPER = {"closed": 129, "attempted_three_links": 273}
CLASSES = ("mid_day_max", "mid_day_min", "mid_night_min", "eq_evening_max", "high_night")
BANDS_MHZ = ((2.0, 5.0), (5.0, 10.0), (10.0, 20.01))
REFERENCE_B1 = Path(__file__).resolve().parents[3] / "data" / "reference" / "chartier2022_b1" / "b1_counts.json"

DEFAULTS: dict[str, Any] = {"altitudes_km": [500.0, 900.0, 1400.0], "inclination_deg": 80.0,
                            "sizes": [[12, 3], [36, 6]], "phasing": 1, "n_snapshots": 8, "f_start_mhz": 2.0, "f_stop_mhz": 20.0, "f_step_mhz": 0.2,
                            "profiles": list(CLASSES), "iri_profile_dir": None}


def freqs_hz(opts: dict[str, Any]) -> np.ndarray:
    n = int(round((opts["f_stop_mhz"] - opts["f_start_mhz"]) / opts["f_step_mhz"])) + 1
    return (opts["f_start_mhz"] + opts["f_step_mhz"] * np.arange(n)) * 1e6


def _runs(mask: np.ndarray, f_mhz: np.ndarray) -> dict[str, Any]:
    idx = np.flatnonzero(mask)
    return {"closed": int(idx.size), "f_min_mhz": round(float(f_mhz[idx[0]]), 3) if idx.size else None,
            "f_max_mhz": round(float(f_mhz[idx[-1]]), 3) if idx.size else None}


def _read_table(path: Path):
    from tss.l1_propagation.oblique_links import TabulatedProfile

    rows = np.loadtxt(path, delimiter=",", skiprows=1)
    return TabulatedProfile(rows[:, 0] * 1e3, rows[:, 1])


def two_satellite_check(opts: dict[str, Any]) -> dict[str, Any]:
    """Closed frequencies of the Chartier Fig. 2 geometry with the stratified closure test."""
    from tss.l1_propagation import oblique_links as ol
    from tss.l1_propagation.stratified_link import QUIET_DAYTIME

    f = freqs_hz(opts)
    f_mhz = f / 1e6
    r = R_EARTH_M + CHARTIER_ALT_M
    theta = math.radians(ol.central_angle_deg(*CHARTIER_SATS[0], *CHARTIER_SATS[1]))
    cases: dict[str, Any] = {}

    def one(name: str, p_sat1, p_mid, p_sat2) -> None:
        rng = ol.closure_ranges(p_mid, r, f)
        ob = (theta >= rng[:, 0]) & (theta <= rng[:, 1])
        v1 = ol.vertical_closes(p_sat1, CHARTIER_ALT_M, f)
        v2 = ol.vertical_closes(p_sat2, CHARTIER_ALT_M, f)
        cases[name] = {"vertical_sat1": _runs(v1, f_mhz), "oblique": _runs(ob, f_mhz), "vertical_sat2": _runs(v2, f_mhz),
                       "total_three_links": int(v1.sum() + ob.sum() + v2.sum()),
                       "total_four_links": int(v1.sum() + 2 * ob.sum() + v2.sum()), "mask_oblique": ob.tolist()}

    one("chapman_chartier", QUIET_DAYTIME, QUIET_DAYTIME, QUIET_DAYTIME)
    d = opts.get("iri_profile_dir")
    if d:
        d = Path(d)
        one("iri_2020_r12_100", _read_table(d / "iri_sat1.csv"), _read_table(d / "iri_mid.csv"), _read_table(d / "iri_sat2.csv"))
    ref: dict[str, Any] = {"nisc_verify_chapman": NISC, "paper": PAPER}
    if REFERENCE_B1.is_file():
        b = json.loads(REFERENCE_B1.read_text())
        ref["pharlap_iri2020_b1"] = {k: b[k] for k in ("link_1_1", "link_1_2", "link_2_2", "link_2_1",
                                                      "total_closed_3_links_1_1_1_2_2_2", "total_closed_4_links_with_2_1") if k in b}
    return {"central_angle_deg": math.degrees(theta), "ground_km": theta * R_EARTH_M / 1e3, "freq_mhz": f_mhz.tolist(),
            "cases": cases, "reference": ref}


def profile_for(name: str):
    from tss.l1_propagation.oblique_links import chapman_class
    from tss.studies import wp4_campaign as w

    _lat, _lt, fo, hm, hp, _d = w.PROFILES[name]
    return chapman_class(fo, hm, hp)


def snapshot_metrics(theta: np.ndarray, rng: np.ndarray, f_mhz: np.ndarray) -> dict[str, Any]:
    """Availability of one snapshot: ``theta`` the (n, n) central angles, ``rng`` the (n_freq, 2) closure ranges."""
    n = theta.shape[0]
    iu = np.triu_indices(n, 1)
    th = theta[iu]
    with np.errstate(invalid="ignore"):
        closed = (th[:, None] >= rng[None, :, 0]) & (th[:, None] <= rng[None, :, 1])      # (pairs, freq)
    any_f = closed.any(axis=1)
    out: dict[str, Any] = {"n_sat": n, "n_pairs": int(th.size), "pairs_closed_any": int(any_f.sum()),
                           "share_pairs_any": float(any_f.mean()), "share_pair_freq": float(closed.mean()),
                           "mean_closed_freqs_per_pair": float(closed.sum(axis=1).mean())}
    partner = np.zeros(n, dtype=int)
    np.add.at(partner, iu[0][any_f], 1)
    np.add.at(partner, iu[1][any_f], 1)
    out["share_sats_with_partner"] = float((partner > 0).mean())
    out["mean_partners_per_sat"] = float(partner.mean())
    for lo, hi in BANDS_MHZ:
        m = (f_mhz >= lo) & (f_mhz < hi)
        out[f"share_pairs_band_{lo:g}_{min(hi, 20):g}"] = float(closed[:, m].any(axis=1).mean()) if m.any() else float("nan")
    return out


def constellation(opts: dict[str, Any]) -> dict[str, Any]:
    from tss.l1_propagation import oblique_links as ol

    f = freqs_hz(opts)
    f_mhz = f / 1e6
    n_snap = int(opts["n_snapshots"])
    runs: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    reach: list[dict[str, Any]] = []
    for alt_km in opts["altitudes_km"]:
        alt = float(alt_km) * 1e3
        tables = {}
        for name in opts["profiles"]:
            prof = profile_for(name)
            t0 = time.perf_counter()
            rng = ol.closure_ranges(prof, R_EARTH_M + alt, f)
            tables[name] = rng
            th_max = float(np.nanmax(rng[:, 1])) if np.isfinite(rng[:, 1]).any() else float("nan")
            reach.append({"altitude_km": float(alt_km), "profile": name,
                          "foF2_mhz": float(np.max(ol.plasma_frequency_hz(prof, np.arange(60e3, alt, 2e3))) / 1e6),
                          "max_reach_deg": math.degrees(th_max), "max_reach_ground_km": th_max * R_EARTH_M / 1e3,
                          "table_s": time.perf_counter() - t0})
        for n_sat, n_planes in opts["sizes"]:
            orbits = ol.walker_orbits(alt, opts["inclination_deg"], int(n_sat), int(n_planes), int(opts["phasing"]))
            period = orbits[0].period
            times = [period * k / n_snap for k in range(n_snap)]
            thetas = [ol.central_angles(ol.unit_vectors(orbits, t)) for t in times]
            nn = [np.degrees(np.min(th + np.eye(len(orbits)) * 10.0, axis=1)) for th in thetas]
            run: dict[str, Any] = {"altitude_km": float(alt_km), "n_sat": int(n_sat), "n_planes": int(n_planes),
                                   "inclination_deg": opts["inclination_deg"], "period_s": period,
                                   "nearest_neighbour_deg_median": float(np.median(np.concatenate(nn))),
                                   "nearest_neighbour_km_median": float(np.median(np.concatenate(nn)) * math.pi / 180.0 * R_EARTH_M / 1e3),
                                   "classes": {}}
            for name in opts["profiles"]:
                per = []
                for k, th in enumerate(thetas):
                    m = snapshot_metrics(th, tables[name], f_mhz)
                    rows.append({"altitude_km": float(alt_km), "n_sat": int(n_sat), "profile": name, "snapshot": k, "t_s": times[k], **m})
                    per.append(m)
                run["classes"][name] = {key: {"mean": float(np.mean([p[key] for p in per])), "min": float(np.min([p[key] for p in per])),
                                              "max": float(np.max([p[key] for p in per]))}
                                        for key in per[0] if key not in ("n_sat", "n_pairs")}
            runs.append(run)
    t0 = time.perf_counter()
    idx = np.arange(128)
    sym = np.abs(idx[:, None] - idx[None, :]) * 0.02            # 128 x 128 central angles of a made-up pattern, for timing only
    snapshot_metrics(sym, tables[opts["profiles"][0]], f_mhz)
    return {"altitudes": [float(a) for a in opts["altitudes_km"]], "runs": runs, "reach": reach, "rows": rows, "pair_evaluation_128_s_for_full_scan": time.perf_counter() - t0}


def compute(config: dict[str, Any]) -> dict[str, Any]:
    opts = {**DEFAULTS, **dict(config.get("oblique_b2", {}) or {})}
    opts["profiles"] = opts["profiles"] if isinstance(opts["profiles"], list) else [opts["profiles"]]
    t0 = time.perf_counter()
    check = two_satellite_check(opts)
    con = constellation(opts)
    return {"options": {k: opts[k] for k in DEFAULTS}, "check": check, "constellation": con,
            "wall_s": time.perf_counter() - t0}


def _text(res: dict[str, Any]) -> str:
    c, k = res["check"], res["constellation"]
    lines = ["# oblique_b2: closure of oblique links, and constellation availability", "",
             f"Run time {res['wall_s']:.0f} s.  Spherically stratified ionosphere, no field; see the module docstring.", "",
             f"## Check, Chartier Fig. 2 (central angle {c['central_angle_deg']:.2f} deg, {c['ground_km']:.0f} km on the ground)", "",
             "| Source | vertical sat 1 | oblique | vertical sat 2 | total, 3 links | total, 4 links |", "|---|---|---|---|---|---|"]

    def cell(d):
        return f"{d['closed']} ({d['f_min_mhz']} to {d['f_max_mhz']} MHz)" if d["closed"] else "0"

    for name, d in c["cases"].items():
        lines.append(f"| stratified, {name} | {cell(d['vertical_sat1'])} | {cell(d['oblique'])} | {cell(d['vertical_sat2'])} | "
                     f"{d['total_three_links']} | {d['total_four_links']} |")
    n = c["reference"]["nisc_verify_chapman"]
    lines.append(f"| nisc-verify tracer, Chapman | {n['vertical_sat1'][0]} ({n['vertical_sat1'][1]} to {n['vertical_sat1'][2]} MHz) | "
                 f"{n['oblique'][0]} ({n['oblique'][1]} to {n['oblique'][2]} MHz) | {n['vertical_sat2'][0]} "
                 f"({n['vertical_sat2'][1]} to {n['vertical_sat2'][2]} MHz) | {n['total']} | n/a |")
    b = c["reference"].get("pharlap_iri2020_b1")
    if b:
        def pl(key):
            d = b[key]
            return f"{d['closed']} ({d['fmin_closed_MHz']} to {d['fmax_closed_MHz']} MHz)"

        lines.append(f"| PHaRLAP, IRI-2020 (B1) | {pl('link_1_1')} | {pl('link_1_2')} | {pl('link_2_2')} | "
                     f"{b['total_closed_3_links_1_1_1_2_2_2']} | {b['total_closed_4_links_with_2_1']} |")
    lines += [f"| paper | | | | {c['reference']['paper']['closed']} of {c['reference']['paper']['attempted_three_links']} | |", "",
              "## Reach: the largest central angle that closes at any frequency of the scan", "",
              "| Altitude (km) | " + " | ".join(f"{r['profile']} (foF2 {r['foF2_mhz']:.1f} MHz)" for r in k["reach"][:len(k["reach"]) // len(k["altitudes"])]) + " |",
              "|---|" + "---|" * (len(k["reach"]) // len(k["altitudes"]))]
    per_alt = len(k["reach"]) // len(k["altitudes"])
    for i, alt in enumerate(k["altitudes"]):
        rr = k["reach"][i * per_alt:(i + 1) * per_alt]
        lines.append(f"| {alt:g} | " + " | ".join(f"{r['max_reach_ground_km']:.0f} km" for r in rr) + " |")
    lines += ["", "## Constellations (Walker delta, " + f"{k['runs'][0]['inclination_deg']:g} deg, {opts_n(res)} snapshots over one orbit)", "",
              "Mean over the snapshots (minimum to maximum) for a uniform ionosphere of each profile class.", ""]
    for run in k["runs"]:
        lines += [f"### {run['n_sat']} spacecraft on {run['n_planes']} planes at {run['altitude_km']:g} km: median nearest neighbour "
                  f"{run['nearest_neighbour_km_median']:.0f} km ({run['nearest_neighbour_deg_median']:.1f} deg)", "",
                  "| Profile class | pairs with a link | spacecraft with a partner | (pair, frequency) closed | partners per spacecraft |",
                  "|---|---|---|---|---|"]
        for name, m in run["classes"].items():
            lines.append(f"| {name} | {_rng(m, 'share_pairs_any')} | {_rng(m, 'share_sats_with_partner')} | "
                         f"{_rng(m, 'share_pair_freq')} | {m['mean_partners_per_sat']['mean']:.1f} |")
        lines.append("")
    lines += [f"Timing: the closure table is {max(r['table_s'] for r in k['reach']):.0f} s per profile and altitude for the scan "
              f"(91 frequencies), and the pair evaluation of a 128-spacecraft snapshot (128 x 128 pairs, whole scan) took "
              f"{k['pair_evaluation_128_s_for_full_scan']:.2f} s."]
    return "\n".join(lines) + "\n"


def _rng(m: dict[str, Any], key: str) -> str:
    pc = lambda x: f"{100 * x:.0f} %"  # noqa: E731
    return f"{pc(m[key]['mean'])} ({pc(m[key]['min'])} to {pc(m[key]['max'])})"


def opts_n(res: dict[str, Any]) -> int:
    return int(res["options"]["n_snapshots"])


@register_study(
    "oblique_b2",
    description="Oblique echoes B2: closure of oblique inter-satellite links and constellation availability (stratified)",
    work_packages=["WP2", "WP5", "WP7"],
    claims=["C3", "C5"],
    status="implemented",
    requirements=["MIS-06", "SCI-28"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    del manifest
    res = compute(dict(config))
    rows = res["constellation"]["rows"]
    cols = list(rows[0])
    csv_path = out_dir / "oblique_b2_snapshots.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in rows:
            w.writerow([f"{r[c]:.6g}" if isinstance(r[c], float) else r[c] for c in cols])
    js = out_dir / "oblique_b2.json"
    js.write_text(json.dumps({k: v for k, v in res.items()}, indent=1, default=str), encoding="utf-8")
    chk = res["check"]["cases"]["chapman_chartier"]
    return StudyResult(outputs=[csv_path, js], summary=_text(res),
                       metrics={"oblique_closed_chapman": chk["oblique"]["closed"],
                                "share_pairs_any_mean": float(np.mean([m["share_pairs_any"]["mean"] for run in res["constellation"]["runs"]
                                                                       for m in run["classes"].values()]))})
