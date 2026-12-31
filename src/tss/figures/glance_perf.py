"""Layer: support
WP: WP8
Claims: C1, C2, C3, C4, C5
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07, SCI-15, SCI-18, SCI-23, INS-01a, INS-16

The performance figures of the Technical Volume's "at a glance" chapter (the C figures of the figure plan of 30 December 2026)
and the two figures of the defaults that read pins (B2, B3).

Every figure here draws from stored results, as the rest of :mod:`tss.figures` does; no study is rerun.  Where a pin gives a number the
reader returns it and the figure prints it, so a figure never carries a number typed by hand.  The pins each figure reads are in its
``inputs`` (``tss figure list``) and in a small source line at the foot of the drawing, with the commit of the run that made the pin.

The tracker-defaults pins are the final ones of 30 December 2026: ``wp6_startdefaults_*`` for the WP6 steps and ``wp7_p3_sweep_defaults2``
and ``wp7_p3_c3_route_two_900km_5m_defaults2`` for WP7; the 17 borderline crossed cells of the WP7 sweep are the 400-scene rows of
``wp7_p3_refine_borderline`` (the final closing count, 41 of 64).  Steps that were not rerun on the defaults (the M2 gate on ISIS-1, the depletion
screen, the field inversion, the first-lamina and law tables) stay on the ``wp6_p6b_*`` pins by decision, and the figures say so.
"""

from __future__ import annotations

import csv
import gzip
import json
import math
import statistics
from pathlib import Path
from typing import Any

from tss.figures.figures import _load_json, read_table, register_figure

# -- pins ----------------------------------------------------------------------------------------------------------------------------

REF = "data/reference"
_M2_ISIS = f"{REF}/wp6_p6b_m2_isis1/isis1_retrieval_records.csv"
_M2_CHAPMAN = f"{REF}/wp6_p6b_m2_chapman_on/wp4_campaign_runs.csv"
_SD_CAMPAIGN = f"{REF}/wp6_startdefaults_campaign/wp6_campaign_runs.csv"
_SD_PEAK_CHAPMAN = f"{REF}/wp6_startdefaults_peak_chapman/wp6_peak.json"
_SD_PEAK_ISIS = f"{REF}/wp6_startdefaults_peak_isis1/wp6_peak.json"
_SD_BUDGET = f"{REF}/wp6_startdefaults_budget/wp6_budget_table.csv"
_SD_TILT = f"{REF}/wp6_startdefaults_tilt_sweep/wp6_tilt_sweep.csv"
_SD_ROUTE_TWO = f"{REF}/wp6_startdefaults_route_two/wp5_route_two.json"
_SD_COVERAGE = f"{REF}/wp6_startdefaults_coverage/wp6_coverage.json"
_WP7_SWEEP = f"{REF}/wp7_p3_sweep/trade_space_cells.csv"
_WP7_DEFAULTS = f"{REF}/wp7_p3_sweep_defaults/trade_space_cells.csv"
_WP7_DEFAULTS2 = f"{REF}/wp7_p3_sweep_defaults2/trade_space_cells.csv"
_WP7_REFINE = f"{REF}/wp7_p3_refine_borderline/trade_space_cells.csv"
_STATUS = "config/requirements/verification_status.yaml"


def _root() -> Path:
    from tss.config import repo_root

    return repo_root()


def pin_commit(path: str | Path) -> str:
    """The seven-character commit that a pin's manifest records, with ``*`` when its tree was dirty; ``""`` when there is no manifest.

    ``path`` is a file or a folder of a pin, relative to the repository or absolute.  The manifest is looked for in the pin folder
    (the folder named in the path under ``data/reference/``).
    """
    p = Path(path)
    if not p.is_absolute():
        p = _root() / p
    parts = p.parts
    if "reference" in parts:
        k = parts.index("reference")
        folder = Path(*parts[: k + 2])
    else:
        folder = p if p.is_dir() else p.parent
    manifest = folder / "manifest.json"
    if not manifest.exists():
        return ""
    git = (json.loads(manifest.read_text(encoding="utf-8")).get("git") or {})
    commit = str(git.get("commit") or "")[:7]
    return commit + ("*" if git.get("dirty") else "") if commit else ""


def pin_name(path: str | Path) -> str:
    """The folder name of a pin from any path under ``data/reference/``."""
    parts = Path(path).parts
    return parts[parts.index("reference") + 1] if "reference" in parts else Path(path).stem


def source_line(pins: list[str] | tuple[str, ...]) -> str:
    """``pin (commit); pin (commit)`` for the foot of a figure, each pin once, in the order given."""
    seen: list[str] = []
    out: list[str] = []
    for p in pins:
        n = pin_name(p)
        if n in seen:
            continue
        seen.append(n)
        c = pin_commit(p)
        out.append(f"{n} ({c})" if c else n)
    return "; ".join(out)


