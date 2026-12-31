"""Layer: support
WP: WP7
Claims: C2
Status: implemented
Requirements: SCI-07, INS-10, INS-14, INS-01a

The density limit of the 1400 km cells (31 December 2026): where the sounder stops meeting SCI-07 and why, from the scene plasma frequency at the
spacecraft, ``f_N``.  Tables and the figure ``wp7_1400km_fn_limit``.

Definitions (all stated again in the pin's ``fn_limit.md``):

* a *scored* run is an in-band scene (``scene_band`` of at least 1, the sweep reaches the plasma frequency of the spacecraft's own level),
  weighted by ``scene_weight`` (the weights of a cell sum to 1 over all its scenes, so the in-band weights sum to the in-band share);
* a run *passes* when ``sci07_m`` is at most 20 km; a run with no ``sci07_m`` (no trace, no estimate) fails;
* ``f_N`` is ``scene_fn_sat_hz``; ``N_e = f**2 / 80.6`` in m^-3 (``1.24e10 * f_MHz**2``);
* ``f_lim`` at a rate *r* is the lowest ``f_N`` such that the scenes with ``f_N`` at or above it pass at a weighted rate of at least *r*: the
  cumulative pass rate is scanned from the top down to the lowest ``f_N`` at which it is still at least *r* (it is not monotone, so a rate that
  dips below *r* higher up and recovers lower down still counts; failures at high ``f_N`` are not caused by the density).

The interpolated altitudes of table (d) are an inference: straight interpolation of ``log f_N`` of the median against altitude between the four
altitudes of the grid, not a run.

Every reader takes a table, so a test can feed it a fixture; the figure reads stored results only (``data/reference/``).
"""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from tss.figures.figures import register_figure

REF = "data/reference"
DEFAULTS2_RUNS = f"{REF}/wp7_p3_sweep_defaults2/trade_space_runs.csv"
POWER_RUNS = f"{REF}/wp7_p3_power_1400km/trade_space_runs.csv"
SCI07_LIMIT_M = 20_000.0
BAND_EDGE_MHZ = 0.33
ALTITUDES_KM = (500, 700, 900, 1400)
ANTENNAS_M = (5, 10, 20, 40)
SURVEY_ANTENNAS_M = (5, 10, 20)
SURVEY_POWERS_W = (1.0, 2.0, 5.0, 10.0)
RATES = (0.90, 0.95)
BINS_MHZ = (0.0, 0.4, 0.6, 0.9, 1.3, float("inf"))
BIN_LABELS = ("<=0.4", "0.4-0.6", "0.6-0.9", "0.9-1.3", ">1.3")
SEASONS = ("DJF", "MAM", "JJA", "SON")
PERCENTILES = (10, 50, 90)


DEFINITIONS = """Definitions.  A scored run is an in-band scene (`scene_band` of at least 1), weighted by `scene_weight`.  A run passes when `sci07_m` is at most 20 km;
a run with no `sci07_m` (no trace, no estimate) fails.  `f_N` is `scene_fn_sat_hz`, the plasma frequency at the spacecraft; `N_e = f^2 / 80.6` in m^-3
(`1.24e10 * f_MHz^2`).  `f_lim` at a rate r is the lowest `f_N` such that the scenes with `f_N` at or above it pass at a weighted rate of at least r (the cumulative pass
rate is scanned from the top down to the lowest `f_N` at which it is still at least r; it is not monotone, and failures at high `f_N` are not caused by
the density); `n_above` is the number of scenes at or above `f_lim`.  Table (d) is a straight interpolation of log f_N of the median against altitude between the four altitudes of the grid: an inference, not a run.
INS-14 stays at 1 W; the 2, 5 and 10 W rows are a survey."""


def ne_m3(f_hz: float) -> float:
    """The plasma density in m^-3 for a plasma frequency in Hz: ``f**2 / 80.6``."""
    return float(f_hz) ** 2 / 80.6


