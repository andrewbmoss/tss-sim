"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-18, SCI-07

WP6 Phase 1b, step 4: where the systematic height error comes from, and what it does
to route two's difference of two heights.

(1) THE STEADY BIAS OF TECHNICAL VOLUME TABLE 7.1, REMEASURED AND SPLIT
    The whole-chain bias of the magnetoionic inversion of ``field_inversion`` (ordinary
    echo only, a Chapman truth at five latitudes, six noise seeds) on the current chain,
    and the same chain with the dispersion within a dwell switched off in the instrument
    model.  Two exact-trace cases at each latitude separate the rest: the inversion of
    the noise-free ordinary trace with the true starting value (what the lamina
    approximation costs) and with the tracker's starting value (half a step below the
    first sounding).  The parts: the lamina discretisation, the starting value, the
    leading edge with the detector's and tracker's reading of the trace (what is left),
    and the dispersion smear.

(2) THE LAMINA LAW
    The height error of an exact trace inverted with the true starting value, on the six
    Chapman profiles and the six exponential topsides.  The error is set by the first
    lamina, which fixes an offset for every level below it, and its sign follows the
    curvature of the profile; a slope in depth explains little of it (the share of variance
    is reported).  The term of the bias budget is a magnitude: the median over the Chapman
    profiles of the rms error.

(3) THE LEADING-EDGE SHARE OF THE RANGE BIAS
    The Chapman runs of the harness (``baseline``, default ``wp5_rebaseline_campaign``)
    repeated with the dispersion switched off:
    the median residual (tracker range less truth) of the clean samples with and
    without it.  Their ratio is the share of the range bias that is not dispersion.

(4) THE DIFFERENTIAL BIAS OF A PAIR
    Route two differences the height of one plasma frequency between two passes.  A
    Chapman layer is moved up by a known amount (a rigid shift: ``w dt``), or moved and
    its scale height raised by 10 % (a case that does not move rigidly), the noise-free
    ordinary trace of each position is inverted with the tracker's starting value and with
    the true one, and the retrieved difference of heights at a common set of plasma
    frequencies is compared with the truth difference.  Errors that the two passes share
    cancel and do not appear; what remains is the differential bias, in metres and, divided
    by ``dt``, as an error of the vertical drift.

RUNNING
-------
``tss study wp6_bias --out results/wp6_bias --strict`` (a few minutes on 17 workers).
Writes ``bias.yaml``, the table for ``config/uncertainty/``.
"""

from __future__ import annotations

import csv
import io
import json
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.l4_retrieval.bias_table import BiasTable, write_bias_table
from tss.studies import StudyResult, register_study

LATITUDES_DEG = (0.0, 20.0, 40.0, 60.0, 80.0)
SEEDS = (1, 2, 3, 4, 5, 6)
"""The latitudes and noise seeds of ``field_inversion``'s whole-chain case."""
PAIR_DELTAS_M = tuple(np.linspace(0.4e3, 8.0e3, 24))
"""The shifts of the pair study: 0.4 to 8 km, which is ``w dt`` for 1 to 20 m/s over 400 s."""
SHAPE_FACTORS = (("rigid", 1.0), ("non_rigid", 1.1))
DTS_S = (60.0, 120.0, 264.0, 522.0)

DEFAULTS: dict[str, Any] = {"workers": None, "pair_deltas_m": [float(x) for x in PAIR_DELTAS_M]}


def _config() -> dict[str, Any]:
    from tss.studies import base_config

    return base_config([])


# -- small pieces ---------------------------------------------------------------------


def depth_slope(depth_m: np.ndarray, error_m: np.ndarray) -> tuple[float, float]:
    """The slope of the height error against depth through the origin, and the share of the variance it explains."""
    d = np.asarray(depth_m, dtype=float)
    e = np.asarray(error_m, dtype=float)
    ok = np.isfinite(d) & np.isfinite(e)
    d, e = d[ok], e[ok]
    if d.size < 3 or float(d @ d) == 0.0:
        return float("nan"), float("nan")
    slope = float(d @ e / (d @ d))
    tot = float(np.sum((e - e.mean()) ** 2))
    return slope, (1.0 - float(np.sum((e - slope * d) ** 2)) / tot) if tot > 0 else float("nan")


