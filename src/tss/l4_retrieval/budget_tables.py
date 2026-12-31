"""Layer: L4
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, SCI-18

The two budget tables per configuration that WP7 reads (WP6 Phase 6a): the random part of the height
and density error, and every term of the bias budget, for the standard cases and by plasma-frequency band.

WHAT A ROW IS
-------------
A row is a *cell*: the retrieved points of the chain runs of one configuration that fall in one
case (a Chapman profile with clutter on or off), one band of the plasma frequency at the spacecraft,
or one band of the plasma frequency at the retrieved point.  Its numbers are medians (and 90th
percentiles) over those points.  The functions here take the arrays a ``wp6_campaign`` run keeps
(one row per run, one per retrieved point) so that the same code builds the table from a pinned
folder and from the arrays of a test.

SWITCHED-OFF TERMS
------------------
Each bias term has a ``<term>_state`` column and is never silently zero.  The study evaluates every
term with its switch on, so the value is what the term would add.  The state says what the default
pipeline does with it (``config/default.yaml``): ``on`` (it is in ``flags["alt_sigma_total_m"]`` and
the predicted bias), ``off_default`` (evaluated here, off in the pipeline's default, so a WP7 budget
adds it by choice) or ``not_evaluated`` (the run had no value for the term).

HONEST LIMITS
-------------
The chain, and so the table, exists for the A1 stepped sweep only.  A row also carries
``share_sci05_threshold``, the share of its runs whose SCI-05 is at or better than the threshold,
because the budget describes a retrieval that has started on the right plasma frequency: a row
whose runs mostly miss the threshold is a configuration where the budget is not defined, and the
random sigma there is not a statement about the error (the retrieval is wrong by far more than it
reports).  :func:`budget_table` refuses a configuration that was not tabulated and never
interpolates between two.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval.error_budget import BIAS_TERMS, UNSIGNED_BIAS_TERMS

__all__ = [
    "FN_BANDS_MHZ", "BIAS_STATES", "SCI05_THRESHOLD", "SCI07_THRESHOLD_M", "SIGNED_TERMS", "band_of",
    "BAND_EDGE_MHZ", "configuration_name", "cell_row", "build_rows", "assemble_folder", "budget_table", "default_folder",
    "covered_configurations",
]

BAND_EDGE_MHZ = 0.33
"""The lower end of the sweep (INS-01): a plasma frequency below it has no echo of its own to start the inversion from."""
FN_BANDS_MHZ: tuple[tuple[float, float], ...] = ((0.0, BAND_EDGE_MHZ), (BAND_EDGE_MHZ, 1.5), (1.5, 2.5), (2.5, 4.0), (4.0, 99.0))
"""The plasma-frequency bands of ``isis1_retrieval`` (MHz) with its lowest band split at the band edge, so the cell where the
start is below the sweep is not mixed with the one where it is not."""
SCI05_THRESHOLD = 0.15
"""SCI-05, fractional density error (``config/requirements/requirements.yaml``), checked by a test."""
SCI07_THRESHOLD_M = 2.0e4
"""SCI-07, height error in metres (same file)."""
SIGNED_TERMS = tuple(t for t in BIAS_TERMS if t not in UNSIGNED_BIAS_TERMS)
"""The terms with a sign; the others are magnitudes for the quadrature sum."""
BIAS_STATES: dict[str, str] = {
    "leading_edge": "on", "dispersion_smear": "on", "mislabelling": "on", "trace_quality": "on",
    "lamina_law": "on", "starting_value": "on", "uncorrected_doppler": "on",
    "first_lamina": "on", "field_model": "on", "lateral_gradient": "off_default",
}
"""What ``config/default.yaml`` does with each term (``uncertainty: first_lamina, field_model`` on since the
re-baseline freeze of 16 December 2026; the lateral term is new, off by default, report-only)."""
_P = (50.0, 90.0)


def band_of(fn_mhz: float) -> str:
    """The band label of a plasma frequency in MHz (the labels of ``isis1_retrieval``)."""
    for lo, hi in FN_BANDS_MHZ:
        if lo <= fn_mhz < hi:
            return f">= {lo:g} MHz" if hi >= 99.0 else f"{lo:g}-{hi:g} MHz"
    return "nan"


def configuration_name(altitude_km: float, antenna_length_m: float, sweep: str = "A1") -> str:
    """The name of a WP7 grid configuration, as ``config/configurations/wp7_*.yaml`` (``wp7_a1_900km_5m``)."""
    return f"wp7_{str(sweep).lower()}_{int(round(float(altitude_km)))}km_{int(round(float(antenna_length_m)))}m"


def _med(x: np.ndarray, q: float = 50.0) -> float:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    return float(np.percentile(x, q)) if x.size else float("nan")


def cell_row(runs: Sequence[Mapping[str, Any]], levels: Sequence[Mapping[str, np.ndarray]],
             mask: Sequence[np.ndarray | None]) -> dict[str, Any]:
    """The statistics of one cell.

    ``runs`` and ``levels`` are parallel (one entry per chain run); ``mask`` selects the points of each
    run's levels that belong to the cell (``None``: all of them).  Runs with no points in the cell are
    counted in ``n_runs`` only if they have a point in it.
    """
    pts: dict[str, list[np.ndarray]] = {}
    keep_runs: list[Mapping[str, Any]] = []
    for run, lv, m in zip(runs, levels, mask, strict=True):
        if lv is None:
            continue
        n = int(np.asarray(lv["alt_m"]).size)
        sel = np.ones(n, dtype=bool) if m is None else np.asarray(m, dtype=bool)
        if not sel.any():
            continue
        keep_runs.append(run)
        for key, val in lv.items():
            v = np.asarray(val, dtype=float)
            if v.size == n:
                pts.setdefault(key, []).append(v[sel])
    row: dict[str, Any] = {"n_runs": len(keep_runs)}
    cat = {k: np.concatenate(v) for k, v in pts.items()}
    n_pts = int(cat["alt_m"].size) if "alt_m" in cat else 0
    row["n_points"] = n_pts
    sci05 = np.array([float(r.get("sci05", np.nan)) for r in keep_runs])
    sci07 = np.array([float(r.get("sci07_m", np.nan)) for r in keep_runs])
    row["share_sci05_threshold"] = float(np.mean(sci05 <= SCI05_THRESHOLD)) if sci05.size else float("nan")
    row["share_sci07_threshold"] = float(np.mean(sci07 <= SCI07_THRESHOLD_M)) if sci07.size else float("nan")
    row["sci05_median"] = _med(sci05)
    row["sci07_median_m"] = _med(sci07)
    row["fn_spacecraft_mhz_median"] = _med(np.array([float(r.get("fn_sat_true_hz", np.nan)) for r in keep_runs]) / 1e6)
    if not n_pts:
        return row
    for q, tag in zip(_P, ("", "_p90"), strict=True):
        row[f"sigma_h_range_m{tag}"] = _med(cat["sigma_range_m"], q)
        row[f"sigma_h_start_m{tag}"] = _med(cat["sigma_f0_m"], q)
        row[f"sigma_h_random_m{tag}"] = _med(cat["alt_sigma_m"], q)
        row[f"sigma_ne_rel{tag}"] = _med(cat["ne_sigma"] / cat["ne"], q)
    signed = np.zeros(n_pts)
    quad = np.zeros(n_pts)
    quad_no_lateral = np.zeros(n_pts)
    for term in BIAS_TERMS:
        v = cat.get(f"bias_{term}_m")
        if v is None or not np.isfinite(v).any():
            row[f"{term}_median_m"] = float("nan")
            row[f"{term}_p90_m"] = float("nan")
            row[f"{term}_state"] = "not_evaluated"
            continue
        row[f"{term}_median_m"] = _med(v, 50.0)
        row[f"{term}_p90_m"] = _med(np.abs(v), 90.0)
        row[f"{term}_state"] = BIAS_STATES[term]
        w = np.nan_to_num(v)
        quad += w**2
        if term != "lateral_gradient":
            quad_no_lateral += w**2
        if term in SIGNED_TERMS:
            signed += w
    row["bias_predicted_m"] = _med(signed)
    row["bias_measured_mean_m"] = float(np.nanmean(cat["height_error_m"]))
    row["bias_measured_median_m"] = _med(cat["height_error_m"])
    rnd2 = cat["alt_sigma_m"] ** 2
    row["sigma_h_total_m"] = _med(np.sqrt(rnd2 + quad))
    row["sigma_h_total_no_lateral_m"] = _med(np.sqrt(rnd2 + quad_no_lateral))
    return row


def build_rows(configuration: str, runs: Sequence[Mapping[str, Any]],
               levels: Mapping[str, Mapping[str, np.ndarray]]) -> list[dict[str, Any]]:
    """Every cell of one configuration, ``basis`` naming how the cell is cut.

    ``runs`` are the rows of ``wp6_campaign_runs.csv`` (keys ``run_id``, ``case``, ``clutter``,
    ``fn_sat_true_hz``, ``sci05``, ``sci07_m``); ``levels`` maps a run id to its points' columns.
    """
    ids = [str(r["run_id"]) for r in runs]
    ok = [i in levels for i in ids]
    rs = [r for r, k in zip(runs, ok, strict=True) if k]
    ls = [levels[i] for i, k in zip(ids, ok, strict=True) if k]
    rows: list[dict[str, Any]] = []

    def add(basis: str, label: str, clutter: str, sel_runs: list[int], masks: list[np.ndarray | None]) -> None:
        row = cell_row([rs[i] for i in sel_runs], [ls[i] for i in sel_runs], masks)
        if row["n_runs"]:
            rows.append({"configuration": configuration, "basis": basis, "cell": label, "clutter": clutter, **row})

    clutters = sorted({str(r["clutter"]) for r in rs})
    cases = sorted({str(r["case"]) for r in rs})
    for cl in (*clutters, "all"):
        pick = [i for i, r in enumerate(rs) if cl == "all" or str(r["clutter"]) == cl]
        for case in (*cases, "all"):
            sel = [i for i in pick if case == "all" or str(rs[i]["case"]) == case]
            add("case", case, cl, sel, [None] * len(sel))
        for lo, hi in FN_BANDS_MHZ:
            label = band_of(lo + 1e-9)
            sel = [i for i in pick if lo <= float(rs[i]["fn_sat_true_hz"]) / 1e6 < hi]
            add("spacecraft_fn_band", label, cl, sel, [None] * len(sel))
            sel = list(pick)
            masks = [(np.asarray(ls[i]["plasma_freq_hz"], dtype=float) / 1e6 >= lo)
                     & (np.asarray(ls[i]["plasma_freq_hz"], dtype=float) / 1e6 < hi) for i in sel]
            add("level_fn_band", label, cl, sel, masks)
    return rows


# -- the pinned folder -----------------------------------------------------------------


PINNED_FOLDERS: tuple[str, ...] = ("wp6_startdefaults_budget", "wp6_p6d_budget", "wp6_p6c_budget", "wp6_p6b_budget", "wp6_budget")
"""The pinned budget tables, newest first.  ``wp6_budget`` (22 December 2026) is the first pin: the linear lamina law and the
12-level peak fit.  ``wp6_p6b_budget`` is Jackson's law.  ``wp6_p6c_budget`` adds the starting-value cut-off and ``wp6_p6d_budget``
the 10 degree tilt of the lateral term (26 December 2026).  ``wp6_startdefaults_budget`` is the rerun on the tracker defaults of 29 December 2026
(30 December 2026) with the tilt at 10 degrees.  A pin is never replaced, so the older ones stay."""


def default_folder() -> Path:
    """The newest of :data:`PINNED_FOLDERS` that exists under ``data/reference``: the pinned tables WP7 reads."""
    from tss.config import repo_root

    ref = Path(repo_root()) / "data" / "reference"
    for name in PINNED_FOLDERS:
        if (ref / name / "wp6_budget_table.csv").exists():
            return ref / name
    return ref / PINNED_FOLDERS[-1]


def _frame(folder: Path) -> Any:
    import pandas as pd

    path = Path(folder) / "wp6_budget_table.csv"
    if not path.exists():
        raise FileNotFoundError(f"no budget table at {path}; run `tss study wp6_budget`")
    return pd.read_csv(path)


def covered_configurations(folder: str | Path | None = None) -> list[str]:
    """The configurations the pinned folder tabulates."""
    df = _frame(Path(folder) if folder else default_folder())
    return sorted(str(c) for c in df["configuration"].unique())


def budget_table(config: Mapping[str, Any] | str, *, folder: str | Path | None = None,
                 table: str | None = None, basis: str | None = None) -> Any:
    """The budget table of one configuration as a :class:`pandas.DataFrame` (WP7's input).

    ``config`` is a configuration name (``"wp7_a1_900km_5m"``) or a mapping with ``altitude_km`` and
    ``antenna_length_m`` and optionally ``sweep`` (``"A1"``).  The rows are the cells of
    :func:`build_rows`; ``table`` of ``"random"`` or ``"bias"`` keeps the columns of that table (with
    the cell columns), ``None`` keeps all of them; ``basis`` keeps one cut (``"case"``,
    ``"spacecraft_fn_band"`` or ``"level_fn_band"``).  A configuration that was not tabulated raises
    ``KeyError`` listing the ones that were.  Nothing is interpolated: the sweep A2, orbit class and
    altitudes or antennas off the grid have no table.
    """
    name = config if isinstance(config, str) else configuration_name(
        config["altitude_km"], config["antenna_length_m"], str(config.get("sweep", "A1")))
    df = _frame(Path(folder) if folder else default_folder())
    got = df[df["configuration"] == name]
    if got.empty:
        raise KeyError(f"configuration {name!r} has no budget table; tabulated: {sorted(df['configuration'].unique())}")
    if basis is not None:
        got = got[got["basis"] == basis]
    if table is not None:
        keep = columns_of(table, got.columns)
        got = got[keep]
    return got.reset_index(drop=True)


_CELL = ("configuration", "basis", "cell", "clutter", "n_runs", "n_points", "fn_spacecraft_mhz_median", "share_sci05_threshold",
         "share_sci07_threshold", "sci05_median", "sci07_median_m")


def columns_of(table: str, columns: Sequence[str]) -> list[str]:
    """The columns of the ``random`` or the ``bias`` table among ``columns``."""
    if table not in ("random", "bias"):
        raise ValueError(f"table must be 'random' or 'bias', not {table!r}")
    cols = [c for c in columns if c in _CELL]
    if table == "random":
        cols += [c for c in columns if c.startswith(("sigma_h_range", "sigma_h_start", "sigma_h_random", "sigma_ne_rel"))]
    else:
        cols += [c for c in columns
                 if c.startswith(("bias_", "sigma_h_total")) or any(c.startswith(f"{t}_") for t in BIAS_TERMS)]
    return cols


def assemble_folder(folders: Mapping[str, str | Path]) -> list[dict[str, Any]]:
    """Cells of several configurations from their ``wp6_campaign`` folders (name -> folder)."""
    import csv
    import gzip

    rows: list[dict[str, Any]] = []
    for name, folder in folders.items():
        folder = Path(folder)
        with open(folder / "wp6_campaign_runs.csv", newline="", encoding="utf-8") as fh:
            runs = [r for r in csv.DictReader(fh) if r.get("set") == "chapman" and not r.get("error")]
        with gzip.open(folder / "wp6_campaign_levels.csv.gz", "rt", newline="", encoding="utf-8") as fh:
            rd = csv.DictReader(fh)
            cols: dict[str, dict[str, list[float]]] = {}
            for rec in rd:
                d = cols.setdefault(rec["run_id"], {k: [] for k in rec if k != "run_id"})
                for k, v in rec.items():
                    if k != "run_id":
                        d[k].append(float(v) if v not in ("", None) else float("nan"))
        levels = {rid: {k: np.asarray(v, dtype=float) for k, v in d.items()} for rid, d in cols.items()}
        rows += build_rows(name, runs, levels)
    return rows
