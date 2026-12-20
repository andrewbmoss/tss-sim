"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: INS-09

WP5 Phase 5, the exit of the ionogram-mode part of INS-09: how much of the Doppler
range bias is left after the ephemeris correction when the layer is tilted.

WHAT IS RUN
-----------
The six Chapman ionospheres of ``wp4_campaign``, clutter on, A1 stepped sweep, at
injected layer tilts of 0 to 5 degrees.  The analytic L1 tier sounds at vertical
incidence, so a tilt is injected where it acts on an ionogram: the echo closes at
``v_h sin(tilt)`` (:class:`TiltedEchoes`), which the ephemeris does not know.  The
L2 Doppler impairment is on (the campaign instrument leaves it off), and L3 runs
with ``ionogram_doppler: correct``.  Odd seeds close and even seeds open.

The same seeds give the same noise and clutter at every tilt, so the range a
column reads at a tilt less the range it reads at zero tilt is the bias the chain
actually kept.  With ``pairing`` on, a down sweep of the same scene is run one
period later and the two are paired (:mod:`tss.l3_signal.novel.sweep_pairing`).

WHAT IS COUNTED
---------------
One sample is one column with an O trace.  ``residual_m`` is the bias the
injected tilt leaves, from the echo's own Doppler shift, ``f_d c / (2 K_i)``;
``predicted_shift_m`` is the same with its sign; ``shift_m`` is the measured range
less that of the zero-tilt run; ``cell_m`` is the cell of the column's dwell.
``residual_m`` is therefore computed, not read from the ionogram, and the median
of ``shift_m / predicted_shift_m`` is what says the chain kept it.  The measured
shift also carries the detector's own scatter, a pick that moves to another peak
included, so its share within one cell is the lower of the two.  With ``control``
on, the zero-tilt scene is run once more with other noise and clutter, and
``control_shift_m`` is the difference of the two level runs: the scatter a pick
has with no Doppler at all, the number the measured share is to be read against.  The exit is that the residual is at most one
cell on 95 % of samples; where it is not, the bound is stated by frequency and
tilt: with the rate and the cell both of one dwell ``T``, one cell is reached at

    f = c / (2 T v_h sin(tilt))

whatever the step's rate (:func:`one_cell_frequency_hz`).

CONFIGURATION
-------------
``wp5_ins09`` block, all optional::

    seeds: [1, 2, 3, 4, 5]
    tilts_deg: [0, 1, 2, 3, 4, 5]     # must hold 0
    profiles: [mid_day_max, ...]      # default: all six
    configuration: leo_500km_single
    pairing: true
    control: true                     # a second zero-tilt run with other noise
    workers: null                     # default: cores less two

RUNNING
-------
``tss study wp5_ins09 --out results/wp5_ins09 --strict``.
"""

from __future__ import annotations

import io
import json
import os
import time
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT as _C_LIGHT
from tss.studies import StudyResult, register_study
from tss.studies.jobs import record_seeds

DEFAULTS: dict[str, Any] = {
    "seeds": [1, 2, 3, 4, 5], "tilts_deg": [0.0, 1.0, 2.0, 3.0, 4.0, 5.0], "profiles": None,
    "configuration": "leo_500km_single", "pairing": True, "control": True, "workers": None,
}
FREQUENCY_BANDS_HZ = ((0.0, 3.0e6), (3.0e6, 6.0e6), (6.0e6, 8.4e6), (8.4e6, 2.1e7))


class TiltedEchoes:
    """An L1 tier whose echoes close as they would off a layer tilted by ``tilt_deg``.

    Only the Doppler shift changes: it is taken from a second call of the inner
    tier with ``v_h sin(tilt)`` added to the platform's rate of descent, so it
    carries the inner tier's refractive index at the platform.  The platform the
    rest of the chain sees, the ephemeris, is not touched.
    """

    def __init__(self, inner: Any, tilt_deg: float) -> None:
        self.inner = inner
        self.tilt_deg = float(tilt_deg)

    def echoes(self, state: Any, platform: Any, freq_hz: np.ndarray, rng: np.random.Generator) -> Any:
        flat = self.inner.echoes(state, platform, freq_hz, rng)
        v = np.asarray(platform.velocity_ned_mps, dtype=float)
        closing = float(np.hypot(v[0], v[1])) * float(np.sin(np.radians(self.tilt_deg)))
        tilted = self.inner.echoes(state, replace(platform, velocity_ned_mps=v + np.array([0.0, 0.0, closing])),
                                   freq_hz, rng)
        return replace(flat, doppler_hz=tilted.doppler_hz)


def one_cell_frequency_hz(tilt_deg: float, *, v_horizontal_mps: float, dwell_s: float) -> float:
    """The frequency up to which a tilt's bias stays within one cell of one dwell (mu of 1)."""
    v = float(v_horizontal_mps) * float(np.sin(np.radians(abs(float(tilt_deg)))))
    return float("inf") if v <= 0.0 else _C_LIGHT / (2.0 * float(dwell_s) * v)


