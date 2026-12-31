"""Layer: support
WP: WP8
Claims: C1, C2, C3, C4
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07, SCI-15, SCI-18, SCI-23, INS-01a, INS-10, INS-16

The figure set "at a glance", part three: the scorecard, the limits and the history of the defaults.

``glance_perf`` draws what the instrument and the chain achieve.  This module draws where it stops: the requirement scorecard (C1), the
open limit on measured ionospheres (C3), the drift checks on routes one and two and on the depletion walls (C6), the oblique echoes (C7),
the band edge and the sky bracket (C8), and the timeline of the defaults with the effect each one had where a pin comparison exists (B2).

Every figure reads stored results only (``data/reference/``); each reader is a small function that takes a table or a dictionary, so a test
can feed it a fixture.  The numbers are the pins' numbers.  A figure that has no like-for-like input says so in its caption instead of
drawing one.
"""

from __future__ import annotations

import statistics
import textwrap
from pathlib import Path
from typing import Any

from tss.figures.figures import read_table, register_figure
from tss.figures.glance_perf import (
    _C3_900,
    _SD_CAMPAIGN,
    _SD_COVERAGE,
    _SD_ROUTE_TWO,
    _SD_TILT,
    _WP7_DEFAULTS2,
    _WP7_REFINE,
    C4_CONFIGS,
    REF,
    _csv,
    _json,
    _root,
    b3_peak_series,
    b3_series,
    closing_map,
    foot,
    route_two_points,
    tilt_totals,
    wilson,
)

# -- band edge and the sky bracket (C8) -----------------------------------------------------------------------------------------------

_BAND = f"{REF}/band_edge/minfreq_summary.csv"
_BAND_ENS = f"{REF}/band_edge_goal_1400/ensemble.csv"
_SKY = f"{REF}/sky_noise_bracket/sky_noise_bracket.csv"

#: INS-01a, the lowest frequency the sweep must reach (MHz): threshold at 95 per cent coverage of the orbit, goal at 99 per cent.
INS01A_THRESHOLD_MHZ = 0.33
INS01A_GOAL_MHZ = 0.26
#: The Cane and Dulk polar sky temperature at 0.33 MHz (K), as stated in ``sky_noise_bracket/summary.md``.
CANE_SKY_K = 2.57e7
INS10_DB = 10.0


def band_edge_curves(summary: list[dict[str, str]], ensemble: list[dict[str, str]], solar: str = "min") -> dict[str, dict[str, list[tuple[float, float]]]]:
    """``{orbit_class: {"95": [(alt_km, f_min_MHz)], "99": [...]}}`` for one solar case.

    The 500 to 900 km points are the NeQuick cases of the frozen run that set INS-01a (``minfreq_summary.csv``); the 1000 to 1400 km points
    are the three-topside ensemble of ``band_edge_goal_1400`` (the governing model at 95 per cent is NeQuick throughout).
    """
    out: dict[str, dict[str, list[tuple[float, float]]]] = {}
    for r in summary:
        if r["solar"] != solar or r["topside"] != "NeQuick":
            continue
        d = out.setdefault(r["orbit_class"], {"95": [], "99": []})
        d["95"].append((float(r["altitude_km"]), float(r["f_min_for_95pct_coverage_MHz"])))
        d["99"].append((float(r["altitude_km"]), float(r["f_min_for_99pct_coverage_MHz"])))
    for r in ensemble:
        if r["solar"] != solar:
            continue
        d = out.setdefault(r["orbit_class"], {"95": [], "99": []})
        d["95"].append((float(r["altitude_km"]), float(r["f_min_95_ensemble_MHz"])))
        d["99"].append((float(r["altitude_km"]), float(r["f_min_99_ensemble_MHz"])))
    return {k: {q: sorted(v) for q, v in d.items()} for k, d in out.items()}


def sky_snr_curves(rows: list[dict[str, str]]) -> dict[float, list[tuple[float, float]]]:
    """``{length_m: [(t_sky_K, snr_dB), ...]}`` sorted by temperature."""
    out: dict[float, list[tuple[float, float]]] = {}
    for r in rows:
        out.setdefault(float(r["length_m"]), []).append((float(r["t_sky_k"]), float(r["snr_db"])))
    return {k: sorted(v) for k, v in sorted(out.items())}