def foot(fig, pins: list[str] | tuple[str, ...], extra: str = "", *, y: float = -0.01) -> None:
    """The source line under a figure, in muted ink: the pins read and the commit of each."""
    from tss.figures import style

    text = "Pins: " + source_line(pins) + ("  " + extra if extra else "")
    style.caption(fig, text, y=y)


def _csv(rel: str, source: str | Path | None = None) -> list[dict[str, str]]:
    return read_table(_root() / rel if source is None else source)


def _json(rel: str) -> dict[str, Any]:
    return _load_json(_root() / rel)


def _share(flags: list[bool]) -> float:
    return sum(flags) / len(flags) if flags else float("nan")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The Wilson interval of ``k`` in ``n``."""
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1.0 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


# -- the M2 gate by segment (C2) ---------------------------------------------------------------------------------------------------


def at_or_better(verdict: str) -> bool:
    """A verdict that is at threshold or better."""
    return verdict in ("goal", "threshold")


def m2_segment_shares(rows: list[dict[str, str]], clutter: str = "on") -> dict[str, dict[str, dict[str, Any]]]:
    """Shares of ISIS-1 records at threshold or better, span scope, by segment, from ``isis1_retrieval_records.csv``.

    Returns ``{group: {segment: {"n", "sci05", "sci07"}}}`` for the groups ``all``, ``fn_band`` (plasma frequency at the spacecraft) and
    ``stratum`` (latitude, local time and solar activity).  The records whose verdict is ``not_evaluated`` are counted in ``n`` and not in
    the share, which is how the pin's own summary counts them.
    """
    sel = [r for r in rows if r["clutter"] == clutter and not r.get("error")]
    out: dict[str, dict[str, dict[str, Any]]] = {"all": {}, "fn_band": {}, "stratum": {}}

    def cell(rs: list[dict[str, str]]) -> dict[str, Any]:
        return {"n": len(rs), "sci05": _share([at_or_better(r["sci05_span_verdict"]) for r in rs]),
                "sci07": _share([at_or_better(r["sci07_span_verdict"]) for r in rs])}

    out["all"]["all"] = cell(sel)
    for group, key in (("fn_band", "fn_band"), ("stratum", "stratum")):
        names = sorted({r[key] for r in sel})
        for n in names:
            out[group][n] = cell([r for r in sel if r[key] == n])
    return out


def chapman_profile_shares(rows: list[dict[str, str]]) -> dict[str, dict[str, Any]]:
    """Per profile of the six Chapman cases (clutter on): runs, and the shares at threshold or better, from ``wp4_campaign_runs.csv``."""
    out: dict[str, dict[str, Any]] = {}
    for p in sorted({r["profile"] for r in rows}):
        rs = [r for r in rows if r["profile"] == p]
        out[p] = {"n": len(rs), "sci05": _share([at_or_better(r["sci05_verdict"]) for r in rs]),
                  "sci07": _share([at_or_better(r["sci07_verdict"]) for r in rs])}
    return out


_BAND_ORDER = ("0-1.5 MHz", "1.5-2.5 MHz", "2.5-4 MHz", ">= 4 MHz")


@register_figure(
    "glance_m2_gate",
    description="At a glance, C2: the M2 gate of SCI-05 and SCI-07 on 7,790 ISIS-1 records, the share at threshold or better by plasma-frequency band and by stratum, against the 80 % gate, and the effect of clutter.",
    inputs=(_M2_ISIS, _M2_CHAPMAN),
    status="implemented",
    produced_by="tss study isis1_retrieval and wp4_campaign (references wp6_p6b_m2_isis1, wp6_p6b_m2_chapman_on)",
)
def _fig_glance_m2_gate(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Share of the ISIS-1 records at threshold or better, clutter on, for SCI-05 (blue) and SCI-07 (orange), over all records, by the
    plasma frequency at the spacecraft and by stratum; the dashed line is the 80 % of the M2 gate and the dotted lines are the 95 and 99 %
    bars that the WP7 trade space keeps for these requirements.  (b) Clutter off to on by plasma-frequency band.  The six Chapman profiles pass in all 30 runs (the foot of the figure).  The M2 pins are the
    ``wp6_p6b_*`` ones: the real-ISIS settings keep the earlier start rules, so the tracker defaults of 29 and 30 December do not move
    them."""
    from tss.figures import style

    shares = m2_segment_shares(_csv(_M2_ISIS, source))
    chap = chapman_profile_shares(_csv(_M2_CHAPMAN))
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.4, 4.6), gridspec_kw={"width_ratios": [1.9, 1.0], "wspace": 0.55})
    labels: list[str] = []
    rows: list[tuple[str, dict[str, Any]]] = [("all records", shares["all"]["all"])]
    rows += [(f"f_N {k}", shares["fn_band"][k]) for k in _BAND_ORDER if k in shares["fn_band"]]
    rows += [(k, v) for k, v in shares["stratum"].items()]
    y = list(range(len(rows)))
    for j, (lab, c) in enumerate(rows):
        labels.append(f"{lab}  (n = {c['n']:,})")
        a.plot([c["sci05"]], [j - 0.14], "o", color=style.SERIES[0], zorder=3, markersize=4.5)
        a.plot([c["sci07"]], [j + 0.14], "s", color=style.SERIES[1], zorder=3, markersize=4.5)
    a.set_yticks(y, labels, fontsize=7.5)
    a.set_ylim(len(rows) - 0.5, -0.5)
    a.axvline(0.8, color=style.INK, linestyle="--", linewidth=1.0, zorder=2)
    for v in (0.95, 0.99):
        a.axvline(v, color=style.INK_MUTED, linestyle=":", linewidth=1.0, zorder=2)
    a.set_xlim(0.45, 1.01)
    a.set_xlabel("share of records at threshold or better")
    a.set_title("(a) ISIS-1, 7,790 records, clutter on", loc="left", fontsize=9.5)
    a.plot([], [], "o", color=style.SERIES[0], label="SCI-05, 15 %")
    a.plot([], [], "s", color=style.SERIES[1], label="SCI-07, 20 km")
    style.grid(a, "x")
    a.plot([], [], "--", color=style.INK, label="M2 gate, 80 %")
    a.plot([], [], ":", color=style.INK_MUTED, label="95 and 99 % bars of WP7")
    a.legend(frameon=False, fontsize=7.5, loc="lower left")
    off = m2_segment_shares(_csv(_M2_ISIS, source), "off")
    keys = [("all records", "all", "all")] + [(f"f_N {k}", "fn_band", k) for k in _BAND_ORDER]
    for j, (_lab, grp, k) in enumerate(keys):
        for q, mark, colour, dy in (("sci05", "o", style.SERIES[0], -0.14), ("sci07", "s", style.SERIES[1], 0.14)):
            lo, hi = off[grp][k][q], shares[grp][k][q]
            b.plot([lo, hi], [j + dy, j + dy], "-", color=colour, linewidth=1.2, zorder=2)
            b.plot([lo], [j + dy], mark, color=colour, markerfacecolor="none", markersize=4.5, zorder=3)
            b.plot([hi], [j + dy], mark, color=colour, markersize=4.5, zorder=3)
    b.set_yticks(range(len(keys)), [k[0] for k in keys], fontsize=7.5)
    b.set_ylim(len(keys) - 0.5, -0.5)
    b.set_xlim(0.74, 1.01)
    b.axvline(0.8, color=style.INK, linestyle="--", linewidth=1.0, zorder=2)
    b.set_xlabel("share at threshold or better")
    b.set_title("(b) clutter off (open) to on (filled)", loc="left", fontsize=9.5)
    style.grid(b, "x")
    n_chap = sum(c["n"] for c in chap.values())
    at_chap = sum(round(c["n"] * min(c["sci05"], c["sci07"])) for c in chap.values())
    foot(fig, [_M2_ISIS, _M2_CHAPMAN], f"Chapman, clutter on: {at_chap} of {n_chap} runs at threshold or better for both requirements.  "
         "Real-ISIS settings keep the earlier start rules, so these pins are not rerun on the defaults.", y=-0.005)
    return style.savefig(fig, Path(out) / "glance_m2_gate", formats=("pdf", "png"))


