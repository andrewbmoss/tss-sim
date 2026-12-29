"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: -

WP6 Phase 5, the minimum on depletion crossings: does the chain notice a depleted
layer below the spacecraft, and how often does it cry wolf?

WHAT IS RUN
-----------
A synthetic set drawn by :func:`draw_cases`.  Each case is one of the six Chapman
ionospheres of ``wp4_campaign`` with hmF2 moved by up to 30 km and the scale height
by up to 20 %, clutter on, A1 stepped sweep, one noise realisation.  A depleted case
carries a :class:`BiteOut` between the spacecraft and the peak: a Gaussian in height
and, zonally, a Gaussian 300 km across at half depth, 1 to 3 decades deep at its
centre, sounded within 150 km of the centre.  A level case has none.

This is a vertical 1-D depletion.  A real bubble has walls that return off-vertical
echoes, which the analytic L1 tier does not model; inversion across a crossing and
the wall echoes stay with WP10.

WHAT IS COUNTED
---------------
A case is a **crossing** when the true plasma frequency falls again somewhere going
down from the spacecraft to the undisturbed peak, so that the lamination's premise
fails.  Detection is the share of crossings that yield a profile and are flagged by
:func:`tss.l4_retrieval.depletion.screen_depletion`; the false alarm rate is the
share of level cases that yield a profile and are flagged.  A case with no traced
point yields no profile and is counted separately.

The thresholds of the detector were set on the set of seed ``dev_seed`` and the
rates are read on the set of seed ``test_seed``.  Beside the rates: the median height
error of the levels before the screen and of those it keeps, and what each pair of
thresholds would have given (:func:`threshold_sweep`).

CONFIGURATION
-------------
``wp6_depletion`` block, all optional::

    dev_seed: 101
    dev_per_profile: 15       # 0 leaves the development set out
    test_seed: 202
    test_per_profile: 40      # each depleted and level
    workers: null             # default: cores less two
    reader: trace             # or "second": tss.l3_signal.second_reading

With ``reader: second`` the screen judges the second reading, with its own thresholds, and every row also carries the
verdict on the tracker's trace (``detected_trace``, ``error_kept_trace_m``), so the two are compared on the same
cases, and the verdict with only the readings within 20 km of the true O echo (``detected_true_readings``).

RUNNING
-------
``tss study wp6_depletion --out results/wp6_depletion --strict``.
"""

from __future__ import annotations

import io
import json
import os
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import fields, replace
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT, R_EARTH_M
from tss.studies import StudyResult, register_study

SPACECRAFT_ALT_M = 5.0e5
ENVELOPE_FWHM_M = 3.0e5
MAX_ECHO_DELAY_S = 3.0e3
"""Echoes delayed longer than this are dropped before the receiver.

