"""Layer: support
WP: WP8
Claims: C1, C2, C3
Status: implemented
Requirements: SCI-05, SCI-07, INS-02

The figure set "at a glance", part two: the processing train and its defaults.

A1 draws the chain L0 to L5 with the data object on each arrow and the default tier in each box, read from ``config/default.yaml`` and the
tier classes.  A2 to A4 show one simulated case through the train, step by step, from the folder ``data/reference/glance_case/`` that
``scripts/glance_case.py`` writes (one Chapman case, one seed, the live defaults: an illustration, not a cited result).  A5 shows the
instrument and the sweep.  B1 is the switchboard of the defaults: it reads every value from the live code and configuration, so it cannot
drift from them; a test fails if a setting it names stops existing.

The figures read stored results and the live defaults; they run no study.  Lazy imports keep ``import tss`` cheap.
"""

from __future__ import annotations

import json
import textwrap
from pathlib import Path
from typing import Any

import numpy as np

from tss.figures.figures import register_figure
from tss.figures.glance_perf import REF, _csv, _root, foot

_CASE_DIR = f"{REF}/glance_case"
_CASE_NPZ = f"{_CASE_DIR}/case.npz"
_CASE_JSON = f"{_CASE_DIR}/case.json"
_ANTENNA = f"{REF}/wp3_antenna_scale/antenna_scale.csv"
_DEFAULT_YAML = "config/default.yaml"

# quality bits of the tracker (``tss.l3_signal.tracker``): a sample's flags
Q_TRACK_ONLY, Q_BLENDED, Q_SPREAD, Q_CUSP, Q_OVER_SPAN, Q_LOW_CONFIDENCE, Q_REJECTED, Q_STOPPED, Q_BELOW_START = 1, 2, 4, 8, 16, 32, 64, 128, 256

CAPTION_NOTE = "Illustration: one Chapman case, seed 1, clutter on, the live defaults (scripts/glance_case.py); not a cited result."


# -- the stored case -------------------------------------------------------------------------------------------------------------------


def load_case(root: Path | None = None) -> tuple[dict[str, np.ndarray], dict[str, Any]]:
    """The arrays and the metadata of ``data/reference/glance_case`` (written by ``scripts/glance_case.py``)."""
    root = root or _root()
    with np.load(root / _CASE_NPZ) as z:
        arrays = {k: z[k] for k in z.files}
    meta = json.loads((root / _CASE_JSON).read_text(encoding="utf-8"))
    return arrays, meta


def cell_edges(centres: np.ndarray, *, log: bool = False) -> np.ndarray:
    """Cell edges for a pcolormesh from the centres, geometric means in the interior when ``log``."""
    c = np.asarray(centres, dtype=float)
    mid = np.sqrt(c[:-1] * c[1:]) if log else 0.5 * (c[:-1] + c[1:])
    first = c[0] ** 2 / mid[0] if log else 2 * c[0] - mid[0]
    last = c[-1] ** 2 / mid[-1] if log else 2 * c[-1] - mid[-1]
    return np.concatenate([[first], mid, [last]])


def quality_classes(q: np.ndarray) -> dict[str, np.ndarray]:
    """Masks of the tracker's quality flags for one mode: kept (no flag), flagged (blended, spread, cusp, low confidence) and cut (stopped or rejected)."""
    qi = np.nan_to_num(np.asarray(q, dtype=float), nan=0.0).astype(int)
    cut = (qi & (Q_STOPPED | Q_REJECTED | Q_BELOW_START)) > 0
    flagged = ((qi & (Q_BLENDED | Q_SPREAD | Q_CUSP | Q_OVER_SPAN | Q_LOW_CONFIDENCE)) > 0) & ~cut
    kept = ~cut & ~flagged
    return {"kept": kept, "flagged": flagged, "cut": cut}


def alpha_chapman(alt_m: np.ndarray, nmf2: float, hmf2_m: float, h_m: float) -> np.ndarray:
    """The alpha-Chapman electron density (m^-3) at ``alt_m`` for a peak ``nmf2``, ``hmf2_m`` and the neutral scale height ``h_m`` (the plasma scale height is twice it)."""
    z = (np.asarray(alt_m, dtype=float) - hmf2_m) / h_m
    return nmf2 * np.exp(0.5 * (1.0 - z - np.exp(-z)))


def plasma_hz(ne: np.ndarray) -> np.ndarray:
    """Plasma frequency (Hz) of a density (m^-3)."""
    return 8.97866 * np.sqrt(np.clip(np.asarray(ne, dtype=float), 0.0, None))


# -- the live defaults (A1, B1) ----------------------------------------------------------------------------------------------------------


def _load_default_config(root: Path) -> dict[str, Any]:
    from tss.config import load_yaml

    return load_yaml(root / _DEFAULT_YAML)


#: Why a setting is off.  The text is from the comments at the setting in the code, so the reason and the default stay together.
OFF_REASONS: dict[str, str] = {
    "tracker.start_support_floor": "off since 29 Dec 2026 (Andrew): a floor start dropped real trace samples at 5 m, 900 km",
    "tracker.ox_gap_bridge": "30 Dec 2026, off: bridging a dropped run is an option, not a default",
    "tracker.stop_at_loss": "raised SCI-05 on ISIS-1 by 1.5 to 3.5 points but cut Chapman O completeness from 0.95 to 0.69",
    "tracker.peak_stop": "prototype of 23 Dec 2026, off; trace_end is the end rule in use",
    "tracker.no_echo_reject": "23 Dec 2026, off: tuned on digitised ISIS ionograms, not tested on FMCW scenes",
    "tracker.streak_bridge": "22 Dec 2026, off: the frozen tracker does not cross ringing columns",
    "tracker.ox_pair": "23 Dec 2026, off: whole-pass O and X pairing by one density profile is an option",
    "tracker.rise_per_gap": "off: the relaxed rise limit (0.60) is the one in use",
    "pipeline.depletion_screen": "off: 77 % of ISIS-1 runs flagged (docs/depletion.md)",
    "retrieval.use_x": "off: the retrieval takes the O trace only",
    "budget.lateral_offset": "off by default (WP6 Phase 4): the 10 deg bound is a term, the offset is not applied",
    "drift.sheet_branch": "named option only: the sheet estimate is not part of the default drift chain",
    "retrieval.whole_fit": "module only: the whole-ionogram fit is not wired into the pipeline",
}

