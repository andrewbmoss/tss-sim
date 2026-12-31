"""Layer: support
WP: WP8
Claims: C1, C2, C3, C4, C5
Status: partial
Requirements: -

The named figure registry.

Every figure in the dissertation is produced by ``tss figure <name>`` from a
stored result, which is the reproducibility promise of Section 4.2 made
operational.  A figure function loads a result file, draws, and writes; it
never computes a result.  If a figure needs a number the stored result does not
carry, the fix is to put the number in the result, not to recompute it here,
because a number recomputed at plotting time is not the number that was scored.

Declared but not written
------------------------
Most of the dissertation's figures are registered here with a description, an
input path and ``status="declared"``.  They are declared rather than omitted so
that the figure inventory is a list in the code rather than a list in someone's
head, and so that ``tss figure <name>`` on an unwritten figure says which study
has to run first instead of "unknown figure".

Asking for a declared figure returns exit status 2 and prints what is missing.
Asking for an implemented figure whose input is not on disk returns 3 and names
the file and the study that writes it.  Neither draws anything, which is the
point: a figure drawn from data that is not there would be a figure of nothing.

The implemented figures read files this package writes itself, so their data
shape is fixed by the code that writes them (:mod:`tss.verify.report`,
:mod:`tss.l5_assessment.report`, ``scripts/wp5_route_one_tables.py``) rather
than guessed at.  The rest wait on the studies that produce their inputs.
"""

from __future__ import annotations

import csv
import json
import math
import re
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

__all__ = [
    "Figure",
    "FIGURES",
    "register_figure",
    "available_figures",
    "default_figure_dir",
    "results_dir",
    "read_table",
    "m3_points",
]


@dataclass(frozen=True)
class Figure:
    """One named figure: what it shows, what it reads, and whether it exists."""

    name: str
    description: str
    inputs: tuple[str, ...]
    status: str                       # "implemented" or "declared"
    produced_by: str = ""             # which study or command writes the input
    draw: Callable[..., list[Path]] | None = None

    def as_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "inputs": list(self.inputs),
            "status": self.status,
            "produced_by": self.produced_by,
        }


FIGURES: dict[str, Figure] = {}


def results_dir() -> Path:
    """``results/`` under the repository root."""
    from tss.config import repo_root

    return repo_root() / "results"


def default_figure_dir() -> Path:
    """``results/figures/``, the path ``config/default.yaml`` names."""
    return results_dir() / "figures"


def register_figure(
    name: str,
    *,
    description: str,
    inputs: tuple[str, ...] = (),
    status: str = "declared",
    produced_by: str = "",
) -> Callable[[Callable[..., list[Path]]], Callable[..., list[Path]]]:
    """Register a figure.  Used as a decorator for the implemented ones."""

    def _decorate(fn: Callable[..., list[Path]]) -> Callable[..., list[Path]]:
        if name in FIGURES:
            raise ValueError(f"figure {name!r} is already registered")
        FIGURES[name] = Figure(
            name=name,
            description=description,
            inputs=inputs,
            status=status,
            produced_by=produced_by,
            draw=fn,
        )
        return fn

    return _decorate


def _declare(name: str, description: str, inputs: tuple[str, ...], produced_by: str) -> None:
    """Register a figure that is described but not yet written."""
    if name in FIGURES:
        raise ValueError(f"figure {name!r} is already registered")
    FIGURES[name] = Figure(
        name=name,
        description=description,
        inputs=inputs,
        status="declared",
        produced_by=produced_by,
        draw=None,
    )


def available_figures() -> dict[str, dict[str, Any]]:
    """Every registered figure, for ``tss figure list`` and for tests."""
    return {name: fig.as_dict() for name, fig in sorted(FIGURES.items())}


# ---------------------------------------------------------------------------
# Implemented figures
# ---------------------------------------------------------------------------


@register_figure(
    "verification_summary",
    description=(
        "Verdict counts per verification level, showing how much of the suite "
        "actually ran.  The not-run bar is the point of the figure."
    ),
    inputs=("results/verification/verification.json",),
    status="implemented",
    produced_by="tss verify --level all --write",
)
def _fig_verification_summary(out: Path) -> list[Path]:
    """Stacked bars of verification verdicts by level.

    The figure is drawn so that ``not_run`` and ``skipped`` are visually
    dominant when they dominate the counts, because a verification report whose
    checks mostly did not run should not be able to look like a clean sweep.
    """
    import numpy as np

    from tss.figures import style

    payload = _load_json(results_dir() / "verification" / "verification.json")
    levels = list(payload["levels"])
    verdict_order = ("pass", "partial", "fail", "skipped", "not_run")

    counts = {
        verdict: np.array(
            [
                sum(1 for r in payload["levels"][lev] if r["verdict"] == verdict)
                for lev in levels
            ],
            dtype=float,
        )
        for verdict in verdict_order
    }

    style.use()
    fig, ax = style.figure(figsize=(7.0, 3.6))
    bottom = np.zeros(len(levels))
    for verdict in verdict_order:
        values = counts[verdict]
        if not values.any():
            continue
        ax.bar(
            levels,
            values,
            bottom=bottom,
            label=verdict.replace("_", " "),
            color=style.VERDICT_COLOURS.get(verdict, style.INK_MUTED),
            width=0.62,
            zorder=3,
        )
        bottom += values

    ax.set_ylabel("checks")
    ax.set_title("Verification coverage by level")
    ax.legend(ncol=len(verdict_order), loc="upper right")
    style.grid(ax, axis="y")

    ran = payload["summary"]["pass"] + payload["summary"]["fail"] + payload["summary"]["partial"]
    style.caption(
        fig,
        f"{ran} of {payload['total_checks']} registered checks ran.  "
        f"Requirement set {payload['requirements_revision']}.  "
        "A check reported not run has no implementation to test; a skipped one "
        "has no MATLAB, PHaRLAP or cached data on this machine.",
    )
    return style.savefig(fig, Path(out) / "verification_summary")


@register_figure(
    "requirements_scorecard",
    description=(
        "Per-requirement verdict for one configuration, with the achieved value "
        "against threshold and goal.  Unevaluated requirements are shown, not "
        "dropped."
    ),
    inputs=("results/assessments/<configuration>.json",),
    status="implemented",
    produced_by="tss run <campaign>, via tss.l5_assessment.report.write_report",
)
def _fig_requirements_scorecard(out: Path, *, configuration: str | None = None) -> list[Path]:
    """Horizontal verdict bar per requirement for one assessment.

    Every requirement in the set appears, in ID order, including the ones that
    were not evaluated.  ``docs/architecture.md`` accepts the extra verbosity
    for the reason this figure makes visual: a scorecard that showed only what
    was scored would read as a clean sweep.
    """
    from tss.figures import style

    directory = results_dir() / "assessments"
    if configuration:
        path = directory / f"{configuration}.json"
    else:
        candidates = sorted(directory.glob("*.json")) if directory.exists() else []
        if not candidates:
            raise FileNotFoundError(
                f"no assessment JSON under {directory}; run a campaign first"
            )
        path = candidates[0]
    payload = _load_json(path)

    records = payload["requirements"]
    ids = sorted(records)
    verdicts = [str(records[rid].get("verdict", "not_evaluated")) for rid in ids]
    colours = [style.VERDICT_COLOURS.get(v, style.INK_MUTED) for v in verdicts]

    style.use()
    height = max(3.0, 0.28 * len(ids) + 1.4)
    fig, ax = style.figure(figsize=(7.4, height))
    positions = range(len(ids))
    ax.barh(list(positions), [1.0] * len(ids), color=colours, height=0.62, zorder=3)
    ax.set_yticks(list(positions))
    ax.set_yticklabels(ids)
    ax.set_ylim(len(ids) - 0.5, -0.5)
    ax.set_xticks([])
    ax.set_xlim(0.0, 1.0)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_visible(False)

    for y, rid in enumerate(ids):
        record = records[rid]
        achieved = record.get("achieved")
        label = record.get("verdict", "not_evaluated")
        if achieved is not None:
            label = f"{label}  ({_short(achieved)} {record.get('unit', '')})".strip()
        ax.text(0.02, y, label, va="center", ha="left", fontsize=9, color=style.SURFACE)

    summary = payload["summary"]
    ax.set_title(f"Requirements: {payload['configuration']}")
    style.caption(
        fig,
        f"{summary['goal']} goal, {summary['threshold']} threshold, "
        f"{summary['fail']} fail, {summary['not_evaluated']} not evaluated.  "
        "Not evaluated means the metric was not computed by this run, not that "
        "the requirement was met.  Source: " + str(path.name),
    )
    return style.savefig(fig, Path(out) / f"requirements_{payload['configuration']}")


# -- route one at signal level (WP5, M3) ---------------------------------------

#: The tables of ``scripts/wp5_route_one_tables.py`` for the study with the
#: following gate (``wp5_route_one``).
_ROUTE_ONE_TABLES = "data/reference/wp5_route_one_follow/analysis"
#: Estimators in fixed colour slots, so that a colour means the same in both figures.
_ESTIMATORS = (("pinned", 0, "o"), ("joint", 1, "s"), ("joint_fading", 2, "D"))
#: Drawing size, in, of the figures that fill a page of the Technical Volume.
#: Trimmed, they come out close to its 6.0 in text width, so the lettering on
#: the page is the size set here, and short enough to share it with a caption.
_PAGE_FIGSIZE = (6.65, 7.0)
#: Points of ``c3_m3`` need this many formed echoes.
_M3_MIN_FORMED = 20


def read_table(path: str | Path) -> list[dict[str, str]]:
    """The rows of a CSV table; ``FileNotFoundError`` naming it when absent."""
    if not Path(path).exists():
        raise FileNotFoundError(str(path))
    with open(path, newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _route_one_table(name: str, source: str | Path | None) -> list[dict[str, str]]:
    from tss.config import repo_root

    return read_table(repo_root() / _ROUTE_ONE_TABLES / name if source is None else source)


def m3_points(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """The rows of ``m3.csv`` that ``c3_m3`` plots: not 0 dB, at least 20 formed echoes."""
    return [r for r in rows
            if r["level_db"] != "0.0"
            and float(r["formed_pct"]) * float(r["echoes"]) / 100.0 >= _M3_MIN_FORMED - 1e-6]


@register_figure(
    "c3_m3",
    description=(
        "Route one at signal level against the M3 exit: RMS drift error over the "
        "Cramer-Rao bound against SNR per sweep, by fading and by estimator."
    ),
    inputs=(f"{_ROUTE_ONE_TABLES}/m3.csv",),
    status="implemented",
    produced_by="scripts/wp5_route_one_tables.py on the wp5_route_one study",
)
def _fig_c3_m3(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """RMS drift error over the matching Cramer-Rao bound against SNR per sweep.

    (a), above: ``joint_fading``, one colour per fading case: solid over every formed
    echo, dashed without the errors beyond three bounds.  (b) The three
    estimators without fading (solid) and at ``tau_c`` = 0.5 s (dashed), on a
    logarithmic axis.  At the link-budget SNR, which is not joined to the lines,
    a filled marker stands for the solid line and an open one for the dashed.
    The line at 1.2 is the M3 exit.  The bound is the
    Rayleigh-fading one under fading.  The link-budget SNR is plotted apart, at
    the right.  The 0 dB level and any point formed from fewer than 20 echoes
    are left out.  Source: ``m3.csv``; nothing is computed here beyond that
    selection.
    """
    from tss.figures import style

    points = m3_points(_route_one_table("m3.csv", source))
    style.use()
    fig, (left, right) = style.figure(2, 1, figsize=_PAGE_FIGSIZE)
    from matplotlib.lines import Line2D

    snr = ("5.0", "10.0", "15.0", "20.0")
    link_x = 26.0

    def draw(ax: Any, rows: list[dict[str, str]], column: str, colour: str, line: str, marker: str) -> None:
        at = {r["level_db"]: float(r[column]) for r in rows}
        xs = [float(s) for s in snr if s in at]
        if xs:
            ax.plot(xs, [at[s] for s in snr if s in at], linestyle=line, color=colour, marker=marker, zorder=3)
        if "link" in at:
            filled = colour if line == "-" else style.SURFACE
            ax.plot([link_x], [at["link"]], linestyle="none", marker=marker, color=colour,
                    markerfacecolor=filled, zorder=3)

    fading = (("none", "no fading", 3), ("0.1", r"$\tau_c$ = 0.1 s", 4), ("0.5", r"$\tau_c$ = 0.5 s", 6),
              ("1.0", r"$\tau_c$ = 1 s", 7))
    for tau, _, slot in fading:
        rows = [r for r in points if r["estimator"] == "joint_fading" and r["tau_c_s"] == tau]
        draw(left, rows, "rms_over_bound", style.SERIES[slot], "-", "o")
        draw(left, rows, "rms_over_bound_inliers", style.SERIES[slot], "--", "o")
    for est, slot, marker in _ESTIMATORS:
        for tau, line in (("none", "-"), ("0.5", "--")):
            rows = [r for r in points if r["estimator"] == est and r["tau_c_s"] == tau]
            draw(right, rows, "rms_over_bound", style.SERIES[slot], line, marker)
    right.set_yscale("log")
    right.set_yticks([1, 2, 5, 10])
    right.set_yticklabels(["1", "2", "5", "10"])

    for ax, title in ((left, "(a) joint_fading"), (right, "(b) estimators")):
        ax.axhline(1.2, color=style.INK, linewidth=1.0, zorder=2)
        ax.axhline(1.0, color=style.INK_MUTED, linewidth=0.7, linestyle=":", zorder=2)
        ax.axvline(23.0, color=style.GRID, linewidth=1.0, zorder=1)
        ax.set_xticks([5, 10, 15, 20, link_x])
        ax.set_xticklabels(["5", "10", "15", "20", "link\nbudget"])
        ax.set_xlim(3.5, 28.0)
        ax.set_xlabel("SNR per sweep (dB)")
        ax.set_title(title)
        style.grid(ax, axis="y")

    handles = [Line2D([], [], color=style.SERIES[slot], marker="o", label=label) for _, label, slot in fading]
    solid = {"color": style.INK_2, "linestyle": "-", "marker": "o"}
    dashed = {"color": style.INK_2, "linestyle": "--", "marker": "o", "markerfacecolor": style.SURFACE}
    handles += [Line2D([], [], label="every echo", **solid),
                Line2D([], [], label="without outliers", **dashed),
                Line2D([], [], color=style.INK, linewidth=1.0, label="M3 exit, 1.2")]
    left.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.31), ncol=3)
    handles = [Line2D([], [], color=style.SERIES[slot], marker=marker, label=est)
               for est, slot, marker in _ESTIMATORS]
    handles += [Line2D([], [], label="no fading", **solid),
                Line2D([], [], label=r"$\tau_c$ = 0.5 s", **dashed)]
    right.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.31), ncol=3)
    for ax in (left, right):
        ax.set_ylabel("RMS error / bound")
    fig.subplots_adjust(hspace=0.8)
    return style.savefig(fig, Path(out) / "c3_m3", formats=("pdf", "png"))


#: Halo cases of ``c3_halo`` in plotting order: ``(halo, halo_ratio, label)``.
_HALO_CASES = (("none", "nan", "none"), ("K10", "2.0", "K = 10\n2 lengths"), ("K10", "4.0", "K = 10\n4 lengths"),
               ("K3", "2.0", "K = 3\n2 lengths"), ("K3", "4.0", "K = 3\n4 lengths"),
               ("K0", "2.0", "K = 0, no facet\n2 lengths"))