# -- the cumulative effect of the defaults on SCI-05, SCI-07 and hmF2 (B3) ----------------------------------------------------------------


#: The like-for-like chain of the ISIS-1 retrieval: the same 400 records (the development sample of ``wp6_campaign``), clutter on, span
#: scope.  ``kind`` says how the pin is read: ``m2`` is a full M2 pin restricted to the sample's record indices, ``campaign`` the campaign's
#: own runs.  The simulator and the retrieval changed with the tracker at the steps marked in ``what``.
B3_CHAIN: tuple[dict[str, str], ...] = (
    {"label": "first tracker", "pin": "wp4_m2_isis1", "kind": "m2", "what": "WP4 tracker, field-free reading of the start, 12-level peak fit"},
    {"label": "range and start fixes", "pin": "trk_m2_isis1", "kind": "m2", "what": "centroid range, dispersion correction, start check (5 Dec)"},
    {"label": "re-baseline freeze", "pin": "wp5_rebaseline_m2_isis1", "kind": "m2", "what": "low start, rise limit 0.60, Doppler and row jitter in the simulator (15 and 16 Dec)"},
    {"label": "Jackson, n_fit 8, trace_end", "pin": "wp6_p6b_m2_isis1", "kind": "m2", "what": "Jackson's law, 8-point peak fit, trace_end (22 to 24 Dec)"},
    {"label": "start-value cut-off", "pin": "wp6_p6c_campaign", "kind": "campaign", "what": "starting value cut off at (1 - 1e-3) of the first sounding (25 Dec)"},
    {"label": "start rules", "pin": "wp6_startdefaults_campaign", "kind": "campaign", "what": "start_support, ring_zero, start_agree, ox_gap on; floor off (27 to 29 Dec)"},
)