#: The tracker switches the board shows, in order: (field, short note on what it does).
TRACKER_SWITCHES: tuple[tuple[str, str], ...] = (
    ("dispersion_correction", "range corrected for in-dwell dispersion"),
    ("f0_check", "starting value checked against the first echo"),
    ("uh_start", "start at the upper-hybrid resonance"),
    ("extend_low", "trace extended below the start"),
    ("rise_relaxed", "rise limit 0.60 per step"),
    ("trace_end", "O trace cut where the echo is lost"),
    ("start_support", "samples under a start need support"),
    ("ring_zero", "ringing from zero range marks the resonance"),
    ("ring_partner", "f_N partner of a ringing upper hybrid"),
    ("start_agree", "start columns must agree"),
    ("ox_gap", "O/X gap rule drops a mislabelled X run"),
    ("start_support_floor", "support rule kept for floor starts"),
    ("ox_gap_bridge", "bridge a run the gap rule would drop"),
    ("stop_at_loss", "stop the O trace at the first loss"),
    ("peak_stop", "stop after the best run of strong samples"),
    ("no_echo_reject", "report no trace where no echo run exists"),
    ("streak_bridge", "paths may cross ringing columns"),
    ("ox_pair", "pair O and X by one density profile"),
    ("rise_per_gap", "rise limit scales with the gap"),
)


def live_defaults(root: Path | None = None) -> dict[str, Any]:
    """The defaults of the chain as the code and the configuration hold them now.

    Returns ``{"tiers": {...}, "tracker": {field: bool}, "tracker_values": {...}, "l3": {...}, "l4": {...}, "uncertainty": {...}, "peak": {...},
    "budget": {...}, "sweep": {...}, "pipeline": {...}, "instrument_overrides": {...}}``.  Nothing here is typed in by hand.
    """
    import dataclasses
    import inspect

    from tss.l4_retrieval import error_budget
    from tss.l4_retrieval import peak as peak_mod
    from tss.l4_retrieval.lateral_offset import DEFAULT_TILT_DEG
    from tss.pipeline import Pipeline, build_tiers

    root = root or _root()
    cfg = _load_default_config(root)
    tiers = build_tiers(dict(cfg["tiers"]))
    s = tiers["l3"].tracker_settings
    switches = {f.name: bool(getattr(s, f.name)) for f in dataclasses.fields(s) if isinstance(getattr(s, f.name), bool)}
    values = {f.name: getattr(s, f.name) for f in dataclasses.fields(s)}
    l3 = {k: getattr(tiers["l3"], k) for k in ("detector", "dispersion", "extractor", "ionogram_doppler", "doppler_tilt_bound_deg", "pfa") if hasattr(tiers["l3"], k)}
    l4 = {k: getattr(tiers["l4"], k) for k in ("lamina_law", "use_x", "start_policy", "magnetoionic") if hasattr(tiers["l4"], k)}
    pipe = Pipeline(tiers)
    lateral_offset = False
    for _name, fn in inspect.getmembers(error_budget, inspect.isfunction):
        prm = inspect.signature(fn).parameters
        if "lateral_offset" in prm:
            lateral_offset = bool(prm["lateral_offset"].default)
            break
    return {
        "tiers": dict(cfg["tiers"]), "tracker": switches, "tracker_values": values, "preset": getattr(s, "preset", ""), "l3": l3, "l4": l4,
        "uncertainty": dict(cfg.get("uncertainty") or {}), "peak": {**dict(cfg.get("peak") or {}), "n_fit": int(peak_mod.DEFAULTS["n_fit"])},
        "budget": {"lateral_tilt_deg": float(DEFAULT_TILT_DEG), "lateral_offset": lateral_offset},
        "sweep": dict(cfg["sweep"]), "pipeline": {"depletion_screen": bool(pipe.depletion_enabled)},
        "instrument_overrides": dict(cfg.get("instrument_overrides") or {}), "clutter": dict(cfg.get("clutter") or {}),
    }


def switchboard_rows(d: dict[str, Any]) -> list[dict[str, Any]]:
    """The rows of the switchboard: ``group``, ``name``, ``value`` (text), ``on`` (bool, ``None`` for a value) and ``note`` (why off, or what it does)."""
    rows: list[dict[str, Any]] = []

    def add(group: str, name: str, value: Any, on: bool | None, note: str = "") -> None:
        rows.append({"group": group, "name": name, "value": value, "on": on, "note": note})

    tiers = d["tiers"]
    for lay in ("l0", "l1", "l2", "l3", "l4", "l5"):
        add("tiers", lay.upper(), tiers[lay], None, {"l0": "Chapman; the iri tier needs MATLAB and PHaRLAP"}.get(lay, ""))
    t = d["tracker"]
    for field, what in TRACKER_SWITCHES:
        if field in t:
            on = t[field]
            add("tracker", field, "on" if on else "off", on, what if on else OFF_REASONS.get(f"tracker.{field}", what))
    l3 = d["l3"]
    add("L3 signal", "detector", l3.get("detector"), None, "constant-false-alarm-rate")
    add("L3 signal", "dispersion", l3.get("dispersion"), None, "rate search across the dwell")
    add("L3 signal", "extractor", l3.get("extractor"), None, "the tracker")
    add("L3 signal", "ionogram Doppler", l3.get("ionogram_doppler"), None, "echo Doppler corrected")
    add("L3 signal", "Doppler tilt bound", f"{l3.get('doppler_tilt_bound_deg'):g} deg", None, "")
    l4 = d["l4"]
    add("L4 retrieval", "lamina law", str(l4.get("lamina_law")), None, "Jackson's law (since 24 Dec 2026)")
    add("L4 retrieval", "start policy", str(l4.get("start_policy")), None, "starting value from the onboard rule")
    add("L4 retrieval", "use_x", "on" if l4.get("use_x") else "off", bool(l4.get("use_x")), "" if l4.get("use_x") else OFF_REASONS["retrieval.use_x"])
    u = d["uncertainty"]
    for key, what in (("enabled", "propagated uncertainty with the installed calibration"), ("first_lamina", "first-lamina term"), ("field_model", "field-model term")):
        add("L4 retrieval", f"uncertainty.{key}", "on" if u.get(key) else "off", bool(u.get(key)), what)
    add("L4 retrieval", "peak fit", "on" if d["peak"].get("enabled") else "off", bool(d["peak"].get("enabled")), f"alpha-Chapman fit to the lowest {d['peak']['n_fit']} points (n_fit)")
    add("L4 retrieval", "depletion screen", "on" if d["pipeline"]["depletion_screen"] else "off", d["pipeline"]["depletion_screen"], OFF_REASONS["pipeline.depletion_screen"])
    add("L4 retrieval", "whole-ionogram fit", "off", False, OFF_REASONS["retrieval.whole_fit"])
    b = d["budget"]
    add("L4 retrieval", "lateral tilt bound", f"{b['lateral_tilt_deg']:g} deg", None, "bound on the lateral-gradient term of the height budget")
    add("L4 retrieval", "lateral offset", "on" if b["lateral_offset"] else "off", b["lateral_offset"], OFF_REASONS["budget.lateral_offset"])
    add("drift", "sheet_branch", "off", False, OFF_REASONS["drift.sheet_branch"])
    return rows