@register_figure(
    "glance_band_edge",
    description="At a glance, C8: the lowest frequency the sweep must reach for 95 and 99 per cent of the orbit against altitude (INS-01a, 0.33 MHz threshold and 0.26 MHz goal) and the whole-budget signal to noise across the 1e7 to 4e7 K sky bracket for 5 to 40 m dipoles.",
    inputs=(_BAND, _BAND_ENS, _SKY),
    status="implemented",
    produced_by="tss study min_frequency (band_edge, band_edge_goal_1400) and sky_noise_bracket",
)
def _fig_glance_band_edge(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) f_min against altitude for O1 and O2 at solar minimum (95 per cent solid, 99 per cent dashed) and solar maximum (95 per cent, grey).
    (b) The whole-budget SNR at the 0.33 MHz band edge against the sky temperature for each dipole length, with the INS-10 floor."""
    from tss.figures import style

    summary = _csv(_BAND, source)
    ens = _csv(_BAND_ENS)
    mn = band_edge_curves(summary, ens, "min")
    mx = band_edge_curves(summary, ens, "max")
    sky = sky_snr_curves(_csv(_SKY))
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.4, 3.9), gridspec_kw={"wspace": 0.34})
    col = {"O1": style.SERIES[0], "O2": style.SERIES[1]}
    for cls in ("O1", "O2"):
        a.plot(*zip(*mn[cls]["95"], strict=True), "-o", color=col[cls], markersize=3, label=f"{cls}, solar minimum, 95 %")
        a.plot(*zip(*mn[cls]["99"], strict=True), "--", color=col[cls], linewidth=1.2, label=f"{cls}, solar minimum, 99 %")
        a.plot(*zip(*mx[cls]["95"], strict=True), "-", color=style.INK_MUTED, linewidth=1.0, alpha=0.8 if cls == "O1" else 0.5)
    a.axhline(INS01A_THRESHOLD_MHZ, color=style.INK, linestyle="--", linewidth=1.0)
    a.axhline(INS01A_GOAL_MHZ, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    a.text(1405, INS01A_THRESHOLD_MHZ * 1.05, "threshold 0.33 MHz", fontsize=7, ha="right", va="bottom")
    a.text(490, INS01A_GOAL_MHZ * 0.93, "goal 0.26 MHz", fontsize=7, ha="left", va="top", color=style.INK_2)
    a.text(1050, 1.25, "solar maximum, 95 % (grey)", fontsize=7, color=style.INK_2)
    gov = dict(mn["O1"]["95"]).get(900.0)
    if gov is not None:
        a.plot([900], [gov], "o", markersize=9, markerfacecolor="none", markeredgecolor=style.INK, markeredgewidth=1.2, label=f"governing: {gov:.3f} MHz, O1, 900 km", zorder=6)
    a.set_yscale("log")
    a.set_xlim(480, 1420)
    a.set_ylim(0.1, 4.0)
    a.set_xlabel("orbit altitude (km)")
    a.set_ylabel("lowest frequency to reach (MHz)")
    a.set_title("(a) band edge by altitude", loc="left", fontsize=9)
    a.legend(frameon=False, fontsize=6.8, loc="upper right", bbox_to_anchor=(1.0, 0.99))
    style.grid(a)
    for k, (length, pts) in enumerate(sky.items()):
        b.plot([p[0] / 1e7 for p in pts], [p[1] for p in pts], "-o", color=style.SERIES[k], markersize=3, label=f"{length:g} m dipole")
    b.axhline(INS10_DB, color=style.INK, linestyle="--", linewidth=1.0)
    b.text(1.02, INS10_DB + 0.8, "INS-10 10 dB", fontsize=7, va="bottom")
    b.axvline(CANE_SKY_K / 1e7, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    b.text(CANE_SKY_K / 1e7 + 0.05, 52, "Cane and Dulk\npolar 2.57e7 K", fontsize=7, color=style.INK_2, va="top")
    b.set_xlabel("sky temperature at 0.33 MHz (1e7 K)")
    b.set_ylabel("whole-budget SNR (dB)")
    b.set_title("(b) sky bracket, 1 W", loc="left", fontsize=9)
    b.set_ylim(3.0, 52.0)
    b.legend(frameon=False, fontsize=6.6, loc="lower center", ncol=2, bbox_to_anchor=(0.5, 0.0))
    style.grid(b)
    foot(fig, [_BAND, _BAND_ENS, _SKY], "The solar-minimum tail is not directly tested and the noise below 0.6 MHz is a bracket, not a measurement (INS-01a, INS-10 open items).", y=-0.03)
    return style.savefig(fig, Path(out) / "glance_band_edge", formats=("pdf", "png"))


# -- oblique echoes (C7) -----------------------------------------------------------------------------------------------------------------

_OBL_DIST = f"{REF}/oblique_a3_confirmed_by_distance/by_distance.json"
_OBL_RATES = f"{REF}/oblique_a3_rates/oblique_a3.json"
_OBL_CONFIRMED = f"{REF}/oblique_a3_confirmed/oblique_a3.json"


def oblique_distance_rows(d: dict[str, Any]) -> list[dict[str, Any]]:
    """The per-distance rows of ``by_distance.json`` for the five wall distances, in order, with the three Wilson-interval rates."""
    out = []
    for key in ("20 km", "50 km", "100 km", "200 km", "400 km"):
        if key not in d:
            continue
        r = d[key]
        out.append({
            "walls_km": float(key.split()[0]),
            "contaminated": r["contaminated"],
            "detected": r["detected_contaminated"],
            "other": r["flagged_other_walls"],
            "median_change_m": r["median_error_change_contaminated_m"]["median"] if r["median_error_change_contaminated_m"]["n"] else None,
        })
    return out


def oblique_near_totals(rows: list[dict[str, Any]], near_km: tuple[float, ...] = (20.0, 50.0)) -> dict[str, float | tuple[float, float]]:
    """Pool the rows at the near walls: contaminated k of n, detected k of n, with Wilson intervals."""
    sel = [r for r in rows if r["walls_km"] in near_km]
    kc, nc = sum(r["contaminated"]["k"] for r in sel), sum(r["contaminated"]["n"] for r in sel)
    kd, nd = sum(r["detected"]["k"] for r in sel), sum(r["detected"]["n"] for r in sel)
    return {"kc": kc, "nc": nc, "rate_c": kc / nc if nc else float("nan"), "ci_c": wilson(kc, nc),
            "kd": kd, "nd": nd, "rate_d": kd / nd if nd else float("nan"), "ci_d": wilson(kd, nd)}


@register_figure(
    "glance_oblique",
    description="At a glance, C7: the oblique echoes of the INS-16 flag by distance to the walls: the share of profiles corrupted, the share of those the flag catches and the share of other profiles it flags (14 per cent corrupted near the walls, 64 per cent caught, about 9 to 11 per cent false alarms).",
    inputs=(_OBL_DIST, _OBL_RATES),
    status="implemented",
    produced_by="tss study oblique_a3 (references oblique_a3_confirmed, oblique_a3_rates), derived by oblique_a3_by_distance",
)
def _fig_glance_oblique(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The share of profiles corrupted by an oblique echo, by distance to the walls; (b) the share of the corrupted ones the off-vertical
    flag catches and the share of the other walls it flags, by distance, with Wilson 95 per cent intervals."""
    from tss.figures import style

    d = _json(_OBL_DIST) if source is None else _json(str(source))
    rows = oblique_distance_rows(d)
    tot = oblique_near_totals(rows)
    rates = _json(_OBL_RATES)["summary"]["rates"]["false_alarm_clean"]
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.4, 3.6), gridspec_kw={"wspace": 0.3})
    xs = list(range(len(rows)))
    labels = [f"{r['walls_km']:g}" for r in rows]
    for x, r in zip(xs, rows, strict=True):
        c = r["contaminated"]
        a.bar(x, c["rate"] * 100, color=style.SERIES[1], width=0.6, zorder=3)
        a.errorbar(x, c["rate"] * 100, yerr=[[(c["rate"] - c["lo"]) * 100], [(c["hi"] - c["rate"]) * 100]], color=style.INK_2, capsize=2.5, linewidth=0.9, zorder=4)
        a.text(x, c["hi"] * 100 + 1.0, f"{c['k']} of {c['n']}", ha="center", fontsize=6.8, color=style.INK_2)
    a.set_xticks(xs, labels)
    a.set_ylim(0, 30)
    a.set_xlabel("distance of the walls (km)")
    a.set_ylabel("profiles corrupted (%)")
    a.set_title(f"(a) corrupted: {tot['kc']:.0f} of {tot['nc']:.0f}, {tot['rate_c'] * 100:.0f} %, at 20 and 50 km", loc="left", fontsize=8.5)
    style.grid(a, "y")
    off = (-0.12, 0.12)
    for key, colr, lab, o in (("detected", style.SERIES[0], "flag catches the corrupted", off[0]), ("other", style.SERIES[2], "flag on the other walls", off[1])):
        for x, r in zip(xs, rows, strict=True):
            c = r[key]
            if not c["n"]:
                continue
            b.errorbar(x + o, c["rate"] * 100, yerr=[[(c["rate"] - c["lo"]) * 100], [(c["hi"] - c["rate"]) * 100]], fmt="o", color=colr, markersize=4.5,
                       capsize=2.5, linewidth=0.9, label=lab if x == 0 else None, zorder=3)
    b.axhline(rates["rate"] * 100, color=style.INK_MUTED, linestyle=":", linewidth=1.0, label=f"false alarms on clean profiles, {rates['rate'] * 100:.1f} %")
    b.set_xticks(xs, labels)
    b.set_ylim(0, 100)
    b.set_xlabel("distance of the walls (km)")
    b.set_ylabel("flagged (%)")
    b.set_title(f"(b) caught: {tot['kd']:.0f} of {tot['nd']:.0f}, {tot['rate_d'] * 100:.0f} %, at 20 and 50 km", loc="left", fontsize=8.5)
    b.legend(frameon=False, fontsize=6.8, loc="upper right")
    style.grid(b, "y")
    med = [r["median_change_m"] for r in rows if r["walls_km"] in (20.0, 50.0) and r["median_change_m"] is not None]
    extra = ("Median height-error change of the corrupted profiles: " + " and ".join(f"{m / 1e3:.1f} km" for m in med) + " at 20 and 50 km.  "
             f"Clean-profile false alarms: {rates['k']} of {rates['n']} (oblique_a3_rates).")
    foot(fig, [_OBL_DIST, _OBL_CONFIRMED, _OBL_RATES], extra, y=-0.01)
    return style.savefig(fig, Path(out) / "glance_oblique", formats=("pdf", "png"))