#: The same chain for the peak: pins of ``wp6_peak`` in the order of the retrieval changes.
B3_PEAK_CHAIN: tuple[tuple[str, str, str], ...] = (
    ("12-level fit, linear law", "wp5_rebaseline_peak_isis1", "wp5_rebaseline_peak_chapman"),
    ("Jackson, n_fit 8, trace_end", "wp6_p6b_peak_isis1", "wp6_p6b_peak_chapman"),
    ("start-value cut-off", "wp6_p6c_peak_isis1", "wp6_p6c_peak_chapman"),
    ("start rules", "wp6_startdefaults_peak_isis1", "wp6_startdefaults_peak_chapman"),
)

SCI05_THRESHOLD = 0.15
SCI07_THRESHOLD_M = 2.0e4


def campaign_sample_indices(rows: list[dict[str, str]], clutter: str = "on") -> set[int]:
    """The ISIS-1 record indices of a campaign's runs."""
    return {int(r["index"]) for r in rows if r["set"] == "isis1" and r["clutter"] == clutter}


def span_shares_m2(rows: list[dict[str, str]], indices: set[int], clutter: str = "on") -> dict[str, float]:
    """SCI-05 and SCI-07 shares at threshold or better of an M2 pin's records at the given indices (span scope)."""
    sel = [r for r in rows if r["clutter"] == clutter and int(r["index"]) in indices]
    return {"n": len(sel), "sci05": _share([at_or_better(r["sci05_span_verdict"]) for r in sel]),
            "sci07": _share([at_or_better(r["sci07_span_verdict"]) for r in sel])}


def span_shares_campaign(rows: list[dict[str, str]], clutter: str = "on") -> dict[str, float]:
    """The same shares from the campaign's own runs: ``sci05_span`` at or under 0.15 and ``sci07_span_m`` at or under 20 km."""
    sel = [r for r in rows if r["set"] == "isis1" and r["clutter"] == clutter and not r["error"] and r["sci05_span"] != ""]
    return {"n": len(sel), "sci05": _share([float(r["sci05_span"]) <= SCI05_THRESHOLD for r in sel]),
            "sci07": _share([float(r["sci07_span_m"]) <= SCI07_THRESHOLD_M for r in sel])}


def b3_series(root: Path | None = None) -> list[dict[str, Any]]:
    """The SCI-05 and SCI-07 shares along :data:`B3_CHAIN` on the same 400 records."""
    root = root or _root()
    ref = root / REF
    campaign = read_table(ref / "wp6_startdefaults_campaign" / "wp6_campaign_runs.csv")
    idx = campaign_sample_indices(campaign)
    out = []
    for step in B3_CHAIN:
        if step["kind"] == "m2":
            vals = span_shares_m2(read_table(ref / step["pin"] / "isis1_retrieval_records.csv"), idx)
        else:
            vals = span_shares_campaign(read_table(ref / step["pin"] / "wp6_campaign_runs.csv"))
        out.append({**step, **vals})
    return out


def peak_medians(path: Path) -> dict[str, float]:
    """The hmF2 and NmF2 median absolute errors of a ``wp6_peak.json`` (Chapman six profiles and the ISIS-1 400 records, clutter on)."""
    t = _load_json(path)["table"]
    out: dict[str, float] = {}
    for tag, key in (("chapman", "chapman/all six, clutter on"), ("isis1", "isis1/ISIS-1, clutter on")):
        if key in t:
            out[f"{tag}_hmf2_km"] = float(t[key]["hmf2_abs_median_m"]) / 1e3
            out[f"{tag}_nmf2_pct"] = float(t[key]["nmf2_abs_median"]) * 100.0
    return out


def b3_peak_series(root: Path | None = None) -> list[dict[str, Any]]:
    """hmF2 and NmF2 along :data:`B3_PEAK_CHAIN`: Chapman from the Chapman pin and ISIS-1 from the ISIS-1 pin of each step."""
    root = root or _root()
    ref = root / REF
    out = []
    for label, isis_pin, chap_pin in B3_PEAK_CHAIN:
        isis = peak_medians(ref / isis_pin / "wp6_peak.json")
        chap = peak_medians(ref / chap_pin / "wp6_peak.json")
        out.append({"label": label, "pin": isis_pin, **{k: v for k, v in isis.items() if k.startswith("isis1")},
                    **{k: v for k, v in chap.items() if k.startswith("chapman")}})
    return out