def split_steady_bias(*, full: float, dispersion_off: float, exact_tracker_start: float, exact_in_situ: float) -> dict[str, float]:
    """The steady bias of the whole chain as four additive parts (all metres, retrieved less true)."""
    return {
        "dispersion_smear": full - dispersion_off,
        "leading_edge_and_extraction": dispersion_off - exact_tracker_start,
        "starting_value": exact_tracker_start - exact_in_situ,
        "lamina_discretisation": exact_in_situ,
    }


def leading_edge_fraction(*, median_on: float, median_off: float) -> float:
    """The share of the clean range bias that remains with the dispersion off, clipped to [0, 1]."""
    if not math.isfinite(median_on) or median_on == 0.0 or not math.isfinite(median_off):
        return 0.5
    return float(min(max(median_off / median_on, 0.0), 1.0))


def exact_trace_errors(case: dict[str, Any], *, start: str = "in_situ",
                       lamina_law: str = "linear_f") -> tuple[np.ndarray, np.ndarray]:
    """Depth and height error (retrieved less true, at matched density) of the levels of an exact trace.

    ``start="in_situ"`` inverts with the true plasma frequency at the spacecraft, so the error is the
    lamina law's; ``"tracker"`` with the tracker's value.
    """
    from tss.l5_assessment.scoring import truth_altitude_at_density_m
    from tss.studies import wp6_uncertainty as wu

    c = dict(case)
    if start == "in_situ":
        c["f0_hz"] = c["f0_true_hz"]
    _, _, prof = wu.production_objects(c, 300.0, lamina_law)
    alt = np.asarray(prof.alt_m, dtype=float)[:-1]          # the sounding levels; the last point is the spacecraft
    ne = np.asarray(prof.ne, dtype=float)[:-1]
    from tss.interfaces import DensityProfile

    t = truth_altitude_at_density_m(DensityProfile(alt_m=alt, ne=ne), case["truth"])
    ok = np.isfinite(t)
    return (case["h_s_m"] - alt)[ok], (alt - t)[ok]


def _shifted_l0(name: str, delta_m: float, shape_factor: float) -> Any:
    from tss.registry import build
    from tss.studies import wp4_campaign as w

    _lat, _lt, fo, hm, hp, _d = w.PROFILES[name]
    kw: dict[str, Any] = {"hmf2_m": hm + float(delta_m), "plasma_scale_height_m": hp * float(shape_factor)}
    if fo is not None:
        kw["nmf2"] = w._nm_from_fo(fo)
    return build("l0", "chapman", **kw)


def pair_differences(name: str, deltas_m: list[float], config: dict[str, Any], *, start: str,
                     shape_factor: float) -> dict[str, Any]:
    """Retrieved difference of heights between a profile and the same profile moved up, less the truth difference.

    For each shift the noise-free ordinary traces of the two positions are inverted (``start`` the
    tracker's value or the true one) and the heights at 25 common plasma frequencies are compared.
    Returns the errors of every comparison (metres), the shifts, and the truth differences.
    """
    from tss.constants import density_from_plasma_frequency, plasma_frequency
    from tss.interfaces import DensityProfile
    from tss.l4_retrieval.error_budget import height_at_plasma_frequency_m
    from tss.l5_assessment.scoring import truth_altitude_at_density_m
    from tss.studies import wp6_uncertainty as wu

    def retrieve(l0: Any) -> tuple[Any, Any]:
        case = wu.chapman_case(name, config, "leo_500km_single", l0=l0)
        if start == "in_situ":
            case["f0_hz"] = case["f0_true_hz"]
        _, _, prof = wu.production_objects(case, 300.0)
        return prof, case["truth"]

    prof1, truth1 = retrieve(_shifted_l0(name, 0.0, 1.0))
    errors: list[float] = []
    shifts: list[float] = []
    truth_diff: list[float] = []
    for delta in deltas_m:
        prof2, truth2 = retrieve(_shifted_l0(name, float(delta), float(shape_factor)))
        pf1, pf2 = plasma_frequency(prof1.ne), plasma_frequency(prof2.ne)
        # the span both profiles cover, without the top three levels of either: near the peak the
        # lamina law and the cusp dominate, and the truth height at a density there is steep in density
        lo, hi = max(pf1.min(), pf2.min()) * 1.001, min(np.sort(pf1)[-4], np.sort(pf2)[-4])
        if hi <= lo:
            continue
        f_req = np.linspace(lo, hi, 25)
        z1, _ = height_at_plasma_frequency_m(prof1, f_req)
        z2, _ = height_at_plasma_frequency_m(prof2, f_req)
        ne_req = density_from_plasma_frequency(f_req)
        dummy = DensityProfile(alt_m=np.zeros_like(ne_req), ne=ne_req)
        t1 = truth_altitude_at_density_m(dummy, truth1)
        t2 = truth_altitude_at_density_m(dummy, truth2)
        err = (z2 - z1) - (t2 - t1)
        ok = np.isfinite(err)
        errors += err[ok].tolist()
        shifts += [float(delta)] * int(np.count_nonzero(ok))
        truth_diff += (t2 - t1)[ok].tolist()
    return {"errors_m": np.asarray(errors), "shifts_m": np.asarray(shifts), "truth_diff_m": np.asarray(truth_diff)}