# -- SCI-01 on measured ionospheres (C3) -------------------------------------------------------------------------------------------------

_SD_PEAK_RUNS = f"{REF}/wp6_startdefaults_peak_isis1/wp6_peak_runs.csv"
_CENSUS = f"{REF}/isr_echo_census/summary.json"
SCI01_TARGET_KM = 20.0
CENSUS_CLASSES: tuple[tuple[str, str], ...] = (
    ("reaches", "sweep reaches the peak with an echo"), ("ends_below", "echo ends below the peak"), ("no_echo", "no echo"),
    ("sweep_short", "sweep too short"), ("no_frequencies", "no frequencies"))
FN_BANDS = ("0-1.5 MHz", "1.5-2.5 MHz", "2.5-4 MHz", ">= 4 MHz")


def hmf2_abs_errors_by_band(rows: list[dict[str, str]]) -> dict[str, list[float]]:
    """Absolute hmF2 errors (km) of the ISIS-1 records by f_N band, clutter on; ``"Chapman"`` holds the Chapman runs."""
    out: dict[str, list[float]] = {b: [] for b in FN_BANDS}
    out["Chapman"] = []
    for r in rows:
        if r.get("clutter", "on") != "on" or not r.get("hmf2_error_m"):
            continue
        v = abs(float(r["hmf2_error_m"])) / 1e3
        if r["set"] == "chapman":
            out["Chapman"].append(v)
        elif r["set"] == "isis1" and r["fn_band"] in out:
            out[r["fn_band"]].append(v)
    return out