@register_figure(
    "glance_defaults_effect",
    description="At a glance, B3: the cumulative effect of the retrieval defaults on SCI-05, SCI-07 and hmF2: the share of the same 400 ISIS-1 records at threshold, and the hmF2 median error, pin by pin from the first tracker to the defaults of 30 December 2026.",
    inputs=tuple(f"{REF}/{s['pin']}/" + ("isis1_retrieval_records.csv" if s["kind"] == "m2" else "wp6_campaign_runs.csv") for s in B3_CHAIN)
    + tuple(f"{REF}/{p[1]}/wp6_peak.json" for p in B3_PEAK_CHAIN) + tuple(f"{REF}/{p[2]}/wp6_peak.json" for p in B3_PEAK_CHAIN),
    status="implemented",
    produced_by="tss study isis1_retrieval, wp6_campaign and wp6_peak (the pins named in the inputs)",
)
def _fig_glance_defaults_effect(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) SCI-05 and SCI-07 shares at threshold or better on the same 400 ISIS-1 records, clutter on, span scope, at each step of the
    pin chain.  (b) hmF2 median absolute error on Chapman (six profiles) and on the 400 ISIS-1 records against IRI's peak, with the 20 km
    target.  The steps from the re-baseline freeze change the simulator as well as the tracker, so the steps are not a clean ablation of one default."""
    from tss.figures import style

    chain = b3_series()
    peak = b3_peak_series()
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.4, 3.9), gridspec_kw={"wspace": 0.38})
    x = list(range(len(chain)))
    a.plot(x, [c["sci05"] for c in chain], "-o", color=style.SERIES[0], label="SCI-05 within 15 %", zorder=3)
    a.plot(x, [c["sci07"] for c in chain], "-s", color=style.SERIES[1], label="SCI-07 within 20 km", zorder=3)
    for i, c in enumerate(chain):
        a.annotate(f"{c['sci05'] * 100:.1f}", (i, c["sci05"]), textcoords="offset points", xytext=(7, -11), fontsize=7, color=style.SERIES[0], ha="left")
        a.annotate(f"{c['sci07'] * 100:.1f}", (i, c["sci07"]), textcoords="offset points", xytext=(-3, 6), fontsize=7, color=style.SERIES[1], ha="right")
    a.set_xticks(x, [c["label"] for c in chain], rotation=35, ha="right", fontsize=7.5)
    a.set_ylabel("share of the 400 records at threshold or better")
    a.set_ylim(0.8, 1.0)
    a.set_title("(a) SCI-05 and SCI-07, ISIS-1 sample", loc="left", fontsize=9.5)
    a.legend(frameon=False, fontsize=7.5, loc="lower right")
    style.grid(a)
    x2 = list(range(len(peak)))
    b.plot(x2, [p["isis1_hmf2_km"] for p in peak], "-o", color=style.SERIES[2], label="ISIS-1, 400 records (vs IRI)", zorder=3)
    b.plot(x2, [p["chapman_hmf2_km"] for p in peak], "-s", color=style.SERIES[6], label="Chapman, 30 runs", zorder=3)
    for i, p in enumerate(peak):
        b.annotate(f"{p['isis1_hmf2_km']:.1f}", (i, p["isis1_hmf2_km"]), textcoords="offset points", xytext=(0, 6), fontsize=7, ha="center", color=style.SERIES[2])
        b.annotate(f"{p['chapman_hmf2_km']:.1f}", (i, p["chapman_hmf2_km"]), textcoords="offset points", xytext=(0, 6), fontsize=7, ha="center", color=style.SERIES[6])
    b.axhline(20.0, color=style.INK, linestyle="--", linewidth=1.0)
    b.text(len(peak) - 1, 21.5, "target 20 km", fontsize=7.5, ha="right")
    b.set_yscale("log")
    b.set_ylim(1.5, 110.0)
    b.set_xticks(x2, [p["label"] for p in peak], rotation=35, ha="right", fontsize=7.5)
    b.set_ylabel("hmF2 error, median (km)")
    b.set_title("(b) hmF2", loc="left", fontsize=9.5)
    b.legend(frameon=False, fontsize=7.5, loc="center right")
    style.grid(b)
    pins = [f"{REF}/{s['pin']}/" for s in chain] + [f"{REF}/{p['pin']}/" for p in peak]
    foot(fig, pins, "From the re-baseline step the simulator changed with the tracker; the steps are cumulative, not single-default ablations.", y=-0.22)
    return style.savefig(fig, Path(out) / "glance_defaults_effect", formats=("pdf", "png"))


# -- the height-error budget by term and the tilt sweep (C4) -----------------------------------------------------------------------


#: The configurations drawn in C4: label and the configuration name of ``wp6_budget``.
C4_CONFIGS: tuple[tuple[str, str], ...] = (
    ("500 km, 5 m", "leo_500km_single"),
    ("900 km, 5 m", "wp7_a1_900km_5m"),
    ("900 km, 20 m", "wp7_a1_900km_20m"),
    ("1400 km, 5 m", "wp7_a1_1400km_5m"),
    ("1400 km, 20 m", "wp7_a1_1400km_20m"),
)

#: The terms of the height budget: the label and the column of ``wp6_budget_levels.csv.gz``.  The first two are random (a 1 sigma
#: height), the rest are bias terms (magnitudes), the last the lateral bound at the tilt the budget was made with (10 deg).
C4_TERMS: tuple[tuple[str, str], ...] = (
    ("range", "sigma_range_m"),
    ("starting value", "sigma_f0_m"),
    ("trace quality", "bias_trace_quality_m"),
    ("lamina law", "bias_lamina_law_m"),
    ("first lamina", "bias_first_lamina_m"),
    ("field model", "bias_field_model_m"),
    ("lateral gradient, 10 deg", "bias_lateral_gradient_m"),
)


def budget_terms(rows: list[dict[str, str]], clutter: str = "on") -> dict[str, dict[str, float]]:
    """Median over the retrieved points of each term (a magnitude), per configuration, from ``wp6_budget_levels.csv.gz``.

    Only the runs with the given clutter setting (the run id ends in ``:on`` or ``:off``) are pooled; empty and ``nan`` cells are left out.
    """
    by: dict[str, dict[str, list[float]]] = {}
    for r in rows:
        if not r["run_id"].endswith(f":{clutter}"):
            continue
        cfg = by.setdefault(r["configuration"], {col: [] for _, col in C4_TERMS})
        for _, col in C4_TERMS:
            v = r.get(col, "")
            if v not in ("", "nan"):
                cfg[col].append(abs(float(v)))
    return {c: {col: (statistics.median(v) if v else float("nan")) for col, v in cols.items()} for c, cols in by.items()}


def _read_gz_csv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def tilt_totals(rows: list[dict[str, str]], clutter: str = "on") -> dict[str, list[tuple[float, float]]]:
    """``{configuration: [(tilt_deg, total_median_m), ...]}`` of the tilt sweep, sorted by tilt."""
    out: dict[str, list[tuple[float, float]]] = {}
    for r in rows:
        if r["clutter"] == clutter:
            out.setdefault(r["configuration"], []).append((float(r["tilt_deg"]), float(r["total_median_m"])))
    return {k: sorted(v) for k, v in out.items()}


@register_figure(
    "glance_height_budget",
    description="At a glance, C4: the height-error budget by term at 500, 900 and 1400 km (median over the retrieved points) and the total height sigma against the tilt of the isodensity surfaces from 0 to 10 deg.",
    inputs=(f"{REF}/wp6_startdefaults_budget/wp6_budget_levels.csv.gz", _SD_TILT),
    status="implemented",
    produced_by="tss study wp6_budget and wp6_tilt_sweep (references wp6_startdefaults_budget, wp6_startdefaults_tilt_sweep)",
)
def _fig_glance_height_budget(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The terms of the height-error budget, median over the retrieved points of all six Chapman profiles, clutter on, for five
    configurations (log scale, metres).  Range and starting value are random (1 sigma), the others are bias terms; the lateral gradient
    is the bound at the 10 deg tilt the budget is made with.  (b) The median total height sigma against the tilt, 0 to 10 deg."""
    from tss.figures import style

    root = _root()
    terms = budget_terms(_read_gz_csv(root / REF / "wp6_startdefaults_budget" / "wp6_budget_levels.csv.gz" if source is None else Path(source)))
    tilt = tilt_totals(read_table(root / _SD_TILT))
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.4, 4.0), gridspec_kw={"width_ratios": [1.25, 1.0], "wspace": 0.42})
    colours = (style.INK_MUTED, style.SERIES[0], style.SERIES[2], style.SERIES[1], style.SERIES[3])
    marks = ("o", "o", "s", "s", "D")
    n = len(C4_TERMS)
    for k, (label, cfg) in enumerate(C4_CONFIGS):
        xs = [max(terms[cfg][col], 1.0) for _, col in C4_TERMS]
        a.plot(xs, [j + (k - 2) * 0.12 for j in range(n)], marks[k], color=colours[k], markersize=4.5, label=label, zorder=3)
    a.set_xscale("log")
    a.set_yticks(range(n), [t for t, _ in C4_TERMS], fontsize=8)
    a.set_ylim(n - 0.4, -0.6)
    a.axhline(1.5, color=style.GRID, linewidth=1.0)
    a.set_xlabel("term, median over retrieved points (m; floor 1 m)")
    a.set_title("(a) terms (random above the line, bias below)", loc="left", fontsize=8.5)
    a.legend(frameon=False, fontsize=7, loc="upper left")
    style.grid(a, "x")
    for k, (label, cfg) in enumerate(C4_CONFIGS):
        pts = tilt[cfg]
        b.plot([p[0] for p in pts], [p[1] for p in pts], "-", color=colours[k], label=label, zorder=3)
    b.set_yscale("log")
    b.set_xlim(0.0, 10.0)
    b.set_xlabel("tilt of the isodensity surfaces (deg)")
    b.set_ylabel("total height sigma, median (m)")
    b.axvspan(5.4, 9.5, color=style.GRID, alpha=0.6, zorder=0)
    b.text(7.45, b.get_ylim()[1] * 0.93, "IRI gradients\nat 15 deg N", fontsize=7, ha="center", va="top", color=style.INK_2)
    b.set_title("(b) total sigma against tilt (colours as in a)", loc="left", fontsize=8.5)
    style.grid(b)
    foot(fig, [f"{REF}/wp6_startdefaults_budget/", _SD_TILT], "Control: the 0 deg point equals the budget's total without the lateral term.", y=-0.05)
    return style.savefig(fig, Path(out) / "glance_height_budget", formats=("pdf", "png"))