# -- workers --------------------------------------------------------------------------


def _chain_job(args: tuple[Any, ...]) -> dict[str, Any]:
    """The whole-chain bias at one latitude and seed, with the dispersion on or off (field_inversion's chain).

    ``args`` is ``(lat, seed, variant)`` or ``(lat, seed, variant, l3)``, ``l3`` the run's L3 tier
    (``tiers.l3`` of the configuration, so the tracker fixes of 2026-12-03 reach these runs).
    """
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    from tss.interfaces import PlatformState
    from tss.pipeline import Pipeline, build_tiers
    from tss.studies import build_instrument, campaign_grids, sweep_from_config
    from tss.studies import field_inversion as fi

    lat, seed, variant = args[:3]
    l3_spec = args[3] if len(args) > 3 else "baseline"
    config = _config()
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    epoch = str(config.get("epoch", "2026-01-01T12:00:00Z"))
    platform = PlatformState(alt_m=fi.ALT_SAT_M, lat_deg=lat, lon_deg=0.0,
                             velocity_ned_mps=np.array([7600.0, 0.0, 0.0]), epoch=epoch)
    tiers = build_tiers({"l0": "chapman", "l1": {"name": "analytic", "modes": ["O"]}, "l3": l3_spec,
                         "l4": "lamination_magnetoionic", "l5": "standard"})
    spec: Any = "baseline" if variant == "full" else {"name": "baseline", "in_dwell_dispersion": False}
    tiers["l2"] = build_instrument(spec, config)
    pipe = Pipeline(tiers, seed=int(seed), keep_intermediates=True)
    res = pipe.run_configuration("field_inversion", platform=platform, sweep=sweep, freq_hz=freq_hz, alt_m=alt_m, epoch=epoch)
    truth_start = float(pipe.tiers["l1"].plasma_frequency_at(res.truth, fi.ALT_SAT_M))
    lost = float(res.retrieved.flags.get("start_plasma_hz", math.inf)) > 1.2 * truth_start
    e = res.assessment.errors
    return {"lat": lat, "seed": seed, "variant": variant, "lost": bool(lost),
            "bias_m": float(e["height_error_bias_m"]), "rms_m": float(e["height_error_rms_m"])}


def _exact_latitude(lat: float) -> dict[str, float]:
    """The exact-trace bias at a latitude of the chain: noise-free ordinary trace, true start and tracker's start."""
    from tss.interfaces import IonosphereState, PlatformState
    from tss.l1_propagation.lamination import geomagnetic_field_model
    from tss.l5_assessment.scoring import height_error_at_matched_density_m
    from tss.registry import build
    from tss.studies import campaign_grids
    from tss.studies import field_inversion as fi
    from tss.studies import wp6_uncertainty as wu

    config = _config()
    alt_m, freq_grid = campaign_grids(config)
    epoch = str(config.get("epoch", "2026-01-01T12:00:00Z"))
    platform = PlatformState(alt_m=fi.ALT_SAT_M, lat_deg=lat, lon_deg=0.0,
                             velocity_ned_mps=np.array([7600.0, 0.0, 0.0]), epoch=epoch)
    l0 = build("l0", "chapman")
    truth: IonosphereState = l0.state_at(lat, 0.0, epoch, alt_m)
    l1 = build("l1", "analytic", modes=["O"])
    e = l1.echoes(truth, platform, np.asarray(freq_grid, dtype=float), np.random.default_rng(wu.L1_ECHO_SEED))
    is_o = np.array([str(m) == "O" for m in e.mode]) & np.isfinite(e.group_delay_s)
    order = np.argsort(e.freq_hz[is_o])
    f = np.asarray(e.freq_hz, dtype=float)[is_o][order]
    r = 0.5 * wu.C_LIGHT * np.asarray(e.group_delay_s, dtype=float)[is_o][order]
    f0_true = float(l1.plasma_frequency_at(truth, platform.alt_m))
    keep = f > f0_true
    field, _ = geomagnetic_field_model(lat, 0.0, epoch, platform.alt_m)
    grid = np.asarray(freq_grid, dtype=float)
    case = {"label": f"chain_lat_{lat:g}", "kind": "chapman", "freq_hz": f[keep], "range_m": r[keep], "f0_true_hz": f0_true,
            "f0_hz": wu.tracker_start_hz(grid, float(f[keep][0])), "h_s_m": float(platform.alt_m), "field": field,
            "grid_hz": grid, "platform": platform, "truth": truth, "theta_deg": float("nan")}
    out: dict[str, float] = {"lat": lat}
    for start in ("in_situ", "tracker"):
        c = dict(case)
        if start == "in_situ":
            c["f0_hz"] = c["f0_true_hz"]
        _, _, prof = wu.production_objects(c, 300.0)
        out[start] = float(np.mean(height_error_at_matched_density_m(prof, truth)))
    return out