@register_figure(
    "glance_sci01_isis",
    description="At a glance, C3: SCI-01 on measured ionospheres, the hmF2 error of the 400 ISIS-1 records by f_N band against the 20 km target, beside the Chapman result and the census of the 170 ISIS ionograms against the incoherent-scatter radar.  An open limit.",
    inputs=(_SD_PEAK_RUNS, _CENSUS),
    status="implemented",
    produced_by="tss study wp6_peak and isr_echo_census (references wp6_startdefaults_peak_isis1, isr_echo_census)",
)
def _fig_glance_sci01_isis(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The absolute hmF2 error of each ISIS-1 record against the Chapman cap it is scored against, by f_N band, log scale, with the median
    of each group and the 20 km SCI-01 target.  (b) The census of the radar comparison: what each of the 170 ISIS ionograms has in common with the radar."""
    from tss.figures import style

    rows = _csv(_SD_PEAK_RUNS, source)
    errs = hmf2_abs_errors_by_band(rows)
    census = _json(_CENSUS)
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.4, 3.9), gridspec_kw={"width_ratios": [1.3, 1.0], "wspace": 0.5})
    groups = list(FN_BANDS) + ["Chapman"]
    for i, g in enumerate(groups):
        v = errs[g]
        if not v:
            continue
        jit = [((j * 0.6180339) % 1.0 - 0.5) * 0.5 for j in range(len(v))]
        a.plot([i + x for x in jit], [max(e, 0.05) for e in v], "o", markersize=2.6, alpha=0.55, color=style.SERIES[2] if g == "Chapman" else style.SERIES[0], zorder=3)
        m = statistics.median(v)
        a.plot([i - 0.32, i + 0.32], [m, m], "-", color=style.INK, linewidth=1.6, zorder=4)
        a.text(i + 0.36, m, f"{m:.0f}" if m >= 10 else f"{m:.1f}", fontsize=7, va="center", color=style.INK)
    a.axhline(SCI01_TARGET_KM, color=style.SERIES[1], linestyle="--", linewidth=1.1)
    a.text(-0.55, SCI01_TARGET_KM * 1.12, "SCI-01 target 20 km", fontsize=7, ha="left", color=style.SERIES[1], bbox={"fc": style.SURFACE, "ec": "none", "pad": 1.0}, zorder=5)
    a.set_yscale("log")
    a.set_ylim(0.05, 400)
    a.set_xlim(-0.6, len(groups) - 0.3)
    a.set_xticks(range(len(groups)), [g.replace(" MHz", "") if g != "Chapman" else "Chapman\n(30 runs)" for g in groups], fontsize=7.5)
    a.set_xlabel("ISIS-1 record, f_N band (MHz)")
    a.set_ylabel("absolute hmF2 error (km); bar: median")
    a.set_title("(a) hmF2 error, scored against the cap", loc="left", fontsize=9)
    style.grid(a, "y")
    by = census["classes_by_satellite"]
    order = [k for k, _ in CENSUS_CLASSES]
    colours = (style.SERIES[2], style.SERIES[3], style.SERIES[1], style.INK_MUTED, style.GRID)
    for row, sat in enumerate(("isis1", "isis2")):
        left = 0
        for k, c in zip(order, colours, strict=True):
            n = by[sat].get(k, 0)
            b.barh(row, n, left=left, color=c, edgecolor=style.SURFACE, linewidth=0.8, zorder=3)
            if n >= 6:
                b.text(left + n / 2, row, str(n), ha="center", va="center", fontsize=7, color="white" if c in (style.SERIES[2], style.SERIES[1]) else style.INK)
            left += n
    b.set_yticks([0, 1], ["ISIS-1\n(76)", "ISIS-2\n(94)"])
    b.set_ylim(4.2, -0.6)
    b.set_xlabel("ionograms")
    b.set_title(f"(b) radar census, {census['n']} ionograms, {census['passes']} passes", loc="left", fontsize=9)
    from matplotlib.patches import Patch

    b.legend(handles=[Patch(color=c, label=lab) for (k, lab), c in zip(CENSUS_CLASSES, colours, strict=True)], frameon=False, fontsize=6.6, loc="lower center",
             bbox_to_anchor=(0.5, 0.02), ncol=1)
    r = census["reaching_fof2_vs_radar"]
    extra = (f"Tracker foF2 within 15 % of the radar on {r['within']} of the {census['classes']['reaches']} ionograms where the echo reaches the peak.  "
             "The ISIS-1 truth is a Chapman cap pinned under the lowest scaled height, not a measured peak.  SCI-01 is not verified on measured ionospheres.")
    foot(fig, [_SD_PEAK_RUNS, _CENSUS], extra, y=-0.07)
    return style.savefig(fig, Path(out) / "glance_sci01_isis", formats=("pdf", "png"))


# -- drift: route one, route two and the depletion walls (C6) --------------------------------------------------------------------------

_R1_BUDGET = f"{REF}/wp5_route_one_follow/analysis/budget.csv"
_WALLS_500 = f"{REF}/wp6_startdefaults_walls/wp5_route_two_walls_pairs.csv"
_WALLS_EXIT_500 = f"{REF}/wp6_startdefaults_walls_exit/wp5_route_two_walls_exit_pairs.csv"
_WALLS_900 = (
    ("900 km, 5 m", f"{REF}/wp7_p3_c3_walls_900km_5m_defaults/wp5_route_two_walls_pairs.csv"),
    ("900 km, 10 m", f"{REF}/wp7_p3_c3_walls_900km_10m_defaults/wp5_route_two_walls_pairs.csv"),
    ("900 km, 20 m", f"{REF}/wp7_p3_c3_walls_900km_20m_defaults/wp5_route_two_walls_pairs.csv"),
)
SCI15_THRESHOLD_MPS, SCI15_GOAL_MPS = 100.0, 50.0
SCI23_THRESHOLD_MPS, SCI23_GOAL_MPS = 50.0, 25.0


def route_one_points(rows: list[dict[str, str]], estimator: str = "joint_fading") -> list[dict[str, Any]]:
    """One entry per budget point: frequency, coherence time, the simulated RMS and the TV budget total (m/s)."""
    out = []
    for r in rows:
        if r["estimator"] != estimator:
            continue
        out.append({"f_mhz": float(r["f_mhz"]), "tau": r["tau_c_s"], "rms": float(r["rms_mps"]), "total": float(r["tv_total_mps"]), "n": int(r["n"]), "formed": int(r["formed"])})
    return out


def route_two_cases(summary: dict[str, Any], start: str = "tracker") -> dict[str, list[tuple[float, float]]]:
    """``{case: [(dt_min, sigma_w_robust)]}`` for one start, all cases of a route-two summary."""
    cases = sorted({p["case"] for p in summary["pairs"]})
    return {c: route_two_points(summary, start, c) for c in cases}


def walls_scatter(rows: list[dict[str, str]], *, profile: str = "eq_evening_max", config: str = "trace", rule: str | None = "change",
                  estimator: str | None = None, column: str = "std_mps") -> list[tuple[float, float]]:
    """``[(dt_min, scatter m/s)]`` of one profile and reading of a walls pairs table: rigid depletion, no width change."""
    out = []
    for r in rows:
        if r["profile"] != profile or r["config"] != config or r["kind"] != "rigid" or float(r["width_change"]) != 0.0:
            continue
        if rule is not None and r.get("rule") != rule:
            continue
        if estimator is not None and r.get("estimator") != estimator:
            continue
        out.append((float(r["dt_min"]), float(r[column])))
    return sorted(out)


@register_figure(
    "glance_c3_drift",
    description="At a glance, C6: the C3 drift checks, route one at 500 km (simulated RMS against the budget and the SCI-15 marks), route two at 500 km by interval for each ionospheric case, and the depletion walls (SCI-23) at 500 km and at 900 km for 5, 10 and 20 m.",
    inputs=(_R1_BUDGET, _SD_ROUTE_TWO, _WALLS_500, _WALLS_EXIT_500, *(p for _, p in _WALLS_900)),
    status="implemented",
    produced_by="tss study wp5_route_one, wp5_route_two, wp5_route_two_walls and wp5_route_two_walls_exit (references wp5_route_one_follow, wp6_startdefaults_route_two, wp6_startdefaults_walls, wp6_startdefaults_walls_exit, wp7_p3_c3_walls_900km_*_defaults)",
)
def _fig_glance_c3_drift(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Route one at 500 km, the RMS error of the jointly fitted drift (with fading) against the total of the Technical Volume budget, for
    5 and 10 MHz with and without a 0.5 s coherence time; (b) route two at 500 km, the robust scatter of the vertical drift against the interval,
    tracker start, for each ionospheric case; (c) the depletion walls, scatter of the drift from the entry edge (and from the mean of both edges)
    against the interval at 500 km and at 900 km for the three antennas."""
    from tss.figures import style

    r1 = route_one_points(_csv(_R1_BUDGET, source))
    r2 = route_two_cases(_json(_SD_ROUTE_TWO)["summary"])
    style.use()
    fig = style.figure(figsize=(7.4, 6.4))[0]
    fig.clf()
    gs = fig.add_gridspec(2, 2, height_ratios=[1.0, 1.05], hspace=0.62, wspace=0.34)
    a = fig.add_subplot(gs[0, 0])
    b = fig.add_subplot(gs[0, 1])
    c = fig.add_subplot(gs[1, :])
    xs = range(len(r1))
    w = 0.36
    a.bar([x - w / 2 for x in xs], [p["total"] for p in r1], w, color=style.GRID, edgecolor=style.INK_MUTED, linewidth=0.6, label="Technical Volume budget total", zorder=3)
    a.bar([x + w / 2 for x in xs], [p["rms"] for p in r1], w, color=style.SERIES[0], label="simulated RMS, joint fit with fading", zorder=3)
    for x, p in zip(xs, r1, strict=True):
        a.text(x + w / 2, p["rms"] + 1.2, f"{p['rms']:.1f}", ha="center", fontsize=7, color=style.INK)
    a.axhline(SCI15_GOAL_MPS, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    a.text(len(r1) - 0.5, SCI15_GOAL_MPS + 1.5, "SCI-15 goal 50 m/s", fontsize=7, ha="right", color=style.INK_2)
    a.set_ylim(0, 78)
    a.set_xticks(list(xs), [f"{p['f_mhz']:g} MHz\n" + ("no fading" if p["tau"] == "none" else f"τc {p['tau']} s") for p in r1], fontsize=7)
    a.set_ylabel("line-of-sight Doppler error (m/s)")
    a.set_title("(a) route one, 500 km", loc="left", fontsize=9)
    a.legend(frameon=False, fontsize=6.6, loc="upper left")
    style.grid(a, "y")
    for case, pts in r2.items():
        main = case == "shift"
        b.plot([p[0] for p in pts], [p[1] for p in pts], "-o" if main else "-", markersize=3.2, linewidth=1.8 if main else 0.9,
               color=style.SERIES[0] if main else style.INK_MUTED, alpha=1.0 if main else 0.6, zorder=3 if main else 2)
    b.text(1.05, 15.5, "shift (main case)", fontsize=7, color=style.SERIES[0])
    b.text(1.05, 2.0, "other cases: ramps, thick", fontsize=7, color=style.INK_2)
    b.axhline(SCI15_GOAL_MPS, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    b.text(8.5, SCI15_GOAL_MPS * 1.08, "goal 50 m/s", fontsize=7, ha="right", color=style.INK_2)
    b.set_xscale("log")
    b.set_yscale("log")
    b.set_xticks([1.0, 2.0, 4.4, 8.7], ["1", "2", "4.4", "8.7"])
    b.minorticks_off()
    b.set_ylim(0.6, 120)
    b.set_xlabel("interval between passes (min)")
    b.set_ylabel("vertical drift scatter, robust (m/s)")
    b.set_title("(b) route two, 500 km", loc="left", fontsize=9)
    style.grid(b)
    series = [("500 km, entry edge", walls_scatter(_csv(_WALLS_500), rule="change"), style.INK_MUTED, "-o"),
              ("500 km, mean of both edges", walls_scatter(_csv(_WALLS_EXIT_500), rule=None, estimator="mean"), style.INK, "--o")]
    for k, (label, rel) in enumerate(_WALLS_900):
        series.append((label + ", entry edge", walls_scatter(_csv(rel), rule="change"), style.SERIES[k], "-o"))
    for label, pts, colr, fmt in series:
        c.plot([p[0] for p in pts], [p[1] for p in pts], fmt, color=colr, markersize=3.5, label=label, zorder=3)
    c.axhline(SCI23_THRESHOLD_MPS, color=style.INK, linestyle="--", linewidth=1.0)
    c.axhline(SCI23_GOAL_MPS, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    c.text(14.8, SCI23_THRESHOLD_MPS * 1.08, "SCI-23 threshold 50 m/s", fontsize=7, ha="right")
    c.text(14.8, SCI23_GOAL_MPS * 1.08, "goal 25 m/s", fontsize=7, ha="right", color=style.INK_2)
    c.set_xscale("log")
    c.set_yscale("log")
    c.set_xticks([4.4, 8.7, 10.0], ["4.4", "8.7", "10"])
    c.minorticks_off()
    c.set_xlim(4.0, 15.0)
    c.set_ylim(18, 3000)
    c.set_xlabel("interval between passes (min)")
    c.set_ylabel("drift scatter at the walls (m/s)")
    c.set_title("(c) depletion walls, equatorial evening, tracker trace, rigid depletion", loc="left", fontsize=9)
    c.legend(frameon=False, fontsize=7, loc="upper center", ncol=3)
    style.grid(c)
    foot(fig, [_R1_BUDGET, _SD_ROUTE_TWO, _WALLS_500, _WALLS_EXIT_500, *(p for _, p in _WALLS_900)],
         "Route one was measured at 500 km only, so no 900 km route-one figure exists.  SCI-23 is open at 900 km.", y=0.015)
    return style.savefig(fig, Path(out) / "glance_c3_drift", formats=("pdf", "png"))


# -- the requirement scorecard (C1) ------------------------------------------------------------------------------------------------------

_STATUS = "config/requirements/verification_status.yaml"
STATUS_ORDER: tuple[str, ...] = ("verified", "through", "partial", "open", "declared", "outside")
FAMILY_NAMES = {"SCI": "science", "INS": "instrument", "MIS": "mission", "SW": "software", "SYS": "system"}


def status_counts(entries: dict[str, dict[str, Any]]) -> dict[str, dict[str, int]]:
    """``{family: {status: count}}`` from the ``requirements`` of ``verification_status.yaml``; the family is the identifier's prefix."""
    out: dict[str, dict[str, int]] = {}
    for rid, v in entries.items():
        out.setdefault(rid.split("-")[0], {}).setdefault(v["status"], 0)
        out[rid.split("-")[0]][v["status"]] += 1
    return out


def load_status(root: Path | None = None) -> dict[str, dict[str, Any]]:
    """The ``requirements`` mapping of the verification-status file (read as UTF-8)."""
    import yaml

    return yaml.safe_load(((root or _root()) / _STATUS).read_text(encoding="utf-8"))["requirements"]


def _med(v: list[float]) -> float:
    return statistics.median(v) if v else float("nan")


def scorecard_rows(root: Path | None = None) -> list[dict[str, str]]:
    """The headline rows of the scorecard, each a requirement, its mark, the value read from the pins and a verdict word.

    Verdicts: ``met`` (at threshold on the evidence the pin gives), ``conditional`` (met with a stated condition), ``open`` (a limit the
    dissertation carries), ``characterised`` (the behaviour is measured and no mark is claimed).
    """
    root = root or _root()
    b3 = b3_series(root)
    last = b3[-1]
    peaks = b3_peak_series(root)[-1]
    cov = _json(_SD_COVERAGE)["table"]
    cq, ci = cov["quad_half_step|chapman/on"], cov["quad_half_step|isis1/on"]
    r1 = route_one_points(_csv(_R1_BUDGET))
    r2 = _json(_SD_ROUTE_TWO)["summary"]
    r2_pts = dict(route_two_points(r2, "tracker"))
    r2_900 = dict(route_two_points(_json(_C3_900[1][1])["summary"], "tracker"))
    walls_mean = dict(walls_scatter(_csv(_WALLS_EXIT_500), rule=None, estimator="mean"))
    walls_900 = dict(walls_scatter(_csv(_WALLS_900[0][1]), rule="change"))
    band = band_edge_curves(_csv(_BAND), _csv(_BAND_ENS), "min")
    gov = dict(band["O1"]["95"]).get(900.0, float("nan"))
    cmap = closing_map(_wp7_final_cells(root))
    n_close = sum(1 for m in cmap.values() for c in m.values() if c["state"] == "closes")
    n_all = sum(len(m) for m in cmap.values())
    obl = oblique_near_totals(oblique_distance_rows(_json(_OBL_DIST)))
    fa = _json(_OBL_RATES)["summary"]["rates"]["false_alarm_clean"]
    return [
        {"id": "SCI-05", "mark": "density error 15 % (goal 10 %)", "value": f"{last['sci05'] * 100:.1f} % of 400 ISIS-1 records at threshold; Chapman 30 of 30",
         "verdict": "met", "note": "agreement with IRI, not in-situ"},
        {"id": "SCI-07", "mark": "height error 20 km (goal 10 km)", "value": f"{last['sci07'] * 100:.1f} % of 400 ISIS-1 records at threshold; Chapman 30 of 30",
         "verdict": "met", "note": "agreement with IRI, not radar"},
        {"id": "SCI-01", "mark": "hmF2 within 20 km", "value": f"Chapman {peaks['chapman_hmf2_km']:.1f} km; ISIS-1 {peaks['isis1_hmf2_km']:.1f} km median",
         "verdict": "open", "note": "not verified on measured ionospheres"},
        {"id": "SCI-18", "mark": "uncertainty with stated coverage", "value": f"beyond 3 sigma: Chapman {cq['beyond_3'] * 100:.1f} %, ISIS-1 {ci['beyond_3'] * 100:.1f} %",
         "verdict": "characterised", "note": "stated, not scored; 0.3 % for a normal error"},
        {"id": "SCI-15", "mark": "drift 100 m/s (goal 50 m/s)", "value": f"500 km: route one {max(p['rms'] for p in r1):.0f} m/s worst, route two {r2_pts.get(1.0, float('nan')):.0f} m/s at 1 min; "
         f"900 km, 5 m: {r2_900.get(1.0, float('nan')):.0f} m/s at 1 min", "verdict": "open", "note": "open at 900 km"},
        {"id": "SCI-23", "mark": "wall drift 50 m/s (goal 25 m/s)", "value": f"500 km, mean of both edges: {walls_mean.get(8.7, float('nan')):.0f} m/s at 8.7 min; "
         f"900 km, 5 m entry edge: {walls_900.get(8.7, float('nan')):.0f} m/s", "verdict": "conditional", "note": "met at 500 km on smooth Chapman layers; open at 900 km"},
        {"id": "INS-01a", "mark": "0.33 MHz (goal 0.26 MHz)", "value": f"{gov:.3f} MHz at 95 % of the orbit (O1, 900 km, solar minimum)", "verdict": "conditional",
         "note": "set from this run; tail not tested; noise is a bracket"},
        {"id": "INS-16", "mark": "off-vertical flag", "value": f"{obl['rate_c'] * 100:.0f} % corrupted near walls; flag catches {obl['rate_d'] * 100:.0f} %; false alarms {fa['rate'] * 100:.0f} %",
         "verdict": "characterised", "note": "oblique echoes modelled and characterised"},
        {"id": "WP7", "mark": "trade-space closure", "value": f"{n_close} of {n_all} crossed cells close at threshold", "verdict": "conditional",
         "note": "no cell at 1400 km closes; 17 borderline cells at 400 scenes"},
    ]


def _wp7_cells(path: Path) -> dict[tuple[int, int, str, str], dict[str, str]]:
    from tss.figures.figures import wp7_crossed_cells

    return wp7_crossed_cells(read_table(path), [])


def _wp7_final_cells(root: Path) -> dict[tuple[int, int, str, str], dict[str, str]]:
    """The 64 crossed cells of the final state: `wp7_p3_sweep_defaults2` with the 17 borderline cells at their 400-scene rows."""
    from tss.figures.figures import wp7_crossed_cells, wp7_final_cells

    return wp7_crossed_cells(wp7_final_cells(root), [])


@register_figure(
    "glance_scorecard",
    description="At a glance, C1: the requirement scorecard, the verification status of all 78 requirements by family and the headline marks (SCI-05, SCI-07, SCI-01, SCI-18, SCI-15, SCI-23, INS-01a, INS-16 and the WP7 closing map) with the value read from the pins and a verdict.",
    inputs=(_STATUS, _SD_CAMPAIGN, _SD_COVERAGE, _R1_BUDGET, _SD_ROUTE_TWO, _WALLS_EXIT_500, _BAND, _BAND_ENS, _OBL_DIST, _WP7_DEFAULTS2, _WP7_REFINE),
    status="implemented",
    produced_by="the verification-status file and the pins named in the inputs",
)
def _fig_glance_scorecard(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Verification status of every requirement by family; (b) the headline marks with the value read from the pins and a verdict chip."""
    from matplotlib.patches import FancyBboxPatch

    from tss.figures import style

    root = _root()
    entries = load_status(root)
    counts = status_counts(entries)
    rows = scorecard_rows(root)
    style.use()
    fig = style.figure(figsize=(7.4, 7.4))[0]
    fig.clf()
    gs = fig.add_gridspec(2, 1, height_ratios=[0.85, 3.6], hspace=0.28)
    a = fig.add_subplot(gs[0])
    colours = {"verified": style.SERIES[2], "through": style.SERIES[0], "partial": style.SERIES[3], "open": style.SERIES[1], "declared": style.GRID, "outside": style.INK_MUTED}
    fams = sorted(counts, key=lambda f: -sum(counts[f].values()))
    for i, f in enumerate(fams):
        left = 0
        for s in STATUS_ORDER:
            n = counts[f].get(s, 0)
            if not n:
                continue
            a.barh(i, n, left=left, color=colours[s], edgecolor=style.SURFACE, linewidth=0.8, label=s if i == 0 else None, zorder=3)
            if n >= 3:
                a.text(left + n / 2, i, str(n), ha="center", va="center", fontsize=7, color="white" if s in ("verified", "through", "open") else style.INK)
            left += n
    a.set_yticks(range(len(fams)), [f"{FAMILY_NAMES.get(f, f)} ({sum(counts[f].values())})" for f in fams], fontsize=8)
    a.invert_yaxis()
    a.set_xlabel("requirements")
    total = sum(sum(c.values()) for c in counts.values())
    a.set_title(f"(a) verification status of the {total} requirements", loc="left", fontsize=9)
    handles = [__import__("matplotlib.patches", fromlist=["Patch"]).Patch(color=colours[s], label=s) for s in STATUS_ORDER if any(c.get(s) for c in counts.values())]
    a.legend(handles=handles, frameon=False, fontsize=7, ncol=2, loc="lower right")
    style.grid(a, "x")
    b = fig.add_subplot(gs[1])
    b.set_xlim(0, 100)
    b.set_ylim(len(rows) + 0.4, -1.1)
    b.axis("off")
    chip = {"met": style.SERIES[2], "conditional": style.SERIES[3], "open": style.SERIES[1], "characterised": style.INK_MUTED}
    for x, t in ((0.5, "ID"), (10.5, "mark"), (31, "value read from the pins"), (87, "verdict")):
        b.text(x, -0.75, t, fontsize=7.6, weight="bold", color=style.INK_2, va="center")
    for i, r in enumerate(rows):
        b.add_patch(FancyBboxPatch((0, i - 0.46), 100, 0.92, boxstyle="round,pad=0,rounding_size=0.3", facecolor=style.GRID if i % 2 == 0 else style.SURFACE, edgecolor="none", alpha=0.45))
        b.text(0.5, i, r["id"], fontsize=8, weight="bold", va="center")
        b.text(10.5, i, textwrap.fill(r["mark"], 22), fontsize=6.6, va="center", color=style.INK_2, linespacing=1.15)
        b.text(31, i - 0.1, textwrap.fill(r["value"], 62), fontsize=6.6, va="center", color=style.INK, linespacing=1.15)
        b.text(31, i + 0.33, textwrap.shorten(r["note"], 78, placeholder="..."), fontsize=6.0, va="center", color=style.INK_MUTED)
        b.add_patch(FancyBboxPatch((85.5, i - 0.26), 13.5, 0.52, boxstyle="round,pad=0,rounding_size=0.25", facecolor=chip[r["verdict"]], edgecolor="none"))
        b.text(92.25, i, r["verdict"], fontsize=6.6, color=style.INK if r["verdict"] == "conditional" else "white", ha="center", va="center", weight="bold")
    b.set_title("(b) headline marks", loc="left", fontsize=9, pad=10)
    foot(fig, [_STATUS, _SD_CAMPAIGN, _SD_COVERAGE, _R1_BUDGET, _SD_ROUTE_TWO, _WALLS_EXIT_500, _BAND, _OBL_DIST, _WP7_DEFAULTS2, _WP7_REFINE],
         "WP7 closure: wp7_p3_sweep_defaults2 with the 17 borderline cells at 400 scenes.", y=0.015)
    return style.savefig(fig, Path(out) / "glance_scorecard", formats=("pdf", "png"))


# -- the timeline of the defaults (B2) --------------------------------------------------------------------------------------------------


def wp7_closing_counts(root: Path | None = None) -> dict[str, tuple[int, int]]:
    """``{pin: (cells that close, crossed cells)}`` for the three WP7 sweeps, and ``"final"`` for `wp7_p3_sweep_defaults2` with the 17
    borderline cells at their 400-scene rows (`wp7_p3_refine_borderline`)."""
    root = root or _root()
    out = {}
    for pin in ("wp7_p3_sweep", "wp7_p3_sweep_defaults", "wp7_p3_sweep_defaults2"):
        cm = closing_map(_wp7_cells(root / REF / pin / "trade_space_cells.csv"))
        out[pin] = (sum(1 for m in cm.values() for c in m.values() if c["state"] == "closes"), sum(len(m) for m in cm.values()))
    cm = closing_map(_wp7_final_cells(root))
    out["final"] = (sum(1 for m in cm.values() for c in m.values() if c["state"] == "closes"), sum(len(m) for m in cm.values()))
    return out


def timeline_rows(root: Path | None = None) -> list[dict[str, str]]:
    """The rows of the defaults timeline: date, default, and the effect measured on the pins where a like-for-like comparison exists."""
    root = root or _root()
    b3 = {s["pin"]: s for s in b3_series(root)}
    pk = {p["pin"]: p for p in b3_peak_series(root)}
    tilt = tilt_totals(read_table(root / _SD_TILT))
    cfg = C4_CONFIGS[0][1]
    t0, t10 = tilt[cfg][0][1], tilt[cfg][-1][1]
    w7 = wp7_closing_counts(root)

    def sh(p: str) -> str:
        return f"SCI-05 {b3[p]['sci05'] * 100:.1f} %, SCI-07 {b3[p]['sci07'] * 100:.1f} %"

    def pair(p0: str, p1: str, key: str) -> str:
        return f"{b3[p0][key] * 100:.1f} to {b3[p1][key] * 100:.1f} %"

    return [
        {"date": "5 Dec", "default": "centroid range, dispersion correction, start check",
         "effect": f"SCI-05 {pair('wp4_m2_isis1', 'trk_m2_isis1', 'sci05')}, SCI-07 {pair('wp4_m2_isis1', 'trk_m2_isis1', 'sci07')} (400 ISIS-1 records)"},
        {"date": "12 to 16 Dec", "default": "uh_start, low start (extend_low), rise limit 0.60; simulator re-baselined",
         "effect": f"SCI-05 {pair('trk_m2_isis1', 'wp5_rebaseline_m2_isis1', 'sci05')}, SCI-07 {pair('trk_m2_isis1', 'wp5_rebaseline_m2_isis1', 'sci07')}; the simulator changed too"},
        {"date": "16 Dec", "default": "uncertainty, first lamina, field model and peak fit switched on",
         "effect": "adds sigma and the peak; the retrieved levels and the scores do not change"},
        {"date": "22 to 24 Dec", "default": "Jackson's law, 8-point peak fit, trace_end",
         "effect": f"SCI-05 {pair('wp5_rebaseline_m2_isis1', 'wp6_p6b_m2_isis1', 'sci05')}, SCI-07 {pair('wp5_rebaseline_m2_isis1', 'wp6_p6b_m2_isis1', 'sci07')}; "
                   f"hmF2 ISIS-1 {pk['wp5_rebaseline_peak_isis1']['isis1_hmf2_km']:.1f} to {pk['wp6_p6b_peak_isis1']['isis1_hmf2_km']:.1f} km, "
                   f"Chapman {pk['wp5_rebaseline_peak_isis1']['chapman_hmf2_km']:.1f} to {pk['wp6_p6b_peak_isis1']['chapman_hmf2_km']:.1f} km"},
        {"date": "25 Dec", "default": "starting value cut off at the first sounding",
         "effect": f"shares unchanged ({sh('wp6_p6c_campaign')}); Chapman hmF2 {pk['wp6_p6b_peak_isis1']['chapman_hmf2_km']:.1f} to {pk['wp6_p6c_peak_isis1']['chapman_hmf2_km']:.1f} km"},
        {"date": "26 Dec", "default": "10 deg bound on the lateral gradient in the height budget",
         "effect": f"500 km, 5 m total sigma {t0:,.0f} m at 0 deg, {t10:,.0f} m at 10 deg"},
        {"date": "27 to 29 Dec", "default": "start_support, ring_zero, start_agree, ox_gap on; floor and bridge off",
         "effect": f"crossed cells that close {w7['wp7_p3_sweep'][0]} to {w7['wp7_p3_sweep_defaults'][0]} of {w7['wp7_p3_sweep'][1]}; "
                   f"SCI-07 {pair('wp6_p6c_campaign', 'wp6_startdefaults_campaign', 'sci07')} on the 400 records"},
        {"date": "30 Dec", "default": "ring_partner on",
         "effect": f"closing cells {w7['wp7_p3_sweep_defaults'][0]} to {w7['wp7_p3_sweep_defaults2'][0]}; ox_gap costs the 5 m route-two coverage (0.86 against 0.98 at 2 min, one profile)"},
        {"date": "31 Dec", "default": "no new default: 17 borderline cells rerun at 400 scenes (wp7_p3_refine_borderline)",
         "effect": f"closing cells {w7['wp7_p3_sweep_defaults2'][0]} to {w7['final'][0]} of {w7['final'][1]}, the final WP7 state; the three label changes are within 0.01 of the 0.95 threshold"},
    ]


@register_figure(
    "glance_defaults_timeline",
    description="At a glance, B2: the timeline of when each default was adopted, from the first tracker on 5 December to ring_partner on 30 December 2026, with the effect measured on the pins where a like-for-like comparison exists.",
    inputs=(*(f"{REF}/{pin}/trade_space_cells.csv" for pin in ("wp7_p3_sweep", "wp7_p3_sweep_defaults", "wp7_p3_sweep_defaults2", "wp7_p3_refine_borderline")), _SD_TILT,
            f"{REF}/wp6_startdefaults_campaign/wp6_campaign_runs.csv"),
    status="implemented",
    produced_by="the pins of the retrieval chain (see glance_defaults_effect) and the WP7 sweeps",
)
def _fig_glance_defaults_timeline(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """A vertical timeline, one row per adoption: the date, the default, and what it did to the shares, the peak or the closing map."""
    from tss.figures import style

    rows = timeline_rows(_root())
    style.use()
    fig, ax = style.figure(figsize=(7.4, 5.4))
    n = len(rows)
    ax.set_xlim(0, 100)
    ax.set_ylim(n - 0.4, -0.8)
    ax.axis("off")
    ax.plot([13, 13], [-0.3, n - 0.7], color=style.GRID, linewidth=2.0, zorder=1)
    for i, r in enumerate(rows):
        ax.plot(13, i, "o", color=style.SERIES[0], markersize=7, zorder=3)
        ax.text(11.5, i, r["date"], ha="right", va="center", fontsize=8, weight="bold", color=style.INK_2)
        ax.text(16, i - 0.16, r["default"], ha="left", va="center", fontsize=8, weight="bold", color=style.INK)
        ax.text(16, i + 0.2, r["effect"], ha="left", va="center", fontsize=7, color=style.INK_2)
    ax.text(16, -0.72, "default adopted", fontsize=7.5, color=style.INK_MUTED, va="center")
    ax.text(0, n - 0.35, "Steps are cumulative: from the re-baseline on, the simulator changed together with the tracker, so a step is not a single-default ablation.  "
            "Not defaults: ox_gap_bridge and start_support_floor stay off; the depletion screen stays off (77 % false alarms on ISIS-1).",
            fontsize=6.8, color=style.INK_MUTED, va="top", wrap=True)
    foot(fig, [f"{REF}/wp6_startdefaults_campaign/", f"{REF}/wp6_p6c_campaign/", f"{REF}/wp6_p6b_m2_isis1/", f"{REF}/wp7_p3_sweep_defaults2/", _WP7_REFINE, _SD_TILT], "", y=0.0)
    return style.savefig(fig, Path(out) / "glance_defaults_timeline", formats=("pdf", "png"))