# -- one scene ---------------------------------------------------------------------------


def _range_o(ionogram: Any) -> np.ndarray:
    r = np.asarray(ionogram.virtual_range_m, dtype=float)
    return r[:, 0] if r.ndim == 2 else r


def run_scene(job: tuple[str, int], config: Mapping[str, Any], opts: Mapping[str, Any]) -> list[dict[str, Any]]:
    """One profile and seed at every tilt; the rows of every traced column."""
    from tss import sweep_law
    from tss.config import load_yaml, resolve_path
    from tss.l3_signal.novel.sweep_pairing import pair_sweeps
    from tss.pipeline import build_tiers
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp4_campaign as w

    profile, seed = job
    conf = load_yaml(resolve_path(str(opts["configuration"]), subdir="configurations"))
    sweep, _ = sweep_from_config(config, io.StringIO())
    sweeps = [replace(sweep, direction=1)] + ([replace(sweep, direction=-1)] if opts["pairing"] else [])
    alt_m, freq_hz = campaign_grids(config)
    lat, lt, *_ = w.PROFILES[profile]
    platform = replace(platform_for(conf, w.EPOCH), lat_deg=float(lat), lon_deg=w._lon_for_local_time(lt))
    state = w._l0_for(profile).state_at(float(lat), platform.lon_deg, w.EPOCH, alt_m)
    tiers = build_tiers({k: config["tiers"][k] for k in ("l1", "l3")})
    spec = config["tiers"]["l3"]
    spec = {"name": spec} if isinstance(spec, str) else dict(spec)
    l3 = build_tiers({"l3": {**spec, "ionogram_doppler": "correct"}})["l3"]
    l2 = build_instrument(config["tiers"]["l2"], config, conf)
    l2.impairments = replace(l2.impairments, doppler=True)
    clutter = w._clutter_for(dict(config), "on")
    v_h = float(np.hypot(*platform.velocity_ned_mps[:2]))
    sign = 1.0 if int(seed) % 2 else -1.0

    other: dict[float, float] = {}
    if opts["control"]:
        e = tiers["l1"].echoes(state, platform, freq_hz, np.random.default_rng([int(seed), 0, 0, 1]))
        if clutter is not None:
            e = clutter.augment(e, state, platform, freq_hz, np.random.default_rng([int(seed), 0, 1, 1]))
        again = l3.form_ionogram(l2.receive(e, sweep, np.random.default_rng([int(seed), 0, 2, 1])), platform)
        other = dict(zip(np.asarray(again.freq_hz, dtype=float).round(1).tolist(), _range_o(again).tolist(),
                         strict=True))

    rows: list[dict[str, Any]] = []
    still: np.ndarray | None = None
    tilts = sorted(float(t) for t in opts["tilts_deg"])
    if 0.0 not in tilts:
        raise ValueError("wp5_ins09 tilts_deg must hold 0: the shift is measured against the first tilt")
    for tilt in tilts:
        l1 = TiltedEchoes(tiers["l1"], sign * tilt)
        ions, echoes = [], None
        for k, sw in enumerate(sweeps):
            # the same streams at every tilt, so that the zero-tilt run is the pair of each
            e = l1.echoes(state, platform, freq_hz, np.random.default_rng([int(seed), k, 0]))
            if clutter is not None:
                e = clutter.augment(e, state, platform, freq_hz, np.random.default_rng([int(seed), k, 1]))
            ions.append(l3.form_ionogram(l2.receive(e, sw, np.random.default_rng([int(seed), k, 2])), platform))
            echoes = e if k == 0 else echoes
        up = ions[0]
        f = np.asarray(up.freq_hz, dtype=float)
        r = _range_o(up)
        if tilt == tilts[0]:
            still = r
        cell = np.asarray(up.flags["residual_range_bias_cell_m"], dtype=float)
        rate = np.asarray(sweep_law.rate_hz_per_s(sweeps[0], sweep_law.time_at_frequency_s(sweeps[0], f)), dtype=float)
        # the injected bias of each column, from the O echo's Doppler nearest to it
        o = (np.asarray(echoes.mode).astype(str) == "O") & np.isfinite(np.asarray(echoes.doppler_hz, dtype=float))
        o &= np.array([not str(x).startswith("clutter") for x in echoes.flags])
        f_e, d_e = np.asarray(echoes.freq_hz, dtype=float)[o], np.asarray(echoes.doppler_hz, dtype=float)[o]
        order = np.argsort(f_e)
        predicted = -np.interp(f, f_e[order], d_e[order]) * _C_LIGHT / (2.0 * rate)   # up sweep
        residual = np.abs(predicted)
        pair = None
        if opts["pairing"]:
            pair = pair_sweeps(up, ions[1], sweep_up=sweeps[0], sweep_down=sweeps[1])
        for i in np.flatnonzero(np.isfinite(r)):
            paired = bool(pair is not None and np.isfinite(pair.half_difference_m[i, 0]))
            rows.append({
                "profile": profile, "seed": int(seed), "tilt_deg": float(tilt), "freq_hz": float(f[i]),
                "range_m": float(r[i]), "cell_m": float(cell[i]), "residual_m": float(residual[i]),
                "predicted_shift_m": float(predicted[i]),
                "shift_m": float(r[i] - still[i]) if np.isfinite(still[i]) else float("nan"),
                "control_shift_m": float(other.get(round(float(f[i]), 1), float("nan")) - still[i]),
                "snr_db": float(np.atleast_2d(up.snr_db)[i, 0]), "paired": paired,
                "half_difference_m": float(pair.half_difference_m[i, 0]) if paired else float("nan"),
                "flagged": bool(paired and pair.flagged[i, 0]), "v_horizontal_mps": v_h,
            })
    return rows