def _lamina_job(spec: dict[str, Any]) -> dict[str, Any]:
    from tss.studies import wp6_uncertainty as wu

    config = _config()
    case = (wu.exponential_case(spec["theta_deg"]) if spec["kind"] == "exponential"
            else wu.chapman_case(spec["name"], config, "leo_500km_single"))
    d, e = exact_trace_errors(case)
    slope, r2 = depth_slope(d, e)
    return {"case": case["label"], "depth_m": d, "error_m": e, "slope": slope, "r2": r2,
            "rms_m": float(np.sqrt(np.mean(e**2))), "median_m": float(np.median(e))}


def _pair_job(spec: tuple[str, str, float, str]) -> dict[str, Any]:
    name, label, factor, start = spec
    res = pair_differences(name, list(DEFAULTS["pair_deltas_m"]), _config(), start=start, shape_factor=factor)
    return {"profile": name, "shape": label, "start": start, **res}


def _dispersion_off_job(job: tuple[Any, ...]) -> dict[str, Any]:
    from tss.studies import wp6_campaign as wc

    out = wc.run_job(job)
    s = out["samples"]
    if s is None:
        return {"run_id": out["run"]["run_id"], "error": out["run"].get("error", "")}
    ok = np.isfinite(s["truth_range_m"]) & np.isfinite(s["track_range_m"]) & (s["quality"] == 0)
    return {"run_id": out["run"]["run_id"], "error": "", "resid": (s["track_range_m"] - s["truth_range_m"])[ok]}


def _init_dispersion_off(config: dict[str, Any], opts: dict[str, Any]) -> None:
    from tss.studies import wp6_campaign as wc

    c = json.loads(json.dumps(config, default=str))
    c["tiers"]["l2"] = {"name": "baseline", "in_dwell_dispersion": False}
    wc._init(c, opts)


# -- the study ------------------------------------------------------------------------


def _stats(x: np.ndarray) -> dict[str, float]:
    x = np.asarray(x, dtype=float)
    x = x[np.isfinite(x)]
    if x.size == 0:
        return {"n": 0}
    return {"n": int(x.size), "median": float(np.median(x)), "p5": float(np.percentile(x, 5)),
            "p95": float(np.percentile(x, 95)), "rms": float(np.sqrt(np.mean(x**2))), "mean": float(np.mean(x))}