@register_figure(
    "c3_halo",
    description=(
        "Route one with a diffuse halo around the facet: median drift error and "
        "the share of draws forming a drift, by halo strength and length."
    ),
    inputs=(f"{_ROUTE_ONE_TABLES}/halo.csv",),
    status="implemented",
    produced_by="scripts/wp5_route_one_tables.py on the wp5_route_one study",
)
def _fig_c3_halo(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Drift error and availability against the halo around the facet.

    (a) Median absolute drift error over the draws that formed one, for the three
    estimators, at 10 dB (filled) and 20 dB (open) per sweep; the dotted line is
    the true drift, 25 m/s.  (b) The share of the draws that formed a drift, the
    same for all three estimators.  ``K`` is the facet's power over the halo's at
    overflight, and the lengths are the halo's in facet lengths; ``K = 0`` is the
    halo with no facet.  Source: ``halo.csv``.
    """
    from tss.figures import style

    rows = _route_one_table("halo.csv", source)
    at = {(r["level_db"], r["halo"], r["halo_ratio"], r["estimator"]): r for r in rows}
    style.use()
    fig, (top, bottom) = style.figure(2, 1, figsize=(7.4, 6.0), sharex=True,
                                      gridspec_kw={"height_ratios": [2.2, 1.0]})
    from matplotlib.lines import Line2D

    xs = range(len(_HALO_CASES))
    for k, (est, slot, marker) in enumerate(_ESTIMATORS):
        for level, filled in (("10.0", True), ("20.0", False)):
            got = [(x + 0.18 * (k - 1), at.get((level, halo, ratio, est)))
                   for x, (halo, ratio, _) in zip(xs, _HALO_CASES, strict=True)]
            got = [(x, float(r["median_abs_err_mps"])) for x, r in got if r is not None]
            top.plot([x for x, _ in got], [v for _, v in got], linestyle="none", marker=marker, markersize=7,
                     color=style.SERIES[slot], markerfacecolor=style.SERIES[slot] if filled else style.SURFACE,
                     markeredgewidth=1.5, zorder=3)
    top.axhline(25.0, color=style.INK_MUTED, linewidth=0.9, linestyle=":", zorder=2)
    top.set_yscale("log")
    top.set_ylabel("median |drift error| (m/s)")
    top.set_title("(a) drift error")
    handles = [Line2D([], [], color=style.SERIES[slot], marker=marker, linestyle="none", label=est)
               for est, slot, marker in _ESTIMATORS]
    handles += [Line2D([], [], color=style.INK_2, marker="o", linestyle="none", label="10 dB"),
                Line2D([], [], color=style.INK_2, marker="o", linestyle="none", markerfacecolor=style.SURFACE,
                       label="20 dB"),
                Line2D([], [], color=style.INK_MUTED, linestyle=":", label="true drift, 25 m/s")]
    top.legend(handles=handles, loc="lower right", ncol=2)

    for level, slot, line, filled in (("10.0", 6, "-", True), ("20.0", 6, "--", False)):
        got = [(x, at.get((level, halo, ratio, "pinned")))
               for x, (halo, ratio, _) in zip(xs, _HALO_CASES, strict=True)]
        got = [(x, 100.0 * float(r["formed"]) / float(r["n"])) for x, r in got if r is not None]
        bottom.plot([x for x, _ in got], [v for _, v in got], linestyle=line, marker="o", color=style.SERIES[slot],
                    markerfacecolor=style.SERIES[slot] if filled else style.SURFACE,
                    label=f"{float(level):g} dB", zorder=3)
    bottom.set_ylim(0.0, 108.0)
    bottom.set_ylabel("draws forming\na drift (%)")
    bottom.set_title("(b) availability")
    bottom.legend(loc="lower right", ncol=2)
    bottom.set_xticks(list(xs))
    bottom.set_xticklabels([label for _, _, label in _HALO_CASES])
    bottom.set_xlim(-0.5, len(_HALO_CASES) - 0.5)
    for ax in (top, bottom):
        style.grid(ax, axis="y")
    return style.savefig(fig, Path(out) / "c3_halo", formats=("pdf", "png"))


# -- the rough-patch flag (WP5 P4 B1) ---------------------------------------------------------

_HALO_FADING_TABLE = "data/reference/wp5_halo_fading/flag_table.csv"
#: Cases of ``c3_roughpatch`` in plotting order: ``(halo, label)``.
_ROUGH_CASES = (("none", "true\nreflector"), ("K10", "K = 10"), ("K3", "K = 3"), ("K0", "K = 0"),
                ("K10f", "K = 10\nfollows"), ("K3f", "K = 3\nfollows"), ("K0f", "K = 0\nfollows"))


def rough_rows(rows: list[dict[str, str]]) -> dict[tuple[str, str, str], dict[str, str]]:
    """Held-out rows of ``flag_table.csv`` by (halo, fading time, level)."""
    return {(r["halo"], r["tau_c_s"], r["level_db"]): r for r in rows if r["set"] == "held_out"}


@register_figure(
    "c3_roughpatch",
    description=(
        "The ROUGH_PATCH_SUSPECT flag on held-out seeds: the share of formed drifts flagged for a true reflector and "
        "for each halo case, and the share of drifts that are wrong and not flagged."
    ),
    inputs=(_HALO_FADING_TABLE,),
    status="implemented",
    produced_by="tss study wp5_halo_fading",
)
def _fig_c3_roughpatch(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Share of the drifts formed that carry the flag; (b) the share that are more than 50 m/s wrong and carry
    no flag.  Markers: SNR per sweep 10 dB and the link budget's, without fading and at 0.5 s.  The first case is the
    true reflector, where (a) is the false-flag rate; the K = 0 cases have no facet to fade.  Source:
    ``flag_table.csv``, held-out seeds."""
    from matplotlib.lines import Line2D

    from tss.config import repo_root
    from tss.figures import style

    rows = rough_rows(read_table(repo_root() / _HALO_FADING_TABLE if source is None else source))
    style.use()
    fig, axes = style.figure(2, 1, figsize=(7.4, 6.0), sharex=True)
    combos = (("none", "10.0", 0, "o", True), ("none", "link", 0, "o", False), ("0.5", "10.0", 2, "s", True),
              ("0.5", "link", 2, "s", False))
    xs = range(len(_ROUGH_CASES))
    for ax, column, title in ((axes[0], "flag_share", "(a) drifts flagged"),
                              (axes[1], "wrong_unflagged_share", "(b) wrong (> 50 m/s) and not flagged")):
        for k, (tau, level, slot, marker, filled) in enumerate(combos):
            pts = []
            for x, (halo, _) in zip(xs, _ROUGH_CASES, strict=True):
                r = rows.get((halo, tau, level))
                if r is None and halo in ("K0", "K0f"):  # no facet to fade
                    r = rows.get((halo, "none", level)) if tau == "none" else None
                if r is not None and r[column] not in ("", "nan") and float(r["formed"]) >= 5:
                    pts.append((x + 0.14 * (k - 1.5), 100.0 * float(r[column])))
            ax.plot([p[0] for p in pts], [p[1] for p in pts], linestyle="none", marker=marker, markersize=7,
                    color=style.SERIES[slot], markerfacecolor=style.SERIES[slot] if filled else style.SURFACE,
                    markeredgewidth=1.5, zorder=3)
        ax.set_ylim(-3.0, 103.0)
        ax.set_ylabel("share of drifts formed (%)")
        ax.set_title(title)
        style.grid(ax, axis="y")
    axes[1].legend(handles=[
        Line2D([], [], color=style.SERIES[0], marker="o", linestyle="none", label="no fading, 10 dB"),
        Line2D([], [], color=style.SERIES[0], marker="o", linestyle="none", markerfacecolor=style.SURFACE,
               label="no fading, link SNR"),
        Line2D([], [], color=style.SERIES[2], marker="s", linestyle="none", label="0.5 s, 10 dB"),
        Line2D([], [], color=style.SERIES[2], marker="s", linestyle="none", markerfacecolor=style.SURFACE,
               label="0.5 s, link SNR")], loc="upper right", ncol=2)
    axes[1].set_xticks(list(xs))
    axes[1].set_xticklabels([label for _, label in _ROUGH_CASES])
    axes[1].set_xlim(-0.5, len(_ROUGH_CASES) - 0.5)
    return style.savefig(fig, Path(out) / "c3_roughpatch", formats=("pdf", "png"))


# -- route one's drift budget (WP5, M3) ----------------------------------------

#: The reference run of ``route_one`` with the shared-reference oscillator term.
_BUDGET_TABLE = "data/reference/route_one_credit/route_one_budget.csv"
#: Budget terms of ``c3_budget``: ``(column, label, colour slot or None for grey, marker)``.
#: The independent-reference oscillator term and total are grey, the shared-reference ones blue.
_BUDGET_TERMS = (
    ("overflight_mps", "overflight", 1, "o"),
    ("doppler_mps", "Doppler", 2, "s"),
    ("oscillator_mps", "oscillator, independent reference", None, "D"),
    ("oscillator_shared_mps", "oscillator, shared reference", 0, "D"),
    ("ephemeris_mps", "ephemeris", 6, "^"),
    ("range_scale_mps", "range scale", 3, "v"),
)


def budget_rows(rows: list[dict[str, str]], faded: bool) -> list[dict[str, str]]:
    """The rows of ``route_one_budget.csv`` with or without fading, by frequency and group range."""
    chosen = [r for r in rows if bool(float(r["fading"])) is faded]
    return sorted(chosen, key=lambda r: (float(r["f_mhz"]), float(r["p_group_km"])))


@register_figure(
    "c3_budget",
    description=(
        "Route one's drift budget at its six (frequency, group range) cases: the total "
        "with an independent and a shared reference for the oscillator, and every term."
    ),
    inputs=(_BUDGET_TABLE,),
    status="implemented",
    produced_by="tss study route_one",
)
def _fig_c3_budget(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Route one's drift budget with a shared and with an independent reference.

    (a) without fading and (b) with fading at ``tau_c`` = 0.5 s: the total with
    an independent reference for the oscillator (no cancellation) beside the
    total with a shared one.  (c) the terms, on a logarithmic axis; the
    overflight term is filled without fading and open with it, and the other
    terms do not depend on fading.  A total is the root sum square of
    overflight, Doppler, one oscillator term, ephemeris and range scale, so it
    is not the sum of the markers.  Source: ``route_one_budget.csv``; nothing is
    computed here.
    """
    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _BUDGET_TABLE if source is None else source)
    style.use()
    fig, (clear_ax, faded_ax, terms_ax) = style.figure(3, 1, figsize=_PAGE_FIGSIZE, sharex=True,
                                                       gridspec_kw={"height_ratios": [1.0, 1.0, 1.5]})
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch

    totals = (("total_mps", "independent reference", style.INK_MUTED, -0.2),
              ("total_shared_mps", "shared reference", style.SERIES[0], 0.2))
    highest = max(float(r["total_mps"]) for r in rows)
    panels = ((clear_ax, False, "(a) total, no fading"), (faded_ax, True, r"(b) total, $\tau_c$ = 0.5 s"))
    for ax, faded, title in panels:
        chosen = budget_rows(rows, faded)
        for column, _, colour, shift in totals:
            values = [float(r[column]) for r in chosen]
            xs = [i + shift for i in range(len(chosen))]
            ax.bar(xs, values, width=0.38, color=colour, zorder=3)
            for x, v in zip(xs, values, strict=True):
                ax.text(x, v + 0.015 * highest, f"{v:.1f}", ha="center", va="bottom", fontsize=8.5,
                        color=style.INK_2, zorder=4)
        ax.set_title(title)
        ax.set_ylim(0.0, 1.18 * highest)
        ax.set_ylabel("total (m/s)")
        style.grid(ax, axis="y")
    handles = [Patch(color=colour, label=label) for _, label, colour, _ in totals]
    clear_ax.legend(handles=handles, loc="upper right", ncol=2)

    clear = budget_rows(rows, False)
    faded_rows = budget_rows(rows, True)
    for j, (column, _, slot, marker) in enumerate(_BUDGET_TERMS):
        colour = style.INK_MUTED if slot is None else style.SERIES[slot]
        xs = [i + 0.13 * (j - 2.5) for i in range(len(clear))]
        terms_ax.plot(xs, [float(r[column]) for r in clear], linestyle="none", marker=marker, markersize=6,
                      color=colour, zorder=3)
        if column == "overflight_mps":
            terms_ax.plot(xs, [float(r[column]) for r in faded_rows], linestyle="none", marker=marker, markersize=6,
                          color=colour, markerfacecolor=style.SURFACE, markeredgewidth=1.4, zorder=3)
    terms_ax.set_title("(c) terms")
    terms_ax.set_yscale("log")
    terms_ax.set_yticks([0.03, 0.1, 0.3, 1, 3, 10, 30])
    terms_ax.set_yticklabels(["0.03", "0.1", "0.3", "1", "3", "10", "30"])
    terms_ax.set_ylabel("term (m/s)")
    terms_ax.set_xticks(range(len(clear)))
    terms_ax.set_xticklabels([f"{float(r['f_mhz']):g} MHz\n{float(r['p_group_km']):g} km" for r in clear])
    terms_ax.set_xlim(-0.55, len(clear) - 0.45)
    style.grid(terms_ax, axis="y")
    for i in range(1, len(clear)):
        terms_ax.axvline(i - 0.5, color=style.GRID, linewidth=0.8, zorder=1)

    def mark(label: str, slot: int | None, marker: str, filled: bool = True) -> Line2D:
        colour = style.INK_MUTED if slot is None else style.SERIES[slot]
        return Line2D([], [], linestyle="none", marker=marker, markersize=6, label=label, color=colour,
                      markerfacecolor=colour if filled else style.SURFACE)

    handles = [mark("overflight, no fading", 1, "o"), mark(r"overflight, $\tau_c$ = 0.5 s", 1, "o", False)]
    handles += [mark(label, slot, marker) for column, label, slot, marker in _BUDGET_TERMS
                if column != "overflight_mps"]
    terms_ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.46, -0.2), ncol=2)
    fig.subplots_adjust(hspace=0.34)
    return style.savefig(fig, Path(out) / "c3_budget", formats=("pdf", "png"))


# -- route one at several frequencies (WP5, M3) --------------------------------

#: The reference run of ``route_one_multifreq``.
_MULTIFREQ_TABLE = "data/reference/route_one_multifreq/route_one_multifreq.csv"
#: Where the SCI-15 lines are labelled, in per cent enhancement: between the points
#: at 20 and 40, where both labels are clear of the curves.
_MULTIFREQ_LABEL_AT = 29.0
#: The case the Technical Volume tabulates: this many frequencies.
_MULTIFREQ_N = 3


def multifreq_rows(rows: list[dict[str, str]], f_nf_mhz: float) -> list[dict[str, str]]:
    """The three-frequency rows of one facet plasma frequency, by enhancement."""
    chosen = [r for r in rows
              if int(float(r["n_freq"])) == _MULTIFREQ_N and float(r["f_nf_mhz"]) == float(f_nf_mhz)]
    return sorted(chosen, key=lambda r: float(r["enhancement"]))


@register_figure(
    "c3_multifreq",
    description=(
        "Route one on one facet at three frequencies: drift error against the facet's density "
        "enhancement, without fading and with fading, beside the SCI-15 accuracy."
    ),
    inputs=(_MULTIFREQ_TABLE,),
    status="implemented",
    produced_by="tss study route_one_multifreq",
)
def _fig_c3_multifreq(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Drift error of the several-frequency lever against density enhancement.

    Three frequencies across the facet's reflection band.  Colour gives the
    fading case, as in ``c3_m3``; a solid line is a facet where the background
    plasma frequency is the lower of the two in the table, a dashed one the
    higher.  The horizontal lines are the SCI-15 accuracy, 50 m/s at goal and
    100 m/s at threshold.  Source: ``route_one_multifreq.csv``; nothing is
    computed here.
    """
    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _MULTIFREQ_TABLE if source is None else source)
    style.use()
    fig, ax = style.figure(figsize=(7.4, 4.4))
    from matplotlib.lines import Line2D

    facets = sorted({float(r["f_nf_mhz"]) for r in rows})
    cases = (("none", "no fading", 3), ("fading", r"fading, $\tau_c$ = 0.5 s", 6))
    ticks: list[float] = []
    for case, _, slot in cases:
        for k, (f_nf, line) in enumerate(zip(facets, ("-", "--"), strict=False)):
            chosen = multifreq_rows(rows, f_nf)
            ticks = [100.0 * float(r["enhancement"]) for r in chosen]
            colour = style.SERIES[slot]
            ax.plot(ticks, [float(r[f"drift_err_{case}_mps"]) for r in chosen], linestyle=line, marker="o",
                    color=colour, markerfacecolor=colour if k == 0 else style.SURFACE, zorder=3)
    for limit, name in ((50.0, "SCI-15 goal"), (100.0, "SCI-15 threshold")):
        ax.axhline(limit, color=style.INK_MUTED, linewidth=0.9, linestyle=":", zorder=2)
        ax.text(_MULTIFREQ_LABEL_AT, limit + 2.0, name, ha="center", va="bottom", fontsize=8.5,
                color=style.INK_2)
    ax.set_xticks(ticks)
    ax.set_xticklabels([f"{t:g}" for t in ticks])
    ax.set_ylim(0.0, None)
    ax.set_xlabel("density enhancement of the facet (%)")
    ax.set_ylabel("drift error, three frequencies (m/s)")
    style.grid(ax, axis="y")
    handles = [Line2D([], [], color=style.SERIES[slot], marker="o", label=label) for _, label, slot in cases]
    handles += [Line2D([], [], color=style.INK_2, linestyle=line, marker="o", label=rf"$f_{{Nf}}$ = {f:g} MHz",
                       markerfacecolor=style.INK_2 if k == 0 else style.SURFACE)
                for k, (f, line) in enumerate(zip(facets, ("-", "--"), strict=False))]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=4)
    return style.savefig(fig, Path(out) / "c3_multifreq", formats=("pdf", "png"))


def _load_json(path: Path) -> dict[str, Any]:
    if not Path(path).exists():
        raise FileNotFoundError(str(path))
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _short(value: Any) -> str:
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, float):
        if value == 0.0:
            return "0"
        return f"{value:.3e}" if abs(value) >= 1.0e5 or abs(value) < 1.0e-2 else f"{value:.4g}"
    return str(value)


# ---------------------------------------------------------------------------
# Declared, not yet written
# ---------------------------------------------------------------------------
#
# Each row names the study that has to run before the figure can be drawn.  The
# inventory is here rather than in a document so that `tss figure <name>` can
# answer the question directly.

_declare(
    "band_edge_coverage",
    "Profile coverage against lower band edge over the mission envelope, with "
    "the 95 and 99 per cent points that INS-01's threshold and goal come from.",
    ("results/min_frequency/*.json",),
    "tss study min_frequency",
)
_declare(
    "link_budget_snr",
    "SNR per range cell against sounding frequency for each configuration, "
    "against the INS-10 threshold and goal.  The figure C1 rests on.",
    ("results/link_budget/*.json",),
    "tss study link_budget",
)
_declare(
    "sky_noise_reference",
    "External noise density against frequency, showing where the Franklin and "
    "MacLean measurement ends at about 0.6 MHz and the extrapolation begins.",
    ("results/sky_noise/*.json",),
    "tss study sky_noise",
)
_declare(
    "antenna_scale",
    "Radiation efficiency and achieved SNR against deployed antenna length, "
    "which is the axis the 6U volume constraint binds on.",
    ("results/antenna_scale/*.json",),
    "tss study antenna_scale",
)
_declare(
    "isis1_validation",
    "Retrieved profiles against the hand-scaled ISIS-1 archive, with the "
    "fractional density difference distribution.  The V4 evidence for C1.",
    ("results/isis_validation/*.json",),
    "tss study isis_validation",
)
_declare(
    "baseline_ionogram",
    "A simulated ionogram from the baseline chain, with the extracted trace "
    "overlaid on the range-frequency power surface.",
    ("results/<campaign>/ionogram.npz",),
    "tss run baseline, once the pipeline stores intermediates",
)
# -- the field-aligned branch (WP5 P4 B3) -----------------------------------------------------

_SHEET_DIR = "data/reference/wp5_rebaseline_sheet_constants"