# -- the WP7 closing map and the 900 km C3 check (C5) -------------------------------------------------------------------------------


C5_CASES: tuple[tuple[str, str], ...] = (("O1", "min"), ("O1", "max"), ("O2", "min"), ("O2", "max"))
C5_ANTENNAS = (5, 10, 20, 40)
C5_ALTITUDES = (500, 700, 900, 1400)

_C3_900 = (
    ("500 km, 5 m", f"{REF}/wp6_startdefaults_route_two/wp5_route_two.json"),
    ("900 km, 5 m", f"{REF}/wp7_p3_c3_route_two_900km_5m_defaults2/wp5_route_two.json"),
    ("900 km, 10 m", f"{REF}/wp7_p3_c3_route_two_900km_10m_defaults/wp5_route_two.json"),
    ("900 km, 20 m", f"{REF}/wp7_p3_c3_route_two_900km_20m_defaults/wp5_route_two.json"),
)


def closing_state(row: dict[str, str]) -> str:
    """``closes``, ``goal_altitude`` (does not close at a goal altitude, the expected exceedance) or ``open`` for one cell's label."""
    label = row["label"]
    if label.startswith("closes"):
        return "closes"
    return "goal_altitude" if "goal altitude" in label else "open"


def closing_map(cells: dict[tuple[int, int, str, str], dict[str, str]]) -> dict[tuple[str, str], dict[tuple[int, int], dict[str, Any]]]:
    """``{(orbit_class, solar): {(altitude_km, antenna_m): {"state", "sci05", "sci07"}}}`` from the crossed cells."""
    out: dict[tuple[str, str], dict[tuple[int, int], dict[str, Any]]] = {}
    for (alt, ant, cls, sol), r in cells.items():
        out.setdefault((cls, sol), {})[(alt, ant)] = {
            "state": closing_state(r), "sci05": float(r["sci05_share_threshold"]), "sci07": float(r["sci07_share_threshold"])}
    return out