@register_study(
    "wp6_bias",
    description="WP6 Phase 1b: the steady bias split, the lamina-law slope, the leading-edge share and the differential bias of a pair",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-18", "SCI-07"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.studies import wp4_campaign as w
    from tss.studies import wp6_campaign as wc
    from tss.studies import wp6_uncertainty as wu

    opts = {**DEFAULTS, **dict(config.get("wp6_bias", {}) or {})}
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "chain_noise": list(SEEDS), "l1_echoes": wu.L1_ECHO_SEED}
    workers = int(opts["workers"] or max(min((os.cpu_count() or 2) - 2, 17), 1))
    lines: list[str] = []
    metrics: dict[str, Any] = {}
    outputs: list[Path] = []

    # (1) the steady bias ---------------------------------------------------------------
    l3_spec = (config.get("tiers") or {}).get("l3", "baseline")
    chain_jobs = [(lat, s, v, l3_spec) for lat in LATITUDES_DEG for s in SEEDS for v in ("full", "dispersion_off")]
    with ProcessPoolExecutor(max_workers=min(workers, len(chain_jobs))) as ex:
        chain = list(ex.map(_chain_job, chain_jobs, chunksize=1))
        exact = list(ex.map(_exact_latitude, LATITUDES_DEG))
    rows1 = []
    lines += ["## (1) The steady bias of the whole chain, split", "",
              "Whole chain, ordinary echo only, magnetoionic inversion, the `field_inversion` set-up at five latitudes and six seeds "
              "(median over the seeds that did not lose the low band, with the quartiles in brackets).  Retrieved less true, at matched density, in metres.  "
              "Dispersion off: the instrument model without the dispersion within a dwell.  Exact trace: the noise-free ordinary "
              "trace inverted at the same sounding frequencies, with the true starting value and with the tracker's.", "",
              "| Latitude | Full chain | Dispersion off | Exact, tracker start | Exact, true start | = Dispersion smear | + Leading edge and extraction | "
              "+ Starting value | + Lamina discretisation |", "|---|---|---|---|---|---|---|---|---|"]
    for ex_row in exact:
        lat = ex_row["lat"]
        med = {v: float(np.median([c["bias_m"] for c in chain if c["lat"] == lat and c["variant"] == v and not c["lost"]] or [np.nan]))
               for v in ("full", "dispersion_off")}
        parts = split_steady_bias(full=med["full"], dispersion_off=med["dispersion_off"], exact_tracker_start=ex_row["tracker"],
                                  exact_in_situ=ex_row["in_situ"])
        spread = {v: np.percentile([c["bias_m"] for c in chain if c["lat"] == lat and c["variant"] == v and not c["lost"]] or [np.nan], [25, 75])
                  for v in ("full", "dispersion_off")}
        rows1.append({"lat_deg": lat, "full_m": med["full"], "dispersion_off_m": med["dispersion_off"],
                      "full_p25_m": float(spread["full"][0]), "full_p75_m": float(spread["full"][1]),
                      "dispersion_off_p25_m": float(spread["dispersion_off"][0]), "dispersion_off_p75_m": float(spread["dispersion_off"][1]),
                      "exact_tracker_start_m": ex_row["tracker"], "exact_in_situ_m": ex_row["in_situ"], **{f"part_{k}_m": v for k, v in parts.items()},
                      "n_lost_full": sum(c["lost"] for c in chain if c["lat"] == lat and c["variant"] == "full"),
                      "n_lost_off": sum(c["lost"] for c in chain if c["lat"] == lat and c["variant"] == "dispersion_off")})
        lines.append(f"| {lat:g} | {med['full']:.0f} ({spread['full'][0]:.0f} to {spread['full'][1]:.0f}) | "
                     f"{med['dispersion_off']:.0f} ({spread['dispersion_off'][0]:.0f} to {spread['dispersion_off'][1]:.0f}) | {ex_row['tracker']:.0f} | {ex_row['in_situ']:.0f} | "
                     f"{parts['dispersion_smear']:.0f} | {parts['leading_edge_and_extraction']:.0f} | {parts['starting_value']:.0f} | "
                     f"{parts['lamina_discretisation']:.0f} |")
    metrics["steady"] = rows1
    p1 = out_dir / "wp6_bias_steady.csv"
    with p1.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows1[0]))
        wr.writeheader()
        wr.writerows(rows1)
    outputs.append(p1)

    # (2) the lamina law -------------------------------------------------------------------
    specs = ([{"kind": "chapman", "name": n} for n in w.PROFILES] + [{"kind": "exponential", "theta_deg": t} for t in (5.0, 10.0, 30.0, 50.0, 70.0, 90.0)])
    with ProcessPoolExecutor(max_workers=min(workers, len(specs))) as ex:
        lam = list(ex.map(_lamina_job, specs))
    d_all = np.concatenate([x["depth_m"] for x in lam])
    e_all = np.concatenate([x["error_m"] for x in lam])
    beta, r2 = depth_slope(d_all, e_all)
    chap = [x for x in lam if not x["case"].startswith("exp_")]
    d_c, e_c = np.concatenate([x["depth_m"] for x in chap]), np.concatenate([x["error_m"] for x in chap])
    beta_c, r2_c = depth_slope(d_c, e_c)
    magnitude = float(np.median([x["rms_m"] for x in chap]))
    lines += ["", "## (2) The lamina law", "",
              "Exact ordinary trace, true starting value, height error at matched density (retrieved less true).  The slope "
              "through the origin against depth and the share of the variance it explains show that depth is not the variable; "
              "the rms and median error are what the budget carries.", "",
              "| Case | Levels | Median error (m) | RMS error (m) | Largest error (m) | Slope against depth | Variance explained by it |",
              "|---|---|---|---|---|---|---|"]
    for x in lam:
        lines.append(f"| {x['case']} | {x['depth_m'].size} | {x['median_m']:.0f} | {x['rms_m']:.0f} | {np.max(np.abs(x['error_m'])):.0f} | "
                     f"{x['slope']:.4f} | {x['r2']:.2f} |")
    lines.append(f"| all cases | {d_all.size} | {np.median(e_all):.0f} | {np.sqrt(np.mean(e_all**2)):.0f} | {np.max(np.abs(e_all)):.0f} | {beta:.4f} | {r2:.2f} |")
    lines.append(f"| Chapman cases | {d_c.size} | {np.median(e_c):.0f} | {np.sqrt(np.mean(e_c**2)):.0f} | {np.max(np.abs(e_c)):.0f} | {beta_c:.4f} | {r2_c:.2f} |")
    lines += ["", f"**Lamina-law magnitude for the budget: {magnitude:.0f} m** (the median over the six Chapman profiles of the rms error)."]
    metrics["lamina_law"] = {"slope_all": beta, "r2_all": r2, "slope_chapman": beta_c, "r2_chapman": r2_c,
                             "magnitude_m": magnitude, "per_case_rms_m": {x["case"]: x["rms_m"] for x in lam},
                             "per_case_slope": {x["case"]: x["slope"] for x in lam}}
    p2 = out_dir / "wp6_bias_lamina_law.csv"
    with p2.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["case", "depth_m", "error_m"])
        for x in lam:
            for dd, ee in zip(x["depth_m"], x["error_m"], strict=True):
                wr.writerow([x["case"], repr(float(dd)), repr(float(ee))])
    outputs.append(p2)

    # (3) the leading-edge share ---------------------------------------------------------
    base = Path(opts.get("baseline", "data/reference/wp5_rebaseline_campaign"))
    if not base.is_absolute():
        base = repo_root() / base
    with (base / "wp6_campaign_runs.csv").open(encoding="utf-8", newline="") as fh:
        runs = {r["run_id"]: r for r in csv.DictReader(fh)}
    on_resid: list[float] = []
    for r in wc.read_gz(base / "wp6_campaign_samples.csv.gz"):
        meta = runs[r["run_id"]]
        if meta["set"] != "chapman" or float(r["quality"]) != 0.0:
            continue
        t, o = float(r["truth_range_m"]), float(r["track_range_m"])
        if math.isfinite(t) and math.isfinite(o):
            on_resid.append(o - t)
    jobs3 = [("chapman", p, s, c) for p in w.PROFILES for s in wc.CHAPMAN_SEEDS for c in ("on", "off")]
    wopts = {**wc.DEFAULTS, "isis_sample": 0}
    with ProcessPoolExecutor(max_workers=min(workers, len(jobs3)), initializer=_init_dispersion_off, initargs=(config, wopts)) as ex:
        off = list(ex.map(_dispersion_off_job, jobs3, chunksize=1))
    off_resid = np.concatenate([x["resid"] for x in off if not x["error"]])
    med_on, med_off = float(np.median(on_resid)), float(np.median(off_resid))
    phi = leading_edge_fraction(median_on=med_on, median_off=med_off)
    lines += ["", "## (3) The leading-edge share of the range bias", "",
              f"Clean samples of the 60 Chapman runs of `{base.name}` (dispersion on): {len(on_resid)} samples, median residual "
              f"{med_on:.0f} m.  The same 60 runs with the dispersion within a dwell switched off: {off_resid.size} samples, median "
              f"{med_off:.0f} m.  **Leading-edge share {phi:.2f}**, dispersion smear {1 - phi:.2f}."]
    metrics["leading_edge"] = {"median_on_m": med_on, "median_off_m": med_off, "fraction": phi}

    # (4) the differential bias of a pair ------------------------------------------------
    pair_jobs = [(n, lab, fac, st) for n in w.PROFILES for lab, fac in SHAPE_FACTORS for st in ("tracker", "in_situ")]
    with ProcessPoolExecutor(max_workers=min(workers, len(pair_jobs))) as ex:
        pairs = list(ex.map(_pair_job, pair_jobs, chunksize=1))
    lines += ["", "## (4) The differential bias of a pair", "",
              f"A Chapman layer moved up by {PAIR_DELTAS_M[0] / 1e3:.1f} to {PAIR_DELTAS_M[-1] / 1e3:.1f} km in {len(PAIR_DELTAS_M)} steps "
              "(`rigid`) or moved and with its scale height raised by 10 % (`non_rigid`); noise-free ordinary traces inverted with the "
              "tracker's starting value or the true one; the retrieved difference of heights at 25 common plasma frequencies less the "
              "truth difference (metres), from the lowest frequency both cover to the fourth-highest level of the shorter profile.  What the two passes share cancels; this is what does not.", "",
              "| Profile | Shape | Start | Comparisons | Median (m) | 5th to 95th (m) | RMS (m) | RMS / dt at 1, 4.4, 8.7 min (m/s) |",
              "|---|---|---|---|---|---|---|---|"]
    prow = []
    for p in pairs:
        s = _stats(p["errors_m"])
        prow.append({"profile": p["profile"], "shape": p["shape"], "start": p["start"], **s})
        if s["n"]:
            lines.append(f"| {p['profile']} | {p['shape']} | {p['start']} | {s['n']} | {s['median']:.0f} | {s['p5']:.0f} to {s['p95']:.0f} | "
                         f"{s['rms']:.0f} | " + ", ".join(f"{s['rms'] / dt:.2f}" for dt in (60.0, 264.0, 522.0)) + " |")
    lines += ["", "Pooled over the six profiles:", "", "| Shape | Start | Comparisons | Median (m) | RMS (m) | 95th percentile of |error| (m) |", "|---|---|---|---|---|---|"]
    pooled: dict[str, Any] = {}
    for lab, _ in SHAPE_FACTORS:
        for st in ("tracker", "in_situ"):
            x = np.concatenate([p["errors_m"] for p in pairs if p["shape"] == lab and p["start"] == st])
            s = _stats(x)
            s["p95_abs"] = float(np.percentile(np.abs(x[np.isfinite(x)]), 95))
            pooled[f"{lab}|{st}"] = s
            lines.append(f"| {lab} | {st} | {s['n']} | {s['median']:.0f} | {s['rms']:.0f} | {s['p95_abs']:.0f} |")
    metrics["pairs"] = {"pooled": pooled, "by_profile": prow}
    p4 = out_dir / "wp6_bias_pairs.csv"
    with p4.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["profile", "shape", "start", "shift_m", "truth_diff_m", "error_m"])
        for p in pairs:
            for a, b, c in zip(p["shifts_m"], p["truth_diff_m"], p["errors_m"], strict=True):
                wr.writerow([p["profile"], p["shape"], p["start"], repr(float(a)), repr(float(b)), repr(float(c))])
    outputs.append(p4)

    table = BiasTable(leading_edge_fraction=phi, lamina_law_magnitude_m=magnitude,
                      provenance={"study": "wp6_bias", "git_commit": str(getattr(manifest, "git", {}).get("commit", "")),
                                  "lamina_law_cases": "6 Chapman profiles and 6 exponential topsides, exact traces, true start",
                                  "leading_edge": f"60 Chapman runs of {base.name}, dispersion on and off"})
    p_yaml = out_dir / "bias.yaml"
    write_bias_table(table, p_yaml)
    outputs.append(p_yaml)
    p_json = out_dir / "wp6_bias.json"
    p_json.write_text(json.dumps({"options": opts, "metrics": metrics}, indent=2, default=str), encoding="utf-8")
    outputs.append(p_json)
    return StudyResult(outputs=outputs, summary="\n".join(lines) + "\n", metrics={
        "leading_edge_fraction": phi, "lamina_law_magnitude_m": magnitude, "steady_full_median_m": float(np.median([r["full_m"] for r in rows1])),
        "pair_rms_tracker_rigid_m": pooled["rigid|tracker"]["rms"], "pair_rms_in_situ_rigid_m": pooled["rigid|in_situ"]["rms"]})