A sounding frequency that lands on a layer's peak gets a delay without bound from the analytic L1 tier, and the
instrument model sizes its record by the longest delay, so one such echo can ask for more memory than there is.  The
longest delay in the pinned run is 1,875 s, so this changes nothing there."""


class BiteOut:
    """An L0 tier with a depletion cut out of another tier's state.

    The density is multiplied by ``1 - (1 - 10**-decades) share g(h)``, ``g`` a
    Gaussian of 1/e half height ``half_height_m`` about ``centre_alt_m`` and
    ``share`` the zonal envelope, one on the centre meridian and one half
    ``fwhm_m / 2`` east or west of it.  The structure is field aligned: it does not
    change along the meridian.  The magnetic field is untouched.  Motion comes from
    :class:`~tss.l0_ionosphere.TranslatedTruth` around it.
    """

    name = "bite_out"
    layer = "l0"

    def __init__(self, inner: Any, *, decades: float, half_height_m: float, centre_alt_m: float,
                 centre_lat_deg: float, centre_lon_deg: float, fwhm_m: float = ENVELOPE_FWHM_M) -> None:
        self.inner = inner
        self.decades = float(decades)
        self.half_height_m = float(half_height_m)
        self.centre_alt_m = float(centre_alt_m)
        self.centre_lat_deg = float(centre_lat_deg)
        self.centre_lon_deg = float(centre_lon_deg)
        self.fwhm_m = float(fwhm_m)

    def share(self, lat_deg: float, lon_deg: float) -> float:
        dlon = (float(lon_deg) - self.centre_lon_deg + 180.0) % 360.0 - 180.0
        east = np.radians(dlon) * R_EARTH_M * np.cos(np.radians(self.centre_lat_deg))
        return float(np.exp(-4.0 * np.log(2.0) * (east / self.fwhm_m) ** 2))

    def state_at(self, lat_deg: float, lon_deg: float, epoch: str, alt_m: np.ndarray) -> Any:
        base = self.inner.state_at(lat_deg, lon_deg, epoch, alt_m)
        g = np.exp(-(((np.asarray(base.alt_m, dtype=float) - self.centre_alt_m) / self.half_height_m) ** 2))
        factor = 1.0 - (1.0 - 10.0 ** (-self.decades)) * self.share(lat_deg, lon_deg) * g
        return replace(base, ne=base.ne * factor, source=f"{base.source} + bite_out({self.decades:g} decades)")

    def describe(self) -> Mapping[str, Any]:
        return {"layer": "l0", "name": self.name, "decades": self.decades, "half_height_m": self.half_height_m,
                "centre_alt_m": self.centre_alt_m, "centre_lat_deg": self.centre_lat_deg,
                "centre_lon_deg": self.centre_lon_deg, "fwhm_m": self.fwhm_m, "inner": dict(self.inner.describe())}


def draw_cases(n_per_profile: int, *, seed: int, depleted: bool) -> list[dict[str, Any]]:
    """``n_per_profile`` cases of each of the six profiles, depleted or level."""
    from tss.studies import wp4_campaign as w

    rng = np.random.default_rng([int(seed), int(bool(depleted))])
    out: list[dict[str, Any]] = []
    for profile, (_lat, _lt, _fo, hm, hp, _d) in w.PROFILES.items():
        for i in range(int(n_per_profile)):
            hmf2 = min(hm + rng.uniform(-3.0e4, 3.0e4), SPACECRAFT_ALT_M - 6.0e4)
            scale = hp * rng.uniform(0.8, 1.2)
            decades = rng.uniform(1.0, 3.0)
            half = min(rng.uniform(2.0e4, 5.0e4), (SPACECRAFT_ALT_M - hmf2) / 2.5)
            centre = rng.uniform(hmf2 + half, SPACECRAFT_ALT_M - half)
            offset = rng.uniform(-0.5, 0.5) * ENVELOPE_FWHM_M
            out.append({"profile": profile, "index": i, "depleted": bool(depleted),
                        "hmf2_m": float(hmf2), "scale_m": float(scale),
                        "decades": float(decades) if depleted else 0.0, "half_height_m": float(half),
                        "centre_alt_m": float(centre), "offset_m": float(offset),
                        "noise_seed": int(rng.integers(1, 2**31))})
    return out


def l0_for_case(case: Mapping[str, Any], *, lat_deg: float, lon_deg: float) -> Any:
    """The L0 tier of one case, the sub-satellite point ``offset_m`` east of the depletion's centre."""
    from tss.registry import build
    from tss.studies import wp4_campaign as w

    fo = w.PROFILES[case["profile"]][2]
    kw: dict[str, Any] = {"hmf2_m": case["hmf2_m"], "plasma_scale_height_m": case["scale_m"]}
    if fo is not None:
        kw["nmf2"] = w._nm_from_fo(fo)
    layer = build("l0", "chapman", **kw)
    if not case["depleted"]:
        return layer
    centre_lon = float(lon_deg) - float(np.degrees(case["offset_m"] / (R_EARTH_M * np.cos(np.radians(lat_deg)))))
    return BiteOut(layer, decades=case["decades"], half_height_m=case["half_height_m"],
                   centre_alt_m=case["centre_alt_m"], centre_lat_deg=lat_deg, centre_lon_deg=centre_lon)


