"""Layer: support
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-01

The topside-to-bottomside link, drawn (31 December 2026).

Three figures from the two link studies, ``topside_bottomside_link`` (IRI-based, simulated truths) and ``topside_bottomside_link_isr`` (measured
incoherent-scatter profiles as truth):

* ``link_peak_share``: how much of a ground-to-ground HF path's error comes from the F2 peak, and which model parameters move which observable;
* ``link_update_dose``: what a peak update is worth as its own error grows, with the break-even against the reference model;
* ``link_isr_check``: the same question on measured ionospheres, and whether the bottomside thickness follows the topside thickness.

Every figure reads a stored result folder only; a reader is a small function over the study's JSON so a test can feed it a fixture.  The numbers
are the studies' numbers; a figure never recomputes one.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tss.figures.figures import read_table, register_figure

REF = "data/reference"
SIM_DIR = f"{REF}/topside_bottomside_link"
ISR_DIR = f"{REF}/topside_bottomside_link_isr"

#: observable key, short label, unit
OBSERVABLES = (
    ("muf_pct", "MUF", "%"),
    ("skip_km", "skip distance", "km"),
    ("reg_el_km", "registration, elevation", "km"),
    ("reg_delay_km", "registration, delay", "km"),
    ("plan_km", "pointing", "km"),
)
RANGES = ("1000", "2000", "3000")
DOSE_F = (0, 3, 10, 20)
DOSE_H = (0, 15, 40)
PERTURBATIONS = (
    ("fof2_p5pct", "foF2 +5 %"),
    ("hmf2_p20km", "hmF2 +20 km"),
    ("b0_p25pct", "B0 +25 %"),
    ("b1_p30pct", "B1 +30 %"),
    ("topside_iri2001", "topside option"),
    ("f1_none", "no F1 layer"),
)


def _json(folder: str | Path, name: str) -> dict[str, Any]:
    from tss.config import repo_root

    base = Path(folder)
    base = base if base.is_absolute() else repo_root() / base
    path = base / f"{name}.json"
    if not path.exists():
        raise FileNotFoundError(str(path))
    return json.loads(path.read_text(encoding="utf-8")).get("summary", {})


def peak_share(summary: dict[str, Any]) -> dict[str, dict[str, float]]:
    """``{range_km: {observable: share of the reference's squared error removed by a perfect peak}}``."""
    return {
        rng: {obs: float(v["removed_share_of_variance"]) for obs, v in per.items() if isinstance(v, dict)}
        for rng, per in summary["peak_removal"].items()
    }


def dose_grid(summary: dict[str, Any], obs: str, rng: str = "2000") -> dict[tuple[int, int], float]:
    """RMS of one observable for each update error ``(foF2 per cent, hmF2 km)``."""
    return {(f, h): float(summary["by_scenario"][f"upd_f{f}_h{h}"][rng][obs]["rms"]) for f in DOSE_F for h in DOSE_H}


def reference_rms(summary: dict[str, Any], obs: str, rng: str = "2000") -> float:
    return float(summary["by_scenario"]["reference"][rng][obs]["rms"])


def response_medians(summary: dict[str, Any], obs: str, rng: str = "2000") -> dict[str, float]:
    """Median absolute response of an observable to each one-at-a-time perturbation of the reference."""
    return {k: float(summary["sensitivity"][k][rng][obs]["median_abs"]) for k, _ in PERTURBATIONS}


def _style():
    from tss.figures import style

    style.use()
    import matplotlib as mpl

    mpl.rcParams.update({"font.size": 8.5, "axes.labelsize": 8.5, "axes.titlesize": 9, "xtick.labelsize": 8.5, "ytick.labelsize": 8.5,
                         "legend.fontsize": 8.5})
    return style


@register_figure(
    "link_peak_share",
    description="How much of a skywave path's error is the F2 peak: the share of the IRI reference's squared error that a perfect (foF2, hmF2) update removes, for MUF, skip distance, registration (with elevation and from delay) and pointing at three ranges, and the median response of each observable to a one-at-a-time change of foF2, hmF2, B0, B1, the topside option and the F1 layer.",
    inputs=(f"{SIM_DIR}/topside_bottomside_link.json",),
    status="implemented",
    produced_by="tss study topside_bottomside_link",
)
def _fig_link_peak_share(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The share removed by a perfect peak, grouped by observable with one bar per range.  (b) The median response to each perturbation of the
    reference at 2000 km, as a share of the response to the largest one for that observable, so that MUF (percent) and registration (km) share an axis."""
    s = _json(source or SIM_DIR, "topside_bottomside_link")
    style = _style()
    fig, (a, b) = style.figure(1, 2, figsize=(7.2, 3.4), gridspec_kw={"wspace": 0.38, "width_ratios": [1.0, 1.1]})
    share = peak_share(s)
    n_obs = len(OBSERVABLES)
    w = 0.26
    for k, rng in enumerate(RANGES):
        xs = [i + (k - 1) * w for i in range(n_obs)]
        a.bar(xs, [100 * share[rng][o] for o, _, _ in OBSERVABLES], w * 0.92, color=style.SERIES[k], label=f"{int(rng) / 1000:g} Mm", zorder=3)
    a.set_xticks(range(n_obs), ["MUF", "skip", "reg.\nelevation", "reg.\ndelay", "pointing"], fontsize=8)
    a.set_ylim(0, 128)
    a.set_yticks(range(0, 101, 20))
    a.set_ylabel("error removed (%)")
    a.set_title("(a) peak share", loc="left")
    a.legend(loc="upper center", ncol=3, handlelength=1.0, columnspacing=0.8, frameon=False)
    style.grid(a, "y")
    keys = [k for k, _ in PERTURBATIONS]
    obs_show = (("muf_pct", "MUF"), ("reg_el_km", "registration (elevation)"), ("skip_km", "skip distance"))
    h = 0.26
    for j, (obs, lab) in enumerate(obs_show):
        r = response_medians(s, obs)
        top = max(r.values()) or 1.0
        ys = [i + (j - 1) * h for i in range(len(keys))]
        b.barh(ys, [100 * r[k] / top for k in keys], h * 0.92, color=style.SERIES[j], label=lab, zorder=3)
    b.set_yticks(range(len(keys)), [lab for _, lab in PERTURBATIONS])
    b.invert_yaxis()
    b.set_xlabel("median response, share of the largest (%)")
    b.set_xlim(0, 105)
    b.set_title("(b) what moves what, 2 Mm", loc="left")
    b.legend(loc="lower right", handlelength=1.0, frameon=False)
    style.grid(b, "x")
    style.caption(fig, f"Simulated truths: {s.get('by_scenario', {}).get('reference', {}).get('2000', {}).get('muf_pct', {}).get('n', 0)} F-region cases at 2 Mm, six latitudes, four seasons, four local times, two solar levels.  "
                  "The topside option and the F1 layer change nothing below the peak.", y=-0.02)
    return style.savefig(fig, Path(out) / "link_peak_share", formats=("pdf", "png"))


@register_figure(
    "link_update_dose",
    description="What a peak update is worth: RMS MUF error and RMS registration error (with elevation) at 2 Mm for an update whose foF2 and hmF2 carry an error, with the IRI reference's own error as the break-even; cells worse than the reference are marked.",
    inputs=(f"{SIM_DIR}/topside_bottomside_link.json",),
    status="implemented",
    produced_by="tss study topside_bottomside_link",
)
def _fig_link_update_dose(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Two heat maps over the update's error (foF2 per cent by hmF2 km), the MUF RMS (percent) and the registration RMS (km) at 2 Mm.  A cell at or
    above the reference's RMS is outlined: the update would be no better than leaving the model alone."""
    s = _json(source or SIM_DIR, "topside_bottomside_link")
    style = _style()
    import numpy as np

    fig, axes = style.figure(1, 2, figsize=(7.2, 3.3), gridspec_kw={"wspace": 0.45})
    for ax, (obs, title, unit) in zip(axes, (("muf_pct", "(a) MUF error, RMS", "%"), ("reg_el_km", "(b) registration error, RMS", "km")), strict=True):
        g = dose_grid(s, obs)
        ref = reference_rms(s, obs)
        z = np.array([[g[(f, h)] for f in DOSE_F] for h in DOSE_H])
        im = ax.imshow(z, cmap=style.sequential("blue"), aspect="auto", origin="lower", vmin=0)
        ax.set_xticks(range(len(DOSE_F)), [f"{f}" for f in DOSE_F])
        ax.set_yticks(range(len(DOSE_H)), [f"{h}" for h in DOSE_H])
        ax.set_xlabel("update error in foF2 (%)")
        ax.set_ylabel("update error in hmF2 (km)")
        ax.set_title(f"{title} ({unit})", loc="left")
        ax.grid(False)
        for i, h in enumerate(DOSE_H):
            for j, f in enumerate(DOSE_F):
                v = g[(f, h)]
                bad = v >= ref
                ax.text(j, i, f"{v:.0f}" if obs != "muf_pct" else f"{v:.1f}", ha="center", va="center", fontsize=8.5,
                        color="white" if v > 0.55 * z.max() else style.INK, fontweight="bold" if bad else "normal")
                if bad:
                    ax.add_patch(__import__("matplotlib").patches.Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor=style.SERIES[1], linewidth=1.8))
        fig.colorbar(im, ax=ax, fraction=0.05, pad=0.03)
        ax.annotate(f"reference: {ref:.1f} {unit}" if obs == "muf_pct" else f"reference: {ref:.0f} {unit}", (0.0, 1.14), xycoords="axes fraction", fontsize=8.5,
                    color=style.SERIES[1])
    style.caption(fig, "Orange outline: no better than the IRI reference (bold figure).  Truths scatter 10 % in foF2 and 20 km in hmF2 about IRI, so the break-even "
                  "is an update error of about the reference's own.  Registration is the harder case: a peak error of 15 km still helps, 40 km does not.", y=-0.04)
    return style.savefig(fig, Path(out) / "link_update_dose", formats=("pdf", "png"))


@register_figure(
    "link_isr_check",
    description="The link on measured ionospheres: the IRI reference's foF2 and hmF2 error against incoherent-scatter radar, the RMS MUF and registration error of the reference, the radar's own peak, the TOPIST peak and the layered peak at 2 Mm over the ISIS-2 cases, and the radar-measured bottomside half thickness against the topside half thickness.",
    inputs=(f"{ISR_DIR}/topside_bottomside_link_isr.json", f"{ISR_DIR}/isr_shape_rows.csv"),
    status="implemented",
    produced_by="tss study topside_bottomside_link_isr",
)
def _fig_link_isr_check(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) IRI hmF2 against the radar's, by window.  (b) Bottomside against topside half thickness of the radar profiles, with IRI's.  (c) RMS MUF error
    of the four profiles at 2 Mm over the paired ISIS-2 cases.  (d) The same for registration with elevation."""
    from tss.config import repo_root

    base = Path(source or ISR_DIR)
    base = base if base.is_absolute() else repo_root() / base
    s = _json(base, "topside_bottomside_link_isr")
    rows = read_table(base / "isr_shape_rows.csv")
    style = _style()

    def num(r: dict[str, str], k: str) -> float:
        try:
            return float(r[k])
        except (KeyError, ValueError):
            return float("nan")

    fig, ((a, b), (c, d)) = style.figure(2, 2, figsize=(7.0, 6.0), gridspec_kw={"wspace": 0.34, "hspace": 0.7})
    rh = [num(r, "radar_hmf2_km") for r in rows]
    ih = [num(r, "iri_hmf2_km") for r in rows]
    a.plot([180, 450], [180, 450], color=style.INK_MUTED, linewidth=1.0, linestyle="--")
    a.plot(rh, ih, "o", color=style.SERIES[0], markersize=4.5)
    a.set_xlabel("radar hmF2 (km)")
    a.set_ylabel("IRI hmF2 (km)")
    a.set_title("(a) IRI hmF2 vs radar", loc="left")
    style.grid(a)
    bb = [(num(r, "radar_bot_half_km"), num(r, "radar_top_half_km")) for r in rows]
    bi = [(num(r, "iri_bot_half_km"), num(r, "iri_top_half_km")) for r in rows]
    b.plot([x for x, y in bi], [y for x, y in bi], "s", color=style.SERIES[1], markersize=4, label="IRI at the same points")
    b.plot([x for x, y in bb], [y for x, y in bb], "o", color=style.SERIES[0], markersize=4.5, label="radar")
    b.set_xlabel("bottomside half thickness (km)")
    b.set_ylabel("topside half thickness (km)")
    b.set_title("(b) shape of the layer", loc="left")
    b.legend(loc="lower left", ncol=2, handlelength=1.0, frameon=False, bbox_to_anchor=(0.0, -0.50), columnspacing=1.0)
    style.grid(b)
    pair = s.get("shape_correlation", {}).get("pairs", {}).get("bot_half_km vs top_half_km", {})
    if "radar" in pair:
        b.text(0.97, 0.03, f"radar r = {pair['radar']['pearson']:.2f} (n = {pair['radar']['n']})", transform=b.transAxes, fontsize=8.5, ha="right")
    pt = s["paired_topist"]
    names = (("reference", "IRI"), ("radar_peak", "radar peak"), ("topist", "TOPIST peak"), ("layered", "layered peak"))
    for ax, (obs, title, unit) in zip((c, d), (("muf_pct", "(c) MUF error, RMS", "%"), ("reg_el_km", "(d) registration error, RMS", "km")), strict=True):
        vals = [float(pt[k]["2000"][obs]["rms"]) for k, _ in names]
        ax.bar(range(4), vals, 0.6, color=[style.SERIES[4], style.SERIES[1], style.SERIES[2], style.SERIES[0]], zorder=3)
        ax.set_xticks(range(4), [lab for _, lab in names], rotation=18, ha="right")
        ax.set_ylabel(unit)
        ax.set_title(f"{title} ({unit}), 2 Mm", loc="left")
        for x, v in enumerate(vals):
            ax.text(x, v, f"{v:.0f}" if unit == "km" else f"{v:.1f}", ha="center", va="bottom", fontsize=8.5)
        ax.set_ylim(0, max(vals) * 1.15)
        style.grid(ax, "y")
    style.caption(fig, f"{s['n_windows']} radar windows (ISIS-1, ISIS-2 coincidences); {s['paired_cases_with_all_four']} ISIS-2 cases with all four profiles.  "
                  "Retrieved peaks are from the ISIS-2 ionograms, not a verification of SCI-01.  A perfect peak lowers MUF error but not registration: the measured bottomside thickness varies about twice as much as IRI's.", y=-0.03)
    return style.savefig(fig, Path(out) / "link_isr_check", formats=("pdf", "png"))


SIM_UPD_DIR = f"{REF}/topside_bottomside_link_sim"
TEC_DIR = f"{REF}/topside_bottomside_link_tec"
SIM_SCENARIOS = (("reference", "IRI reference"), ("sim_500:10", "500 km"), ("sim_500:10_sig20", "500 km, σ ≤ 20 km"), ("sim_700:10", "700 km"),
                 ("sim_700:10_sig20", "700 km, σ ≤ 20 km"))


def sim_rms(summary: dict[str, Any], scenario: str, obs: str, rng: str = "2000") -> float:
    return float(summary["by_scenario"][scenario][rng][obs]["rms"])


@register_figure(
    "link_sim_vs_isis",
    description="The F2-peak update with the peak errors of the simulated sounder (10 m antenna at 500 and 700 km, paired foF2 and hmF2 errors of the pinned sweep) and with the ISIS-2 retrievals: the paired errors, the RMS MUF and registration error at 2 Mm against the IRI reference, and the share of truths for which the update is better or worse than the reference.",
    inputs=(f"{SIM_UPD_DIR}/topside_bottomside_link_sim.json", f"{SIM_UPD_DIR}/sim_pairs.csv", f"{ISR_DIR}/topside_bottomside_link_isr.json"),
    status="implemented",
    produced_by="tss study topside_bottomside_link_sim and topside_bottomside_link_isr",
)
def _fig_link_sim_vs_isis(out: Path, *, source: str | Path | None = None, isr_source: str | Path | None = None) -> list[Path]:
    """(a) The paired peak errors drawn (simulated, 500 and 700 km).  (b, c) RMS MUF and registration error at 2 Mm: IRI reference, the simulated
    updates with and without a gate on the reported hmF2 sigma, and the ISIS-2 retrievals (different truths, so a separate group).  (d) Share of
    truths for which the simulated update's MUF error is smaller or larger than the reference's."""
    from tss.config import repo_root

    base = Path(source or SIM_UPD_DIR)
    base = base if base.is_absolute() else repo_root() / base
    s = _json(base, "topside_bottomside_link_sim")
    pairs = read_table(base / "sim_pairs.csv")
    isr = _json(isr_source or ISR_DIR, "topside_bottomside_link_isr")
    style = _style()
    fig, ((a, b), (c, d)) = style.figure(2, 2, figsize=(7.6, 6.6), gridspec_kw={"wspace": 0.34, "hspace": 0.75})
    for k, cfg in enumerate(("500:10", "700:10")):
        pts = [(float(r["dhmf2_km"]), float(r["dfof2_pct"])) for r in pairs if r["config"] == cfg and r["delivered"] == "True" and r["pair"] == "0"]
        a.plot([p[0] for p in pts], [p[1] for p in pts], "o", color=style.SERIES[k], markersize=3.2, alpha=0.7, label=f"{cfg.split(':')[0]} km")
    a.axhline(0, color=style.INK_MUTED, linewidth=0.8)
    a.axvline(0, color=style.INK_MUTED, linewidth=0.8)
    a.set_xlabel("hmF2 error (km)")
    a.set_ylabel("foF2 error (%)")
    a.set_title("(a) simulated sounder's peak errors", loc="left", fontsize=8.5)
    a.legend(loc="lower left", handlelength=1.0, frameon=False)
    style.grid(a)

    def bars(ax, obs: str, title: str, unit: str) -> None:
        vals = [sim_rms(s, k, obs) for k, _ in SIM_SCENARIOS]
        cols = [style.SERIES[4], style.SERIES[0], style.SERIES[0], style.SERIES[1], style.SERIES[1]]
        xs = list(range(len(vals)))
        bs = ax.bar(xs, vals, 0.7, color=cols, zorder=3)
        bs[2].set_alpha(0.55)
        bs[4].set_alpha(0.55)
        for x, v in zip(xs, vals, strict=True):
            ax.text(x, v, f"{v:.1f}" if unit == "%" else f"{v:.0f}", ha="center", va="bottom", fontsize=8)
        n = len(xs)
        pt = isr["paired_topist"]
        iv = [float(pt[k]["2000"][obs]["rms"]) for k in ("reference", "topist", "layered")]
        x2 = [n + 0.8, n + 1.8, n + 2.8]
        ax.bar(x2, iv, 0.7, color=[style.SERIES[4], style.SERIES[2], style.SERIES[5]], zorder=3, hatch="//", edgecolor="white")
        for x, v in zip(x2, iv, strict=True):
            ax.text(x, v, f"{v:.1f}" if unit == "%" else f"{v:.0f}", ha="center", va="bottom", fontsize=8)
        ax.set_xticks([*xs, *x2], ["IRI", "500", "500\nσ≤20", "700", "700\nσ≤20", "IRI", "TOP-\nIST", "lay-\nered"], fontsize=7.5)
        ax.text(2, -0.2, "simulated sounder (km)", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=7.5, color=style.INK_MUTED)
        ax.text(n + 1.8, -0.2, "ISIS-2 (radar truth)", transform=ax.get_xaxis_transform(), ha="center", va="top", fontsize=7.5, color=style.INK_MUTED)
        ax.set_ylabel(unit)
        ax.set_title(title, loc="left", fontsize=8.5)
        ax.set_ylim(0, max([*vals, *iv]) * 1.18)
        style.grid(ax, "y")

    bars(b, "muf_pct", "(b) MUF error, RMS, 2 Mm", "%")
    bars(c, "reg_el_km", "(c) registration error, RMS, 2 Mm", "km")
    better = s["better_than_reference"]
    keys = [k for k, _ in SIM_SCENARIOS if k != "reference"]
    xs = range(len(keys))
    bt = [100 * better[k]["2000"]["muf_pct"]["better"] for k in keys]
    wr = [100 * better[k]["2000"]["muf_pct"]["worse"] for k in keys]
    d.bar(xs, bt, 0.7, color=style.SERIES[2], label="better", zorder=3)
    d.bar(xs, wr, 0.7, bottom=bt, color=style.SERIES[7], label="worse", zorder=3)
    d.set_xticks(list(xs), ["500 km", "500,\nσ≤20", "700 km", "700,\nσ≤20"], fontsize=8)
    d.set_ylabel("share of truths (%)")
    d.set_ylim(0, 118)
    d.set_title("(d) MUF error against the reference", loc="left", fontsize=8.5)
    d.legend(loc="upper right", ncol=2, handlelength=1.0, frameon=False)
    style.grid(d, "y")
    style.caption(fig, "Solid: simulated truths (1536 IRI-based cases, 3 peak-error pairs each) with the peak errors of the simulated sounder; where a gate "
                  "fails the reference is kept.  Hatched: 22 ISIS-2 cases against radar truth.  σ ≤ 20: update used only when the "
                  "reported hmF2 sigma is at most 20 km.", y=-0.04)
    return style.savefig(fig, Path(out) / "link_sim_vs_isis", formats=("pdf", "png"))


@register_figure(
    "link_tec_route",
    description="The TEC route: the foF2 inferred from a total electron content with the reference model's slab thickness and with a measured topside shape, against the error of the measured topside scale, and the MUF and registration error left at 2 Mm.",
    inputs=(f"{TEC_DIR}/topside_bottomside_link_tec.json",),
    status="implemented",
    produced_by="tss study topside_bottomside_link_tec",
)
def _fig_link_tec_route(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) RMS foF2 error against the error of the measured topside scale for a perfect and a 10 per cent TEC, with the model-only scheme as the
    break-even.  (b, c) RMS MUF and registration error at 2 Mm with a 10 per cent TEC error: the IRI reference, the model-only TEC scheme and the
    measured-topside scheme at three scale errors (with the sounder's hmF2) and at a perfect scale with the reference's hmF2."""
    s = _json(source or TEC_DIR, "topside_bottomside_link_tec")
    style = _style()
    fig, (a, b, c) = style.figure(1, 3, figsize=(7.6, 4.0), gridspec_kw={"wspace": 0.42})
    sw = s["scale_sweep"]
    for k, ts in enumerate(sw):
        xs = [100 * float(x) for x in sw[ts]]
        a.plot(xs, [v["all"]["rms"] for v in sw[ts].values()], "-o", color=style.SERIES[k], markersize=3.5, label=f"TEC error {100 * float(ts):.0f} %")
    model = s["peak_errors"]["tec_model|tec0.1"]["dfof2_pct"]["rms"]
    a.axhline(model, color=style.INK, linestyle="--", linewidth=1.0)
    a.text(1, model * 1.04, "model slab thickness", fontsize=8, va="bottom")
    a.set_xlabel("error of measured topside scale (%)")
    a.set_ylabel("foF2 error, rms (%)")
    a.set_title("(a) peak from TEC", loc="left", fontsize=8.5)
    a.legend(loc="lower right", handlelength=1.2, frameon=False, fontsize=8)
    style.grid(a)
    order = (("reference", "IRI"), ("tec_model|tec0.1", "TEC, model slab"), ("tec_topside_hmref|tec0.1|scale0", "TEC + shape, IRI hmF2"),
             ("tec_topside|tec0.1|scale0", "TEC + shape, 0 % error"), ("tec_topside|tec0.1|scale0.05", "TEC + shape, 5 %"), ("tec_topside|tec0.1|scale0.1", "TEC + shape, 10 %"))
    cols = [style.SERIES[4], style.SERIES[1], style.SERIES[3], style.SERIES[0], style.SERIES[0], style.SERIES[0]]
    for ax, obs, title, unit in ((b, "muf_pct", "(b) MUF error, 2 Mm", "%"), (c, "reg_el_km", "(c) registration, 2 Mm", "km")):
        vals = [float(s["by_scenario"][k]["2000"][obs]["rms"]) for k, _ in order]
        bs = ax.bar(range(len(vals)), vals, 0.7, color=cols, zorder=3)
        bs[4].set_alpha(0.7)
        bs[5].set_alpha(0.5)
        for x, v in enumerate(vals):
            ax.text(x, v, f"{v:.1f}" if unit == "%" else f"{v:.0f}", ha="center", va="bottom", fontsize=7.5)
        ax.set_xticks(range(len(vals)), [lab for _, lab in order], fontsize=7.5, rotation=40, ha="right", rotation_mode="anchor")
        ax.set_ylabel(f"rms ({unit})")
        ax.set_title(title, loc="left", fontsize=8.5)
        ax.set_ylim(0, max(vals) * 1.18)
        style.grid(ax, "y")
    style.caption(fig, "Simulated truths: 768 (192 bases, four draws), with one of three IRI topside options each.  TEC to 2000 km; (b) and (c) use a 10 % TEC error.  "
                  "The measured topside is the truth's shape scaled by the stated error; its hmF2 error is 10 km where the scale is not perfect.", y=-0.12)
    return style.savefig(fig, Path(out) / "link_tec_route", formats=("pdf", "png"))