# -- the counting --------------------------------------------------------------------------


def _share(mask: np.ndarray) -> float:
    return float(np.mean(mask)) if mask.size else float("nan")


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The exit numbers: the share of samples within one cell, and what the pairing flags."""
    res = np.array([r["residual_m"] for r in rows], dtype=float)
    cell = np.array([r["cell_m"] for r in rows], dtype=float)
    shift = np.array([r["shift_m"] for r in rows], dtype=float)
    tilt = np.array([r["tilt_deg"] for r in rows], dtype=float)
    f = np.array([r["freq_hz"] for r in rows], dtype=float)
    paired = np.array([r["paired"] for r in rows], dtype=bool)
    flagged = np.array([r["flagged"] for r in rows], dtype=bool)
    within, measured = res <= cell, np.isfinite(shift)
    shift_within = np.abs(shift) <= cell

    def block(m: np.ndarray) -> dict[str, Any]:
        return {"n_samples": int(np.count_nonzero(m)), "fraction_within_one_cell": _share(within[m]),
                "n_measured": int(np.count_nonzero(m & measured)),
                "fraction_measured_within_one_cell": _share(shift_within[m & measured])}

    out = block(np.ones(len(rows), dtype=bool))
    predicted = np.array([r.get("predicted_shift_m", float("nan")) for r in rows], dtype=float)
    readable = measured & np.isfinite(predicted) & (res >= 0.2 * cell)
    out["median_measured_over_predicted"] = (float(np.median(shift[readable] / predicted[readable]))
                                             if readable.any() else float("nan"))
    control = np.array([r.get("control_shift_m", float("nan")) for r in rows], dtype=float)
    level = (tilt == 0.0) & np.isfinite(control)
    out["n_control"] = int(np.count_nonzero(level))
    out["fraction_control_within_one_cell"] = _share(np.abs(control[level]) <= cell[level])
    hd = np.array([r.get("half_difference_m", float("nan")) for r in rows], dtype=float)
    both = paired & np.isfinite(hd) & np.isfinite(predicted) & (res >= 0.2 * cell)
    out["median_half_difference_over_predicted"] = (float(np.median(hd[both] / predicted[both]))
                                                    if both.any() else float("nan"))
    out["by_tilt"] = {f"{t:.1f}": block(tilt == t) for t in sorted(set(tilt.tolist()))}
    profile = np.array([r["profile"] for r in rows], dtype=object)
    worst = tilt == (float(tilt.max()) if tilt.size else 0.0)
    out["by_profile_at_max_tilt"] = {str(p): block(worst & (profile == p)) for p in dict.fromkeys(profile.tolist())}
    out["by_band"] = {f"{lo / 1e6:g}-{hi / 1e6:g} MHz": block((f >= lo) & (f < hi)) for lo, hi in FREQUENCY_BANDS_HZ}
    over, under = paired & ~within, paired & within
    out["pairing"] = {"n_over": int(np.count_nonzero(over)), "flagged_of_over": _share(flagged[over]),
                      "n_within": int(np.count_nonzero(under)), "flagged_of_within": _share(flagged[under])}
    return out


def _worker(args: tuple[tuple[str, int], dict[str, Any], dict[str, Any]]) -> list[dict[str, Any]]:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    return run_scene(*args)


def compute(config: dict[str, Any]) -> dict[str, Any]:
    from tss.studies import wp4_campaign as w

    opts = {**DEFAULTS, **dict(config.get("wp5_ins09", {}) or {})}
    profiles = list(opts["profiles"] or w.PROFILES)
    if 0.0 not in [float(t) for t in opts["tilts_deg"]]:
        raise ValueError("wp5_ins09.tilts_deg must hold 0: the measured shift is taken against it")
    jobs = [((p, int(s)), config, opts) for p in profiles for s in opts["seeds"]]
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    workers = max(1, min(workers, len(jobs)))
    t0 = time.perf_counter()
    if workers == 1:
        parts = [run_scene(*j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            parts = list(ex.map(_worker, jobs))
    rows = [row for part in parts for row in part]
    v_h = float(np.median([r["v_horizontal_mps"] for r in rows])) if rows else float("nan")
    dwell = float((config.get("sweep") or {}).get("step_dwell_s", 0.0268))
    bound = {f"{float(t):.1f}": one_cell_frequency_hz(float(t), v_horizontal_mps=v_h, dwell_s=dwell) / 1e6
             for t in opts["tilts_deg"] if float(t) > 0.0}
    return {"profiles": profiles, "seeds": [int(s) for s in opts["seeds"]], "tilts_deg": list(opts["tilts_deg"]),
            "pairing": bool(opts["pairing"]), "workers": workers, "wall_s": time.perf_counter() - t0,
            "one_cell_frequency_mhz": bound, "summary": summarise(rows), "rows": rows}


def _text(res: dict[str, Any]) -> str:
    s = res["summary"]
    lines = [
        "# wp5_ins09: the ionogram-mode part of INS-09 under layer tilt",
        "",
        f"{len(res['profiles'])} Chapman profiles x {len(res['seeds'])} seeds x {len(res['tilts_deg'])} tilts,"
        f" clutter on; {res['workers']} workers, {res['wall_s'] / 60:.1f} min.",
        "",
        "| Set | samples | within one cell | measured | measured within one cell |",
        "|---|---|---|---|---|",
    ]
    top = max(float(t) for t in res["tilts_deg"])
    sets = [("all", s)] + [(f"tilt {k} deg", v) for k, v in s["by_tilt"].items()] + list(s["by_band"].items())
    sets += [(f"{k}, {top:g} deg", v) for k, v in s["by_profile_at_max_tilt"].items()]
    for name, b in sets:
        lines.append(f"| {name} | {b['n_samples']} | {b['fraction_within_one_cell']:.3f} | {b['n_measured']}"
                     f" | {b['fraction_measured_within_one_cell']:.3f} |")
    lines += ["", "One cell is reached at: " + ", ".join(
        f"{f:.1f} MHz at {t} deg" for t, f in res["one_cell_frequency_mhz"].items()) + "."]
    lines += ["", f"Median of the measured shift over the predicted one: {s['median_measured_over_predicted']:.2f}."]
    if s["n_control"]:
        lines += ["", f"Control, two level runs with different noise: {s['fraction_control_within_one_cell']:.3f}"
                      f" of {s['n_control']} columns agree within one cell."]
    p = s["pairing"]
    if res["pairing"]:
        lines += ["", f"Pairing: of {p['n_over']} paired samples over one cell {p['flagged_of_over']:.2f} are flagged;"
                      f" of {p['n_within']} within one cell {p['flagged_of_within']:.2f} are.  Median of the half"
                      f" difference over the predicted bias: {s['median_half_difference_over_predicted']:.2f}."]
    return "\n".join(lines)


@register_study(
    "wp5_ins09",
    description="WP5 P5 exit: Doppler range bias left under 0 to 5 degrees of layer tilt, and the pairing check",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["INS-09"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(dict(config))
    record_seeds(manifest, res)
    rows = res.pop("rows")
    path = out_dir / "wp5_ins09_samples.csv"
    cols = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join(f"{r[c]:.6g}" if isinstance(r[c], float) else str(r[c]) for c in cols) + "\n")
    jpath = out_dir / "wp5_ins09.json"
    jpath.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    s = res["summary"]
    return StudyResult(outputs=[path, jpath], summary=_text(res),
                       metrics={"fraction_within_one_cell": s["fraction_within_one_cell"],
                                "fraction_measured_within_one_cell": s["fraction_measured_within_one_cell"],
                                "n_samples": s["n_samples"]})