def drop_unbounded_delays(echoes: Any, max_delay_s: float = MAX_ECHO_DELAY_S) -> Any:
    """The echoes delayed no longer than ``max_delay_s``; the set itself when none is longer."""
    delay = np.asarray(echoes.group_delay_s, dtype=float)
    keep = ~(delay > float(max_delay_s))
    if keep.all():
        return echoes
    cut = {f.name: np.asarray(v)[keep] for f in fields(echoes)
           if (v := getattr(echoes, f.name)) is not None and np.shape(v)[:1] == delay.shape}
    return replace(echoes, **cut)


TRUE_READING_M = 2.0e4
"""A reading within this of the true O echo's virtual range counts as a reading of that echo."""


def true_range_m(echoes: Any, freq_hz: np.ndarray, mode: str = "O") -> np.ndarray:
    """The shortest true virtual range of ``mode`` ("O" or "X") at each sounding, NaN where none returns."""
    ef = np.asarray(echoes.freq_hz, dtype=float)
    delay = np.asarray(echoes.group_delay_s, dtype=float)
    of_mode = np.asarray(echoes.mode).astype(str) == str(mode)
    out = np.full(np.shape(freq_hz), np.nan)
    for i, f in enumerate(np.asarray(freq_hz, dtype=float)):
        sel = of_mode & (np.abs(ef - f) < 2.0e3)
        if sel.any():
            out[i] = C_LIGHT * float(delay[sel].min()) / 2.0
    return out


def true_o_range_m(echoes: Any, freq_hz: np.ndarray) -> np.ndarray:
    """The shortest true O virtual range at each sounding, NaN where no O echo returns."""
    return true_range_m(echoes, freq_hz, "O")


def is_crossing(f_n_hz: np.ndarray, *, tolerance_hz: float = 1.0e3) -> bool:
    """Whether plasma frequency, listed from the spacecraft downward, falls again anywhere."""
    f = np.asarray(f_n_hz, dtype=float)
    return bool(np.any(np.diff(f) < -float(tolerance_hz)))


def run_case(case: Mapping[str, Any], config: Mapping[str, Any]) -> dict[str, Any]:
    """One case through L0 to L4; the trace, the truth's verdict and the retrieved profile."""
    from tss.config import load_yaml, resolve_path
    from tss.constants import plasma_frequency
    from tss.pipeline import build_tiers
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp4_campaign as w

    conf = load_yaml(resolve_path("leo_500km_single", subdir="configurations"))
    lat, lt, *_ = w.PROFILES[case["profile"]]
    lon = w._lon_for_local_time(lt)
    platform = replace(platform_for(conf, w.EPOCH), lat_deg=float(lat), lon_deg=lon)
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    l0 = l0_for_case(case, lat_deg=float(lat), lon_deg=lon)

    down = np.arange(float(platform.alt_m), case["hmf2_m"], -500.0)[::-1]
    truth_fine = l0.state_at(float(lat), lon, w.EPOCH, down)
    crossing = is_crossing(plasma_frequency(np.asarray(truth_fine.ne, dtype=float))[::-1])

    state = l0.state_at(float(lat), lon, w.EPOCH, alt_m)
    tiers = build_tiers({k: config["tiers"][k] for k in ("l1", "l3", "l4")})
    l2 = build_instrument(config["tiers"]["l2"], config, conf)
    clutter = w._clutter_for(dict(config), "on")
    stream = int(case["noise_seed"])
    echoes = tiers["l1"].echoes(state, platform, freq_hz, np.random.default_rng([stream, 0]))
    echoes_truth = echoes
    if clutter is not None:
        echoes = clutter.augment(echoes, state, platform, freq_hz, np.random.default_rng([stream, 1]))
    echoes = drop_unbounded_delays(echoes)
    signal = l2.receive(echoes, sweep, np.random.default_rng([stream, 2]))
    ionogram = tiers["l3"].form_ionogram(signal, platform)
    profile = tiers["l4"].invert(ionogram, platform)
    traced = int(np.count_nonzero(np.isfinite(np.asarray(ionogram.virtual_range_m, dtype=float)[:, 0])))
    return {**case, "crossing": bool(crossing), "n_trace": traced, "ionogram": ionogram, "profile_l4": profile,
            "truth": truth_fine, "l3": tiers["l3"], "signal": signal, "platform": platform,
            "echoes_truth": echoes_truth, "f0_true_hz": float(plasma_frequency(np.asarray(truth_fine.ne, dtype=float))[-1])}