def season_of(month: int) -> str:
    """DJF, MAM, JJA or SON from a calendar month."""
    return SEASONS[((int(month) % 12) // 3)]


def prepare(runs: Any) -> Any:
    """The crossed-cell scenes of a runs table as a frame with ``antenna_m``, ``altitude_km``, ``cls``, ``solar``, ``power_w``, ``season``,
    ``band``, ``w``, ``fn_hz``, ``ok`` (SCI-07 met) and ``noest`` (no ``sci07_m``: no trace or no peak estimate).  Chapman rows (no scene band) are dropped; a cell name with a power suffix
    (``_p2w``) carries that power, any other cell is 1 W.  ``runs`` is a DataFrame or a path."""
    import pandas as pd

    df = pd.read_csv(runs, low_memory=False) if isinstance(runs, (str, Path)) else runs.copy()
    df = df[df["scene_band"].notna() & df["scene_fn_sat_hz"].notna()].copy()
    parts = df["configuration"].str.extract(r"^wp7_a1_(\d+)km_(\d+)m_(o[12])_(min|max)(?:_p([0-9.]+)w)?$")
    keep = parts[0].notna()
    df, parts = df[keep].copy(), parts[keep]
    df["altitude_km"] = parts[0].astype(int)
    df["antenna_m"] = parts[1].astype(int)
    df["cls"] = parts[2].str.upper()
    df["solar"] = parts[3]
    df["power_w"] = parts[4].astype(float).fillna(1.0)
    df["band"] = df["scene_band"].astype(int)
    df["w"] = df["scene_weight"].astype(float)
    df["fn_hz"] = df["scene_fn_sat_hz"].astype(float)
    df["season"] = pd.to_datetime(df["epoch"], utc=True).dt.month.map(season_of)
    sci = pd.to_numeric(df["sci07_m"], errors="coerce")
    df["noest"] = sci.isna()
    df["ok"] = (sci <= SCI07_LIMIT_M) & sci.notna()
    return df[["configuration", "altitude_km", "antenna_m", "cls", "solar", "power_w", "season", "band", "w", "fn_hz", "ok", "noest"]]


def scored(df: Any) -> Any:
    """The in-band scenes: those the sweep can reach (``scene_band`` of at least 1)."""
    return df[df["band"] >= 1]


def f_limit(fn_hz: Any, w: Any, ok: Any, rate: float) -> dict[str, float]:
    """The lowest ``f_N`` such that the scenes at or above it pass at a weighted rate of at least ``rate``.

    Scenes of equal ``f_N`` enter together.  ``f_lim_hz`` is NaN when no ``f_N`` reaches ``rate``.  ``n`` is the number of
    scenes at or above ``f_lim_hz``, ``n_total`` all scenes given, ``w_share`` the weight of those scenes in the weight given, and
    ``rate_at`` the weighted pass rate at ``f_lim_hz``."""
    import numpy as np

    f, w, ok = np.asarray(fn_hz, float), np.asarray(w, float), np.asarray(ok, bool)
    out = {"f_lim_hz": float("nan"), "n": 0, "n_total": int(len(f)), "w_share": 0.0, "rate_at": float("nan")}
    if len(f) == 0:
        return out
    order = np.argsort(-f, kind="stable")
    f, w, ok = f[order], w[order], ok[order]
    cw, cp = np.cumsum(w), np.cumsum(w * ok)
    # last index of each distinct f (scenes of equal f_N enter together)
    last = np.r_[f[1:] != f[:-1], True]
    idx = np.flatnonzero(last)
    best = None
    for i in idx:                      # from the highest f_N down; the last one that reaches the rate is the lowest
        if cp[i] / cw[i] + 1e-12 >= rate:
            best = i
    if best is None:
        return out
    return {"f_lim_hz": float(f[best]), "n": int(best + 1), "n_total": int(len(f)), "w_share": float(cw[best] / w.sum()),
            "rate_at": float(cp[best] / cw[best])}


def limits_table(df: Any, *, label: str) -> list[dict[str, Any]]:
    """Table (a): per antenna (and power) of ``df`` (scored scenes only), ``f_lim`` at both rates with the density and the counts."""
    rows = []
    s = scored(df)
    for (ant, p), g in s.groupby(["antenna_m", "power_w"]):
        row: dict[str, Any] = {"set": label, "antenna_m": int(ant), "power_w": float(p), "n_scored": int(len(g))}
        for r in RATES:
            lim = f_limit(g["fn_hz"], g["w"], g["ok"], r)
            tag = f"{r:.2f}"
            row[f"f_lim_{tag}_mhz"] = lim["f_lim_hz"] / 1e6
            row[f"ne_{tag}_m3"] = ne_m3(lim["f_lim_hz"]) if not math.isnan(lim["f_lim_hz"]) else float("nan")
            row[f"n_above_{tag}"] = lim["n"]
            row[f"rate_{tag}"] = lim["rate_at"]
        row["pass_rate_all"] = float((g["w"] * g["ok"]).sum() / g["w"].sum()) if len(g) else float("nan")
        row["no_estimate_rate"] = float((g["w"] * g["noest"]).sum() / g["w"].sum()) if len(g) else float("nan")
        rows.append(row)
    return sorted(rows, key=lambda r: (r["antenna_m"], r["power_w"]))


def below_edge_shares(df: Any) -> list[dict[str, Any]]:
    """Table (b): the weighted share of the orbit samples whose ``f_N`` lies below the 0.33 MHz band edge (``scene_band`` 0, not sounded), by
    altitude, class and solar level, and at 1400 km by season.  One antenna's scenes (they are shared across antennas)."""
    one = df[df["antenna_m"] == int(df["antenna_m"].min())]
    rows = []
    for (h, c, sol), g in one.groupby(["altitude_km", "cls", "solar"]):
        rows.append(_share_row(g, int(h), str(c), str(sol), "all"))
    k = one[one["altitude_km"] == 1400]
    for (c, sol, sea), g in k.groupby(["cls", "solar", "season"]):
        rows.append(_share_row(g, 1400, str(c), str(sol), str(sea)))
    return sorted(rows, key=lambda r: (r["altitude_km"], r["season"] != "all", r["cls"], r["solar"], r["season"]))


def _share_row(g: Any, h: int, c: str, sol: str, sea: str) -> dict[str, Any]:
    below = g["band"] == 0
    return {"altitude_km": h, "cls": c, "solar": sol, "season": sea, "n": int(len(g)), "n_below": int(below.sum()),
            "share_below_edge": float(g.loc[below, "w"].sum() / g["w"].sum())}


def wquantile(x: Any, w: Any, q: float) -> float:
    """The weighted quantile ``q`` (0 to 1) of ``x``: the smallest value whose cumulative weight reaches ``q`` of the total."""
    import numpy as np

    x, w = np.asarray(x, float), np.asarray(w, float)
    o = np.argsort(x, kind="stable")
    c = np.cumsum(w[o]) / w.sum()
    return float(x[o][min(int(np.searchsorted(c, q - 1e-12)), len(x) - 1)])


def fn_percentiles(df: Any) -> list[dict[str, Any]]:
    """Table (c): the 10, 50 and 90 per cent values of ``f_N`` (MHz) at each altitude for solar minimum and maximum (both classes, each
    class weighted as its cell weights give), and for each season.  One antenna's scenes."""
    one = df[df["antenna_m"] == int(df["antenna_m"].min())]
    rows = []
    for (h, sol), g in one.groupby(["altitude_km", "solar"]):
        rows.append(_pct_row(g, int(h), str(sol), "all"))
    for (h, sol, sea), g in one.groupby(["altitude_km", "solar", "season"]):
        rows.append(_pct_row(g, int(h), str(sol), str(sea)))
    return sorted(rows, key=lambda r: (r["solar"], r["season"] != "all", r["season"], r["altitude_km"]))


def _pct_row(g: Any, h: int, sol: str, sea: str) -> dict[str, Any]:
    row: dict[str, Any] = {"altitude_km": h, "solar": sol, "season": sea, "n": int(len(g))}
    for q in PERCENTILES:
        row[f"p{q}_mhz"] = wquantile(g["fn_hz"], g["w"], q / 100.0) / 1e6
    return row


def interpolate_altitude(alts_km: Any, medians_mhz: Any, f_lim_mhz: float) -> tuple[float, str]:
    """The altitude at which the median ``f_N`` equals ``f_lim`` by straight interpolation of ``log f_N`` against altitude between the points
    given, and a note.  ``"interpolated"`` when the limit lies between the medians; otherwise the end segment is continued and the note says
    ``"extrapolated above the highest altitude"`` (the median is already below the limit at the highest altitude) or ``"extrapolated below
    the lowest altitude"``: an inference outside the grid, shown only so that the distance is visible.  ``"no limit"`` when ``f_lim`` is NaN."""
    if f_lim_mhz is None or math.isnan(f_lim_mhz):
        return float("nan"), "no limit"
    pts = sorted(zip(alts_km, medians_mhz, strict=True))
    lf = [(a, math.log(m)) for a, m in pts]
    target = math.log(f_lim_mhz)
    for (a0, y0), (a1, y1) in zip(lf, lf[1:], strict=False):
        if (y0 - target) * (y1 - target) <= 0.0 and y0 != y1:
            return a0 + (target - y0) / (y1 - y0) * (a1 - a0), "interpolated"
    if target < min(y for _, y in lf):
        (a0, y0), (a1, y1) = lf[-2], lf[-1]
        return a1 + (target - y1) / (y1 - y0) * (a1 - a0), "extrapolated above the highest altitude"
    (a0, y0), (a1, y1) = lf[0], lf[1]
    return a0 + (target - y0) / (y1 - y0) * (a1 - a0), "extrapolated below the lowest altitude"


def altitude_limits(pct_rows: list[dict[str, Any]], limits: dict[int, float]) -> list[dict[str, Any]]:
    """Table (d): per antenna, the altitude at which the median ``f_N`` equals the antenna's ``f_lim`` (0.90, all four 1400 km cases at 1 W),
    by solar level and by season (each season over both solar levels pooled is not formed: the rows of table (c) are by solar level)."""
    rows = []
    keys = sorted({(r["solar"], r["season"]) for r in pct_rows}, key=lambda k: (k[0], k[1] != "all", k[1]))
    for ant, flim in sorted(limits.items()):
        for sol, sea in keys:
            pts = sorted((r["altitude_km"], r["p50_mhz"]) for r in pct_rows if r["solar"] == sol and r["season"] == sea)
            alt, note = interpolate_altitude([p[0] for p in pts], [p[1] for p in pts], flim)
            rows.append({"antenna_m": ant, "solar": sol, "season": sea, "f_lim_0.90_mhz": flim, "altitude_km": alt, "note": note})
    return rows


def failure_by_bin(df: Any) -> list[dict[str, Any]]:
    """The weighted failure rate of SCI-07 (``1 - pass rate``) in the ``f_N`` bins of ``BINS_MHZ``, for each antenna and power of ``df``
    (scored scenes), with the scene count of each bin."""
    s = scored(df)
    rows = []
    for (ant, p), g in s.groupby(["antenna_m", "power_w"]):
        f = g["fn_hz"].to_numpy() / 1e6
        for k, label in enumerate(BIN_LABELS):
            lo, hi = BINS_MHZ[k], BINS_MHZ[k + 1]
            m = (f > lo) & (f <= hi) if k else (f <= hi)
            w = g["w"].to_numpy()[m]
            ok = g["ok"].to_numpy()[m]
            rows.append({"antenna_m": int(ant), "power_w": float(p), "bin": label, "n": int(m.sum()),
                         "failure_rate": float(1.0 - (w * ok).sum() / w.sum()) if m.any() else float("nan"),
                         "no_estimate_rate": float((w * g["noest"].to_numpy()[m]).sum() / w.sum()) if m.any() else float("nan"),
                         "weight": float(w.sum())})
    return rows


def build(root: Path | None = None, *, defaults2: Any = None, power: Any = None) -> dict[str, Any]:
    """Every table of the density limit.  ``defaults2`` and ``power`` are runs tables or paths (default: the pins)."""
    import pandas as pd

    from tss.config import repo_root

    root = root or repo_root()
    d2 = prepare(defaults2 if defaults2 is not None else root / DEFAULTS2_RUNS)
    k = d2[d2["altitude_km"] == 1400]
    pw_path = root / POWER_RUNS
    pw = prepare(power if power is not None else pw_path) if (power is not None or pw_path.exists()) else None
    all4 = k[k["power_w"] == 1.0]
    o1min = all4[(all4["cls"] == "O1") & (all4["solar"] == "min")]
    limits = limits_table(all4, label="1400 km, four cases, 1 W") + limits_table(o1min, label="1400 km, O1 solar minimum, 1 W")
    if pw is not None:
        surv = pd.concat([o1min[o1min["antenna_m"].isin(SURVEY_ANTENNAS_M)], pw])
        limits += [r for r in limits_table(surv, label="1400 km, O1 solar minimum, survey") if r["power_w"] > 1.0]
    pct = fn_percentiles(d2[d2["power_w"] == 1.0])
    lim90 = {r["antenna_m"]: r["f_lim_0.90_mhz"] for r in limits if r["set"].startswith("1400 km, four") and r["power_w"] == 1.0}
    bins_a = failure_by_bin(all4)
    bins_b = failure_by_bin(pd.concat([o1min[o1min["antenna_m"].isin(SURVEY_ANTENNAS_M)], pw]) if pw is not None else o1min[o1min["antenna_m"].isin(SURVEY_ANTENNAS_M)])
    return {"limits": limits, "below_edge": below_edge_shares(d2[d2["power_w"] == 1.0]), "percentiles": pct,
            "altitudes": altitude_limits(pct, lim90), "bins_a": bins_a, "bins_b": bins_b,
            "n_scored_o1min": int(len(scored(o1min[o1min["antenna_m"] == 5]))), "has_survey": pw is not None}


def _fmt(v: Any) -> str:
    if isinstance(v, float):
        if math.isnan(v):
            return ""
        return f"{v:.4g}"
    return str(v)


def write_tables(out_dir: str | Path, tables: dict[str, Any]) -> list[Path]:
    """``fn_limit.csv`` (table a) and ``fn_limit.md`` (tables a to d with the definitions) in ``out_dir``."""
    import csv

    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    lim = tables["limits"]
    with (out / "fn_limit.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(lim[0]))
        w.writeheader()
        w.writerows(lim)

    def md(rows: list[dict[str, Any]], cols: list[str] | None = None) -> str:
        cols = cols or list(rows[0])
        return "\n".join(["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)] + ["| " + " | ".join(_fmt(r[c]) for c in cols) + " |" for r in rows])

    text = ["# The density limit of the 1400 km cells", "", DEFINITIONS, "",
            f"O1 solar minimum has only {tables['n_scored_o1min']} in-band scenes: its limits are coarse (a change of a few scenes moves them).",
            "", "## (a) The lowest f_N that still passes SCI-07, by antenna", "", md(lim), "",
            "## (b) Share of orbit samples below the 0.33 MHz band edge (not sounded), weighted", "", md(tables["below_edge"]), "",
            "## (c) 10, 50 and 90 per cent of f_N at the spacecraft", "", md(tables["percentiles"]), "",
            "## (d) Altitude at which the median f_N equals f_lim (0.90): an interpolation, an inference, not a run", "", md(tables["altitudes"]), ""]
    (out / "fn_limit.md").write_text("\n".join(text), encoding="utf-8")
    return [out / "fn_limit.csv", out / "fn_limit.md"]


@register_figure(
    "wp7_1400km_fn_limit",
    description="WP7, 1400 km: the SCI-07 failure rate against the plasma frequency at the spacecraft for 5 to 40 m at 1 W and for the power survey, and the f_N percentiles against altitude with the band edge and the antennas' limits: the instrument loses the low-density returns and so has a lower bound on the density it can sense and track there.",
    inputs=(DEFAULTS2_RUNS, POWER_RUNS),
    status="implemented",
    produced_by="tss study trade_space (references wp7_p3_sweep_defaults2, wp7_p3_power_1400km), tables by tss.figures.wp7_fn_limit.build",
)
def _fig_wp7_1400km_fn_limit(out: Path, *, source: str | Path | None = None) -> list[Path]:
    """(a) The weighted failure rate of SCI-07 against ``f_N`` for the four antennas at 1 W, all four 1400 km cases; (b) the same for O1 solar
    minimum with 5, 10 and 20 m at 1, 2, 5 and 10 W; (c) the 10, 50 and 90 per cent values of ``f_N`` against altitude for solar minimum and
    maximum, with the band edge and the 0.90 limits of the antennas."""
    from tss.config import repo_root
    from tss.figures import style
    from tss.figures.glance_perf import foot

    t = build(Path(source) if source is not None else repo_root())
    style.use()
    fig, (a, b, c) = style.figure(1, 3, figsize=(11.6, 3.9), gridspec_kw={"wspace": 0.34})
    xs = list(range(len(BIN_LABELS)))
    for k, ant in enumerate(ANTENNAS_M):
        rows = [r for r in t["bins_a"] if r["antenna_m"] == ant]
        a.plot(xs, [next(r["failure_rate"] for r in rows if r["bin"] == lab) * 100 for lab in BIN_LABELS], "-o", color=style.SERIES[k], markersize=4, label=f"{ant} m")
    n_a = [next(r["n"] for r in t["bins_a"] if r["antenna_m"] == ANTENNAS_M[0] and r["bin"] == lab) for lab in BIN_LABELS]
    a.set_xticks(xs, [f"{lab}\nn={n}" for lab, n in zip(BIN_LABELS, n_a, strict=True)], fontsize=7.5)
    a.set_xlabel("f_N (MHz), scenes per bin")
    a.set_ylabel("SCI-07 failure rate (%, weighted)")
    b.set_ylabel("SCI-07 failure rate (%, weighted)")
    a.set_ylim(-2, 100)
    a.set_title("(a) 1 W, four 1400 km cases", loc="left", fontsize=9)
    a.legend(fontsize=7.5, loc="upper right")
    style.grid(a)
    ramp = style.sequential("blue")
    shades = {p: ramp(0.25 + 0.7 * i / (len(SURVEY_POWERS_W) - 1)) for i, p in enumerate(SURVEY_POWERS_W)}
    styles = {5: ":", 10: "--", 20: "-"}
    for ant in SURVEY_ANTENNAS_M:
        for p in SURVEY_POWERS_W:
            rows = [r for r in t["bins_b"] if r["antenna_m"] == ant and r["power_w"] == p]
            if not rows:
                continue
            b.plot(xs, [next(r["failure_rate"] for r in rows if r["bin"] == lab) * 100 for lab in BIN_LABELS], styles[ant], marker="o", markersize=3, color=shades[p], linewidth=1.4)
    n_b = [next((r["n"] for r in t["bins_b"] if r["antenna_m"] == 5 and r["power_w"] == 1.0 and r["bin"] == lab), 0) for lab in BIN_LABELS]
    b.set_xticks(xs, [f"{lab}\nn={n}" for lab, n in zip(BIN_LABELS, n_b, strict=True)], fontsize=7.5)
    b.set_xlabel("f_N (MHz), scenes per bin (1 W row)")
    b.set_ylim(-2, 100)
    b.set_title("(b) O1 solar minimum, power survey", loc="left", fontsize=9)
    from matplotlib.lines import Line2D

    handles = [Line2D([0], [0], color=shades[p], linewidth=2, label=f"{p:g} W") for p in SURVEY_POWERS_W if any(r["power_w"] == p for r in t["bins_b"])]
    handles += [Line2D([0], [0], color=style.INK_2, linestyle=styles[m], linewidth=1.4, label=f"{m} m") for m in SURVEY_ANTENNAS_M]
    b.legend(handles=handles, fontsize=7, loc="upper right", ncol=2)
    style.grid(b)
    cols = {"min": style.SERIES[0], "max": style.SERIES[1]}
    for sol in ("min", "max"):
        rows = sorted((r for r in t["percentiles"] if r["solar"] == sol and r["season"] == "all"), key=lambda r: r["altitude_km"])
        alt = [r["altitude_km"] for r in rows]
        c.fill_between(alt, [r["p10_mhz"] for r in rows], [r["p90_mhz"] for r in rows], color=cols[sol], alpha=0.18, linewidth=0)
        c.plot(alt, [r["p50_mhz"] for r in rows], "-o", color=cols[sol], markersize=4, label=f"solar {'minimum' if sol == 'min' else 'maximum'}: median, 10 to 90 %")
    c.axhline(BAND_EDGE_MHZ, color=style.INK, linestyle="--", linewidth=1.0)
    c.text(505, BAND_EDGE_MHZ * 0.96, "band edge 0.33 MHz", fontsize=7, va="top")
    lims = sorted((f, ant) for ant, f in ((r["antenna_m"], r["f_lim_0.90_mhz"]) for r in t["limits"] if r["set"].startswith("1400 km, four") and r["power_w"] == 1.0) if not math.isnan(f))
    ypos = []
    for f, _ in lims:                                       # stagger the labels on the right so that close limits stay readable
        ypos.append(f if not ypos else max(f, ypos[-1] * 1.13))
    for (f, ant), y in zip(lims, ypos, strict=True):
        c.axhline(f, color=style.SERIES[ANTENNAS_M.index(ant)], linestyle=":", linewidth=1.2)
        c.text(1415, y, f"{ant} m {f:.2f}", fontsize=6.8, va="center", color=style.INK_2)
    c.set_yscale("log")
    c.set_xlim(480, 1560)
    c.set_xlabel("orbit altitude (km)")
    c.set_ylabel("f_N at the spacecraft (MHz)")
    c.set_title("(c) f_N by altitude, with the 90 % limits (dotted)", loc="left", fontsize=9)
    c.legend(fontsize=7, loc="upper right")
    style.grid(c)
    foot(fig, [DEFAULTS2_RUNS, POWER_RUNS], "In-band scenes only (scene_band 1 or 2), weighted; SCI-07 is met at 20 km. INS-14 stays at 1 W: the power cells are a survey. O1 solar minimum has few in-band scenes, so panel (b) is coarse.", y=-0.04)
    return style.savefig(fig, Path(out) / "wp7_1400km_fn_limit", formats=("pdf", "png"))