def route_two_points(summary: dict[str, Any], start: str = "tracker", case: str = "shift") -> list[tuple[float, float]]:
    """``[(dt_min, sigma_w_robust_mps), ...]`` of one start and case, sorted."""
    pts = [(float(p["dt_s"]) / 60.0, float(p["sigma_w_robust_mps"])) for p in summary["pairs"] if p["case"] == case and p["start"] == start]
    return sorted(pts)


def profile_coverage(summary: dict[str, Any], profile: str, dt_s: float, start: str = "tracker", case: str = "shift") -> float | None:
    """The coverage of one profile at one interval from the ``by_profile`` rows of a route-two summary, or ``None``."""
    for r in summary.get("by_profile", []):
        if r["profile"] == profile and r["case"] == case and r["start"] == start and abs(float(r["dt_s"]) - dt_s) < 1.0:
            return float(r["coverage"])
    return None


@register_figure(
    "glance_wp7_map",
    description="At a glance, C5: the WP7 closing map (altitude by antenna length for each orbit class and solar case; 41 of 64 close at threshold, the 17 borderline cells at 400 scenes) and the 900 km C3 check, the route-two drift scatter at 5, 10 and 20 m against the 500 km reference and the SCI-15 threshold and goal.",
    inputs=(_WP7_DEFAULTS2, _WP7_REFINE, _WP7_SWEEP, *(p for _, p in _C3_900), f"{REF}/wp7_p3_c3_route_two_900km/wp5_route_two.json"),
    status="implemented",
    produced_by="tss study trade_space and wp5_route_two (references wp7_p3_sweep_defaults2, wp7_p3_refine_borderline, wp7_p3_c3_route_two_900km_*_defaults, wp6_startdefaults_route_two)",
)
def _fig_glance_wp7_map(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Four panels, one per orbit class and solar case, of altitude (500, 700, 900, 1400 km) by antenna length (5 to 40 m): the cell
    closes at threshold where evaluated (blue), does not close at a goal altitude, the expected exceedance (hatched), or does not close
    (grey); the number is the SCI-07 share at threshold.  (b) Route two at 900 km, robust scatter of the vertical drift against the
    interval, tracker start, for the three antennas and for the 500 km reference, with the SCI-15 threshold and goal."""
    from matplotlib.patches import Rectangle

    from tss.figures import style
    from tss.figures.figures import wp7_crossed_cells, wp7_final_cells

    root = _root()
    cmap = closing_map(wp7_crossed_cells(wp7_final_cells(root) if source is None else read_table(source), []))
    n_close = sum(1 for m in cmap.values() for c in m.values() if c["state"] == "closes")
    n_all = sum(len(m) for m in cmap.values())
    style.use()
    fig, _ax0 = style.figure(figsize=(7.4, 5.6))
    _ax0.remove()
    gs = fig.add_gridspec(2, 4, height_ratios=[1.0, 1.15], hspace=0.62, wspace=0.28)
    face = {"closes": style.SERIES[0], "goal_altitude": style.SURFACE, "open": style.GRID}
    for k, (cls, sol) in enumerate(C5_CASES):
        ax = fig.add_subplot(gs[0, k])
        for i, alt in enumerate(C5_ALTITUDES):
            for j, ant in enumerate(C5_ANTENNAS):
                c = cmap[(cls, sol)][(alt, ant)]
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, facecolor=face[c["state"]], edgecolor=style.SURFACE, linewidth=1.2))
                if c["state"] == "goal_altitude":
                    ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, hatch="////", edgecolor=style.INK_MUTED, linewidth=0.0))
                ax.text(j, i, f"{c['sci07'] * 100:.0f}", ha="center", va="center", fontsize=7,
                        color="white" if c["state"] == "closes" else style.INK)
        ax.set_xlim(-0.5, 3.5)
        ax.set_ylim(3.5, -0.5)
        ax.set_xticks(range(4), [str(x) for x in C5_ANTENNAS], fontsize=7.5)
        ax.set_yticks(range(4), [str(x) for x in C5_ALTITUDES] if k == 0 else [], fontsize=7.5)
        ax.set_xlabel("antenna (m)", fontsize=8)
        if k == 0:
            ax.set_ylabel("altitude (km)", fontsize=8)
        ax.set_title(f"{cls}, solar {sol}", loc="left", fontsize=8.5)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.tick_params(length=0)
    fig.text(0.5, 0.965, f"(a) cases that close at threshold: {n_close} of {n_all} (number: SCI-07 share at threshold, per cent)", ha="center", fontsize=9.5, weight="bold")
    from matplotlib.patches import Patch

    fig.legend(handles=[Patch(facecolor=face["closes"], label="closes at threshold"),
                        Patch(facecolor=face["goal_altitude"], hatch="////", edgecolor=style.INK_MUTED, label="does not close, goal altitude (expected)"),
                        Patch(facecolor=face["open"], label="does not close")],
               loc="upper center", bbox_to_anchor=(0.5, 0.56), ncol=3, frameon=False, fontsize=7.5)
    b = fig.add_subplot(gs[1, :])
    colours = (style.INK_MUTED, style.SERIES[0], style.SERIES[1], style.SERIES[2])
    sums = []
    for k, (label, rel) in enumerate(_C3_900):
        s = _json(rel)["summary"]
        sums.append(s)
        pts = route_two_points(s, "tracker")
        b.plot([p[0] for p in pts], [p[1] for p in pts], "-o", color=colours[k], markersize=3.5, label=label, zorder=3)
    b.axhline(100.0, color=style.INK, linestyle="--", linewidth=1.0)
    b.axhline(50.0, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    b.text(8.7, 106.0, "SCI-15 threshold 100 m/s", fontsize=7.5, ha="right", va="bottom")
    b.text(8.7, 53.0, "goal 50 m/s", fontsize=7.5, ha="right", va="bottom", color=style.INK_2)
    b.set_xscale("log")
    b.set_yscale("log")
    b.set_xticks([1.0, 2.0, 4.4, 8.7], ["1", "2", "4.4", "8.7"])
    b.minorticks_off()
    b.set_xlabel("interval between passes (min)")
    b.set_ylabel("vertical drift scatter, robust (m/s)")
    b.set_title("(b) the C3 check at 900 km, route two, shift case, tracker start", loc="left", fontsize=9.5)
    b.legend(frameon=False, fontsize=7.5, loc="lower left")
    style.grid(b)
    cov_new = profile_coverage(sums[1], "high_night", 120.0)
    cov_old = profile_coverage(_json(f"{REF}/wp7_p3_c3_route_two_900km/wp5_route_two.json")["summary"], "high_night", 120.0)
    note = ""
    if cov_new is not None and cov_old is not None:
        note = f"5 m, high_night at 2 min: coverage {cov_new:.2f} with ox_gap on, {cov_old:.2f} with the start rules off."
    note = ("(a) is wp7_p3_sweep_defaults2 with the 17 borderline cells at 400 scenes (wp7_p3_refine_borderline).  " + note).strip()
    foot(fig, [_WP7_DEFAULTS2, _WP7_REFINE, *(p for _, p in _C3_900)], note, y=0.03)
    return style.savefig(fig, Path(out) / "glance_wp7_map", formats=("pdf", "png"))