def rates(rows: list[Mapping[str, Any]]) -> dict[str, Any]:
    """Detection and false alarm over the rows of a set."""
    crossing = [r for r in rows if r["depleted"] and r["crossing"]]
    level = [r for r in rows if not r["depleted"]]
    with_c = [r for r in crossing if r["n_trace"] > 0]
    with_l = [r for r in level if r["n_trace"] > 0]

    def share(rs: list[Mapping[str, Any]]) -> float:
        return float(np.mean([bool(r["detected"]) for r in rs])) if rs else float("nan")

    return {"n_crossing_with_profile": len(with_c), "n_crossing_without_profile": len(crossing) - len(with_c),
            "detection": share(with_c), "n_level_with_profile": len(with_l),
            "n_level_without_profile": len(level) - len(with_l), "false_alarm": share(with_l),
            "n_depleted_not_crossing": sum(1 for r in rows if r["depleted"] and not r["crossing"])}


# -- the study -----------------------------------------------------------------------------

DEFAULTS: dict[str, Any] = {"dev_seed": 101, "dev_per_profile": 15, "test_seed": 202, "test_per_profile": 40,
                            "workers": None, "reader": "trace"}
SWEEP_LATE_HZ = (2.5e5, 3.0e5, 3.5e5, 4.0e5, 5.0e5, 7.0e5, 1.0e9)
SWEEP_SLOPE_M_PER_HZ = (-1.0, 0.0, 0.005, 0.010, 0.015, 0.020, 0.030, 0.050)


def _height_error_m(profile: Any, truth: Any) -> float:
    """Median height error at matched density of the levels below the spacecraft's point, NaN with none."""
    from tss.l5_assessment.scoring import truth_altitude_at_density_m

    if np.size(profile.alt_m) < 2:
        return float("nan")
    e = np.abs(np.asarray(profile.alt_m, dtype=float) - truth_altitude_at_density_m(profile, truth))[:-1]
    e = e[np.isfinite(e)]
    return float(np.median(e)) if e.size else float("nan")