@register_figure(
    "c3_sheet_branch",
    description=(
        "The field-aligned branch of the drift tier: the error of assuming the rotation about B is zero against "
        "heading, closed form and signal level, and the branch's availability and error against SNR and fading."
    ),
    inputs=(f"{_SHEET_DIR}/wp5_sheet_rows.csv.gz", f"{_SHEET_DIR}/analysis/availability.csv"),
    status="implemented",
    produced_by="tss study wp5_sheet",
)
def _fig_c3_sheet_branch(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Magnitude of the drift error with the rotation ``phi`` about B taken as zero, against the track's heading
    from the magnetic meridian, at a dip of 10 degrees: lines are the closed form for ``phi`` of 2, 5, 10 and 30
    degrees, points the branch in the forward model; the dotted lines are the SCI-15 goal and threshold.  (b) The
    share of sequences in which the branch accepted the echo, with ``phi`` given, against the SNR per sweep, without
    fading and at 0.5 s (nine sheets at a dip of 10 degrees, 16 draws each; the dashed line is the wider band of
    slopes).  Source: ``wp5_sheet_rows.csv.gz`` and ``analysis/availability.csv`` in ``source`` (a folder) or
    the reference run."""
    import gzip

    import numpy as np

    from tss.config import repo_root
    from tss.figures import style
    from tss.l3_signal.novel.sheet_branch import phi_error_mps

    folder = repo_root() / _SHEET_DIR if source is None else Path(source)
    with gzip.open(folder / "wp5_sheet_rows.csv.gz", "rt", newline="", encoding="utf-8") as fh:
        grid = [r for r in csv.DictReader(fh) if r["block"] == "grid" and r["treatment"] == "assume"
                and r["dip_deg"] == "10.0" and r["accepted"] == "True"]
    avail = read_table(folder / "analysis" / "availability.csv")
    style.use()
    fig, (left, right) = style.figure(1, 2, figsize=(7.4, 3.6))
    heads = np.linspace(0.0, 45.0, 181)
    for k, phi in enumerate((2.0, 5.0, 10.0, 30.0)):
        left.semilogy(heads, [max(abs(phi_error_mps(10.0, float(h), phi)), 1e-2) for h in heads],
                      color=style.SERIES[k], linewidth=1.2, zorder=2)
        pts = [(float(r["heading_deg"]), abs(float(r["err_mps"]))) for r in grid if float(r["phi_deg"]) == phi]
        left.plot([p[0] for p in pts], [max(p[1], 1e-2) for p in pts], linestyle="none", marker="o", markersize=5,
                  color=style.SERIES[k], label=f"phi = {phi:g} deg", zorder=3)
    for limit in (50.0, 100.0):
        left.axhline(limit, color=style.INK_MUTED, linewidth=0.9, linestyle=":", zorder=1)
    left.set_xlabel("heading from the magnetic meridian (deg)")
    left.set_ylabel("|drift error|, phi assumed 0 (m/s)")
    left.set_title("(a) the rotation about B")
    left.set_ylim(0.05, 600.0)
    left.legend(loc="lower right")
    style.grid(left)

    order = ["link", "10.0", "15.0", "20.0"]
    for k, tau in enumerate(("none", "0.5")):
        got = {r["level_db"]: r for r in avail if r["treatment"] == "given" and r["tau_c_s"] == tau}
        xs = [i for i, lv in enumerate(order) if lv in got]
        right.plot(xs, [100.0 * float(got[order[i]]["accepted"]) / float(got[order[i]]["sequences"]) for i in xs],
                   marker="o", color=style.SERIES[2 * k], label="no fading" if tau == "none" else "0.5 s")
        right.plot(xs, [100.0 * float(got[order[i]]["accepted_wide"]) / float(got[order[i]]["sequences"]) for i in xs],
                   linestyle="--", linewidth=1.0, color=style.SERIES[2 * k])
    right.set_xticks(range(len(order)))
    right.set_xticklabels(["link" + chr(10) + "(0 dB)", "10 dB", "15 dB", "20 dB"])
    right.set_ylim(-3.0, 103.0)
    right.set_ylabel("sequences accepted (%)")
    right.set_title("(b) availability, phi given")
    right.legend(loc="upper left")
    style.grid(right, axis="y")
    return style.savefig(fig, Path(out) / "c3_sheet_branch", formats=("pdf", "png"))

# -- the several-frequency lever through the forward model (WP5 P4 B2) ----------------------------

_MULTIFREQ_FACTORS = "data/reference/wp5_multifreq/analysis/lever_factors.csv"


def multifreq_points(rows: list[dict[str, str]], estimator: str = "joint_fading") -> list[dict[str, str]]:
    """The rows of ``lever_factors.csv`` that ``c3_multifreq_signal`` plots: one estimator, the link SNR."""
    return [r for r in rows if r["estimator"] == estimator and r["level_db"] == "link"]


@register_figure(
    "c3_multifreq_signal",
    description=(
        "Route one at three frequencies through the forward model: the scatter of the fitted drift against the "
        "facet's density enhancement at the link SNR, without fading and with fading shared by the bands, against "
        "the lever's prediction from the error of one band."
    ),
    inputs=(_MULTIFREQ_FACTORS,),
    status="implemented",
    produced_by="scripts/wp5_multifreq_tables.py on the wp5_multifreq study",
)
def _fig_c3_multifreq_signal(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Standard deviation of the drift fitted across three bands, ``joint_fading``, the 1 degree facet at the link
    SNR, against the facet's density enhancement.  Solid markers: no fading.  Open markers: fading at 0.5 s shared by
    the three bands (sets with all three bands formed, at least 10).  Dashed: the lever's prediction for equal
    independent errors, the factor of the bands simulated times the scatter of one band.  Facets where the
    background plasma frequency is 2.5 and 4 MHz.  Source: ``lever_factors.csv``."""
    from matplotlib.lines import Line2D

    from tss.config import repo_root
    from tss.figures import style

    rows = multifreq_points(read_table(repo_root() / _MULTIFREQ_FACTORS if source is None else source))
    style.use()
    fig, ax = style.figure(1, 1, figsize=(6.4, 4.2))
    for f_nf, slot in (("2.5", 0), ("4.0", 2)):
        for fading, filled in (("none", True), ("corr0.5", False)):
            sel = sorted((r for r in rows if r["f_nf_mhz"] == f_nf and r["fading"] == fading),
                         key=lambda r: float(r["enhancement"]))
            ax.plot([100.0 * float(r["enhancement"]) for r in sel], [float(r["w_sd_mps"]) for r in sel], marker="o",
                    markersize=7, linestyle="none", color=style.SERIES[slot],
                    markerfacecolor=style.SERIES[slot] if filled else style.SURFACE, markeredgewidth=1.5, zorder=3)
        sel = sorted((r for r in rows if r["f_nf_mhz"] == f_nf and r["fading"] == "none"),
                     key=lambda r: float(r["enhancement"]))
        ax.plot([100.0 * float(r["enhancement"]) for r in sel],
                [float(r["factor_w_predicted"]) * float(r["sigma_one_band_mps"]) for r in sel],
                linestyle="--", linewidth=1.0, color=style.SERIES[slot], zorder=2)
    ax.set_yscale("log")
    ax.set_xlabel("density enhancement of the facet (%)")
    ax.set_ylabel("scatter of the fitted drift (m/s)")
    ax.legend(handles=[
        Line2D([], [], color=style.SERIES[0], marker="o", linestyle="none", label="f_Nf 2.5 MHz, no fading"),
        Line2D([], [], color=style.SERIES[0], marker="o", linestyle="none", markerfacecolor=style.SURFACE,
               label="f_Nf 2.5 MHz, 0.5 s shared"),
        Line2D([], [], color=style.SERIES[2], marker="o", linestyle="none", label="f_Nf 4 MHz, no fading"),
        Line2D([], [], color=style.SERIES[2], marker="o", linestyle="none", markerfacecolor=style.SURFACE,
               label="f_Nf 4 MHz, 0.5 s shared"),
        Line2D([], [], color=style.INK_2, linestyle="--", label="lever prediction")], loc="upper right")
    style.grid(ax)
    return style.savefig(fig, Path(out) / "c3_multifreq_signal", formats=("pdf", "png"))


_ROUTE_TWO_PAIRS = "data/reference/wp6_startdefaults_route_two/wp5_route_two_pairs.csv"
_TV_ROUTE_TWO_SIGMA_Z_M = 126.0
"""The height sigma of TV ``tab:wp6routetwo`` (tracker's bound, uniform), a parameter-level figure."""


def route_two_series(rows: list[dict[str, str]], start: str, case: str = "shift") -> dict[str, list[float]]:
    """One case and starting value of ``wp5_route_two_pairs.csv``, by interval.  ``formula_mps`` is
    sqrt(2) sigma_z / dt with the Monte Carlo sigma_z of the first pass."""
    mine = sorted((r for r in rows if r["case"] == case and r["start"] == start), key=lambda r: float(r["dt_s"]))
    out = {k: [float(r[k]) for r in mine]
           for k in ("dt_s", "sigma_w_mps", "sigma_w_robust_mps", "median_error_mps", "p95_abs_mps")}
    out["formula_mps"] = [float(r["sigma_w_mps"]) / float(r["ratio_formula_mc"]) for r in mine]
    return out


@register_figure(
    "wp5_route_two",
    description=(
        "Route two at signal level: the scatter and the median error of the vertical drift from two passes of one "
        "ground track through the full chain, against the interval between the passes."
    ),
    inputs=(_ROUTE_TWO_PAIRS,),
    status="implemented",
    produced_by="tss study wp5_route_two (reference wp6_startdefaults_route_two)",
)
def _fig_wp5_route_two(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """The rigid-shift case of the study, drift 25 m/s.

    (a) Scatter of the drift error with the true starting value (filled: standard deviation; open: from the median
    absolute deviation), sqrt(2) sigma_z / dt with the Monte Carlo sigma_z (dashed), and the same with the 126 m
    of TV ``tab:wp6routetwo`` (the tracker's start as a uniform bound, run of 26 December 2026) (dotted).  (b) Median drift error with the true and the tracker's starting value.
    Median over the six Chapman profiles for (a); all levels and seeds together for (b).  Source:
    ``wp5_route_two_pairs.csv``; nothing is computed here but the two formula lines.
    """
    import numpy as np

    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _ROUTE_TWO_PAIRS if source is None else source)
    truth, tracker = route_two_series(rows, "truth"), route_two_series(rows, "tracker")
    minutes = np.asarray(truth["dt_s"]) / 60.0
    style.use()
    fig, axes = style.figure(1, 2, figsize=(8.8, 3.6), gridspec_kw={"wspace": 0.3})
    a, b = axes[0], axes[1]
    a.plot(minutes, truth["sigma_w_mps"], "o", color=style.SERIES[0], markersize=7, label="full chain, std")
    a.plot(minutes, truth["sigma_w_robust_mps"], "o", color=style.SERIES[0], markerfacecolor=style.SURFACE,
           markeredgewidth=1.5, markersize=7, label="full chain, robust")
    a.plot(minutes, truth["formula_mps"], "--", color=style.SERIES[0], linewidth=1.0,
           label=r"$\sqrt{2}\sigma_z/\Delta t$, this run")
    a.plot(minutes, np.sqrt(2.0) * _TV_ROUTE_TWO_SIGMA_Z_M / np.asarray(truth["dt_s"]), ":", color=style.INK_2,
           label=r"$\sigma_z$ = 126 m (parameter level)")
    a.set_yscale("log")
    a.set_ylabel("scatter of the drift (m/s)")
    a.set_title("(a)", loc="left")
    a.legend(loc="upper right", fontsize=8)
    for series, slot, name in ((truth, 0, "true starting value"), (tracker, 2, "tracker's starting value")):
        b.plot(minutes, series["median_error_mps"], "o-", color=style.SERIES[slot], markersize=7, label=name)
    b.axhline(0.0, color=style.INK_2, linewidth=0.8)
    b.set_ylabel("median drift error (m/s)")
    b.set_title("(b)", loc="left")
    b.legend(loc="lower right", fontsize=8)
    for ax in (a, b):
        ax.set_xlabel("interval between passes (min)")
        style.grid(ax)
    return style.savefig(fig, Path(out) / "wp5_route_two", formats=("pdf", "png"))


_FACET_DIR = "data/reference/wp5_route_two_facets"
_FACET_INPUTS = tuple(f"{_FACET_DIR}/wp5_route_two_facets_{name}.csv" for name in ("pairs", "passes", "false_match"))
_FACET_FADING = (("none", "no fading"), ("0.1", r"$\tau_c$ = 0.1 s"), ("0.5", r"$\tau_c$ = 0.5 s"),
                 ("1", r"$\tau_c$ = 1.0 s"))
FACET_MIN_PAIRS = 5
"""A cell of the facet study with fewer correctly matched pairs than this is not plotted."""


def facet_drift_series(rows: list[dict[str, str]], estimator: str, tau: str, column: str,
                       min_pairs: int = FACET_MIN_PAIRS) -> tuple[list[float], list[float]]:
    """``(interval, value)`` of one estimator and fading level of ``wp5_route_two_facets_pairs.csv``: the
    median of ``column`` over the frequencies that have at least ``min_pairs`` correctly matched pairs."""
    import numpy as np

    by: dict[float, list[float]] = {}
    for r in rows:
        if r["estimator"] != estimator or r["tau_c_s"] != tau:
            continue
        if round(float(r["matched_correct"]) * int(r["n"])) >= min_pairs:
            by.setdefault(float(r["dt_s"]), []).append(float(r[column]))
    dts = sorted(by)
    return dts, [float(np.median(by[d])) for d in dts]


@register_figure(
    "wp5_route_two_facets",
    description=(
        "Route two on a compact facet at signal level: horizontal and vertical drift scatter against the interval, "
        "range precision of the echo, usable pairs, and false matches against the number of other facets."
    ),
    inputs=_FACET_INPUTS,
    status="implemented",
    produced_by="tss study wp5_route_two_facets (reference wp5_route_two_facets)",
)
def _fig_wp5_route_two_facets(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Two passes over one 2 km facet at 3, 5 and 10 MHz, 100 m/s along track and 25 m/s up, at the link budget
    (30 to 34 dB per sweep).

    (a), (b) Horizontal drift scatter (from the median absolute deviation) with the pinned and the joint fading
    estimator, median over the frequencies; grey: the parameter level of TV ``sec:c3twohow``, which is for 10 dB
    per sweep.  Open markers: the 0.1 s cells, 4 to 7 pairs.  (c) Vertical drift scatter from the change of
    ``P'``, with sqrt(2) 100 m / dt.  (d) Range precision of one pass against the 100 m assumed.  (e) Correctly
    matched pairs of 50, mean over the intervals.  (f) Calculated share of false matches at 4.4 min.  The
    nearest-candidate rule with the partner gone is false whenever another facet is there, and is not drawn.
    ``source`` is a folder holding the study's tables.
    """
    import numpy as np
    from matplotlib.lines import Line2D

    from tss.config import repo_root
    from tss.figures import style

    base = repo_root() / _FACET_DIR if source is None else Path(source)
    pairs, passes, false = (read_table(base / f"wp5_route_two_facets_{n}.csv")
                            for n in ("pairs", "passes", "false_match"))
    style.use()
    fig, axes = style.figure(3, 2, figsize=(8.8, 10.2), gridspec_kw={"wspace": 0.3, "hspace": 0.42})
    (a, b), (c, d), (e, f) = axes

    markers = ("o", "s", "D", "^")
    for ax, est, title in ((a, "pinned", "(a) along track, pinned"),
                           (b, "joint_fading", "(b) along track, joint fading")):
        for i, (tau, _) in enumerate(_FACET_FADING):
            dts, v = facet_drift_series(pairs, est, tau, "u_robust_mps")
            ax.plot(np.asarray(dts) / 60.0, v, "-", marker=markers[i], color=style.SERIES[i], markersize=6,
                    markerfacecolor=style.SURFACE if tau == "0.1" else style.SERIES[i])
        ref = sorted({(float(r["dt_s"]), float(r["parameter_u_no_fading_mps"]), float(r["parameter_u_fading_mps"]))
                      for r in pairs})
        x = np.array([q[0] for q in ref]) / 60.0
        ax.plot(x, [q[1] for q in ref], "--", color=style.INK_2, linewidth=1.0)
        ax.plot(x, [q[2] for q in ref], ":", color=style.INK_2, linewidth=1.4)
        ax.set_yscale("log")
        ax.set_ylim(0.04, 60.0)
        ax.set_ylabel("drift scatter (m/s)")
        ax.set_title(title, loc="left")

    for i, (tau, _) in enumerate(_FACET_FADING):
        dts, v = facet_drift_series(pairs, "joint_fading", tau, "w_robust_mps")
        c.plot(np.asarray(dts) / 60.0, v, "-", marker=markers[i], color=style.SERIES[i], markersize=6,
               markerfacecolor=style.SURFACE if tau == "0.1" else style.SERIES[i])
    dts = np.array(sorted({float(r["dt_s"]) for r in pairs}))
    c.plot(dts / 60.0, np.sqrt(2.0) * 100.0 / dts, "--", color=style.INK_2, linewidth=1.0)
    c.set_yscale("log")
    c.set_ylim(0.02, 5.0)
    c.set_ylabel("drift scatter (m/s)")
    c.set_title("(c) vertical", loc="left")
    for ax in (a, b, c):
        ax.set_xlabel("interval between passes (min)")

    ramp = ("#a9a0e0", "#7a6cc4", "#4a3aa7")
    freqs = ("3", "5", "10")
    x = np.arange(len(_FACET_FADING), dtype=float)
    for j, mhz in enumerate(freqs):
        rng = [float(next(r for r in passes if r["f_mhz"] == mhz and r["tau_c_s"] == tau
                          and r["estimator"] == "pinned")["range_robust_m"]) for tau, _ in _FACET_FADING]
        d.plot(x + 0.14 * (j - 1), rng, markers[j], color=ramp[j], markersize=7, label=f"{mhz} MHz")
        count = [np.mean([float(r["matched_correct"]) * int(r["n"]) for r in pairs
                          if r["f_mhz"] == mhz and r["tau_c_s"] == tau and r["estimator"] == "pinned"])
                 for tau, _ in _FACET_FADING]
        e.bar(x + 0.27 * (j - 1), count, 0.25, color=ramp[j], label=f"{mhz} MHz")
    d.axhline(100.0, color=style.INK_2, linestyle="--", linewidth=1.0)
    d.text(3.3, 96.0, "100 m assumed", ha="right", va="top", color=style.INK_2, fontsize=8)
    d.set_ylim(0.0, 110.0)
    d.set_ylabel("range scatter of one pass (m)")
    d.set_title("(d) range precision", loc="left")
    d.legend(loc="center right", fontsize=8)
    e.set_ylim(0.0, 55.0)
    e.set_ylabel("matched pairs of 50")
    e.set_title("(e) usable pairs", loc="left")
    for ax in (d, e):
        ax.set_xticks(x, ["none", "0.1 s", "0.5 s", "1.0 s"])
        ax.set_xlabel(r"fading, $\tau_c$")

    longest = max(float(r["dt_s"]) for r in false)
    cases = (("nearest", "True", 1, "nearest, partner there"), ("drift_gate", "True", 0, "drift gate, partner there"),
             ("drift_gate", "False", 7, "drift gate, partner gone"))
    for rule, partner, slot, _ in cases:
        for tau, line in (("none", "-"), ("0.5", "--")):
            sel = [r for r in false if r["rule"] == rule and r["partner"] == partner and r["tau_c_s"] == tau
                   and r["estimator"] == "joint_fading" and float(r["dt_s"]) == longest]
            ks = sorted({int(r["neighbours"]) for r in sel})
            f.plot(ks, [100.0 * np.mean([float(r["false"]) for r in sel if int(r["neighbours"]) == k]) for k in ks],
                   line, marker="o", color=style.SERIES[slot], markersize=5)
    f.set_xlabel("other facets in the window")
    f.set_ylabel("false matches (%)")
    f.set_ylim(0.0, 65.0)
    f.set_title("(f) false matches", loc="left")
    f.legend(handles=[*(Line2D([], [], color=style.SERIES[slot], marker="o", label=name)
                        for _, _, slot, name in cases),
                      Line2D([], [], color=style.INK_2, linestyle="-", label="no fading"),
                      Line2D([], [], color=style.INK_2, linestyle="--", label=r"$\tau_c$ = 0.5 s")],
             loc="upper left", fontsize=7.5)

    handles = [Line2D([], [], color=style.SERIES[i], marker=markers[i], label=name,
                      markerfacecolor=style.SURFACE if tau == "0.1" else style.SERIES[i])
               for i, (tau, name) in enumerate(_FACET_FADING)]
    handles += [Line2D([], [], color=style.INK_2, linestyle="--", label="parameter level, quiet; (c) 100 m"),
                Line2D([], [], color=style.INK_2, linestyle=":", label="parameter level, fading")]
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, 0.945), fontsize=8.5,
               frameon=False)
    for ax in axes.flat:
        style.grid(ax)
    return style.savefig(fig, Path(out) / "wp5_route_two_facets", formats=("pdf", "png"))


_LEVEL_RUNS = (("10 dB", "data/reference/wp5_route_two_facets_10db", "parameter_u_mps"),
               ("30 to 34 dB (link budget)", _FACET_DIR, "parameter_u_at_run_snr_mps"))
_LEVEL_PARAMETER = "data/reference/wp5_route_two_parameter/wp5_route_two_parameter_drift.csv"
_LEVEL_INPUTS = (*(f"{folder}/wp5_route_two_facets_{name}.csv" for _, folder, _ in _LEVEL_RUNS
                   for name in ("pair_rows", "pairs", "passes")), _LEVEL_PARAMETER)


def facet_pooled_drift(rows: list[dict[str, str]], estimator: str, tau: str, dt_s: float,
                       u_mps: float = 100.0) -> tuple[int, float]:
    """``(pairs, robust scatter)`` of the horizontal drift error over the correctly matched noisy pairs of
    ``wp5_route_two_facets_pair_rows.csv``, pooled over the frequencies; NaN with fewer than
    :data:`FACET_MIN_PAIRS`."""
    import numpy as np

    err = np.array([float(r["u_mps"]) - u_mps for r in rows
                    if r["noise"] == "True" and r["matched"] == "correct" and r["estimator"] == estimator
                    and float(r["dt_s"]) == float(dt_s)
                    and (r["tau_c_s"] == tau or (tau != "none" and r["tau_c_s"] != "none"
                                                 and float(r["tau_c_s"]) == float(tau)))])
    if err.size < FACET_MIN_PAIRS:
        return int(err.size), float("nan")
    return int(err.size), float(1.4826 * np.median(np.abs(err - np.median(err))))


@register_figure(
    "wp5_route_two_levels",
    description=(
        "Route two on a compact facet at 10 dB and at the link budget: horizontal drift scatter of the two "
        "estimators beside the parameter level at the same SNR, usable pairs and range precision."
    ),
    inputs=_LEVEL_INPUTS,
    status="implemented",
    produced_by="tss study wp5_route_two_facets (with and without snr_db=10) and wp5_route_two_parameter",
)
def _fig_wp5_route_two_levels(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Left column 10 dB per sweep, right column the link budget (30 to 34 dB).

    (a) to (d) Horizontal drift scatter against the interval, without fading and at tau_c 0.5 s, pooled over 3, 5 and
    10 MHz; the number beside each joint-fading point is the pairs behind it.  Dashed: the parameter level at the same
    SNR, median over the frequencies.  The 10 dB points are of the facets that formed a drift on both passes, the
    parameter level of every facet.  (e) Correctly matched pairs, per cent, mean over frequencies and intervals.
    (f) Range scatter of one pass, median over the frequencies, with the 100 m assumed.  ``source`` is not used.
    """
    import numpy as np
    from matplotlib.lines import Line2D

    from tss.config import repo_root
    from tss.figures import style

    root = repo_root()
    parameter = read_table(root / _LEVEL_PARAMETER)
    tables = [{n: read_table(root / folder / f"wp5_route_two_facets_{n}.csv") for n in ("pair_rows", "pairs", "passes")}
              for _, folder, _ in _LEVEL_RUNS]
    style.use()
    fig, axes = style.figure(3, 2, figsize=(8.8, 10.0), gridspec_kw={"wspace": 0.28, "hspace": 0.45})

    estimators = (("pinned", "pinned", "o"), ("joint_fading", "joint fading", "s"))
    letters = iter("abcd")
    for row, (tau, what) in enumerate((("none", "no fading"), ("0.5", r"$\tau_c$ = 0.5 s"))):
        for col, ((label, _, par_column), t) in enumerate(zip(_LEVEL_RUNS, tables, strict=True)):
            ax = axes[row][col]
            dts = sorted({float(r["dt_s"]) for r in t["pairs"]})
            x = np.asarray(dts) / 60.0
            for i, (est, _, marker) in enumerate(estimators):
                got = [facet_pooled_drift(t["pair_rows"], est, tau, d) for d in dts]
                ax.plot(x, [g[1] for g in got], "-", marker=marker, color=style.SERIES[i], markersize=6)
                if est == "joint_fading":
                    for xx, (n, v) in zip(x, got, strict=True):
                        if np.isfinite(v):
                            ax.annotate(f"{n}", (xx, v), textcoords="offset points", xytext=(4, -11), fontsize=7.5,
                                        color=style.INK_2)
            par = [np.median([float(r[par_column]) for r in parameter
                              if float(r["dt_s"]) == d and r["tau_c_s"] in ((tau,) if tau != "none" else
                                                                            ("none", "nan"))]) for d in dts]
            ax.plot(x, par, "--", color=style.INK_2, linewidth=1.2)
            ax.set_yscale("log")
            ax.set_ylim(0.04, 60.0)
            ax.set_xlim(0.8, 4.7)
            ax.set_xlabel("interval between passes (min)")
            ax.set_ylabel("drift scatter (m/s)")
            ax.set_title(f"({next(letters)}) {label.split(' (')[0]}, {what}", loc="left")

    e, f = axes[2]
    ramp = ("#a9a0e0", "#4a3aa7")
    xf = np.arange(len(_FACET_FADING), dtype=float)
    for j, ((label, _, _), t) in enumerate(zip(_LEVEL_RUNS, tables, strict=True)):
        share = [100.0 * np.mean([float(r["matched_correct"]) for r in t["pairs"]
                                  if r["tau_c_s"] == tau and r["estimator"] == "pinned"]) for tau, _ in _FACET_FADING]
        e.bar(xf + 0.38 * (j - 0.5), share, 0.36, color=ramp[j], label=label)
        rng = [np.median([float(r["range_robust_m"]) for r in t["passes"]
                          if r["tau_c_s"] == tau and r["estimator"] == "pinned"]) for tau, _ in _FACET_FADING]
        f.plot(xf, rng, "o" if j == 0 else "D", color=ramp[j], markersize=7, label=label)
    e.set_ylim(0.0, 125.0)
    e.set_yticks([0, 25, 50, 75, 100])
    e.set_ylabel("matched pairs (%)")
    e.set_title("(e) usable pairs", loc="left")
    e.legend(loc="upper right", fontsize=8)
    f.axhline(100.0, color=style.INK_2, linestyle="--", linewidth=1.0)
    f.text(3.3, 103.0, "100 m assumed", ha="right", va="bottom", color=style.INK_2, fontsize=8)
    f.set_ylim(0.0, 125.0)
    f.set_ylabel("range scatter of one pass (m)")
    f.set_title("(f) range precision", loc="left")
    f.legend(loc="lower center", fontsize=8, frameon=True)
    for ax in (e, f):
        ax.set_xticks(xf, ["none", "0.1 s", "0.5 s", "1.0 s"])
        ax.set_xlabel(r"fading, $\tau_c$")

    handles = [Line2D([], [], color=style.SERIES[i], marker=marker, label=name)
               for i, (_, name, marker) in enumerate(estimators)]
    handles.append(Line2D([], [], color=style.INK_2, linestyle="--", label="parameter level, same SNR"))
    fig.legend(handles=handles, loc="upper center", ncols=3, bbox_to_anchor=(0.5, 0.93), fontsize=8.5, frameon=False)
    for ax in axes.flat:
        style.grid(ax)
    return style.savefig(fig, Path(out) / "wp5_route_two_levels", formats=("pdf", "png"))


@register_figure(
    "wp5_route_two_walls_geometry",
    description="The geometry of the depletion wall study: the depletion along the track and two passes' sweeps.",
    status="implemented",
    produced_by="the geometry of tss study wp5_route_two_walls; no run is read",
)
def _fig_wp5_route_two_walls_geometry(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The depth of the depletion along the track, one wall width.  (b) The nine sweeps of two passes, each
    32 km long, the window placed differently in each.  ``source`` is not used."""
    import numpy as np
    from matplotlib.patches import Rectangle

    from tss.figures import style
    from tss.studies import wp5_route_two_walls as walls

    s = walls.Settings()
    spacing = s.speed_mps * 4.2612 / 1.0e3                 # km, the A1 sweep
    wall = 30.0
    x = np.linspace(-220.0, 380.0, 601)
    style.use()
    fig, (top, low) = style.figure(2, 1, figsize=(8.0, 4.6), sharex=True,
                                   gridspec_kw={"height_ratios": (2.2, 1.0), "hspace": 0.12})
    top.plot(x, walls.wall_share(x * 1.0e3, s.width_m, wall * 1.0e3), color=style.SERIES[0], linewidth=2.0)
    top.set_ylabel("share of full depth")
    top.set_ylim(-0.05, 1.18)
    for edge, text, side, ha in ((0.0, "entry edge\n(share one half)", 8, "left"),
                                 (s.width_m / 1.0e3, "exit edge\n(not scored)", -8, "right")):
        top.axvline(edge, color=style.INK_2, linewidth=1.0, linestyle=":")
        top.annotate(text, (edge, 0.12), textcoords="offset points", xytext=(side, 0), ha=ha, fontsize=8.5,
                     color=style.INK_2)
    top.annotate("", (wall / 2 + 2, 1.08), (-wall / 2 - 2, 1.08),
                 arrowprops={"arrowstyle": "<->", "color": style.INK_2, "linewidth": 1.0})
    top.annotate("wall, 10 to 50 km", (wall / 2 + 6, 1.08), va="center", fontsize=8.5, color=style.INK_2)
    for row, (name, phase, offset) in enumerate((("first pass", 0.8, -1), ("second pass", 0.25, 1))):
        c = walls.sweep_centres_m(phase, spacing, s.sweeps, offset)
        for centre in c:
            low.add_patch(Rectangle((centre - 0.46 * spacing, 1 - row - 0.3), 0.92 * spacing, 0.6,
                                    facecolor=style.SERIES[0] if centre > 0 else "none", alpha=0.55 if centre > 0 else 1,
                                    edgecolor=style.SERIES[0], linewidth=1.0))
        low.annotate(name, (-216.0, 1 - row + 0.42), fontsize=8.5, color=style.INK_2)
    low.axvline(0.0, color=style.INK_2, linewidth=1.0, linestyle=":")
    low.set_ylim(-0.45, 1.75)
    low.set_yticks([])
    low.set_xlim(-220.0, 380.0)
    low.set_xlabel("along the track from the entry edge (km); filled: sweep centred inside")
    style.grid(top)
    return style.savefig(fig, Path(out) / "wp5_route_two_walls_geometry", formats=("pdf", "png"))


@register_figure(
    "wp5_route_two_walls_exit_geometry",
    description="The geometry of the two-edge depletion study: the depletion and the two windows of each pass.",
    status="implemented",
    produced_by="the geometry of tss study wp5_route_two_walls_exit; no run is read",
)
def _fig_wp5_route_two_walls_exit_geometry(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The depth of the depletion along the track.  (b) The sweeps of two passes: a window of nine at the
    entry edge and one at the exit edge, on one grid per pass.  ``source`` is not used."""
    import numpy as np
    from matplotlib.patches import Rectangle

    from tss.figures import style
    from tss.studies import wp5_route_two_walls as walls
    from tss.studies import wp5_route_two_walls_exit as both

    s = walls.Settings()
    spacing = s.speed_mps * 4.2612                          # m, the A1 sweep
    x = np.linspace(-220.0, 540.0, 761)
    style.use()
    fig, (top, low) = style.figure(2, 1, figsize=(8.8, 4.6), sharex=True,
                                   gridspec_kw={"height_ratios": (2.0, 1.2), "hspace": 0.12})
    top.plot(x, walls.wall_share(x * 1.0e3, s.width_m, 30.0e3), color=style.SERIES[0], linewidth=2.0)
    top.set_ylabel("share of full depth")
    top.set_ylim(-0.05, 1.18)
    for edge, text, side, ha in ((0.0, "entry edge", 8, "left"), (s.width_m / 1.0e3, "exit edge", -8, "right")):
        top.axvline(edge, color=style.INK_2, linewidth=1.0, linestyle=":")
        top.annotate(text, (edge, 0.12), textcoords="offset points", xytext=(side, 0), ha=ha, fontsize=8.5,
                     color=style.INK_2)
    for row, (name, phase, offset) in enumerate((("first pass", 0.8, -1), ("second pass", 0.25, 1))):
        case = {"profile": "eq_evening_max", "seed": 0}
        pas = {"pass": name.split()[0], "phase": phase, "offset": offset}
        for sweep in both.pass_sweeps(case, pas, spacing, s):
            centre = (sweep["g"] + phase - 0.5) * spacing
            inside = 0.0 < centre < s.width_m
            colour = style.SERIES[1] if sweep["entry"] and sweep["exit"] else (
                style.SERIES[0] if sweep["entry"] else style.SERIES[2])
            low.add_patch(Rectangle(((centre - 0.46 * spacing) / 1.0e3, 1 - row - 0.3), 0.92 * spacing / 1.0e3, 0.6,
                                    facecolor=colour if inside else "none", alpha=0.6 if inside else 1,
                                    edgecolor=colour, linewidth=1.0))
        low.annotate(name, (-214.0, 1 - row + 0.42), fontsize=8.5, color=style.INK_2)
    for edge in (0.0, s.width_m / 1.0e3):
        low.axvline(edge, color=style.INK_2, linewidth=1.0, linestyle=":")
    for text, colour, at in (("sweep of the entry window", style.SERIES[0], 0.9),
                             ("sweep in both windows", style.SERIES[1], 0.75),
                             ("sweep of the exit window", style.SERIES[2], 0.6)):
        top.annotate(text, (356.0, at), fontsize=8.5, color=colour, fontweight="bold")
    low.set_ylim(-0.45, 1.75)
    low.set_yticks([])
    low.set_xlim(-220.0, 540.0)
    low.set_xlabel("along the track from the entry edge (km); filled: sweep centred inside")
    style.grid(top)
    return style.savefig(fig, Path(out) / "wp5_route_two_walls_exit_geometry", formats=("pdf", "png"))


_WALLS = "data/reference/wp6_startdefaults_walls"
_WALL_TABLES = tuple(f"{_WALLS}/wp5_route_two_walls_{n}.csv" for n in ("sweeps", "pairs"))


@register_figure(
    "wp5_route_two_walls",
    description=(
        "Route two on a depletion's entry edge: the share of sweeps flagged against their place, and the drift "
        "error of a pair against the interval between passes."
    ),
    inputs=_WALL_TABLES,
    status="implemented",
    produced_by="tss study wp5_route_two_walls (reference wp6_startdefaults_walls)",
)
def _fig_wp5_route_two_walls(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Left column the equatorial evening (the headline), right column the pool of the six profiles.

    (a), (b) Share of sweeps flagged against the sweep's place from the edge.  (c), (d) Drift scatter of a pair,
    1 sigma, against the interval, over the pairs that found both edges; the lines are SCI-23's 50 and 25 m/s.
    (e), (f) Share of all pairs within 50 m/s, a missed edge counting against.  ``source`` is not used.
    """
    from tss.config import repo_root
    from tss.figures import style

    sweeps, pairs = (read_table(repo_root() / name) for name in _WALL_TABLES)
    style.use()
    fig, axes = style.figure(3, 2, figsize=(8.8, 9.6), sharey="row", gridspec_kw={"wspace": 0.12, "hspace": 0.42})
    columns = (("eq_evening_max", "equatorial evening (120 cases)"), ("all", "six profiles pooled (40 each)"))
    settings = (("trace", "tracker's trace (default)", style.SERIES[0]),
                ("second", "second reading", style.SERIES[1]))
    rules = (("change", "change point", "-", "o"), ("first", "first flag", "--", "s"))
    letters = iter("abcdef")
    for col, (group, title) in enumerate(columns):
        ax = axes[0][col]
        for config, label, colour in settings:
            got = [r for r in sweeps if r["profile"] == group and r["config"] == config]
            ax.plot([int(r["offset"]) for r in got], [float(r["flagged"]) for r in got], "-o", color=colour,
                    markersize=5, label=label)
        ax.axvline(0.0, color=style.INK_2, linewidth=1.0, linestyle=":")
        ax.set_ylim(-0.03, 1.05)
        ax.set_xlabel("sweep, counted from the one at the edge")
        ax.set_title(f"({next(letters)}) {title}", fontsize=10.5)
    for row, (key, what) in enumerate((("std_mps", "drift scatter, 1$\\sigma$ (m/s)"),
                                       ("within_threshold_of_all", "share of all pairs within 50 m/s")), start=1):
        for col, (group, _) in enumerate(columns):
            ax = axes[row][col]
            mine = [r for r in pairs if r["profile"] == group and r["kind"] == "rigid"]

            def line(config: str, rule: str, mine: list = mine, key: str = key) -> tuple[list[float], list[float]]:
                got = [r for r in mine if r["config"] == config and r["rule"] == rule]
                return [float(r["dt_min"]) for r in got], [float(r[key]) for r in got]

            for config, label, colour in settings:
                for rule, name, dash, marker in rules:
                    verdict = " (the verdict)" if (config, rule) == ("trace", "change") else ""
                    ax.plot(*line(config, rule), linestyle=dash, marker=marker, color=colour, markersize=5,
                            label=f"{label}, {name}{verdict}")
            ax.plot(*line("trace", "blind"), linestyle=":", marker="x", color=style.INK_2, label="blind (no detection)")
            if key == "std_mps":
                ax.set_yscale("log")
                ax.set_yticks([10, 25, 50, 100, 200, 400], labels=["10", "25", "50", "100", "200", "400"])
                ax.minorticks_off()
                for level in (50.0, 25.0):
                    ax.axhline(level, color=style.INK_2, linewidth=0.8, linestyle="-.")
            else:
                ax.set_ylim(-0.03, 1.03)
            ax.set_xlim(4.0, 10.5)
            ax.set_xlabel("interval between passes (min)")
            ax.set_title(f"({next(letters)})", fontsize=10.5)
        axes[row][0].set_ylabel(what)
    axes[0][0].set_ylabel("share of sweeps flagged")
    for ax in axes.flat:
        style.grid(ax)
    handles, labels = axes[1][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncols=3, bbox_to_anchor=(0.5, 0.97), fontsize=8.5,
               frameon=False)
    return style.savefig(fig, Path(out) / "wp5_route_two_walls", formats=("pdf", "png"))


_DEPLETION_CASES = "data/reference/wp6_depletion/wp6_depletion_cases.csv"


def depletion_rates_by_profile(rows: list[dict[str, str]], case_set: str = "test",
                               key: str = "detected") -> dict[str, tuple[float, float]]:
    """``(detection, false alarm)`` of each profile and of ``all``, one set of ``wp6_depletion_cases.csv``.
    Cases with no trace are left out, as in the study."""
    mine = [r for r in rows if r["set"] == case_set and int(r["n_trace"]) > 0]

    def share(sel: list[dict[str, str]]) -> float:
        return sum(r[key] == "True" for r in sel) / len(sel) if sel else float("nan")

    groups = {"all": mine, **{p: [r for r in mine if r["profile"] == p] for p in dict.fromkeys(r["profile"] for r in mine)}}
    return {name: (share([r for r in sel if r["depleted"] == "True" and r["crossing"] == "True"]),
                   share([r for r in sel if r["depleted"] != "True"])) for name, sel in groups.items()}


@register_figure(
    "wp6_depletion",
    description="Detection and false alarm of the depletion screen on the unseen set, profile by profile.",
    inputs=(_DEPLETION_CASES,),
    status="implemented",
    produced_by="tss study wp6_depletion (reference wp6_depletion)",
)
def _fig_wp6_depletion(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Share of the depletion crossings detected, (b) share of the level layers flagged, on the unseen set
    (seed 202), by profile and for all.  Dashed: the exit, at least 90 % and at most 5 %.  Source:
    ``wp6_depletion_cases.csv``."""
    from tss.config import repo_root
    from tss.figures import style

    got = depletion_rates_by_profile(read_table(repo_root() / _DEPLETION_CASES if source is None else source))
    labels = {"mid_day_max": "mid day, max", "mid_day_min": "mid day, min", "smoke": "noon default",
              "eq_evening_max": "equator, evening", "mid_night_min": "mid night", "high_night": "high night",
              "all": "all"}
    names = [n for n in labels if n in got]
    y = list(range(len(names)))[::-1]
    style.use()
    fig, axes = style.figure(1, 2, figsize=(8.4, 3.4), sharey=True, gridspec_kw={"wspace": 0.1})
    for ax, k, target, title, top in ((axes[0], 0, 90.0, "(a) crossings detected (%)", 100.0),
                                      (axes[1], 1, 5.0, "(b) level layers flagged (%)", 25.0)):
        values = [100.0 * got[n][k] for n in names]
        ax.barh(y, values, height=0.6, color=[style.INK_2 if n == "all" else style.SERIES[0] for n in names], zorder=3)
        for yy, v in zip(y, values, strict=True):
            ax.annotate(f"{round(v, 1):g}", (v, yy), xytext=(3, 0), textcoords="offset points", va="center", fontsize=8)
        ax.axvline(target, color=style.INK_2, linestyle="--", linewidth=1.0, zorder=4)
        ax.set_xlim(0.0, top * 1.1)
        ax.set_title(title, loc="left", fontsize=10)
        style.grid(ax, axis="x")
    axes[0].set_yticks(y, [labels[n] for n in names])
    return style.savefig(fig, Path(out) / "wp6_depletion", formats=("pdf", "png"))


_DEPLETION_READER_CASES = "data/reference/wp6_p6b_depletion_reader/wp6_depletion_cases.csv"


@register_figure(
    "wp6_depletion_reader",
    description="The depletion screen on the second reading and on the tracker's trace, same unseen cases.",
    inputs=(_DEPLETION_READER_CASES,),
    status="implemented",
    produced_by="tss study wp6_depletion, reader second, test seed 404 (reference wp6_p6b_depletion_reader)",
)
def _fig_wp6_depletion_reader(out: Path, *, source: str | Path | None = None,
                              name: str = "wp6_depletion_reader") -> list[Path]:
    """(a) Share of the depletion crossings detected, (b) share of the level layers flagged, by profile and for all,
    on the unseen set of seed 404: the screen on the tracker's trace and on the second reading.  Dashed: the exit,
    at least 90 % and at most 5 %.  Source: ``wp6_depletion_cases.csv``."""
    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _DEPLETION_READER_CASES if source is None else source)
    sets = (("tracker's trace", depletion_rates_by_profile(rows, key="detected_trace"), style.SERIES[1], 0.19),
            ("second reading", depletion_rates_by_profile(rows), style.SERIES[0], -0.19))
    labels = {"mid_day_max": "mid day, max", "mid_day_min": "mid day, min", "smoke": "noon default",
              "eq_evening_max": "equator, evening", "mid_night_min": "mid night", "high_night": "high night",
              "all": "all"}
    names = [n for n in labels if n in sets[0][1]]
    y = list(range(len(names)))[::-1]
    style.use()
    fig, axes = style.figure(1, 2, figsize=(8.4, 4.4), sharey=True, gridspec_kw={"wspace": 0.1})
    for ax, k, target, title, top in ((axes[0], 0, 90.0, "(a) crossings detected (%)", 100.0),
                                      (axes[1], 1, 5.0, "(b) level layers flagged (%)", 25.0)):
        for who, got, colour, shift in reversed(sets):
            values = [100.0 * got[n][k] for n in names]
            ax.barh([yy - shift for yy in y], values, height=0.36, color=colour, label=who, zorder=3)
            for yy, v in zip(y, values, strict=True):
                ax.annotate(f"{round(v, 1):g}", (v, yy - shift), xytext=(3, 0), textcoords="offset points",
                            va="center", fontsize=7)
        ax.axvline(target, color=style.INK_2, linestyle="--", linewidth=1.0, zorder=4)
        widest = max(100.0 * got[n][k] for _, got, *_ in sets for n in names)
        ax.set_xlim(0.0, max(top, widest) * 1.12)
        ax.set_title(title, loc="left", fontsize=10)
        style.grid(ax, axis="x")
    axes[0].set_yticks(y, [labels[n] for n in names])
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncols=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.04))
    return style.savefig(fig, Path(out) / name, formats=("pdf", "png"))


_DEPLETION_READER_FROZEN_CASES = "data/reference/wp6_depletion_reader_frozen/wp6_depletion_cases.csv"


@register_figure(
    "wp6_depletion_reader_frozen",
    description="The depletion screen with the reader refitted on the frozen tracker, unseen set of seed 404.",
    inputs=(_DEPLETION_READER_FROZEN_CASES,),
    status="implemented",
    produced_by="tss study wp6_depletion, reader second, test seed 404 (reference wp6_depletion_reader_frozen)",
)
def _fig_wp6_depletion_reader_frozen(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """As ``wp6_depletion_reader``, for the frozen tracker, the refitted reader and the unseen set of seed 404."""
    from tss.config import repo_root

    path = repo_root() / _DEPLETION_READER_FROZEN_CASES if source is None else source
    return _fig_wp6_depletion_reader(out, source=path, name="wp6_depletion_reader_frozen")


_DEPLETION_ISIS_ROWS = "data/reference/wp5_depletion_isis/rows.jsonl.gz"


@register_figure(
    "wp5_depletion_isis",
    description="False alarms of the depletion screen on ISIS-1, by regime, with the 5 % condition for turning it on.",
    inputs=(_DEPLETION_ISIS_ROWS,),
    status="implemented",
    produced_by="scripts/score_depletion_isis.py (reference wp5_depletion_isis)",
)
def _fig_wp5_depletion_isis(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Share of the ISIS-1 runs with a profile that the depletion screen flags, on the second reading and on the
    tracker's trace, by regime.  None of the runs contains a depletion.  Dashed: 5 %.  Source: ``rows.jsonl.gz``."""
    import gzip
    import json

    from tss.config import repo_root
    from tss.figures import style

    with gzip.open(repo_root() / _DEPLETION_ISIS_ROWS if source is None else source, "rt", encoding="utf-8") as fh:
        rows = [rec["row"] for rec in map(json.loads, fh)]
    rows = [r for r in rows if not r.get("error") and r["has_profile"]]

    def part(k: int, value: str) -> Any:
        return lambda r: str(r["stratum"]).split("/")[k] == value

    def band(name: str) -> Any:
        return lambda r: str(r.get("fn_band")) == name

    groups = [("all", lambda r: True), ("clutter on", lambda r: r["clutter"] == "on"),
              ("clutter off", lambda r: r["clutter"] == "off"), ("day", part(1, "day")), ("night", part(1, "night")),
              ("low latitude", part(0, "low")), ("mid latitude", part(0, "mid")), ("high latitude", part(0, "high")),
              ("high solar activity", part(2, "high_sun")), ("low solar activity", part(2, "low_sun"))]
    bands = sorted({str(r["fn_band"]) for r in rows}, key=lambda b: float(b.strip(">= ").split("-")[0].split()[0]))
    groups += [(f"$f_N$ {b}", band(b)) for b in bands]
    y = list(range(len(groups)))[::-1]
    style.use()
    fig, ax = style.figure(1, 1, figsize=(7.0, 6.4))
    series = (("tracker's trace", "trace_flagged", style.SERIES[1], 0.19),
              ("second reading", "second_flagged", style.SERIES[0], -0.19))
    for who, key, colour, shift in reversed(series):
        values = []
        for _, keep in groups:
            sel = [bool(r[key]) for r in rows if keep(r)]
            values.append(100.0 * sum(sel) / len(sel) if sel else float("nan"))
        ax.barh([yy - shift for yy in y], values, height=0.36, color=colour, label=who, zorder=3)
        for yy, v in zip(y, values, strict=True):
            ax.annotate(f"{v:.0f}", (v, yy - shift), xytext=(3, 0), textcoords="offset points", va="center", fontsize=7)
    ax.axvline(5.0, color=style.INK_2, linestyle="--", linewidth=1.0, zorder=4)
    ax.set_xlim(0.0, 100.0)
    ax.set_xlabel("runs flagged as a depletion (%), no depletion present; dashed: 5 %")
    ax.set_yticks(y, [name for name, _ in groups])
    style.grid(ax, axis="x")
    fig.legend(*ax.get_legend_handles_labels(), loc="lower center", ncols=2, frameon=False, fontsize=9,
               bbox_to_anchor=(0.5, -0.05))
    return style.savefig(fig, Path(out) / "wp5_depletion_isis", formats=("pdf", "png"))


_declare(
    "doppler_range_bias",
    "Apparent-range bias against sounding frequency for a range of "
    "line-of-sight velocities, and the residual after the up and down sweep "
    "pairing.  The ionogram-mode INS-09 figure.",
    ("results/wp5_ins09/*.json",),
    "WP5 Phase 5, the ionogram-mode INS-09 check",
)
_declare(
    "leakage_residual",
    "De-chirped leakage residual against isolation, with the INS-24 margin "
    "over the weakest echo INS-10 admits.  The figure C4 rests on.",
    ("results/leakage/*.json",),
    "tss study leakage_residual (WP3); WP9 bench measurement if funded",
)
_declare(
    "feasibility_surface",
    "Feasible region over antenna length and transmit power, per "
    "configuration, annotated with the requirement binding each boundary "
    "segment.",
    ("results/trade_space/*.json",),
    "tss run trade_space, blocked on WP7",
)
_declare(
    "retrieval_error_budget",
    "Height and density error against altitude, with the random and the bias "
    "terms shown separately rather than combined.",
    ("results/<campaign>/error_budget.json",),
    "WP6",
)


_WP6_PEAK_RUNS = "data/reference/wp6_startdefaults_peak_chapman/wp6_peak_runs.csv"


@register_figure(
    "wp6_peak_errors",
    description=(
        "WP6 Phase 2: the hmF2 and NmF2 errors of the completion to the peak against the coverage gap, "
        "one point per Chapman run, with the delivered sigma on hmF2 and the exit targets (20 km, 15 %)."
    ),
    inputs=(_WP6_PEAK_RUNS,),
    status="implemented",
    produced_by="tss study wp6_peak (reference wp6_startdefaults_peak_chapman)",
)
def _fig_wp6_peak_errors(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """hmF2 and NmF2 error against the gap, per Chapman profile, with the delivered sigma.

    (a), above: the hmF2 error, estimate less truth, against the lowest measured point above the true hmF2,
    with the delivered one-sigma bar; the lines are the exit target of 20 km.  (b) The NmF2 error in per cent
    against the same gap; the lines are 15 %.  One colour per profile.  Runs the study could not estimate are
    left out.  Source: ``wp6_peak_runs.csv`` of the study; nothing is computed here.
    """
    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _WP6_PEAK_RUNS if source is None else source)
    rows = [r for r in rows if r.get("hmf2_error_m") not in (None, "", "nan") and r.get("coverage_gap_m") not in (None, "", "nan")]
    profiles = sorted({r["case"] for r in rows})
    style.use()
    fig, (top, bottom) = style.figure(2, 1, figsize=(6.65, 6.2), sharex=True)
    from matplotlib.lines import Line2D

    for k, name in enumerate(profiles):
        sel = [r for r in rows if r["case"] == name]
        gap = [float(r["coverage_gap_m"]) / 1e3 for r in sel]
        colour = style.SERIES[k % len(style.SERIES)]
        top.errorbar(gap, [float(r["hmf2_error_m"]) / 1e3 for r in sel],
                     yerr=[float(r["hmf2_sigma_m"]) / 1e3 for r in sel], fmt="o", color=colour, alpha=0.8,
                     elinewidth=1.0, capsize=0, zorder=3)
        bottom.plot(gap, [100.0 * float(r["nmf2_error_fractional"]) for r in sel], "o", color=colour, alpha=0.8, zorder=3)
    for ax, level in ((top, 20.0), (bottom, 15.0)):
        for s in (-1.0, 1.0):
            ax.axhline(s * level, color=style.INK_MUTED, linestyle="--", linewidth=1.0, zorder=2)
        ax.axhline(0.0, color=style.INK_2, linewidth=0.8, zorder=2)
        style.grid(ax)
    top.set_ylabel("hmF2 error (km)")
    bottom.set_ylabel("NmF2 error (%)")
    bottom.set_xlabel("coverage gap: lowest measured point above the true hmF2 (km)")
    top.set_title("Completion to the peak, six Chapman profiles, clutter on")
    top.set_yscale("symlog", linthresh=25.0)
    handles = [Line2D([], [], color=style.SERIES[k % len(style.SERIES)], marker="o", linestyle="none", label=n)
               for k, n in enumerate(profiles)]
    bottom.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3)
    return style.savefig(fig, Path(out) / "wp6_peak_errors", formats=("pdf", "png"))


# -- the ionogram-mode part of INS-09 (WP5 P5) ----------------------------------

_INS09_SAMPLES = "data/reference/wp6_p6b_ins09/wp5_ins09_samples.csv"


@register_figure(
    "wp5_ins09",
    description=(
        "WP5 Phase 5: the Doppler range bias left under 0 to 5 degrees of layer tilt, in range cells against "
        "frequency, and how far the measured range shift scatters beside a control with no tilt."
    ),
    inputs=(_INS09_SAMPLES,),
    status="implemented",
    produced_by="tss study wp5_ins09 (reference wp6_p6b_ins09)",
)
def _fig_wp5_ins09(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """The exit of the ionogram-mode part of INS-09 and what limits reading it column by column.

    (a), above: the bias each tilted sample is left with, computed from its own echo's Doppler shift, in the range
    cells of its dwell, against frequency; one shade per tilt, the dashed line is one cell.  (b) The share of
    columns below a difference, in cells: the measured range shift of the tilted runs less the computed one, and
    the control, two level runs of the same scene with other noise and clutter.  Source:
    ``wp5_ins09_samples.csv`` of the study.
    """
    import numpy as np

    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _INS09_SAMPLES if source is None else source)

    def col(name: str) -> np.ndarray:
        return np.array([float(r[name]) for r in rows])

    tilt, f, cell = col("tilt_deg"), col("freq_hz") / 1e6, col("cell_m")
    residual, predicted = col("residual_m") / cell, col("predicted_shift_m")
    scatter = np.abs(col("shift_m") - predicted) / cell
    control = np.abs(col("control_shift_m")) / cell

    style.use()
    fig, (top, bottom) = style.figure(2, 1, figsize=(6.65, 6.2))
    shades = style.sequential("blue")
    tilts = [t for t in sorted(set(tilt.tolist())) if t > 0.0]
    for k, t in enumerate(tilts):
        m = tilt == t
        top.plot(f[m], residual[m], linestyle="none", marker="o", markersize=3.5, markeredgewidth=0.0,
                 color=shades(0.4 + 0.6 * k / max(len(tilts) - 1, 1)), label=f"{t:g} deg", zorder=3)
    top.axhline(1.0, color=style.INK_MUTED, linestyle="--", linewidth=1.0, zorder=2)
    top.set_xlabel("sounding frequency (MHz)")
    top.set_ylabel("bias left (range cells)")
    top.set_title("(a) the Doppler bias a tilt leaves")
    top.set_ylim(0.0, 1.4)
    top.legend(loc="upper left", title="layer tilt", ncol=5)
    style.grid(top)

    for k, (values, mask, label) in enumerate((
            (scatter, tilt > 0.0, "tilted runs: measured shift less computed"),
            (control, tilt == 0.0, "control: two level runs, other noise"))):
        v = np.sort(values[mask & np.isfinite(values)])
        if v.size:
            bottom.step(np.clip(v, 0.02, None), 100.0 * np.arange(1, v.size + 1) / v.size, where="post",
                        color=style.SERIES[k], linewidth=2.0, label=label)
    bottom.axvline(1.0, color=style.INK_MUTED, linestyle="--", linewidth=1.0, zorder=2)
    bottom.set_xscale("log")
    bottom.set_xlim(0.02, 50.0)
    bottom.set_ylim(0.0, 101.0)
    bottom.set_xlabel("difference (range cells)")
    bottom.set_ylabel("columns below it (%)")
    bottom.set_title("(b) what one column can show")
    bottom.legend(loc="lower right")
    style.grid(bottom)
    fig.tight_layout(h_pad=2.0)
    return style.savefig(fig, Path(out) / "wp5_ins09", formats=("pdf", "png"))


_BUDGET_TABLE = "data/reference/wp6_startdefaults_budget/wp6_budget_table.csv"


def budget_series(rows: list[dict[str, str]]) -> dict[Any, Any]:
    """``{900: [(antenna_m, sigma_h_random_m, share_sci05), ...], 1400: [...], "control": (5, sigma, share)}`` from the
    all-cases, clutter-on rows of ``wp6_budget_table.csv``."""
    out: dict[Any, Any] = {900: [], 1400: []}
    for r in rows:
        if r["basis"] != "case" or r["cell"] != "all" or r["clutter"] != "on":
            continue
        name = r["configuration"]
        point = (float(r["sigma_h_random_m"]), float(r["share_sci05_threshold"]))
        if name == "leo_500km_single":
            out["control"] = (5, *point)
            continue
        alt = int(name.split("_")[2].removesuffix("km"))
        out[alt].append((int(name.rsplit("_", 1)[1].removesuffix("m")), *point))
    for alt in (900, 1400):
        out[alt].sort()
    return out


@register_figure(
    "wp6_budget",
    description="WP7 budget tables: random height sigma and the share of runs at SCI-05 against antenna length.",
    inputs=(_BUDGET_TABLE,),
    status="implemented",
    produced_by="tss study wp6_budget (reference wp6_startdefaults_budget)",
)
def _fig_wp6_budget(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Median random height sigma and (b) the share of runs at or better than SCI-05, against antenna length, for the
    A1 sweep at 900 and 1400 km (all six Chapman cases, clutter on); dotted, the 500 km, 5 m control.  Source:
    ``wp6_budget_table.csv``."""
    from matplotlib.ticker import NullFormatter

    from tss.config import repo_root
    from tss.figures import style

    got = budget_series(read_table(repo_root() / _BUDGET_TABLE if source is None else source))
    style.use()
    fig, axes = style.figure(1, 2, figsize=(8.4, 3.4), gridspec_kw={"wspace": 0.28})
    for ax, k, ylabel in ((axes[0], 1, "random height sigma, median (m)"), (axes[1], 2, "share of runs at or better than SCI-05")):
        for color, marker, alt in ((style.SERIES[0], "o", 900), (style.SERIES[1], "s", 1400)):
            pts = got[alt]
            ax.plot([p[0] for p in pts], [p[k] for p in pts], marker + "-", color=color, label=f"{alt} km", zorder=3)
        ax.axhline(got["control"][k], color=style.INK_MUTED, linestyle=":", linewidth=1.2, label="500 km, 5 m", zorder=2)
        ax.set_xscale("log")
        ax.set_xticks([5, 10, 20, 40], ["5", "10", "20", "40"])
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel("antenna length (m)")
        ax.set_ylabel(ylabel)
        style.grid(ax)
    axes[1].set_ylim(0.0, 1.05)
    axes[0].set_title("(a) random part", loc="left", fontsize=10)
    axes[1].set_title("(b) where the budget is defined", loc="left", fontsize=10)
    axes[0].legend(frameon=False, fontsize=8)
    return style.savefig(fig, Path(out) / "wp6_budget", formats=("pdf", "png"))


_TILT_SWEEP = "data/reference/wp6_startdefaults_tilt_sweep/wp6_tilt_sweep.csv"


def tilt_series(rows: list[dict[str, str]], clutter: str = "on") -> dict[str, list[tuple[float, float, float]]]:
    """``{configuration: [(tilt_deg, total_median_m, within_1sigma), ...]}`` from ``wp6_tilt_sweep.csv`` for one clutter setting."""
    out: dict[str, list[tuple[float, float, float]]] = {}
    for r in rows:
        if r["clutter"] != clutter:
            continue
        out.setdefault(r["configuration"], []).append((float(r["tilt_deg"]), float(r["total_median_m"]), float(r["within_1sigma"])))
    for pts in out.values():
        pts.sort()
    return out


@register_figure(
    "wp6_tilt_sweep",
    description="WP6 close-out: total height sigma and the share of points within 1 sigma against the tilt of the isodensity surfaces, 0 to 10 deg.",
    inputs=(_TILT_SWEEP,),
    status="implemented",
    produced_by="tss study wp6_tilt_sweep (reference wp6_startdefaults_tilt_sweep)",
)
def _fig_wp6_tilt_sweep(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Median total height sigma, lateral bound included, and (b) the share of height errors within 1 sigma, against the tilt, for
    the control and the 900 and 1400 km A1 configurations (all six Chapman cases, clutter on).  Colour is the altitude, the line is
    the antenna length (solid 5 m, dashed 10 m, dash-dot 20 m, dotted 40 m).  The bars along the top are the expected tilts."""
    from matplotlib.transforms import blended_transform_factory

    from tss.config import repo_root
    from tss.figures import style
    from tss.l4_retrieval.tilt_sweep import EXPECTED_TILTS

    got = tilt_series(read_table(repo_root() / _TILT_SWEEP if source is None else source))
    style.use()
    fig, axes = style.figure(1, 2, figsize=(6.8, 3.4), gridspec_kw={"wspace": 0.3})
    dashes = {5: "-", 10: "--", 20: "-.", 40: ":"}
    for name, pts in sorted(got.items()):
        if name == "leo_500km_single":
            color, ls, label = style.INK_MUTED, "-", "500 km, 5 m"
        else:
            alt, ant = int(name.split("_")[2].removesuffix("km")), int(name.rsplit("_", 1)[1].removesuffix("m"))
            color, ls = (style.SERIES[0] if alt == 900 else style.SERIES[1]), dashes[ant]
            label = f"{alt} km, {ant} m"
        for ax, k in ((axes[0], 1), (axes[1], 2)):
            ax.plot([p[0] for p in pts], [p[k] for p in pts], ls, color=color, label=label, zorder=3)
    axes[0].set_yscale("log")
    axes[0].set_ylim(900.0, 4.5e4)   # head room, so that the bars of the expected tilts clear the curves
    axes[0].set_ylabel("total height sigma, median (m)")
    axes[1].set_ylabel("share of points within 1 sigma")
    axes[1].set_ylim(0.0, 1.2)
    axes[1].set_yticks([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
    for ax in axes:
        ax.set_xlim(0.0, 10.0)
        ax.set_xlabel("tilt of the isodensity surfaces (deg)")
        style.grid(ax)
        tr = blended_transform_factory(ax.transData, ax.transAxes)
        for i, (_, lo, hi, _src) in enumerate(EXPECTED_TILTS):
            ax.hlines(0.985 - 0.02 * i, lo, hi, transform=tr, color=style.INK, linewidth=2.0, alpha=0.55, zorder=4)
    axes[0].set_title("(a) total sigma", loc="left", fontsize=10)
    axes[1].set_title("(b) coverage by the sigma", loc="left", fontsize=10)
    handles, labels = axes[0].get_legend_handles_labels()
    order = sorted(range(len(labels)), key=lambda i: (int(labels[i].split(" km")[0]), int(labels[i].split(", ")[1].removesuffix(" m"))))
    fig.legend([handles[i] for i in order], [labels[i] for i in order], frameon=False, fontsize=7, ncol=3, handlelength=3.0,
               loc="upper center", bbox_to_anchor=(0.5, 0.0))
    return style.savefig(fig, Path(out) / "wp6_tilt_sweep", formats=("pdf", "png"))


_F4_PASSES = "data/reference/wp6_f4_stage_b/wp6_f4_passes.csv"
_F4_JSON = "data/reference/wp6_f4_stage_b/wp6_f4_stage_b.json"
F4_FIGURE_ROWS = (("as_built", "as built"), ("xo_bridge_moving", "order, bridge, moving start"),
                  ("xo_bridge_moving_trace_end", "the same and trace_end (same found share)"))
F4_LINE_LABELS = (("found_median", "found, median pass"), ("found_q25", "found, lower quartile"), ("above_top", "O above TOPIST's top"),
                  ("start", "first O within 10 %"), ("fof2", "cusp foF2 within 15 %"))


def f4_found_by_pass(rows: list[dict[str, str]], row: str) -> list[float]:
    """The found share of each pass of one row of ``wp6_f4_passes.csv``, sorted from the largest, as percent."""
    return sorted((100.0 * float(r["found_o"]) for r in rows if r["row"] == row and not r["error"]), reverse=True)


@register_figure(
    "wp6_f4_stage_b",
    description="F4 close: how much of TOPIST's O trace the tracker finds, per pass, and the five exit lines for three settings.",
    inputs=(_F4_PASSES, _F4_JSON),
    status="implemented",
    produced_by="tss study wp6_f4_stage_b (reference wp6_f4_stage_b)",
)
def _fig_wp6_f4_stage_b(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The share of TOPIST's O samples with a tracked O sample within one 15 km cell, pass by pass (sorted), for the tracker
    as built, with the order, bridge and moving-start switches, and with trace_end as well; the 50 % line is the median-pass
    exit line.  (b) The five exit lines for the same three settings: the value (dots) and the line (bar).  Source: the pinned
    ``wp6_f4_stage_b`` folder (``source`` is its directory)."""
    import json

    from tss.config import repo_root
    from tss.figures import style

    base = repo_root() / "data/reference/wp6_f4_stage_b" if source is None else Path(source)
    rows = read_table(base / "wp6_f4_passes.csv")
    scores = json.loads((base / "wp6_f4_stage_b.json").read_text(encoding="utf-8"))["scores"]
    style.use()
    fig, axes = style.figure(1, 2, figsize=(10.0, 3.6), gridspec_kw={"wspace": 0.75, "width_ratios": [1.0, 1.0]})
    a, b = axes
    for color, (name, label) in zip(style.SERIES, F4_FIGURE_ROWS, strict=False):
        y = f4_found_by_pass(rows, name)
        a.plot(range(1, len(y) + 1), y, "--" if name.endswith("trace_end") else "-", color=color, label=label, zorder=3)
    a.axhline(50.0, color=style.INK_MUTED, linestyle=":", linewidth=1.2, zorder=2)
    a.text(1.0, 51.5, "50 % (median pass)", fontsize=8, color=style.INK_MUTED)
    a.set_xlabel("pass, sorted by found share")
    a.set_ylabel("TOPIST O samples found (%)")
    a.set_ylim(0.0, 100.0)
    a.set_title("(a) found share, pass by pass", loc="left", fontsize=10)
    a.legend(frameon=False, fontsize=7.5, loc="upper right")
    style.grid(a)
    ys = list(range(len(F4_LINE_LABELS)))[::-1]
    for k, (key, _label) in zip(ys, F4_LINE_LABELS, strict=True):
        thr = 100.0 * scores["as_built"]["lines"][key]["threshold"]
        b.plot([thr, thr], [k - 0.32, k + 0.32], color=style.INK_MUTED, linewidth=2.2, zorder=2)
        for j, (color, (name, _)) in enumerate(zip(style.SERIES, F4_FIGURE_ROWS, strict=False)):
            b.plot([100.0 * scores[name]["lines"][key]["value"]], [k + (1 - j) * 0.2], "o", color=color, zorder=3)
    b.set_yticks(ys, [label for _, label in F4_LINE_LABELS])
    b.set_xlim(0.0, 100.0)
    b.set_xlabel("per cent (bar: the line; meet it at or above, except O above top: at or below)")
    b.xaxis.label.set_fontsize(7.5)
    b.set_title("(b) the five exit lines", loc="left", fontsize=10)
    style.grid(b)
    return style.savefig(fig, Path(out) / "wp6_f4_stage_b", formats=("pdf", "png"))


_ISR_CENSUS = "data/reference/isr_echo_census/census.csv"
_ISR_EXAMPLES = "data/reference/isr_echo_census/examples.npz"
_ISR_CLASSES = (
    ("reaches", "Echo reaches 0.85 of radar $f_oF_2$"),
    ("ends_below", "Echo ends below that"),
    ("no_echo", "No ionospheric echo seen"),
    ("sweep_short", "Recorded sweep stops short"),
    ("no_frequencies", "File has no frequency values"),
)


@register_figure(
    "isr_echo_census",
    description=(
        "What the radar-coincident ISIS ionograms contain, and where the tracked echo ends against where the "
        "visible echo ends."
    ),
    inputs=(_ISR_CENSUS,),
    status="implemented",
    produced_by="tss study isr_echo_census",
)
def _fig_isr_echo_census(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Ionograms by class and satellite.  (b) Highest tracked frequency against the hand-read end of the visible
    echo, each over the radar's foF2; the band is 15 % about equality.  Source: ``census.csv``."""
    import numpy as np

    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _ISR_CENSUS if source is None else source)
    style.use()
    fig, axes = style.figure(2, 1, figsize=(6.5, 7.8), gridspec_kw={"height_ratios": [1, 2.2]})
    sats = (("isis1", "ISIS-1", 0, "o"), ("isis2", "ISIS-2", 1, "^"))
    ax = axes[0]
    y = np.arange(len(_ISR_CLASSES))[::-1]
    left = np.zeros(len(_ISR_CLASSES))
    for key, label, slot, _ in sats:
        n = np.array([sum(r["data_class"] == c and r["satellite"] == key for r in rows) for c, _ in _ISR_CLASSES])
        ax.barh(y, n, left=left, color=style.SERIES[slot],
                label=f"{label} ({sum(r['satellite'] == key for r in rows)})")
        left += n
    for yy, n in zip(y, left, strict=True):
        ax.text(n + 1, yy, f"{int(n)} ({100 * n / max(len(rows), 1):.0f} %)", va="center", fontsize=8)
    ax.set_yticks(y, [label for _, label in _ISR_CLASSES])
    ax.set_xlim(0, max(left.max(), 1) * 1.27)
    ax.set_xlabel("number of ionograms")
    ax.set_title(f"(a) What the {len(rows)} radar-coincident ionograms contain")
    ax.legend(loc="lower right")
    ax = axes[1]
    x = np.array([0.0, 1.8])
    ax.fill_between(x, 0.85 * x, 1.15 * x, color="0.85", zorder=0, label="within 15 %")
    ax.plot(x, x, color=style.INK_2, linewidth=0.8, label="tracked end = echo end")
    for key, label, slot, marker in sats:
        sel = [r for r in rows if r["satellite"] == key and r["echo_end_mhz"] not in ("", "nan")
               and r["tracked_end_mhz"] not in ("", "nan")]
        fo = [float(r["radar_fof2_mhz"]) for r in sel]
        ax.plot([float(r["echo_end_mhz"]) / f for r, f in zip(sel, fo, strict=True)],
                [float(r["tracked_end_mhz"]) / f for r, f in zip(sel, fo, strict=True)],
                linestyle="none", marker=marker, markersize=4.5, color=style.SERIES[slot], alpha=0.8,
                label=f"{label} ({len(sel)})")
    ax.axvline(0.85, color=style.INK_2, linestyle=":", linewidth=1.0)
    ax.text(0.86, 1.74, "0.85 of radar $f_oF_2$", fontsize=8, va="top")
    ax.set_xlim(0, 1.8)
    ax.set_ylim(0, 1.8)
    ax.set_aspect("equal")
    ax.set_xlabel("highest frequency of visible echo / radar $f_oF_2$")
    ax.set_ylabel("highest tracked frequency / radar $f_oF_2$")
    ax.set_title("(b) Where the tracked echo ends against where the visible echo ends")
    ax.legend(loc="upper left", fontsize=8)
    fig.tight_layout(h_pad=1.5)
    return style.savefig(fig, Path(out) / "isr_echo_census", formats=("pdf", "png"))


@register_figure(
    "isr_echo_examples",
    description="Six recorded ISIS ionograms with the tracked samples, the tracker's foF2 and the radar's foF2.",
    inputs=(_ISR_EXAMPLES, _ISR_CENSUS),
    status="implemented",
    produced_by="tss study isr_echo_census",
)
def _fig_isr_echo_examples(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Two tracked well, one the tracker leaves early, one whose echo ends below the radar's foF2, one with no echo
    and one whose recorded sweep stops short.  ``source`` is the run directory.  Source: ``examples.npz`` and
    ``census.csv``."""
    import numpy as np
    from matplotlib.lines import Line2D

    from tss.config import repo_root
    from tss.figures import style

    run = repo_root() / Path(_ISR_CENSUS).parent if source is None else Path(source)
    rows = read_table(run / "census.csv")
    if not (run / "examples.npz").exists():
        raise FileNotFoundError(str(run / "examples.npz"))
    data = np.load(run / "examples.npz")
    panels = (("a", "1978154T184401", "(a) Tracks well"), ("b", "1981267T072848", "(b) Tracks well"),
              ("c", "1978134T194031", "(c) Tracker stops before the echo ends"),
              ("d", "1981300T234723", "(d) Echo ends below radar $f_oF_2$"),
              ("e", "1979083T165304", "(e) No echo, tracker still reports $f_oF_2$"),
              ("f", "1981350T082943", "(f) Recorded sweep stops short"))
    style.use()
    fig, axes = style.figure(3, 2, figsize=(6.8, 8.6))
    for ax, (key, stamp, title) in zip(axes.ravel(), panels, strict=True):
        r = next(r for r in rows if r["file"].startswith(stamp))
        fof2, fo = float(r["radar_fof2_mhz"]), float(r["tracker_fof2_mhz"])
        ax.pcolormesh(data[f"{key}_freq_mhz"], data[f"{key}_range_km"], data[f"{key}_level_db"].T.astype(float),
                      shading="nearest", cmap="Greys", vmin=6, vmax=30, rasterized=True)
        ax.plot(data[f"{key}_path_mhz"], data[f"{key}_path_km"], linestyle="none", marker="o", markersize=1.3,
                markeredgewidth=0, color="red", alpha=0.8)
        ax.axvline(fof2, color="tab:blue", linestyle="--", linewidth=1.2)
        if math.isfinite(fo):
            ax.axvline(fo, color="red", linewidth=1.0)
        ax.set_xlim(0, 1.25 * fof2)
        ax.set_ylim(0, 3400)
        name = "ISIS-" + r["satellite"][-1]
        ax.set_title(f"{title}\n{name} {stamp}, {r['radar']} {r['distance_km']} km", fontsize=9)
        said = f"tracker {fo:.1f} MHz" if math.isfinite(fo) else "no estimate"
        ax.text(0.97, 0.95, f"radar {fof2:.1f} MHz\n{said}", transform=ax.transAxes, ha="right", va="top", fontsize=8,
                bbox={"fc": "white", "ec": "0.6", "alpha": 0.9, "pad": 2})
    for ax in axes[-1]:
        ax.set_xlabel("frequency (MHz)")
    for ax in axes[:, 0]:
        ax.set_ylabel("virtual range (km)")
    handles = [Line2D([], [], marker="o", linestyle="none", color="red", markersize=4, label="tracked echo"),
               Line2D([], [], color="red", label="tracker $f_oF_2$"),
               Line2D([], [], color="tab:blue", linestyle="--", label="radar $f_oF_2$")]
    fig.legend(handles=handles, loc="lower center", ncol=3, frameon=False)
    fig.tight_layout(rect=(0, 0.035, 1, 1), h_pad=1.0)
    return style.savefig(fig, Path(out) / "isr_echo_examples", formats=("pdf", "png"))


_V2_ROWS = "data/reference/wp2_raytrace_v2_rule/wp2_raytrace_v2_rows.csv"


@register_figure(
    "wp2_raytrace_v2",
    description=(
        "The V2 case for L1: the analytic tier against PHaRLAP at vertical incidence, the group range difference and "
        "the absorption ratio."
    ),
    inputs=(_V2_ROWS,),
    status="implemented",
    produced_by="tss study wp2_raytrace_v2",
)
def _fig_wp2_raytrace_v2(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Virtual range, PHaRLAP minus analytic, against the retardation (virtual range over the geometric range to
    the reflection point), O and X with the field and O with no field.  The band is one range cell, 1 km.  Most rows
    are in the band, and the spread widens above a retardation of about 2, toward the cutoff.  (b) The ratio of PHaRLAP's absorption to the
    analytic tier's against frequency: 1 with no field, above 1 with it.  Source: ``wp2_raytrace_v2_rows.csv``."""
    import numpy as np

    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _V2_ROWS if source is None else source)
    rows = [r for r in rows if r["range_diff_km"] not in ("", "nan")]

    def pick(mode: str, field: bool):
        sel = [r for r in rows if r["mode"] == mode and (r["field"] == "True") == field]
        return (np.array([float(r["retardation"]) for r in sel]), np.array([float(r["range_diff_km"]) for r in sel]),
                np.array([float(r["freq_mhz"]) for r in sel]),
                np.array([float(r["pharlap_absorption_db"]) / float(r["analytic_absorption_db"])
                          if float(r["analytic_absorption_db"]) > 0.05 else np.nan for r in sel]))

    series = (("O, with the field", "O", True, 0, "o"), ("X, with the field", "X", True, 1, "^"),
              ("O, no field", "O", False, 2, "s"))
    style.use()
    fig, axes = style.figure(2, 1, figsize=(6.6, 7.4))
    ax = axes[0]
    ax.axhspan(-1.0, 1.0, color="0.88", zorder=0, label="one range cell (1 km)")
    for label, mode, field, slot, marker in series:
        ret, diff, _, _ = pick(mode, field)
        ax.plot(ret, diff, linestyle="none", marker=marker, markersize=3.5, alpha=0.65, markeredgewidth=0,
                color=style.SERIES[slot], label=f"{label} ({len(ret)})")
    ax.set_xscale("log")
    ax.set_yscale("symlog", linthresh=1.0)
    ax.set_xlabel("retardation (virtual range / geometric range to the reflection point)")
    ax.set_ylabel("PHaRLAP minus analytic (km)")
    ax.set_title("(a) Virtual range, PHaRLAP against the analytic tier")
    ax.legend(loc="upper right", fontsize=8)
    style.grid(ax)
    ax = axes[1]
    for label, mode, field, slot, marker in series:
        _, _, f, ratio = pick(mode, field)
        ax.plot(f, ratio, linestyle="none", marker=marker, markersize=3.5, alpha=0.65, markeredgewidth=0,
                color=style.SERIES[slot], label=label)
    ax.axhline(1.0, color=style.INK_2, linewidth=0.8)
    ax.set_yscale("log")
    ax.set_xlabel("frequency (MHz)")
    ax.set_ylabel("PHaRLAP / analytic absorption")
    ax.set_title("(b) Absorption: the analytic tier has no magnetic field")
    ax.legend(loc="upper right", fontsize=8)
    style.grid(ax)
    fig.tight_layout(h_pad=1.5)
    return style.savefig(fig, Path(out) / "wp2_raytrace_v2", formats=("pdf", "png"))


_I3_ROWS = "data/reference/wp2_p1_iri3d_lateral/wp2_p1_iri3d_rows.csv"


@register_figure(
    "wp2_p1_iri3d_lateral",
    description=(
        "The lateral offset of a vertical sounding through the 3-D IRI grid: the analytic offset against PHaRLAP's through "
        "a uniform and the 3-D ionosphere, and the first-order gradient estimate against PHaRLAP's field-free shift."
    ),
    inputs=(_I3_ROWS,),
    status="implemented",
    produced_by="tss study wp2_p1_iri3d_lateral",
)
def _fig_wp2_p1_iri3d_lateral(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Top, (a) to (f): the north offset of the reflection point against the sounding frequency, O above X, at 15, 45 and 70
    degrees north.  The analytic offset and PHaRLAP's through the uniform ionosphere agree.  Through IRI's 3-D grid the
    reflection point moves by the gradient term, a fraction of the offset for O and as much as the offset for X at 15
    degrees north.  Bottom, (g): the first-order, field-free estimate of that term against PHaRLAP's field-free shift, the
    12 cases, with the line of equality.  Source: ``wp2_p1_iri3d_rows.csv``."""
    import matplotlib.pyplot as plt
    import numpy as np

    from tss.config import repo_root
    from tss.figures import style

    rows = read_table(repo_root() / _I3_ROWS if source is None else source)
    style.use()
    fig = plt.figure(figsize=(9.6, 8.6))
    gs = fig.add_gridspec(3, 3, height_ratios=[1.0, 1.0, 1.1])
    lats = sorted({float(r["lat_deg"]) for r in rows})
    letters = iter("abcdef")
    for i, mode in enumerate(("O", "X")):
        for j, lat in enumerate(lats):
            ax = fig.add_subplot(gs[i, j])
            sel = sorted((r for r in rows if r["mode"] == mode and float(r["lat_deg"]) == lat), key=lambda r: float(r["freq_mhz"]))
            fr = np.array([float(r["freq_mhz"]) for r in sel])
            for key, label, slot, marker in (("analytic", "analytic", 3, ""), ("uniform", "PHaRLAP, uniform", 0, "s"),
                                             ("iri3d", "PHaRLAP, 3-D IRI", 1, "o")):
                y = np.array([float(r[f"{key}_north_m"]) for r in sel]) / 1e3
                ax.plot(fr, y, color=style.SERIES[slot], marker=marker, markersize=4.5, linewidth=1.2 if not marker else 0.8,
                        linestyle="-" if not marker else "none", label=label)
            ax.axhline(0.0, color=style.INK_2, linewidth=0.6)
            ax.set_title(f"({next(letters)}) {mode} wave, {lat:.0f} deg N", fontsize=9)
            if j == 0:
                ax.set_ylabel("north offset (km)")
            if i == 1:
                ax.set_xlabel("frequency (MHz)")
            if i == 0 and j == 0:
                ax.legend(fontsize=7.5, loc="best")
            style.grid(ax)
    ax = fig.add_subplot(gs[2, :])
    o_rows = [r for r in rows if r["mode"] == "O"]
    for slot, lat in enumerate(lats):
        sel = [r for r in o_rows if float(r["lat_deg"]) == lat]
        ax.plot([float(r["nofield_shift_north_m"]) / 1e3 for r in sel], [float(r["estimate_north_m"]) / 1e3 for r in sel],
                linestyle="none", marker="o", markersize=5, color=style.SERIES[slot], label=f"{lat:.0f} deg N")
    lim = np.array(ax.get_xlim() + ax.get_ylim())
    lo, hi = float(lim.min()), float(lim.max())
    ax.plot([lo, hi], [lo, hi], color=style.INK_2, linewidth=0.8, label="equal")
    ax.set_xlabel("PHaRLAP field-free shift from IRI's gradients, north (km)")
    ax.set_ylabel("first-order estimate (km)")
    ax.set_title("(g) The gradient term: an independent first-order estimate against PHaRLAP", fontsize=9)
    ax.legend(fontsize=8, loc="upper left")
    style.grid(ax)
    fig.tight_layout(h_pad=1.4)
    return style.savefig(fig, Path(out) / "wp2_p1_iri3d_lateral", formats=("pdf", "png"))


@register_figure(
    "offvertical_truth",
    description="Off-vertical truth echoes: a bubble wall at three distances, and a tilted layer at three tilts.",
    status="implemented",
    produced_by="tss.l1_propagation.offvertical (A1 of the oblique-echo plan); no run is read",
)
def _fig_offvertical_truth(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The vertical ordinary trace and the wall echoes of a planar wall 30, 60 and 120 km from the spacecraft inside
    a depletion whose density is a tenth of the ambient one.  (b) The vertical trace and a tilted layer at 0, 5 and 10
    degrees.  Chapman truth, 700 km, field-free ordinary mode in every row.  ``source`` is not used."""
    import numpy as np

    from tss.constants import C_LIGHT
    from tss.figures import style
    from tss.interfaces import PlatformState
    from tss.l1_propagation import offvertical as ov
    from tss.l1_propagation.analytic import AnalyticPropagation
    from tss.registry import build

    alt = np.linspace(150.0e3, 1000.0e3, 1701)
    state = build("l0", "chapman").state_at(0.0, 0.0, "2026-01-01T12:00:00Z", alt)
    platform = PlatformState(alt_m=700.0e3, lat_deg=0.0, lon_deg=0.0, velocity_ned_mps=np.zeros(3))
    freq = np.arange(0.2e6, 7.0e6, 0.025e6)
    rng = np.random.default_rng(0)
    vert = AnalyticPropagation(modes=("O",), group_index="field_free").echoes(state, platform, freq, rng)
    ok = np.isfinite(vert.group_delay_s)

    def km(e):
        return np.asarray(e.group_delay_s) * C_LIGHT / 2.0e3

    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(10.0, 4.6), sharey=True)
    for ax in (a, b):
        ax.plot(vert.freq_hz[ok] / 1e6, km(vert)[ok], color=style.INK, linewidth=1.6, label="vertical, O")
        style.grid(ax)
        ax.set_xlabel("sounding frequency (MHz)")
    for k, dist_km in enumerate((30.0, 60.0, 120.0)):
        wall = ov.BubbleWall(distance_m=dist_km * 1e3, scale_length_m=10.0e3, density_ratio=10.0)
        e = ov.off_vertical_echoes(state, platform, freq, structure=wall)
        a.plot(e.freq_hz / 1e6, km(e), color=style.SERIES[k], linewidth=1.6, label=f"wall at {dist_km:g} km")
    for k, tilt in enumerate((0.0, 5.0, 10.0)):
        e = ov.off_vertical_echoes(state, platform, freq, structure=ov.TiltedLayer(tilt_deg=tilt))
        b.plot(e.freq_hz / 1e6, km(e), color=style.SERIES[k], linewidth=1.6,
                    linestyle="--" if tilt == 0.0 else "-", label=f"layer tilted {tilt:g} deg")
    a.set_ylabel("virtual range (km)")
    a.set_ylim(0.0, 600.0)
    a.set_title("(a) bubble wall, N_out / N_in = 10, scale length 10 km", fontsize=9.5, loc="left")
    b.set_title("(b) tilted layer, echo replaces the vertical trace", fontsize=9.5, loc="left")
    a.legend(fontsize=8.5, frameon=False, loc="lower right")
    b.legend(fontsize=8.5, frameon=False, loc="lower right")
    style.caption(fig, "Truth rows of tss.l1_propagation.offvertical: infinite smooth plane, specular upper bound, "
                       "ordinary mode without the field.  Not a measurement of any real bubble.")
    return style.savefig(fig, Path(out) / "offvertical_truth", formats=("pdf", "png"))


_WP7_SWEEP = "data/reference/wp7_p3_sweep/trade_space_cells.csv"
_WP7_40M = "data/reference/wp7_p3_sweep_40m_startrule/trade_space_cells.csv"
_WP7_DEFAULTS = "data/reference/wp7_p3_sweep_defaults2/trade_space_cells.csv"
_WP7_REFINE = "data/reference/wp7_p3_refine_borderline"
_WP7_REFINE_CELLS = f"{_WP7_REFINE}/trade_space_cells.csv"
_WP7_ANTENNAS = (5, 10, 20, 40)
_WP7_ALTITUDES = (500, 700, 900, 1400)


def wp7_replace_rows(base: list[dict[str, str]], refined: list[dict[str, str]], key: tuple[str, ...]) -> list[dict[str, str]]:
    """``base`` without the rows whose ``key`` columns match a row of ``refined``, then the ``refined`` rows."""
    keys = {tuple(r[k] for k in key) for r in refined}
    return [r for r in base if tuple(r[k] for k in key) not in keys] + list(refined)


def wp7_final_cells(root: Path | None = None) -> list[dict[str, str]]:
    """Every cell row of the final WP7 trade-space state: `wp7_p3_sweep_defaults2`, the 17 borderline crossed cells replaced by their
    400-scene rows of `wp7_p3_refine_borderline` (matched on ``cell``).  The slice and Chapman cells are the defaults2 rows."""
    from tss.config import repo_root

    root = root or repo_root()
    base = read_table(root / _WP7_DEFAULTS)
    refined = {r["cell"]: r for r in read_table(root / _WP7_REFINE_CELLS)}
    return [refined.get(r["cell"], r) for r in base]


def wp7_final_records(root: Path | None = None) -> list[dict[str, str]]:
    """The requirement records of the final state: every `wp7_p3_sweep_defaults2` record outside the 17 refined cells, then the
    `wp7_p3_refine_borderline` records of those cells."""
    from tss.config import repo_root

    root = root or repo_root()
    return wp7_replace_rows(read_table(root / _WP7_RECORDS), read_table(root / _WP7_REFINE_RECORDS), ("cell",))


def wp7_o3_pairs(cells: list[dict[str, str]]) -> list[dict[str, str]]:
    """The O3 pairs (the O1 and O2 planes flown together) of a cells table, as `tss.studies.trade_space.o3_pairs` makes them: one row per
    altitude, antenna length and solar case, closing when neither cell has a failing requirement."""
    by = {(int(r["altitude_km"]), int(r["antenna_length_m"]), r["solar"], r["orbit_class"]): r
          for r in cells if r["slice"] in ("False", "false", "", "0") and r["orbit_class"] in ("O1", "O2")}
    out = []
    for (alt, ant, solar, cls), r1 in sorted(by.items()):
        r2 = by.get((alt, ant, solar, "O2"))
        if cls != "O1" or r2 is None:
            continue
        binding = ";".join(sorted({x for x in (r1["binding"], r2["binding"]) if x}))
        out.append({"altitude_km": str(alt), "antenna_length_m": str(ant), "solar": solar, "label_o1": r1["label"], "label_o2": r2["label"],
                    "failing_o1": r1["failing"], "failing_o2": r2["failing"], "closes": str(not (r1["failing"] or r2["failing"])),
                    "binding": binding})
    return out


def wp7_final_o3(root: Path | None = None) -> list[dict[str, str]]:
    """The O3 pairs of the final state, made from the final cells: a pair with one refined cell (900 km 5 m O2 minimum, for one) takes that
    cell's 400-scene row and its partner's defaults2 row, so the pair is replaced whether the refine pin holds it or not."""
    return wp7_o3_pairs(wp7_final_cells(root))


def wp7_crossed_cells(sweep: list[dict[str, str]], rerun: list[dict[str, str]]) -> dict[tuple[int, int, str, str], dict[str, str]]:
    """The 64 crossed cells of the sweep keyed ``(altitude_km, antenna_m, orbit_class, solar)``, the 16 cells of ``rerun`` replacing their own."""
    out: dict[tuple[int, int, str, str], dict[str, str]] = {}
    for r in sweep:
        if r["slice"] in ("False", "false", "", "0") and r["orbit_class"] in ("O1", "O2"):
            out[(int(r["altitude_km"]), int(r["antenna_length_m"]), r["orbit_class"], r["solar"])] = r
    for r in rerun:
        key = (int(r["altitude_km"]), int(r["antenna_length_m"]), r["orbit_class"], r["solar"])
        if key in out:
            out[key] = r
    return out


def wp7_closing_counts(cells: dict[tuple[int, int, str, str], dict[str, str]]) -> dict[tuple[int, int], int]:
    """How many of the four orbit and solar cases of each altitude and antenna carry a label that starts with ``closes``."""
    counts: dict[tuple[int, int], int] = {}
    for (alt, ant, _cl, _sol), r in cells.items():
        counts[(alt, ant)] = counts.get((alt, ant), 0) + int(r["label"].startswith("closes"))
    return counts


@register_figure(
    "wp7_p3_closing",
    description="WP7 P3: how many of the four orbit and solar cases close at threshold, by altitude and antenna, and the SCI-07 share at threshold, on the tracker defaults of 29 December 2026 with `ring_partner` and the 17 borderline cells at 400 scenes (the stored sweep dotted).",
    inputs=(_WP7_DEFAULTS, _WP7_REFINE_CELLS, _WP7_SWEEP),
    status="implemented",
    produced_by="tss study trade_space (references wp7_p3_sweep_defaults2, wp7_p3_refine_borderline, wp7_p3_sweep)",
)
def _fig_wp7_p3_closing(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Number of the four cases (O1 and O2, solar minimum and maximum) whose cell closes at threshold, altitude against antenna
    length, on the whole sweep rerun with the tracker defaults and `ring_partner` (`wp7_p3_sweep_defaults2`), the 17 borderline cells taken from
    their 400-scene rerun (`wp7_p3_refine_borderline`).  (b) The SCI-07 share at threshold, mean of the
    four cases, against antenna length, one line per altitude: solid for the defaults, dotted for the stored sweep (`wp7_p3_sweep`)."""
    from tss.config import repo_root
    from tss.figures import style

    root = repo_root()
    cells = wp7_crossed_cells(wp7_final_cells(root) if source is None else read_table(source), [])
    stored = wp7_crossed_cells(read_table(root / _WP7_SWEEP), [])
    counts = wp7_closing_counts(cells)
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.2, 3.3), gridspec_kw={"wspace": 0.35})
    grid = [[counts[(alt, ant)] for alt in _WP7_ALTITUDES] for ant in _WP7_ANTENNAS]
    a.imshow(grid, cmap=style.sequential("blue"), vmin=0, vmax=4, aspect="auto", origin="upper")
    for i, row in enumerate(grid):
        for j, n in enumerate(row):
            a.text(j, i, f"{n}/4", ha="center", va="center", fontsize=9, color=style.INK if n < 3 else "white")
    a.set_xticks(range(len(_WP7_ALTITUDES)), [str(x) for x in _WP7_ALTITUDES])
    a.set_yticks(range(len(_WP7_ANTENNAS)), [str(x) for x in _WP7_ANTENNAS])
    a.set_xlabel("altitude (km)")
    a.set_ylabel("antenna length (m)")
    a.set_title("(a) cases that close at threshold", loc="left", fontsize=9.5)
    for k, alt in enumerate(_WP7_ALTITUDES):
        ys, ys0 = [], []
        for ant in _WP7_ANTENNAS:
            vals = [float(r["sci07_share_threshold"]) for (al, an, _c, _s), r in cells.items() if al == alt and an == ant]
            ys.append(sum(vals) / len(vals))
            vals0 = [float(r["sci07_share_threshold"]) for (al, an, _c, _s), r in stored.items() if al == alt and an == ant]
            ys0.append(sum(vals0) / len(vals0))
        b.plot(_WP7_ANTENNAS, ys0, ":", color=style.SERIES[k], linewidth=1.0, zorder=2)
        b.plot(_WP7_ANTENNAS, ys, "-o", color=style.SERIES[k], markersize=3.5, label=f"{alt} km", zorder=3)
    b.axhline(0.95, color=style.INK_MUTED, linestyle="--", linewidth=1.0, zorder=2)
    b.set_xscale("log")
    b.set_xticks(_WP7_ANTENNAS, [str(x) for x in _WP7_ANTENNAS])
    b.minorticks_off()
    b.set_ylim(0.3, 1.02)
    b.set_xlabel("antenna length (m)")
    b.set_ylabel("SCI-07 share at threshold")
    b.set_title("(b) share, mean of four cases (dotted: stored sweep)", loc="left", fontsize=9.5)
    b.legend(frameon=False, fontsize=8, loc="lower left")
    style.grid(b)
    fig.subplots_adjust(bottom=0.27)
    style.caption(fig, "wp7_p3_sweep_defaults2; 17 borderline cells at 700 and 900 km are the 400-scene rows of wp7_p3_refine_borderline.", y=0.03)
    return style.savefig(fig, Path(out) / "wp7_p3_closing", formats=("pdf", "png"))


@register_figure(
    "wp7_p3_40m_startrule",
    description="WP7 P3: the SCI-05 and SCI-07 shares at threshold of the 16 crossed 40 m cells in three states: the stored sweep (start rule off), the rerun with start_support on, and the sweep on the tracker defaults.",
    inputs=(_WP7_SWEEP, _WP7_40M, _WP7_DEFAULTS),
    status="implemented",
    produced_by="tss study trade_space (references wp7_p3_sweep, wp7_p3_sweep_40m_startrule, wp7_p3_sweep_defaults2)",
)
def _fig_wp7_p3_40m_startrule(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Three bars for each of the 16 crossed 40 m cells: the share in the stored sweep (grey, start rule off), with `start_support` on
    (light blue) and on the tracker defaults of 29 December 2026 with `ring_partner` (blue), SCI-05 left and SCI-07 right, the 0.95 bar dashed.  Same
    scenes and seeds in all three."""
    from tss.config import repo_root
    from tss.figures import style

    root = repo_root()
    old = {r["cell"]: r for r in read_table(root / _WP7_SWEEP if source is None else source)}
    mid = {r["cell"]: r for r in read_table(root / _WP7_40M)}
    new = {r["cell"]: r for r in read_table(root / _WP7_DEFAULTS) if r["cell"] in mid}
    names = sorted(new, key=lambda c: (int(new[c]["altitude_km"]), new[c]["orbit_class"], new[c]["solar"]))
    style.use()
    fig, axes = style.figure(1, 2, figsize=(7.2, 3.6), sharey=True, gridspec_kw={"wspace": 0.08})
    x = list(range(len(names)))
    for ax, key, title in ((axes[0], "sci05_share_threshold", "(a) SCI-05"), (axes[1], "sci07_share_threshold", "(b) SCI-07")):
        ax.bar([i - 0.27 for i in x], [float(old[c][key]) for c in names], 0.27, color=style.INK_MUTED, label="stored sweep (rule off)", zorder=3)
        ax.bar(x, [float(mid[c][key]) for c in names], 0.27, color=style.sequential("blue")(0.45), label="start_support on", zorder=3)
        ax.bar([i + 0.27 for i in x], [float(new[c][key]) for c in names], 0.27, color=style.SERIES[0], label="defaults of 29 Dec", zorder=3)
        ax.axhline(0.95, color=style.INK, linestyle="--", linewidth=0.9, zorder=4)
        ax.set_xticks(x, [f"{new[c]['altitude_km']} {new[c]['orbit_class']} {new[c]['solar']}" for c in names], rotation=70, ha="right", fontsize=7)
        ax.set_ylim(0.3, 1.02)
        ax.set_title(title, loc="left", fontsize=9.5)
        style.grid(ax, "y")
    axes[0].set_ylabel("share at threshold")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, frameon=False, fontsize=8, ncol=3, loc="upper center", bbox_to_anchor=(0.5, 1.02))
    return style.savefig(fig, Path(out) / "wp7_p3_40m_startrule", formats=("pdf", "png"))


def root_path(source: str | Path | None, default: str) -> Path:
    """``source`` when given, else ``default`` under the repository root."""
    from tss.config import repo_root

    return Path(source) if source is not None else repo_root() / default


_WP7_RECORDS = "data/reference/wp7_p3_sweep_defaults2/trade_space_records.csv"
_WP7_REFINE_RECORDS = f"{_WP7_REFINE}/trade_space_records.csv"
_WP7_REFINE_O3 = f"{_WP7_REFINE}/trade_space_o3.csv"
_WP7_SURFACE_PANELS = (("O1", "min", "(a) O1, solar minimum"), ("O1", "max", "(b) O1, solar maximum"),
                       ("O2", "min", "(c) O2, solar minimum"), ("O2", "max", "(d) O2, solar maximum"))
_WP7_SLICE_ANTENNAS = (5, 20)


def wp7_ci_lower(text: str) -> float:
    """The lower end of a Wilson interval stored as ``"[lo, hi]"`` in a cells file."""
    return float(text.strip().strip("[]").split(",")[0])


def wp7_surface_cell(row: dict[str, str]) -> tuple[float, bool, bool]:
    """``(share, closes, sure)`` of one crossed cell: the lower of the SCI-05 and SCI-07 shares at threshold, whether the label starts with
    ``closes``, and whether the cell closes with the Wilson 95 per cent lower bound of both shares at or above 0.95."""
    share = min(float(row["sci05_share_threshold"]), float(row["sci07_share_threshold"]))
    closes = row["label"].startswith("closes")
    sure = closes and min(wp7_ci_lower(row["sci05_ci_threshold"]), wp7_ci_lower(row["sci07_ci_threshold"])) >= 0.95
    return share, closes, sure


@register_figure(
    "wp7_p3_surfaces",
    description="WP7 P3: the trade-space surfaces, altitude against antenna length for O1 and O2 at solar minimum and maximum: the lower of the SCI-05 and SCI-07 shares at threshold, the closing cells outlined, the sure ones dotted.",
    inputs=(_WP7_DEFAULTS, _WP7_REFINE_CELLS),
    status="implemented",
    produced_by="tss study trade_space (references wp7_p3_sweep_defaults2, wp7_p3_refine_borderline)",
)
def _fig_wp7_p3_surfaces(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """Four panels (O1 and O2, solar minimum and maximum), altitude across and antenna length down, the 64 crossed cells of the sweep on the
    tracker defaults and `ring_partner`, the 17 borderline cells at their 400-scene rows.  Colour and the printed value are the lower of the SCI-05 and SCI-07 shares at threshold; a heavy
    outline marks a cell whose label starts with ``closes``, and a dot a closing cell whose Wilson 95 per cent lower bound is at or above 0.95
    on both shares.  The 1400 km column is the goal altitude and is drawn, not hidden."""
    from matplotlib.patches import Rectangle

    from tss.figures import style

    cells = wp7_crossed_cells(wp7_final_cells() if source is None else read_table(source), [])
    style.use()
    fig, axes = style.figure(2, 2, figsize=(6.8, 6.7), gridspec_kw={"wspace": 0.12, "hspace": 0.4, "bottom": 0.2, "top": 0.96})
    cmap = style.sequential("blue")
    image = None
    for ax, (orbit, solar, title) in zip(axes.ravel(), _WP7_SURFACE_PANELS, strict=True):
        grid = [[wp7_surface_cell(cells[(alt, ant, orbit, solar)])[0] for alt in _WP7_ALTITUDES] for ant in _WP7_ANTENNAS]
        image = ax.imshow(grid, cmap=cmap, vmin=0.6, vmax=1.0, aspect="auto", origin="upper")
        for i, ant in enumerate(_WP7_ANTENNAS):
            for j, alt in enumerate(_WP7_ALTITUDES):
                share, closes, sure = wp7_surface_cell(cells[(alt, ant, orbit, solar)])
                ink = "white" if share >= 0.82 else style.INK
                ax.text(j, i + 0.08, f"{share:.2f}", ha="center", va="center", fontsize=8.5, color=ink)
                if closes:
                    ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor=style.INK, linewidth=2.0, zorder=4, clip_on=False))
                if sure:
                    ax.plot([j], [i - 0.27], "o", markersize=4.2, markerfacecolor="white", markeredgecolor=style.INK,
                            markeredgewidth=0.8, zorder=5)
        ax.set_xticks(range(len(_WP7_ALTITUDES)), [str(a) if a != 1400 else "1400\n(goal)" for a in _WP7_ALTITUDES], fontsize=8.5)
        ax.set_yticks(range(len(_WP7_ANTENNAS)), [str(a) for a in _WP7_ANTENNAS], fontsize=8.5)
        ax.set_xlabel("altitude (km)", fontsize=9)
        ax.set_title(title, loc="left", fontsize=9.5)
        ax.tick_params(length=0)
        for spine in ax.spines.values():
            spine.set_visible(False)
    for ax in axes[:, 0]:
        ax.set_ylabel("antenna length (m)", fontsize=9)
    cbar = fig.colorbar(image, ax=axes.ravel().tolist(), shrink=0.8, pad=0.025, aspect=30)
    cbar.set_label("lower of the SCI-05 and SCI-07 shares at threshold", fontsize=8.5)
    cbar.outline.set_visible(False)
    style.caption(fig, "Heavy outline: the label starts with 'closes'.  Dot: a closing cell whose Wilson 95 % lower bound\n"
                       "is at or above 0.95 on both shares.  1400 km is the goal altitude, drawn and not hidden.\n"
                       "The 64 crossed cells of wp7_p3_sweep_defaults2; the 17 borderline cells at 700 and 900 km\n"
                       "are the 400-scene rows of wp7_p3_refine_borderline.", y=0.03)
    return style.savefig(fig, Path(out) / "wp7_p3_surfaces", formats=("pdf", "png"))


_SLICE_SUFFIX = re.compile(r"_(p[\d.]+w|d[\d.]+ms)$")


def wp7_slice_series(rows: list[dict[str, str]], antenna_m: int, axis: str) -> list[tuple[float, float, float, float]]:
    """``[(x, share, lo, hi), ...]`` of the SCI-07 share at threshold at 900 km, O1, solar minimum, for one antenna: the crossed cell (1 W,
    26.8 ms) and the one-factor slices along ``axis`` (``"power_w"`` or ``"dwell_ms"``), sorted by ``x``.  ``lo`` and ``hi`` are the Wilson 95 per cent interval."""
    other = "dwell_ms" if axis == "power_w" else "power_w"
    base = {"power_w": 1.0, "dwell_ms": 26.8}[other]
    pts = []
    for r in rows:
        if (int(r["altitude_km"]), int(r["antenna_length_m"]), r["orbit_class"], r["solar"]) != (900, antenna_m, "O1", "min"):
            continue
        sliced = r["slice"] in ("True", "true", "1")
        if sliced and not _SLICE_SUFFIX.search(r["cell"]):
            continue
        if abs(float(r[other]) - base) > 1.0e-9:
            continue
        lo, hi = (float(v) for v in r["sci07_ci_threshold"].strip().strip("[]").split(","))
        pts.append((float(r[axis]), float(r["sci07_share_threshold"]), lo, hi))
    return sorted(pts)


@register_figure(
    "wp7_p3_slices",
    description="WP7 P3: the one-factor slices at 900 km, O1, solar minimum: the SCI-07 share at threshold against transmit power and against dwell, 5 and 20 m antennas, Wilson 95 per cent intervals.",
    inputs=(_WP7_DEFAULTS, _WP7_REFINE_CELLS),
    status="implemented",
    produced_by="tss study trade_space (references wp7_p3_sweep_defaults2, wp7_p3_refine_borderline)",
)
def _fig_wp7_p3_slices(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) SCI-07 share at threshold against transmit power (0.1, 0.25, 0.5 and 1 W at 26.8 ms) and (b) against dwell (13.4, 26.8 and 40.2 ms at
    1 W), 900 km, O1, solar minimum, the 5 and 20 m antennas.  The 1 W, 26.8 ms point is the crossed cell.  Bars are the Wilson 95 per cent
    interval of the share; the dashed line is 0.95."""
    from tss.figures import style

    rows = wp7_final_cells() if source is None else read_table(source)
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(6.8, 3.6), gridspec_kw={"wspace": 0.3, "bottom": 0.31, "top": 0.9}, sharey=True)
    for k, ant in enumerate(_WP7_SLICE_ANTENNAS):
        marker = ("o", "s")[k]
        for ax, axis in ((a, "power_w"), (b, "dwell_ms")):
            pts = wp7_slice_series(rows, ant, axis)
            x = [p[0] for p in pts]
            y = [p[1] for p in pts]
            err = [[p[1] - p[2] for p in pts], [p[3] - p[1] for p in pts]]
            ax.errorbar(x, y, yerr=err, fmt=f"-{marker}", color=style.SERIES[k], markersize=4, linewidth=1.3, capsize=2.5,
                        label=f"{ant} m antenna", zorder=3)
    for ax in (a, b):
        ax.axhline(0.95, color=style.INK_MUTED, linestyle="--", linewidth=1.0, zorder=2)
        style.grid(ax)
    a.set_xscale("log")
    a.set_xticks([0.1, 0.25, 0.5, 1.0], ["0.1", "0.25", "0.5", "1"])
    a.minorticks_off()
    a.set_xlabel("transmit power (W), dwell 26.8 ms")
    b.set_xticks([13.4, 26.8, 40.2])
    b.set_xlabel("dwell (ms), power 1 W")
    a.set_ylabel("SCI-07 share at threshold")
    a.set_ylim(0.15, 1.03)
    a.set_title("(a) against transmit power", loc="left", fontsize=9.5)
    b.set_title("(b) against dwell", loc="left", fontsize=9.5)
    a.legend(frameon=False, fontsize=8, loc="lower right")
    style.caption(fig, "900 km, O1, solar minimum.  Bars: Wilson 95 % interval.  Dashed: 0.95.\n"
                       "The 1 W, 26.8 ms point of each line is the crossed cell; the 20 m one is the 400-scene row of\n"
                       "wp7_p3_refine_borderline, every other point is 100 scenes (wp7_p3_sweep_defaults2).", y=0.03)
    return style.savefig(fig, Path(out) / "wp7_p3_slices", formats=("pdf", "png"))


def wp7_ins10_series(cells: dict[tuple[int, int, str, str], dict[str, str]], records: list[dict[str, str]],
                     antenna_m: int) -> list[tuple[int, float, float]]:
    """``[(altitude_km, median_db, share_at_threshold), ...]`` of the INS-10 record of the O1, solar minimum crossed cells of one antenna."""
    by_cell = {r["cell"]: r for r in records if r["requirement"] == "INS-10"}
    pts = []
    for alt in _WP7_ALTITUDES:
        rec = by_cell[cells[(alt, antenna_m, "O1", "min")]["cell"]]
        pts.append((alt, float(rec["achieved_median"]), float(rec["share_threshold"])))
    return pts


@register_figure(
    "wp7_p3_ins10",
    description="WP7 P3: INS-10, logged and not scored: the median level in dB and the share of scenes at or above the 10 dB threshold against altitude, one line per antenna, O1 at solar minimum.",
    inputs=(_WP7_DEFAULTS, _WP7_RECORDS, _WP7_REFINE_CELLS, _WP7_REFINE_RECORDS),
    status="implemented",
    produced_by="tss study trade_space (references wp7_p3_sweep_defaults2, wp7_p3_refine_borderline)",
)
def _fig_wp7_p3_ins10(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Median INS-10 level (dB) of the crossed cells against altitude, one line per antenna length, O1, solar minimum, with the 10 dB threshold
    dashed.  (b) The share of scenes at or above 10 dB.  INS-10 is logged and not scored."""
    from tss.figures import style

    if source is None:
        cells = wp7_crossed_cells(wp7_final_cells(), [])
        records = wp7_final_records()
    else:
        cells = wp7_crossed_cells(read_table(source), [])
        records = read_table(Path(source).with_name("trade_space_records.csv"))
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(6.8, 3.7), gridspec_kw={"wspace": 0.32, "bottom": 0.3, "top": 0.84})
    for k, ant in enumerate(_WP7_ANTENNAS):
        pts = wp7_ins10_series(cells, records, ant)
        a.plot([p[0] for p in pts], [p[1] for p in pts], "-o", color=style.SERIES[k], markersize=3.5, linewidth=1.3, label=f"{ant} m", zorder=3)
        b.plot([p[0] for p in pts], [p[2] for p in pts], "-o", color=style.SERIES[k], markersize=3.5, linewidth=1.3, label=f"{ant} m", zorder=3)
    a.axhline(10.0, color=style.INK_MUTED, linestyle="--", linewidth=1.0, zorder=2)
    for ax in (a, b):
        ax.set_xticks(_WP7_ALTITUDES, [str(x) for x in _WP7_ALTITUDES])
        ax.set_xlabel("altitude (km)")
        style.grid(ax)
    a.set_ylabel("median INS-10 level (dB)")
    b.set_ylabel("share of scenes")
    b.set_ylim(-0.02, 1.02)
    a.set_title("(a) INS-10, logged, not scored:\nmedian level", loc="left", fontsize=9.5)
    b.set_title("(b) INS-10, logged, not scored:\nshare at or above 10 dB", loc="left", fontsize=9.5)
    a.legend(frameon=False, fontsize=8, loc="upper right", title="antenna", title_fontsize=8)
    style.caption(fig, "O1, solar minimum, the crossed cells of wp7_p3_sweep_defaults2; 700 km (5, 40 m)\n"
                       "and 900 km (10, 20, 40 m) are the 400-scene rows of wp7_p3_refine_borderline.\n"
                       "Dashed: the 10 dB threshold.", y=0.03)
    return style.savefig(fig, Path(out) / "wp7_p3_ins10", formats=("pdf", "png"))


_WP7_C3 = (
    ("500 km, 5 m", "data/reference/wp6_startdefaults_walls", "data/reference/wp6_startdefaults_route_two"),
    ("900 km, 5 m", "data/reference/wp7_p3_c3_walls_900km_5m_defaults", "data/reference/wp7_p3_c3_route_two_900km_5m_defaults2"),
    ("900 km, 10 m", "data/reference/wp7_p3_c3_walls_900km_10m_defaults", "data/reference/wp7_p3_c3_route_two_900km_10m_defaults"),
    ("900 km, 20 m", "data/reference/wp7_p3_c3_walls_900km_20m_defaults", "data/reference/wp7_p3_c3_route_two_900km_20m_defaults"),
)


def wp7_route_two_series(summary: dict[str, Any], start: str) -> list[tuple[float, float]]:
    """``[(dt_s, sigma_w_robust_mps), ...]`` for the shift case and one start, from the summary of ``wp5_route_two.json``."""
    pts = [(float(p["dt_s"]), float(p["sigma_w_robust_mps"])) for p in summary["pairs"] if p["case"] == "shift" and p["start"] == start]
    return sorted(pts)


def wp7_walls_drift(summary: dict[str, Any], rule: str, dt_min: float) -> float:
    """Standard deviation (m/s) of the rigid-pair drift, equatorial evening profile, trace screen, one rule and one interval."""
    for p in summary["pairs"]:
        if (p["profile"] == "eq_evening_max" and p["config"] == "trace" and p["rule"] == rule and p["kind"] == "rigid"
                and abs(float(p["dt_min"]) - dt_min) < 0.06):
            return float(p["std_mps"])
    raise KeyError((rule, dt_min))


@register_figure(
    "wp7_p3_c3_900km",
    description="WP7 P3: the C3 checks at 900 km with the 5, 10 and 20 m antennas against the 500 km pins: route-two drift scatter and the walls entry-edge drift scatter.",
    inputs=tuple(f"{d}/{name}" for _, w, r in _WP7_C3 for d, name in ((w, "wp5_route_two_walls.json"), (r, "wp5_route_two.json"))),
    status="implemented",
    produced_by="tss study wp5_route_two_walls and wp5_route_two (references wp6_startdefaults_*, wp7_p3_c3_*_defaults, wp7_p3_c3_route_two_900km_5m_defaults2)",
)
def _fig_wp7_p3_c3_900km(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) Route two, shift case: robust scatter of the vertical drift (m/s) against the interval, tracker start (solid) and true start
    (dotted).  (b) Depletion walls, rule change: standard deviation of the pair drift (m/s) at 4.4, 8.7 and 10 min, with the blind
    rule of the 900 km runs as a dashed line.  The three 900 km antennas are the `_defaults` pins (tracker defaults of 29 December 2026; the 5 m route two is `_defaults2`, with `ring_partner`); the
    500 km pin is the `wp6_startdefaults_*` one (the same tracker defaults, rerun on 29 to 30 December 2026)."""
    from tss.config import repo_root
    from tss.figures import style

    root = repo_root()
    style.use()
    fig, (a, b) = style.figure(1, 2, figsize=(7.2, 3.4), gridspec_kw={"wspace": 0.32})
    colours = (style.INK_MUTED, style.SERIES[0], style.SERIES[1], style.SERIES[2])
    dts = (4.4, 8.7, 10.0)
    width = 0.2
    for k, (label, walls_dir, route_dir) in enumerate(_WP7_C3):
        route = _load_json(root / route_dir / "wp5_route_two.json")["summary"]
        tracker, truth = wp7_route_two_series(route, "tracker"), wp7_route_two_series(route, "truth")
        a.plot([p[0] / 60.0 for p in tracker], [p[1] for p in tracker], "-o", color=colours[k], markersize=3.5, label=label, zorder=3)
        a.plot([p[0] / 60.0 for p in truth], [p[1] for p in truth], ":", color=colours[k], zorder=2)
        walls = _load_json(root / walls_dir / "wp5_route_two_walls.json")["summary"]
        b.bar([i + (k - 1.5) * width for i in range(len(dts))], [wp7_walls_drift(walls, "change", d) for d in dts], width, color=colours[k], zorder=3)
        if label == "900 km, 10 m":
            for i, d in enumerate(dts):
                b.hlines(wp7_walls_drift(walls, "blind", d), i - 0.4, i + 0.4, color=style.INK, linestyle="--", linewidth=1.0, zorder=4)
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xticks([1.0, 2.0, 4.4, 8.7], ["1", "2", "4.4", "8.7"])
    a.minorticks_off()
    a.set_xlabel("interval between passes (min)")
    a.set_ylabel("vertical drift scatter, robust (m/s)")
    a.set_title("(a) route two", loc="left", fontsize=9.5)
    a.legend(frameon=False, fontsize=7.5, loc="upper right")
    style.grid(a)
    b.set_xticks(range(len(dts)), [f"{d:g}" for d in dts])
    b.set_xlabel("interval between passes (min)")
    b.set_ylabel("walls pair drift scatter, rule change (m/s)")
    b.set_title("(b) depletion walls (dashed: blind rule)", loc="left", fontsize=9.5)
    style.grid(b, "y")
    return style.savefig(fig, Path(out) / "wp7_p3_c3_900km", formats=("pdf", "png"))