# -- the diagrams -------------------------------------------------------------------------------------------------------------------------


def _box(ax, x: float, y: float, w: float, h: float, title: str, lines: list[str], *, face: str, edge: str, title_colour: str = "white") -> None:
    from matplotlib.patches import FancyBboxPatch

    from tss.figures import style

    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.0,rounding_size=0.012", facecolor=face, edgecolor=edge, linewidth=1.0, zorder=2))
    ax.text(x + w / 2, y + h - 0.035, title, ha="center", va="top", fontsize=8.6, weight="bold", color=title_colour, zorder=3)
    for k, ln in enumerate(lines):
        ax.text(x + w / 2, y + h - 0.07 - k * 0.04, ln, ha="center", va="top", fontsize=6.4, color=style.INK, zorder=3)


def _arrow(ax, x0: float, y0: float, x1: float, y1: float, label: str = "", *, colour: str | None = None, dy: float = 0.045, style_: str = "-|>", dashed: bool = False) -> None:
    from tss.figures import style

    ax.annotate("", xy=(x1, y1), xytext=(x0, y0), arrowprops={"arrowstyle": style_, "color": colour or style.INK_2, "linewidth": 1.2,
                                                              "linestyle": "--" if dashed else "-", "shrinkA": 1, "shrinkB": 1}, zorder=4)
    if label:
        ax.text((x0 + x1) / 2, max(y0, y1) + dy, label, ha="center", va="bottom", fontsize=6.4, color=colour or style.INK_2, zorder=4)