def score_case(case: Mapping[str, Any], config: Mapping[str, Any]) -> dict[str, Any]:
    """One case run and screened: the row the rates are counted from."""
    from tss.l4_retrieval.depletion import screen_depletion, trace_signatures

    got = run_case(case, config)
    ionogram, profile, truth = got.pop("ionogram"), got.pop("profile_l4"), got.pop("truth")
    l3, signal, platform, echoes = (got.pop(k) for k in ("l3", "signal", "platform", "echoes_truth"))
    reader = str((config.get("wp6_depletion") or {}).get("reader", DEFAULTS["reader"]))
    f0 = (profile.flags or {}).get("start_plasma_hz")
    judged = np.asarray(ionogram.virtual_range_m, dtype=float)[:, 0]
    screened = screen_depletion(profile, ionogram)
    settings: dict[str, Any] = {}
    extra: dict[str, Any] = {}
    if reader == "second":
        from tss.l3_signal import second_reading

        extra["detected_trace"] = bool(((screened.flags or {}).get("depletion") or {}).get("detected"))
        extra["error_kept_trace_m"] = _height_error_m(screened, truth)
        if not (profile.flags or {}).get("no_trace"):
            settings = dict(second_reading.load_model()["signatures"])
            judged = second_reading.second_reading(l3, signal, platform, ionogram, f0_hz=f0)
            screened = screen_depletion(profile, ionogram, reading=judged, **settings)
        # The same verdict with every reading that is not the true O echo taken out: a flag that needs one of
        # those was raised for the wrong reason.
        truth_o = true_o_range_m(echoes, ionogram.freq_hz)
        right = np.where(np.abs(judged - truth_o) <= TRUE_READING_M, judged, np.nan)
        again = screen_depletion(profile, ionogram, reading=right, **settings)
        extra["detected_true_readings"] = bool(((again.flags or {}).get("depletion") or {}).get("detected"))
    elif reader != "trace":
        raise ValueError(f"wp6_depletion reader must be 'trace' or 'second', not {reader!r}")
    record = (screened.flags or {}).get("depletion") or {}
    measures = trace_signatures(ionogram.freq_hz, judged, f0_hz=f0, window=settings.get("window", 4))
    return {**got, **extra, "detected": bool(record.get("detected")),
            "signatures": "+".join(record.get("signatures", [])),
            "affected_from_hz": record.get("affected_from_hz"),
            "levels": int(np.size(profile.alt_m)), "withheld_levels": int(record.get("withheld_levels", 0)),
            "late_by_hz": float(measures["late_by_hz"]), "min_slope_m_per_hz": float(measures["min_slope_m_per_hz"]),
            "nonpositive": int((profile.flags or {}).get("n_nonpositive_laminae", 0) or 0),
            "error_all_m": _height_error_m(profile, truth), "error_kept_m": _height_error_m(screened, truth)}


def threshold_sweep(rows: Sequence[Mapping[str, Any]], *, late_hz: Sequence[float] = SWEEP_LATE_HZ,
                    slope_m_per_hz: Sequence[float] = SWEEP_SLOPE_M_PER_HZ) -> list[dict[str, Any]]:
    """Detection and false alarm of every pair of thresholds, from the stored measures."""
    out = []
    for late in late_hz:
        for slope in slope_m_per_hz:
            hit = [{**r, "detected": bool(r["late_by_hz"] > late or r["min_slope_m_per_hz"] < slope
                                          or r["nonpositive"] > 0)} for r in rows]
            for r in hit:
                r.setdefault("depleted", False)
            got = rates(hit)
            out.append({"late_hz": float(late), "slope_m_per_hz": float(slope), "detection": got["detection"],
                        "false_alarm": got["false_alarm"]})
    return out


def _nanmedian(values: Sequence[float]) -> float:
    v = np.asarray([x for x in values if np.isfinite(x)], dtype=float)
    return float(np.median(v)) if v.size else float("nan")


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Rates of each set, by profile, the height errors behind them and the threshold sweep."""
    out: dict[str, Any] = {}
    for name in dict.fromkeys(r["set"] for r in rows):
        mine = [r for r in rows if r["set"] == name]
        hit = [r for r in mine if r["depleted"] and r["crossing"] and r["n_trace"] > 0]
        level = [r for r in mine if not r["depleted"]]
        out[name] = {
            **rates(mine),
            "by_profile": {p: rates([r for r in mine if r["profile"] == p])
                           for p in dict.fromkeys(r["profile"] for r in mine)},
            "median_error_m": {
                "level": _nanmedian([r["error_all_m"] for r in level]),
                "crossing_caught_before": _nanmedian([r["error_all_m"] for r in hit if r["detected"]]),
                "crossing_caught_kept": _nanmedian([r["error_kept_m"] for r in hit if r["detected"]]),
                "crossing_missed": _nanmedian([r["error_all_m"] for r in hit if not r["detected"]]),
            },
            "levels_kept_of_caught": int(sum(r["levels"] - r["withheld_levels"] - 1 for r in hit if r["detected"])),
            "levels_of_caught": int(sum(r["levels"] - 1 for r in hit if r["detected"])),
            "threshold_sweep": threshold_sweep(mine),
        }
        if "detected_trace" in mine[0]:
            out[name]["on_the_trace"] = rates([{**r, "detected": r["detected_trace"]} for r in mine])
            out[name]["on_true_readings"] = rates([{**r, "detected": r["detected_true_readings"]} for r in mine])
    return out


def _worker(args: tuple) -> dict[str, Any]:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    return score_case(*args)


def compute(config: dict[str, Any]) -> dict[str, Any]:
    opts = {**DEFAULTS, **dict(config.get("wp6_depletion", {}) or {})}
    cases = []
    for name in ("dev", "test"):
        n = int(opts[f"{name}_per_profile"])
        for depleted in (True, False):
            cases += [{**c, "set": name} for c in draw_cases(n, seed=int(opts[f"{name}_seed"]), depleted=depleted)]
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    workers = max(1, min(workers, len(cases)))
    t0 = time.perf_counter()
    if workers == 1:
        rows = [score_case(c, config) for c in cases]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            rows = list(ex.map(_worker, [(c, config) for c in cases]))
    return {"options": {k: opts[k] for k in DEFAULTS if k != "workers"}, "workers": workers,
            "wall_s": time.perf_counter() - t0, "summary": summarise(rows), "rows": rows}


def _text(res: dict[str, Any]) -> str:
    lines = ["# wp6_depletion: detecting a depletion crossing from the trace", "",
             f"{len(res['rows'])} cases on {res['workers']} workers, {res['wall_s'] / 60:.1f} min.  The thresholds were"
             " set on the development set; the test set is the result.", ""]
    for name, s in res["summary"].items():
        e = s["median_error_m"]
        lines += [f"## {name} set", "",
                  f"Detection {s['detection']:.2f} of {s['n_crossing_with_profile']} crossings that gave a profile"
                  f" ({s['n_crossing_without_profile']} gave none); false alarm {s['false_alarm']:.3f} of"
                  f" {s['n_level_with_profile']} level cases.", "",
                  "| Profile | crossings | detection | level | false alarm |", "|---|---|---|---|---|"]
        lines += [f"| {p} | {b['n_crossing_with_profile']} | {b['detection']:.2f} | {b['n_level_with_profile']}"
                  f" | {b['false_alarm']:.2f} |" for p, b in s["by_profile"].items()]
        lines += ["", "Median height error (km): level "
                      f"{e['level'] / 1e3:.1f}; crossings caught {e['crossing_caught_before'] / 1e3:.1f}, the levels kept"
                      f" {e['crossing_caught_kept'] / 1e3:.1f}; crossings missed {e['crossing_missed'] / 1e3:.1f}."
                      f"  Of the {s['levels_of_caught']} levels of the caught crossings,"
                      f" {s['levels_kept_of_caught']} are kept.", ""]
    return "\n".join(lines)


@register_study(
    "wp6_depletion",
    description="WP6 P5: detection and false alarm of the depletion screen on a synthetic set",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-09"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(dict(config))
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}),
                      "wp6_depletion": [res["options"]["dev_seed"], res["options"]["test_seed"]]}
    rows = res["rows"]
    path = out_dir / "wp6_depletion_cases.csv"
    cols = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join(f"{r[c]:.6g}" if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n")
    jpath = out_dir / "wp6_depletion.json"
    jpath.write_text(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=2, default=str),
                     encoding="utf-8")
    test = res["summary"].get("test", {})
    return StudyResult(outputs=[path, jpath], summary=_text(res),
                       metrics={"detection": test.get("detection"), "false_alarm": test.get("false_alarm")})