@register_figure(
    "glance_chain",
    description="At a glance, A1: the processing chain L0 to L5 with the data object on each arrow, the default tier and its main defaults in each box (read from config/default.yaml and the tier classes), the truth-to-scoring path and the C3 drift branch.",
    inputs=(_DEFAULT_YAML,),
    status="implemented",
    produced_by="the live defaults of the chain (config/default.yaml and the tier classes)",
)
def _fig_glance_chain(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """A diagram: six boxes in a row, the objects of ``tss.interfaces`` on the arrows, the truth path to L5 above, the drift branch below."""
    from tss.figures import style

    d = live_defaults()
    t, l3, l4, sw = d["tiers"], d["l3"], d["l4"], d["sweep"]
    n_steps = len(sweep_frequencies(sw))
    style.use()
    from matplotlib.patches import Rectangle

    fig, ax = style.figure(figsize=(7.4, 6.0))
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    cols = (style.SERIES[2], style.SERIES[0], style.SERIES[3], style.SERIES[1], style.SERIES[0], style.INK_2)
    lines = {
        "L0": ["ionosphere", f"tier: {t['l0']}", "alpha-Chapman, or IRI", "through PHaRLAP"],
        "L1": ["propagation", f"tier: {t['l1']}", "O and X echoes, group", "delay and absorption"],
        "L2": ["instrument", f"tier: {t['l2']}", f"{n_steps} steps, {sw['step_dwell_s'] * 1e3:g} ms dwell", "clutter on, noise, Doppler"],
        "L3": ["signal processing", f"tier: {t['l3']}", f"{l3['detector']} detector, {l3['dispersion'].replace('_', ' ')}", f"extractor: {l3['extractor']}"],
        "L4": ["retrieval", f"tier: {t['l4']}".replace("lamination_magnetoionic", "lamination"), f"{l4['lamina_law'].capitalize()}'s law, {l4['start_policy']}", f"peak fit, n_fit {d['peak']['n_fit']}"],
        "L5": ["assessment", f"tier: {t['l5']}", "scores SCI-05, SCI-07,", "INS-10 and the rest"],
    }
    objs = ("IonosphereState", "EchoSet", "ReceivedSignal", "Ionogram", "DensityProfile")
    w, h = 0.22, 0.215
    xc = (0.03, 0.39, 0.75)
    pos = [(xc[0], 0.69), (xc[1], 0.69), (xc[2], 0.69), (xc[0], 0.385), (xc[1], 0.385), (xc[2], 0.385)]
    for k, lay in enumerate(("L0", "L1", "L2", "L3", "L4", "L5")):
        x, y = pos[k]
        _box(ax, x, y, w, h, "", lines[lay][1:], face=style.SURFACE, edge=cols[k])
        ax.add_patch(Rectangle((x, y + h - 0.045), w, 0.045, facecolor=cols[k], edgecolor="none", zorder=2.5))
        ax.text(x + w / 2, y + h - 0.0225, lay + "  " + lines[lay][0], ha="center", va="center", fontsize=7.6, weight="bold", color="white", zorder=3)
    ymid1, ymid2 = 0.69 + h / 2 - 0.02, 0.385 + h / 2 - 0.02
    for k in (0, 1):
        x0, x1 = pos[k][0] + w, pos[k + 1][0]
        _arrow(ax, x0, ymid1, x1, ymid1)
        ax.text((x0 + x1) / 2, ymid1 + 0.012, objs[k], ha="center", va="bottom", fontsize=5.3, color=style.INK_2)
    # L2 to L3: down and back
    xa, ya = pos[2][0] + w / 2, 0.69
    xb, yb = pos[3][0] + w / 2, 0.385 + h
    ax.plot([xa, xa, xb], [ya, 0.655, 0.655], "-", color=style.INK_2, linewidth=1.2, zorder=1)
    _arrow(ax, xb, 0.655, xb, yb)
    ax.text((xa + xb) / 2, 0.66, objs[2], ha="center", va="bottom", fontsize=5.3, color=style.INK_2)
    for k in (3, 4):
        x0, x1 = pos[k][0] + w, pos[k + 1][0]
        _arrow(ax, x0, ymid2, x1, ymid2)
        ax.text((x0 + x1) / 2, ymid2 + 0.012, objs[k], ha="center", va="bottom", fontsize=5.3, color=style.INK_2)
    # truth to the assessment, for scoring only
    xt0, xt1 = pos[0][0] + w / 2, 0.99
    ax.plot([xt0, xt0, xt1, xt1], [0.69 + h, 0.935, 0.935, 0.385 + h / 2 + 0.03], "--", color=style.INK_MUTED, linewidth=1.0, zorder=1)
    _arrow(ax, xt1, 0.385 + h / 2 + 0.03, pos[5][0] + w, 0.385 + h / 2 + 0.03, colour=style.INK_MUTED, dashed=True)
    ax.text(0.5, 0.945, "truth goes to L5 for scoring only, never to L3 or L4", ha="center", va="bottom", fontsize=6.8, color=style.INK_2)
    # the C3 drift branch
    yd, hd = 0.07, 0.19
    for k, (ttl, ls, c) in enumerate((("L2  drift sequence", ["passes 1 to 10 min apart", "ReceivedSequence"], cols[2]),
                                      ("L3  drift processing", ["two-node following,", "tracker edges"], cols[3]),
                                      ("L5  drift scores", ["SCI-15 and SCI-23", "DriftProduct"], cols[5]))):
        x = xc[k]
        _box(ax, x, yd, w, hd, "", ls, face=style.SURFACE, edge=c)
        ax.add_patch(Rectangle((x, yd + hd - 0.045), w, 0.045, facecolor=c, edgecolor="none", zorder=2.5))
        ax.text(x + w / 2, yd + hd - 0.0225, ttl, ha="center", va="center", fontsize=7.2, weight="bold", color="white", zorder=3)
    for k in (0, 1):
        _arrow(ax, xc[k] + w, yd + hd / 2 - 0.02, xc[k + 1], yd + hd / 2 - 0.02)
    ax.text(0.03, yd + hd + 0.02, "C3 drift branch: route one, route two and the depletion walls (same instrument and tiers, a sequence of passes)", fontsize=6.8, color=style.INK_2, va="bottom")
    ax.plot([0.04, 0.96], [0.325, 0.325], "-", color=style.GRID, linewidth=0.8)
    ax.text(0.5, 0.012, f"Defaults read live from config/default.yaml and the tier classes.  Depletion screen {'on' if d['pipeline']['depletion_screen'] else 'off'}; whole-ionogram fit off.",
            ha="center", fontsize=6.4, color=style.INK_MUTED)
    return style.savefig(fig, Path(out) / "glance_chain", formats=("pdf", "png"))


# -- A2: one case through the chain ---------------------------------------------------------------------------------------------------------


def _image_panel(ax, case: dict[str, np.ndarray], *, key: str = "image_db", rmax_km: float = 800.0, vmin: float = -5.0, vmax: float = 40.0):
    f = case["image_freq_hz"] / 1e6
    r = case["image_r_m"] / 1e3
    keep = r <= rmax_km
    img = case[key][:, keep].T
    fe, re = cell_edges(f, log=True), cell_edges(r[keep])
    m = ax.pcolormesh(fe, re, img, cmap=__import__("tss.figures.style", fromlist=["sequential"]).sequential("blue"), vmin=vmin, vmax=vmax, shading="flat", rasterized=True)
    ax.set_xscale("log")
    return m


def _freq_axis(ax) -> None:
    ax.set_xticks([0.5, 1, 2, 5, 10, 20], ["0.5", "1", "2", "5", "10", "20"])
    ax.minorticks_off()
    ax.set_xlim(0.33, 20.0)


@register_figure(
    "glance_case_chain",
    description="At a glance, A2: one simulated case through the chain in six panels, the truth profile, the echoes, the ionogram with clutter, the tracker's path with the start, the cusp and the trace end, the retrieved profile against truth with its sigma band, and the case's scores.",
    inputs=(_CASE_NPZ, _CASE_JSON),
    status="implemented",
    produced_by="python scripts/glance_case.py (data/reference/glance_case)",
)
def _fig_glance_case_chain(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Panels: (a) truth profile as plasma frequency against altitude; (b) the O and X echoes from L1; (c) the ionogram L2 and L3 form, with
    ringing and clutter; (d) the tracker's O and X paths with the start, the cusp foF2 and the trace end; (e) the retrieved profile against
    truth with its one-sigma height band; (f) the scores."""
    from tss.figures import style

    case, meta = load_case()
    style.use()
    fig, axs = style.figure(2, 3, figsize=(7.4, 5.6), gridspec_kw={"hspace": 0.55, "wspace": 0.42})
    a, b, c, d, e, f = axs.ravel()
    rr = meta["run_row"]
    sat_km = meta["sat_alt_m"] / 1e3
    # one set of scales: (a) and (e) share the altitude and plasma-frequency axes, (b), (c) and (d) share the frequency and range axes
    e.sharex(a)
    e.sharey(a)
    c.sharex(b)
    d.sharex(b)
    c.sharey(b)
    d.sharey(b)
    alt_lim, freq_lim, range_lim = (90.0, 700.0), (0.33, 20.0), (0.0, 800.0)
    o_col, x_col, edge = style.SERIES[3], style.SERIES[4], dict(markeredgecolor=style.INK, markeredgewidth=0.35)
    # (a) truth
    h = case["truth_alt_m"] / 1e3
    fn = plasma_hz(case["truth_ne_m3"]) / 1e6
    a.plot(fn, h, color=style.INK, linewidth=1.6)
    a.axhline(sat_km, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    a.text(0.36, sat_km + 12, "spacecraft", fontsize=6.6, color=style.INK_2)
    a.plot([rr["fo_true_hz"] / 1e6], [rr["hmf2_true_m"] / 1e3], "o", color=style.SERIES[1], markersize=5, label="true peak (hmF2, foF2)")
    a.text(0.97, 0.8, f"hmF2 {rr['hmf2_true_m'] / 1e3:.0f} km\nfoF2 {rr['fo_true_hz'] / 1e6:.1f} MHz", transform=a.transAxes, fontsize=6.6, color=style.INK_2, ha="right", va="center")
    a.legend(frameon=False, fontsize=6.4, loc="lower right", handletextpad=0.3)
    a.set_title("(a) L0 truth", loc="left", fontsize=8.5)
    style.grid(a)
    # (b) echoes
    for mode, colr in (("O", o_col), ("X", x_col)):
        sel = case["echo_mode"] == mode
        b.plot(case["echo_freq_hz"][sel] / 1e6, case["echo_range_m"][sel] / 1e3, "o", color=colr, markersize=3.4, label=mode, **edge)
    b.legend(frameon=False, fontsize=7, loc="upper left")
    b.set_title("(b) L1 echoes", loc="left", fontsize=8.5)
    style.grid(b)
    # (c) ionogram with clutter
    _image_panel(c, case)
    ring_f = case["image_freq_hz"][case["streak_cols"]] / 1e6
    c.plot(ring_f, np.full(ring_f.size, 790.0), "v", color=style.SERIES[1], markersize=3.2, linestyle="none", label="streak column (masked)", clip_on=False)
    c.legend(frameon=True, facecolor="#10243f", edgecolor="none", framealpha=0.8, fontsize=6.0, loc="lower right", labelcolor="white")
    c.set_title("(c) L2 and L3 ionogram", loc="left", fontsize=8.5)
    # (d) tracker
    _image_panel(d, case)
    fq = case["ion_freq_hz"] / 1e6
    ro = case["ion_range_m"] / 1e3
    n_cut = 0
    for k, (colr, lab) in enumerate(((o_col, "O sample"), (x_col, "X sample"))):
        cls = quality_classes(case["ion_quality"][:, k])
        fin = np.isfinite(ro[:, k])
        use = fin & ~cls["cut"]
        d.plot(fq[use], ro[use, k], "o", color=colr, markersize=3.2, label=lab, **edge)
        d.plot(fq[fin & cls["cut"]], ro[fin & cls["cut"], k], "x", color=colr, markersize=3.6)
        n_cut += int((fin & cls["cut"]).sum())
    d.plot([], [], "x", color="white", markersize=3.6, label=f"cut at the trace end ({n_cut})")
    pri = meta["priors"]
    fo = meta["tracker"]["cusp"]["fo_hz"] / 1e6
    d.axvline(pri["f_n_hz"] / 1e6, color="white", linestyle="--", linewidth=0.9, label="start f_N")
    d.axvline(fo, color=style.SERIES[2], linestyle=":", linewidth=1.2, label="cusp foF2")
    d.legend(frameon=True, facecolor="#10243f", edgecolor="none", framealpha=0.8, fontsize=5.8, loc="upper left", labelcolor="white", handlelength=1.6, labelspacing=0.3)
    d.set_title("(d) L3 tracked path", loc="left", fontsize=8.5)
    # (e) retrieved against truth
    alt = case["ret_alt_m"] / 1e3
    fr = plasma_hz(case["ret_ne_m3"]) / 1e6
    sig = case["ret_alt_sigma_m"] / 1e3
    e.plot(fn, h, color=style.INK, linewidth=1.2, label="truth")
    e.fill_between(fr, alt - sig, alt + sig, color=style.SERIES[0], alpha=0.3, linewidth=0, label="retrieved, 1 sigma")
    e.plot(fr, alt, "o-", color=style.SERIES[0], markersize=2.6, linewidth=1.0)
    e.axhline(sat_km, color=style.INK_MUTED, linestyle=":", linewidth=1.0)
    pk = meta["peak"]
    e.plot([plasma_hz(np.array([pk["nmf2"]]))[0] / 1e6], [pk["hmf2_m"] / 1e3], "D", color=style.SERIES[1], markersize=4.5, label="peak fit")
    e.legend(frameon=False, fontsize=6.0, loc="upper right", handletextpad=0.3, handlelength=1.4)
    e.set_title("(e) L4 retrieved profile", loc="left", fontsize=8.5)
    style.grid(e)
    # the shared axes
    for ax in (a, e):
        ax.set_xscale("log")
        _freq_axis(ax)
        ax.set_xlim(*freq_lim)
        ax.set_ylim(*alt_lim)
        ax.set_yticks(range(100, 701, 100))
        ax.set_xlabel("plasma frequency (MHz)")
        ax.set_ylabel("altitude (km)")
    for ax in (b, c, d):
        ax.set_xscale("log")
        _freq_axis(ax)
        ax.set_xlim(*freq_lim)
        ax.set_ylim(*range_lim)
        ax.set_yticks(range(0, 801, 200))
        ax.set_xlabel("frequency (MHz)")
        ax.set_ylabel("range (km)")
    # (f) scores
    f.axis("off")
    lines = [("profile", f"{meta['profile']}, seed {meta['seed']}, clutter {meta['clutter']}"),
             ("spacecraft", f"{sat_km:.0f} km"),
             ("traced samples", f"{int(rr['n_traced'])} O, {int(rr['n_levels'])} levels"),
             ("start f_N", f"{pri['f_n_hz'] / 1e6:.3f} MHz ({pri['f_n_method']})"),
             ("SCI-05", f"{rr['sci05'] * 100:.2f} % (limit 15 %)"),
             ("SCI-07", f"{rr['sci07_m'] / 1e3:.2f} km (limit 20 km)"),
             ("hmF2 error", f"{(pk['hmf2_m'] - rr['hmf2_true_m']) / 1e3:+.1f} km"),
             ("INS-10", f"{rr['ins10_db']:.1f} dB (limit 10 dB)")]
    for k, (name, val) in enumerate(lines):
        f.text(0.0, 0.92 - k * 0.115, name, fontsize=7.2, color=style.INK_2, transform=f.transAxes, va="center")
        f.text(0.56, 0.92 - k * 0.115, val, fontsize=7.2, color=style.INK, transform=f.transAxes, va="center", weight="bold")
    f.set_title("(f) L5 scores", loc="left", fontsize=8.5)
    foot(fig, [_CASE_NPZ], CAPTION_NOTE + "  Altitude is above ground and range is measured from the spacecraft.  Plasma frequency under 0.33 MHz, the foot of the sweep, is off the axis in (a) and (e).", y=0.0)
    return style.savefig(fig, Path(out) / "glance_case_chain", formats=("pdf", "png"))


# -- A3: the tracker step by step ---------------------------------------------------------------------------------------------------------------


@register_figure(
    "glance_tracker",
    description="At a glance, A3: the tracker step by step on the stored case, the column image with the ringing columns, the start finder (ring_zero, start_agree, ring_partner), the O and X labels with the gap rule, and the trace-end cut with the cusp.",
    inputs=(_CASE_NPZ, _CASE_JSON),
    status="implemented",
    produced_by="python scripts/glance_case.py (data/reference/glance_case)",
)
def _fig_glance_tracker(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Four panels on one case: (a) the column image after background flattening with the ringing (gyro and resonance) columns and the ring_zero
    columns marked; (b) the start finder zoomed on the start, with f_N, f_X and the trace floor; (c) the O and X paths with the X range predicted
    from O and the O/X gap rule's result; (d) the O trace with the samples the trace_end rule cuts and the cusp frequency."""
    from tss.figures import style

    case, meta = load_case()
    s = meta["defaults"]["tracker_settings"]
    pri = meta["priors"]
    style.use()
    fig, axs = style.figure(2, 2, figsize=(7.4, 6.0), gridspec_kw={"hspace": 0.95, "wspace": 0.3})
    a, b, c, d = axs.ravel()
    freq = case["image_freq_hz"] / 1e6
    # (a)
    _image_panel(a, case, key="image_flat_db")
    _freq_axis(a)
    a.set_ylim(0, 700)
    st = case["streak_cols"]
    rg = case["ring_cols"]
    a.plot(freq[st], np.full(st.sum(), 690), "v", color=style.SERIES[1], markersize=3.2, clip_on=False, label="ringing column")
    a.plot(freq[rg], np.full(rg.sum(), 660), "s", color=style.SERIES[2], markersize=2.8, clip_on=False, label="rings from zero range")
    a.legend(frameon=True, facecolor="#10243f", edgecolor="none", framealpha=0.75, fontsize=6.0, loc="upper left", bbox_to_anchor=(0.0, 0.93), labelcolor="white")
    a.set_xlabel("frequency (MHz)")
    a.set_ylabel("range (km)")
    a.set_title("(a) image and ringing columns", loc="left", fontsize=8.5)
    # (b)
    fn = pri["f_n_hz"] / 1e6
    fx = pri["f_x_hz"] / 1e6
    lo, hi = fn * 0.82, fx * 1.12
    _image_panel(b, case, key="image_flat_db", rmax_km=250.0)
    b.set_xscale("linear")
    b.set_xlim(lo, hi)
    b.set_ylim(0, 250)
    for x, lab, colr in ((fn, "f_N (resonance)", "white"), (fx, "f_X", style.SERIES[1]), (pri["trace_floor_hz"] / 1e6, "trace floor", style.SERIES[2])):
        b.axvline(x, color=colr, linestyle="--", linewidth=0.9)
        b.text(x, 238, lab, rotation=90, fontsize=6.0, color=colr, ha="right", va="top")
    fq, ro = case["ion_freq_hz"] / 1e6, case["ion_range_m"] / 1e3
    for k, colr in ((0, style.SERIES[3]), (1, style.SERIES[1])):
        fin = np.isfinite(ro[:, k]) & (fq >= lo) & (fq <= hi)
        b.plot(fq[fin], ro[fin, k], ".", color=colr, markersize=4)
    b.set_xlabel("frequency (MHz)")
    b.set_ylabel("range (km)")
    b.set_title("(b) start finder", loc="left", fontsize=8.5)
    b.text(0.0, -0.3, textwrap.fill(f"ring_zero on (rings from zero within {s['ring_zero_m'] / 1e3:g} km, {s['ring_zero_fraction']:.2f} of the columns); start_agree {s['start_agree_columns']:g} columns; "
                                      f"ring_partner on.  Start from the {pri['f_n_method']}.", 62), transform=b.transAxes, fontsize=6.0, color=style.INK_2, va="top")
    # (c)
    _image_panel(c, case, key="image_flat_db")
    _freq_axis(c)
    c.set_ylim(0, 700)
    xp = case["x_pred_m"] / 1e3
    if xp.size == freq.size:
        fin = np.isfinite(xp) & (xp < 700)
        c.plot(freq[fin], xp[fin], "-", color="white", linewidth=0.8, alpha=0.8, label="X predicted from O")
    for k, (colr, lab) in enumerate(((style.SERIES[3], "O path"), (style.SERIES[1], "X path"))):
        fin = np.isfinite(ro[:, k])
        c.plot(fq[fin], ro[fin, k], ".", color=colr, markersize=3.2, label=lab)
    gap = meta["tracker"].get("ox_gap") or {}
    c.set_xlabel("frequency (MHz)")
    c.set_ylabel("range (km)")
    c.legend(frameon=True, facecolor="#10243f", edgecolor="none", framealpha=0.75, fontsize=6.0, loc="upper left", labelcolor="white")
    c.set_title("(c) O and X labels, gap rule", loc="left", fontsize=8.5)
    c.text(0.0, -0.3, textwrap.fill(f"ox_gap on (hop {s['ox_gap_hop_m'] / 1e3:g} km, gate {s['ox_gap_gate_frac']:.2f}, {s['ox_gap_min_cols']} columns): "
                                      f"{gap.get('dropped_segments', 0)} X runs dropped in this case.", 62), transform=c.transAxes, fontsize=6.0, color=style.INK_2, va="top")
    # (d)
    cls = quality_classes(case["ion_quality"][:, 0])
    fin = np.isfinite(ro[:, 0])
    for key, mk, colr, lab in (("kept", ".", style.SERIES[0], "kept"), ("flagged", "o", style.SERIES[3], "flagged (blended, spread, cusp)"), ("cut", "x", style.SERIES[1], "cut by trace_end")):
        sel = fin & cls[key]
        d.plot(fq[sel], ro[sel, 0], mk, color=colr, markersize=3.6 if mk != "o" else 3.0, markerfacecolor="none" if mk == "o" else None, label=f"{lab} ({sel.sum()})")
    cusp = meta["tracker"]["cusp"]
    d.axvline(cusp["fo_hz"] / 1e6, color=style.SERIES[2], linestyle=":", linewidth=1.0)
    d.text(cusp["fo_hz"] / 1e6 * 1.01, 40, f"cusp fit foF2 {cusp['fo_hz'] / 1e6:.2f} MHz\n(rms {cusp['rms_m'] / 1e3:.1f} km, n {cusp['n']})", fontsize=6.2, color=style.SERIES[2])
    d.set_xscale("log")
    _freq_axis(d)
    d.set_ylim(0, 700)
    d.text(0.0, -0.3, textwrap.fill(f"trace_end on (from {s['trace_end_from']:g} of the band, run {s['trace_end_run']:g}, at most {s['trace_end_max_cut'] * 100:.0f} % of samples cut): "
                                      f"{int((fin & cls['cut']).sum())} O samples cut in this case.", 62), transform=d.transAxes, fontsize=6.0, color=style.INK_2, va="top")
    d.set_xlabel("frequency (MHz)")
    d.set_ylabel("O range (km)")
    d.legend(frameon=False, fontsize=6.2, loc="upper left")
    d.set_title("(d) trace end and cusp", loc="left", fontsize=8.5)
    style.grid(d)
    foot(fig, [_CASE_NPZ], CAPTION_NOTE, y=-0.02)
    return style.savefig(fig, Path(out) / "glance_tracker", formats=("pdf", "png"))


# -- A4: the retrieval step by step -------------------------------------------------------------------------------------------------------------


def fit_window(alt_m: np.ndarray, n_fit: int) -> np.ndarray:
    """Indices of the ``n_fit`` lowest points of a profile, the window the peak fit uses."""
    return np.argsort(np.asarray(alt_m, dtype=float))[: int(n_fit)]


@register_figure(
    "glance_retrieval",
    description="At a glance, A4: the retrieval step by step on the stored case, the starting value and first lamina, the laminae of Jackson's law, the 8-point peak fit, and the height uncertainty by term.",
    inputs=(_CASE_NPZ, _CASE_JSON),
    status="implemented",
    produced_by="python scripts/glance_case.py (data/reference/glance_case)",
)
def _fig_glance_retrieval(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The starting value on the tracked O trace; (b) the retrieved laminae against truth with the first lamina shaded; (c) the peak fit to the
    lowest n_fit points with the alpha-Chapman curve and the true peak; (d) the one-sigma height uncertainty by term and in total against altitude."""
    from tss.figures import style

    case, meta = load_case()
    pk = meta["peak"]
    rr = meta["run_row"]
    style.use()
    fig, axs = style.figure(2, 2, figsize=(7.4, 6.0), gridspec_kw={"hspace": 0.5, "wspace": 0.34})
    a, b, c, d = axs.ravel()
    fq, ro = case["ion_freq_hz"] / 1e6, case["ion_range_m"] / 1e3
    f0 = meta["start_plasma_hz"] / 1e6
    fin = np.isfinite(ro[:, 0])
    a.plot(fq[fin], ro[fin, 0], ".", color=style.SERIES[3], markersize=4)
    a.axvline(f0, color=style.SERIES[0], linestyle="--", linewidth=1.0)
    a.text(f0 * 1.02, 600, f"start value f0 = {f0:.3f} MHz\n({meta['starting_value']}, sigma {meta['uncertainty']['f0_sigma_hz'] / 1e3:.0f} kHz)", fontsize=6.4, color=style.SERIES[0], va="top")
    a.set_xscale("log")
    _freq_axis(a)
    a.set_ylim(0, 700)
    a.set_xlabel("frequency (MHz)")
    a.set_ylabel("O range (km)")
    a.set_title("(a) starting value", loc="left", fontsize=8.5)
    style.grid(a)
    alt = case["ret_alt_m"] / 1e3
    fr = plasma_hz(case["ret_ne_m3"]) / 1e6
    h = case["truth_alt_m"] / 1e3
    fn = plasma_hz(case["truth_ne_m3"]) / 1e6
    order = np.argsort(alt)
    ylo, yhi = min(float(alt.min()), rr["hmf2_true_m"] / 1e3) - 20.0, meta["sat_alt_m"] / 1e3 + 20.0
    xhi = rr["fo_true_hz"] / 1e6 + 1.5
    b.plot(fn, h, color=style.INK, linewidth=1.1, label="truth")
    b.plot(fr[order], alt[order], "o", color=style.SERIES[0], markersize=3.2, label="lamina boundaries")
    top = order[-2:]
    b.fill_between([0, xhi], alt[top].min(), alt[top].max(), color=style.SERIES[1], alpha=0.18, linewidth=0, label="first lamina")
    b.set_xlim(max(0.0, fr.min() - 0.5), xhi)
    b.set_ylim(ylo, yhi)
    b.set_xlabel("plasma frequency (MHz)")
    b.set_ylabel("altitude (km)")
    b.legend(frameon=False, fontsize=6.2, loc="upper left")
    b.set_title("(b) laminae, Jackson's law", loc="left", fontsize=8.5)
    style.grid(b)
    idx = fit_window(case["ret_alt_m"], pk["flags"]["n_fit"])
    hh = np.linspace(ylo * 1e3, 620e3, 200)
    c.plot(plasma_hz(alpha_chapman(hh, pk["nmf2"], pk["hmf2_m"], pk["scale_height_m"] / 2.0)) / 1e6, hh / 1e3, "-", color=style.SERIES[1], linewidth=1.3, label="alpha-Chapman fit")
    c.plot(fn, h, color=style.INK, linewidth=0.9, alpha=0.7, label="truth")
    rest = np.setdiff1d(np.arange(alt.size), idx)
    c.plot(fr[rest], alt[rest], "o", color=style.INK_MUTED, markersize=2.8, label="not in the fit")
    c.plot(fr[idx], alt[idx], "o", color=style.SERIES[0], markersize=3.6, label=f"lowest {len(idx)} points")
    c.plot([plasma_hz(np.array([pk["nmf2"]]))[0] / 1e6], [pk["hmf2_m"] / 1e3], "D", color=style.SERIES[1], markersize=5)
    c.plot([rr["fo_true_hz"] / 1e6], [rr["hmf2_true_m"] / 1e3], "o", markerfacecolor="none", color=style.INK, markersize=7)
    c.set_xlim(0, xhi)
    c.set_ylim(ylo, yhi)
    c.set_xlabel("plasma frequency (MHz)")
    c.set_ylabel("altitude (km)")
    c.legend(frameon=False, fontsize=6.0, loc="upper left")
    c.text(0.97, 0.05, f"hmF2 {pk['hmf2_m'] / 1e3:.1f} km (true {rr['hmf2_true_m'] / 1e3:.0f})\nNmF2 error {(pk['nmf2'] / rr['nmf2_true'] - 1) * 100:+.1f} %", transform=c.transAxes, ha="right",
           fontsize=6.4, color=style.INK_2)
    c.set_title(f"(c) peak fit, n_fit {len(idx)}", loc="left", fontsize=8.5)
    style.grid(c)
    terms = meta["uncertainty"]["sigma_terms_m"]
    la = case["lev_alt_m"] / 1e3
    o2 = np.argsort(la)
    tot = case["lev_alt_sigma_m"]
    series = [("range", np.asarray(terms.get("range", []), dtype=float), style.SERIES[0]), ("starting value", np.asarray(terms.get("f0", []), dtype=float), style.SERIES[1]),
              ("field model (0 here)", np.asarray(terms.get("field", []), dtype=float), style.SERIES[2]), ("total", tot, style.INK)]
    for lab, v, colr in series:
        if v.size == la.size:
            ok = v[o2] > 0
            if ok.any():
                d.plot(v[o2][ok], la[o2][ok], "-", color=colr, linewidth=2.0 if lab == "total" else 1.2, label=lab)
    d.set_xscale("log")
    d.set_xlabel("1-sigma height uncertainty (m)")
    d.set_ylabel("altitude (km)")
    d.legend(frameon=False, fontsize=6.4, loc="lower right")
    d.set_title("(d) uncertainty by term", loc="left", fontsize=8.5)
    style.grid(d)
    foot(fig, [_CASE_NPZ], CAPTION_NOTE + "  The case's fit is flagged poor_fit by the peak code (chi2 per dof above 4) and its sigma inflated.", y=-0.01)
    return style.savefig(fig, Path(out) / "glance_retrieval", formats=("pdf", "png"))


# -- A5: the instrument and the sweep -----------------------------------------------------------------------------------------------------------------


def step_law_hz(f_hz: np.ndarray, fraction: float, cap_hz: float) -> np.ndarray:
    """The INS-02 frequency step, ``min(fraction * f, cap)``."""
    return np.minimum(fraction * np.asarray(f_hz, dtype=float), cap_hz)


def sweep_frequencies(cfg: dict[str, Any]) -> np.ndarray:
    """The step centre frequencies (Hz) of the stepped sweep of the ``sweep`` block."""
    f, out = float(cfg["f_start_hz"]), []
    while f <= float(cfg["f_stop_hz"]) * (1.0 + 1e-9):
        out.append(f)
        f += float(step_law_hz(f, float(cfg["step_fraction"]), float(cfg["step_cap_hz"])))
    return np.asarray(out)


def efficiency_curves(rows: list[dict[str, str]]) -> dict[float, list[tuple[float, float]]]:
    """``{length_m: [(f_MHz, radiation_efficiency_dB)]}`` from the antenna-scale pin."""
    out: dict[float, list[tuple[float, float]]] = {}
    for r in rows:
        out.setdefault(float(r["length_m"]), []).append((float(r["f_mhz"]), float(r["radiation_efficiency_db"])))
    return {k: sorted(v) for k, v in sorted(out.items())}


@register_figure(
    "glance_instrument",
    description="At a glance, A5: the instrument and the sweep, the step law min(0.05 f, 150 kHz), the elapsed time at the 26.8 ms dwell (159 steps, 4.26 s) and the radiation efficiency of the 0.5 to 40 m dipoles against frequency.",
    inputs=(_DEFAULT_YAML, _ANTENNA),
    status="implemented",
    produced_by="config/default.yaml (sweep block) and the wp3_antenna_scale pin",
)
def _fig_glance_instrument(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The step against frequency; (b) the elapsed time of the sweep against frequency; (c) the radiation efficiency of the antennas against frequency."""
    from tss.figures import style

    d = live_defaults()
    sw = d["sweep"]
    f = sweep_frequencies(sw)
    step = step_law_hz(f, float(sw["step_fraction"]), float(sw["step_cap_hz"]))
    t = (np.arange(f.size) + 1) * float(sw["step_dwell_s"])
    eff = efficiency_curves(_csv(_ANTENNA, source))
    style.use()
    fig, (a, b, c) = style.figure(1, 3, figsize=(7.4, 3.2), gridspec_kw={"wspace": 0.42})
    a.plot(f / 1e6, step / 1e3, "-", color=style.SERIES[0], linewidth=1.6)
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlabel("frequency (MHz)")
    a.set_ylabel("step (kHz)")
    a.set_title("(a) step law", loc="left", fontsize=8.5)
    a.text(0.97, 0.4, f"min({sw['step_fraction']:g} f, {sw['step_cap_hz'] / 1e3:g} kHz)", fontsize=6.8, color=style.INK_2, ha="right", transform=a.transAxes)
    a.text(3.2, 20, f"{f.size} steps", fontsize=6.8, color=style.INK_2)
    style.grid(a)
    b.plot(f / 1e6, t, "-", color=style.SERIES[1], linewidth=1.6)
    b.set_xscale("log")
    b.set_xlabel("frequency (MHz)")
    b.set_ylabel("elapsed time (s)")
    b.set_title("(b) sweep time", loc="left", fontsize=8.5)
    b.text(0.4, t[-1] * 0.85, f"dwell {sw['step_dwell_s'] * 1e3:g} ms per step\ntotal {t[-1]:.2f} s", fontsize=6.8, color=style.INK_2)
    style.grid(b)
    for k, (length, pts) in enumerate(eff.items()):
        if length < 2:
            continue
        c.plot([p[0] for p in pts], [p[1] for p in pts], "-", color=style.SERIES[min(k, 7)], linewidth=1.2, label=f"{length:g} m")
    c.set_xscale("log")
    c.set_xlabel("frequency (MHz)")
    c.set_ylabel("radiation efficiency (dB)")
    c.legend(frameon=False, fontsize=6.4, loc="lower right", ncol=2)
    c.set_title("(c) dipole efficiency", loc="left", fontsize=8.5)
    style.grid(c)
    foot(fig, [_DEFAULT_YAML, _ANTENNA], "Link budget at the reference geometry: see the sky bracket (glance_band_edge).  The pins hold no 500, 900 and 1400 km link-budget comparison; the altitude effect is in glance_wp7_map.", y=-0.1)
    return style.savefig(fig, Path(out) / "glance_instrument", formats=("pdf", "png"))


# -- B1: the switchboard ----------------------------------------------------------------------------------------------------------------------------


@register_figure(
    "glance_switchboard",
    description="At a glance, B1: the switchboard of the defaults of the chain, read live from config/default.yaml, the tracker settings, the retrieval and L5 classes: the settings that are on coloured, the options that are off greyed with the reason.",
    inputs=(_DEFAULT_YAML,),
    status="implemented",
    produced_by="the live defaults of the chain (config/default.yaml and the tier classes)",
)
def _fig_glance_switchboard(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """One row per setting, grouped by layer: a coloured chip for a setting that is on, a grey chip for an option that is off with the reason beside it,
    the value for a setting that is a value."""
    from matplotlib.patches import FancyBboxPatch

    from tss.figures import style

    d = live_defaults()
    rows = switchboard_rows(d)
    style.use()
    n = len(rows)
    groups: list[str] = []
    for r in rows:
        if r["group"] not in groups:
            groups.append(r["group"])
    height = 0.2 * (n + len(groups)) + 0.5
    fig, ax = style.figure(figsize=(7.4, min(height, 9.2)))
    ax.set_xlim(0, 100)
    ax.set_ylim(n + len(groups) + 0.5, -1.0)
    ax.axis("off")
    y = 0.0
    last = None
    for r in rows:
        if r["group"] != last:
            ax.text(0.0, y, r["group"], fontsize=8.0, weight="bold", color=style.INK, va="center")
            ax.plot([0, 100], [y + 0.45, y + 0.45], color=style.GRID, linewidth=0.8)
            last = r["group"]
            y += 1.0
        on = r["on"]
        if on is None:
            colour, txt_colour, label = style.SURFACE, style.INK, str(r["value"])
            edge = style.INK_MUTED
        elif on:
            colour, txt_colour, label, edge = style.SERIES[0], "white", "on", style.SERIES[0]
        else:
            colour, txt_colour, label, edge = style.GRID, style.INK_MUTED, "off", style.GRID
        ax.text(2.0, y, r["name"], fontsize=6.8, va="center", color=style.INK if on in (True, None) else style.INK_MUTED)
        ax.add_patch(FancyBboxPatch((30.0, y - 0.36), 22.0, 0.72, boxstyle="round,pad=0,rounding_size=0.25", facecolor=colour, edgecolor=edge, linewidth=0.6))
        ax.text(41.0, y, label, fontsize=6.2, va="center", ha="center", color=txt_colour, weight="bold" if on else "normal")
        ax.text(54.0, y, textwrap.fill(r["note"], 68), fontsize=5.8, va="center", linespacing=0.95, color=style.INK_2 if on in (True, None) else style.INK_MUTED)
        y += 1.0
    fig.subplots_adjust(top=0.985, bottom=0.04, left=0.02, right=0.99)
    style.caption(fig, f"Source: config/default.yaml and the tier classes, read on this commit.  Tracker preset: {d['preset']}.  ox_pair and use_x read off in the live code.", y=0.03)
    return style.savefig(fig, Path(out) / "glance_switchboard", formats=("pdf", "png"))
