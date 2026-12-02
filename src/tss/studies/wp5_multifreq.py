"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15, INS-26

WP5 P4 step B2: the several-frequency lever through the forward model, the study ``wp5_multifreq``.

``route_one_multifreq`` (TV Table ``c3multifreq``) evaluates the lever from the bias law and takes the error of one
frequency from the budget.  This study runs it through L1, L2 and the drift tier: one facet sounded in three
drift-mode sub-bands, the drift ``w`` and the tilt term ``B`` fitted across them (:mod:`tss.l3_signal.novel.
multifreq_lever`, TV equation ``c3multifreq``).

THE SCENE
---------
A 2 km plasma facet drifting 25 m/s at the depth where the background plasma frequency is ``f_Nf`` (2.5 or 4 MHz,
the TV's, with 1.5 MHz at the spacecraft), tilted along track by 0 to 3 degrees.  It reflects between ``f_Nf`` and
``f_Nf sqrt(1 + d)`` for an enhancement ``d`` (the TV's 10, 20, 40 and 70 %).  The three bands are spread from
``ratio_lo`` times ``f_Nf`` to 0.995 of the top, the TV's rule but with the lowest band at 1.034 where the TV has
1.02: the plate model refuses a plate within ``mu^2 = 0.05`` of its reflection level (``mu_f`` 0.224), and 1.02 is
``mu_f`` 0.197.  The lever of the simulated band is therefore a little shorter than the table's, and the report
gives the table's factors for the band actually run.  The plate model reflects at every frequency, so this checks
the estimator's lever and not whether the medium gives a band that wide (Dyson's 5 to 70 % amplitudes).

THE SEQUENCES
-------------
Each band is a drift-mode sequence at 15 Hz (every third sweep of the 45 Hz mode), the bands offset by one sweep
period, so ``Pipeline.run_sequence`` is unchanged.  The three share one time base (the union of the three
windows), so that fading shared across the bands is shared in time.  The aliasing tilts at 15 Hz are one third
of those of the 45 Hz mode.

THE FADING
----------
Rayleigh specular fading as bounds across the bands, by default at 0.5 s (``fading`` also takes 0.1 and 1.0 s, which
cost the same again each; the first design ran all seven modes and a job took about 40 minutes of this PC's time, so
the run takes none, ``ind0.5`` and ``corr0.5`` over 30 seeds): ``indN`` draws the gain of each band
independently; ``corrN`` applies one gain to all three (the facet's own fading, taken as the same at every
frequency of its reflection band).  The noise (thermal or added white) and the oscillator draw are independent
across the bands in both.  The truth lies between the two.

THE BLOCKS
----------
``free``: every facet, enhancement and tilt, once, noise free through the bare receiver; the go/no-go of decision
D5 against the exit of TV Section ``c3verify`` (drift within 1 m/s and tilt within 0.01 degrees).  ``noise``:
the 1 degree facet at 10 dB per sweep and at the link SNR, each fading mode, 100 seeds.

RUNNING
-------
``tss study wp5_multifreq --out results/wp5_multifreq --strict``.  Each job writes ``parts/<job>.json`` as it
ends, so a run that stops is resumed by the same command from the same commit.  The ``wp5_multifreq``
configuration block (``--set wp5_multifreq.seeds=4``; lists as JSON) sets :class:`Settings`' fields.
"""

from __future__ import annotations

import csv
import dataclasses
import gzip
import json
import math
import multiprocessing
import os
import pickle
import time
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.l3_signal.novel.multifreq_lever import PLATFORM_SPEED_MPS, fit_lever, lever_g, tilt_deg
from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_one as W
from tss.studies.wp5_campaign import Scene

__all__ = [
    "BLOCKS",
    "EXTRAS",
    "MJob",
    "ROW_FIELDS",
    "Settings",
    "band_ratios",
    "band_rows",
    "band_scenes",
    "band_times",
    "fit_sets",
    "jobs",
    "needed_caches",
    "predicted_factors",
    "prepare",
    "run_job",
    "settings",
]

BLOCKS = ("free", "noise")
F_NSAT_HZ = 1.5e6
SWEEP_HZ = W.REPETITION_HZ
TOP_OF_BAND = 0.995
EXTRAS = ("band", "f_nf_mhz", "enhancement", "tilt_deg", "fading")
ROW_FIELDS = (*W.ROW_FIELDS, *EXTRAS)
FADING_MODES = ("none", "ind0.1", "corr0.1", "ind0.5", "corr0.5", "ind1.0", "corr1.0")


@dataclass(frozen=True)
class MJob:
    """One facet (``f_Nf``, enhancement, tilt) and seed: its three bands and every fading mode and level."""

    block: str
    f_nf_mhz: float
    enhancement: float
    tilt_deg: float
    seed: int = 0

    @property
    def job_id(self) -> str:
        return f"{self.block}__fnf{self.f_nf_mhz:g}__d{self.enhancement:g}__t{self.tilt_deg:g}__s{self.seed}"


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_multifreq`` configuration block overrides them."""

    seed: int = 20261202
    seeds: int = 30
    processes: int = 14
    blocks: tuple[str, ...] = BLOCKS
    f_nf_mhz: tuple[float, ...] = (2.5, 4.0)
    enhancements: tuple[float, ...] = (0.1, 0.2, 0.4, 0.7)
    free_tilts_deg: tuple[float, ...] = (0.0, 0.3, 1.0, 3.0)
    noise_enhancements: tuple[float, ...] = (0.2, 0.4, 0.7)
    noise_tilt_deg: float = 1.0
    n_bands: int = 3
    ratio_lo: float = 1.034
    fading: tuple[str, ...] = ("none", "ind0.5", "corr0.5")  # FADING_MODES has 0.1 and 1.0 s too; see the docstring
    levels: tuple[Any, ...] = (10.0, "link")
    estimators: tuple[str, ...] = W.ESTIMATORS
    noise_estimators: tuple[str, ...] = ("joint_fading", "pinned")
    oscillator_main: float = 5.8e-8  # INS-26 threshold, as in wp5_route_one

    @property
    def rep_hz(self) -> float:
        """Sweeps per second of one band: every ``n_bands``-th sweep of the 45 Hz mode."""
        return SWEEP_HZ / self.n_bands


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_multifreq", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_multifreq keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_multifreq.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    if "levels" in given:
        given["levels"] = tuple(v if v == "link" else float(v) for v in given["levels"])
    for key in ("f_nf_mhz", "enhancements", "free_tilts_deg", "noise_enhancements"):
        if key in given:
            given[key] = tuple(float(v) for v in given[key])
    out = Settings(**given)
    bad = set(out.blocks) - set(BLOCKS)
    if bad:
        raise ValueError(f"unknown blocks {sorted(bad)}")
    for mode in out.fading:
        _parse_fading(mode)
    return out


def _parse_fading(mode: str) -> tuple[str, float | None]:
    """``("none", None)``, ``("ind", tau)`` or ``("corr", tau)`` of ``none``, ``ind0.5`` or ``corr0.5``."""
    if mode == "none":
        return "none", None
    for kind in ("ind", "corr"):
        if mode.startswith(kind):
            try:
                return kind, float(mode[len(kind):])
            except ValueError:
                break
    raise ValueError(f"fading must be 'none', 'ind<tau>' or 'corr<tau>', got {mode!r}")


def jobs(s: Settings) -> list[MJob]:
    """Every job of the study, in block order."""
    out: list[MJob] = []
    if "free" in s.blocks:
        out += [MJob("free", f, d, a, 0) for f in s.f_nf_mhz for d in s.enhancements for a in s.free_tilts_deg]
    if "noise" in s.blocks:
        out += [MJob("noise", f, d, s.noise_tilt_deg, n) for f in s.f_nf_mhz for d in s.noise_enhancements
                for n in range(s.seeds)]
    return out


# ---------------------------------------------------------------------------
# Scenes and time bases
# ---------------------------------------------------------------------------


def band_ratios(enhancement: float, s: Settings) -> list[float]:
    """``f / f_Nf`` of the bands: from ``ratio_lo`` to 0.995 of the top of the facet's reflection band."""
    return [float(r) for r in np.linspace(s.ratio_lo, TOP_OF_BAND * math.sqrt(1.0 + enhancement), s.n_bands)]


def band_scenes(f_nf_mhz: float, enhancement: float, tilt_deg_: float, s: Settings) -> list[Scene]:
    """One campaign scene per band; ``mu_facet`` is from ``f_Nf``, so every band has the facet at one depth."""
    out = []
    for i, r in enumerate(band_ratios(enhancement, s)):
        out.append(Scene(
            scene_id=f"MF_fnf{f_nf_mhz:g}_d{enhancement:g}_t{tilt_deg_:g}_b{i}", group="M_multifreq",
            echo_class_truth="compact_facet", medium="plasma", f_mhz=r * f_nf_mhz,
            environment=f"mf_fnf{f_nf_mhz:g}_d{enhancement:g}_b{i}", tilt_deg=float(tilt_deg_), drift_mps=25.0,
            mu_facet=math.sqrt(1.0 - 1.0 / r**2)))
    return out


def band_times(f_nf_mhz: float, enhancement: float, tilt_deg_: float, s: Settings) -> list[np.ndarray]:
    """Sweep start times of each band: one time base, 15 Hz, band ``i`` offset by ``i`` sweeps of the 45 Hz mode."""
    setups = [W.scene_setup(sc) for sc in band_scenes(f_nf_mhz, enhancement, tilt_deg_, s)]
    start = min(float(st.t_s[0]) for st in setups)
    stop = max(float(st.t_s[-1]) for st in setups)
    n = int(math.ceil((stop - start) * s.rep_hz)) + 1
    return [start + (np.arange(n) * s.n_bands + i) / SWEEP_HZ for i in range(s.n_bands)]


def predicted_factors(g: np.ndarray) -> dict[str, float]:
    """The factors by which the lever multiplies the error of one band in ``w`` and in ``B`` (equal errors)."""
    gg = np.asarray(g, dtype=float)
    design = np.column_stack([np.ones(gg.size), gg])
    cov = np.linalg.inv(design.T @ design)
    return {"amp_w": float(math.sqrt(cov[0, 0])), "amp_b": float(math.sqrt(cov[1, 1]))}


def _w_settings(s: Settings) -> W.Settings:
    return W.Settings(seed=s.seed, processes=s.processes, estimators=s.estimators,
                      oscillator_main=s.oscillator_main, levels=s.levels)


def _key(f_nf: float, d: float, a: float, band: int) -> str:
    return f"mf:{f_nf:g}:{d:g}:{a:g}:{band}"


def needed_caches(work: Sequence[MJob], s: Settings) -> list[str]:
    """The prepared bands the jobs read."""
    keys = [_key(j.f_nf_mhz, j.enhancement, j.tilt_deg, b) for j in work for b in range(s.n_bands)]
    return list(dict.fromkeys(keys))


def prepare(key: str, s: Settings) -> dict[str, Any]:
    """L1 and the SNR reference of one band."""
    _, f, d, a, b = key.split(":")
    f, d, a, b = float(f), float(d), float(a), int(b)
    scene = band_scenes(f, d, a, s)[b]
    setup = dataclasses.replace(W.scene_setup(scene), t_s=band_times(f, d, a, s)[b])
    return W._reference(W._straight(setup), _w_settings(s))


# ---------------------------------------------------------------------------
# One job
# ---------------------------------------------------------------------------


def _tag(rows: list[dict[str, Any]], job: MJob, band: int, fading: str, block: str | None = None) -> list[dict[str, Any]]:
    return [{**r, "block": block or job.block, "band": band, "f_nf_mhz": job.f_nf_mhz,
             "enhancement": job.enhancement, "tilt_deg": job.tilt_deg, "fading": fading} for r in rows]


def run_job(job: MJob, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job (``wp5_route_one``'s rows, tagged with the band and the fading mode)."""
    gots = [cache[_key(job.f_nf_mhz, job.enhancement, job.tilt_deg, b)] for b in range(s.n_bands)]
    rows: list[dict[str, Any]] = []
    if job.block == "free":
        ws = dataclasses.replace(_w_settings(s), estimators=s.estimators)
        for b, got in enumerate(gots):
            wjob = W.Job("free", got["setup"].scene_id, job.seed)
            prior = [(math.nan, W._prior("plasma"))]
            rows += _tag(W._rows(wjob, ws, got, got["base"], "none", "none", prior, math.nan), job, b, "none")
        return rows
    ws = dataclasses.replace(_w_settings(s), estimators=s.noise_estimators)
    for mode in s.fading:
        kind, tau = _parse_fading(mode)
        shared = None
        if kind == "corr":  # one gain for every band, drawn once from the first band's echoes and times
            inst = W._instrument(ws.oscillator_main, tau_c_s=tau)
            t0 = gots[0]["setup"].t_s
            shared = inst.fading_gains(list(gots[0]["echoes"]), t0, np.random.default_rng(
                W._seed(ws, "mf_corr", job.f_nf_mhz, job.enhancement, job.tilt_deg, tau, job.seed)))
        for b, got in enumerate(gots):
            wjob = W.Job("monte_carlo", got["setup"].scene_id, job.seed, tau_c_s=tau if kind == "ind" else None)
            if shared is not None:
                inst = W._instrument(ws.oscillator_main, tau_c_s=tau)
                faded = [inst._apply_gains(e, shared, n) for n, e in enumerate(got["echoes"])]
                got = {**got, "echoes": faded}
            part = W._receive_rows(wjob, ws, got)
            # A shared gain is applied before L2, so the rows do not know the fading time.
            part = [{**r, "tau_c_s": tau} if shared is not None else r for r in part]
            rows += _tag(part, job, b, mode)
    return rows


# ---------------------------------------------------------------------------
# The fit
# ---------------------------------------------------------------------------


def band_rows(rows: Sequence[Mapping[str, Any]]) -> list[Mapping[str, Any]]:
    """The facet's echo row of each band, one per estimator, level and fading mode."""
    return [r for r in rows if r["facet_echo"]]


def fit_sets(rows: Sequence[Mapping[str, Any]], *, f_nsat_hz: float = F_NSAT_HZ) -> list[dict[str, Any]]:
    """The lever fit of each (facet, fading mode, level, estimator, seed) from its bands' drifts."""
    groups: dict[tuple, list[Mapping[str, Any]]] = {}
    for r in rows:
        key = (r["f_nf_mhz"], r["enhancement"], r["tilt_deg"], r["fading"], str(r["level_db"]), r["estimator"],
               r["seed"])
        groups.setdefault(key, []).append(r)
    out = []
    nan = math.nan
    for (f_nf, d, a, fading, level, est, seed), sel in groups.items():
        sel = sorted(sel, key=lambda r: r["band"])
        v = np.array([r["drift_mps"] if r["formed"] else nan for r in sel], dtype=float)
        g = lever_g(np.array([r["f_mhz"] for r in sel]) * 1e6, f_nf * 1e6, f_nsat_hz)
        used = int(np.isfinite(v).sum())
        row = {"f_nf_mhz": f_nf, "enhancement": d, "tilt_deg": a, "fading": fading, "level_db": level,
               "estimator": est, "seed": seed, "bands": used, "w_hat_mps": nan, "b_hat_mps": nan,
               "tilt_hat_deg": nan, "w_err_mps": nan, "tilt_err_deg": nan,
               "truth_mps": float(sel[0]["truth_mps"])}
        if used >= 2:
            fit = fit_lever(v, g)
            row.update(w_hat_mps=fit.w_mps, b_hat_mps=fit.b_mps, tilt_hat_deg=tilt_deg(fit.b_mps, PLATFORM_SPEED_MPS))
            row["w_err_mps"] = fit.w_mps - row["truth_mps"]
            row["tilt_err_deg"] = row["tilt_hat_deg"] - float(a)
        out.append(row)
    return out


def fit_summary(fits: Sequence[Mapping[str, Any]], bands: Sequence[Mapping[str, Any]], s: Settings) -> list[dict[str, Any]]:
    """Per facet, fading mode, level and estimator: availability, error of the fit and the lever's factor."""
    key = ("f_nf_mhz", "enhancement", "tilt_deg", "fading", "level_db", "estimator")
    groups: dict[tuple, list[Mapping[str, Any]]] = {}
    for f in fits:
        groups.setdefault(tuple(f[k] for k in key), []).append(f)
    single: dict[tuple, list[float]] = {}
    for r in bands:
        if r["formed"]:
            single.setdefault((r["f_nf_mhz"], r["enhancement"], r["tilt_deg"], r["fading"], str(r["level_db"]),
                               r["estimator"]), []).append(float(r["err_mps"]))
    out = []
    for k, sel in groups.items():
        w_err = np.array([f["w_err_mps"] for f in sel if math.isfinite(f["w_err_mps"])], dtype=float)
        t_err = np.array([f["tilt_err_deg"] for f in sel if math.isfinite(f["tilt_err_deg"])], dtype=float)
        one = np.array(single.get(k, []), dtype=float)
        ratios = np.array(band_ratios(float(k[1]), s))
        pred = predicted_factors(lever_g(ratios * k[0] * 1e6, k[0] * 1e6, F_NSAT_HZ))
        rms = (lambda x: float(np.sqrt(np.mean(x**2))) if x.size else math.nan)  # noqa: E731
        out.append({
            **dict(zip(key, k, strict=True)), "sets": len(sel), "three_bands": sum(f["bands"] == 3 for f in sel),
            "two_bands": sum(f["bands"] == 2 for f in sel), "w_rms_mps": rms(w_err), "tilt_rms_deg": rms(t_err),
            "w_bias_mps": float(w_err.mean()) if w_err.size else math.nan,
            "tilt_bias_deg": float(t_err.mean()) if t_err.size else math.nan,
            "w_max_abs_mps": float(np.max(np.abs(w_err))) if w_err.size else math.nan,
            "tilt_max_abs_deg": float(np.max(np.abs(t_err))) if t_err.size else math.nan,
            "one_band_rms_mps": rms(one),
            "factor_w_measured": rms(w_err) / rms(one) if w_err.size and one.size and rms(one) > 0 else math.nan,
            "factor_w_predicted": pred["amp_w"], "factor_b_predicted": pred["amp_b"],
        })
    return out


def _fmt(x: Any, spec: str = ".2f") -> str:
    if isinstance(x, float):
        return "-" if math.isnan(x) else format(x, spec)
    return str(x)


def _report(summary: list[dict[str, Any]], s: Settings, failed: list[str], n_rows: int) -> tuple[str, dict[str, Any]]:
    lines = ["# wp5_multifreq: the several-frequency lever through the forward model", "",
             f"{n_rows} band rows; seeds per case {s.seeds}.  Definitions in the module `tss.studies.wp5_multifreq`."]
    metrics: dict[str, Any] = {"band_rows": n_rows, "jobs_failed": len(failed), "seeds": s.seeds}
    free = [t for t in summary if t["fading"] == "none" and t["level_db"] == "none"]
    if free:
        lines += ["", "## Noise free: drift and tilt from three bands (exit: 1 m/s and 0.01 degrees)", "",
                  "| estimator | f_Nf MHz | d | tilt deg | bands | drift error m/s | tilt error deg |",
                  "|---|---|---|---|---|---|---|"]
        for t in sorted(free, key=lambda t: (t["estimator"], t["f_nf_mhz"], t["enhancement"], t["tilt_deg"])):
            lines.append(f"| {t['estimator']} | {t['f_nf_mhz']:g} | {t['enhancement']:g} | {t['tilt_deg']:g} | "
                         f"{t['three_bands']}/{t['sets']} | {_fmt(t['w_bias_mps'], '+.3f')} | "
                         f"{_fmt(t['tilt_bias_deg'], '+.4f')} |")
        for est in dict.fromkeys(t["estimator"] for t in free):
            sel = [t for t in free if t["estimator"] == est and t["three_bands"]]
            if sel:
                metrics[f"free_{est}_max_drift_err_mps"] = max(abs(t["w_bias_mps"]) for t in sel)
                metrics[f"free_{est}_max_tilt_err_deg"] = max(abs(t["tilt_bias_deg"]) for t in sel)
    noisy = [t for t in summary if t["level_db"] != "none"]
    if noisy:
        lines += ["", "## With noise and fading (the 1 degree facet)", "",
                  "| estimator | f_Nf | d | fading | level | three bands | drift RMS m/s | one band RMS m/s | factor | "
                  "predicted | tilt RMS deg |", "|" + "---|" * 11]
        for t in sorted(noisy, key=lambda t: (t["estimator"], t["f_nf_mhz"], t["enhancement"], t["fading"],
                                              t["level_db"])):
            lines.append("| " + " | ".join([
                t["estimator"], f"{t['f_nf_mhz']:g}", f"{t['enhancement']:g}", t["fading"], t["level_db"],
                f"{t['three_bands']}/{t['sets']}", _fmt(t["w_rms_mps"], ".1f"), _fmt(t["one_band_rms_mps"], ".1f"),
                _fmt(t["factor_w_measured"], ".1f"), _fmt(t["factor_w_predicted"], ".1f"),
                _fmt(t["tilt_rms_deg"], ".2f")]) + " |")
    if failed:
        lines += ["", "## Failed jobs", ""] + [f"- {f}" for f in failed]
    return "\n".join(lines) + "\n", metrics


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _worker_prepare(args: tuple[str, Settings, Path]) -> str:
    key, s, path = args
    if not path.exists():
        tmp = path.with_suffix(".tmp")
        tmp.write_bytes(pickle.dumps(prepare(key, s)))
        os.replace(tmp, path)
    return key


def _cache_path(folder: Path, key: str) -> Path:
    return folder / (key.replace(":", "_") + ".pkl")


def _worker_job(args: tuple[MJob, Settings, Path, Path]) -> tuple[str, float, str]:
    job, s, cache_dir, part = args
    t0 = time.time()
    try:
        keys = needed_caches([job], s)
        cache = {k: pickle.loads(_cache_path(cache_dir, k).read_bytes()) for k in keys}
        W._write_json(part, run_job(job, s, cache))
    except Exception as exc:  # noqa: BLE001 - one job's failure must not lose the others; it is reported
        return job.job_id, time.time() - t0, f"{type(exc).__name__}: {exc}"
    return job.job_id, time.time() - t0, ""


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)


@register_study(
    "wp5_multifreq",
    description="WP5 P4 B2: the several-frequency lever through the forward model, noise free then with noise and fading",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15", "INS-26"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.provenance import git_state

    s = settings(config)
    out_dir = Path(out_dir)
    parts, cache_dir = out_dir / "parts", out_dir / "cache"
    for folder in (parts, cache_dir):
        folder.mkdir(parents=True, exist_ok=True)
    W._check_parts(out_dir, str(git_state().get("commit")), _w_settings(s))
    meta = out_dir / "parts_meta_multifreq.json"
    wanted = json.loads(json.dumps({k: v for k, v in dataclasses.asdict(s).items() if k != "processes"},
                                   default=str))
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts made with other wp5_multifreq settings; choose a new --out")
    W._write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds})
    todo = [j for j in work if not (parts / W._file_name(j)).exists()]
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    pool = (ProcessPoolExecutor(s.processes, mp_context=multiprocessing.get_context("spawn"))
            if s.processes > 1 else None)
    started = time.time()
    failed: list[str] = []
    try:
        for key in W._map(pool, _worker_prepare, [(k, s, _cache_path(cache_dir, k)) for k in needed_caches(todo, s)]):
            print(f"prepared {key} [{time.time() - started:.0f} s]", flush=True)
        order = sorted(range(len(todo)), key=lambda i: (todo[i].seed, todo[i].block, todo[i].job_id))
        args = [(todo[i], s, cache_dir, parts / W._file_name(todo[i])) for i in order]
        clock = time.time()
        for n, (job_id, seconds, error) in enumerate(W._map(pool, _worker_job, args), start=1):
            if error:
                failed.append(f"{job_id}: {error}")
                print(f"FAILED {job_id}: {error}", flush=True)
            if n % 10 == 0 or n == len(args) or n <= 3 or error:
                W._write_json(out_dir / "progress.json", {
                    "done": n, "of": len(args), "failed": len(failed), "elapsed_s": time.time() - clock,
                    "remaining_s_by_rate": (time.time() - clock) / n * (len(args) - n), "last_job_s": seconds})
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)

    rows: list[dict[str, Any]] = []
    for job in work:
        part = parts / W._file_name(job)
        if part.exists():
            rows += json.loads(part.read_text(encoding="utf-8"))
    bands = band_rows(rows)
    fits = fit_sets(bands)
    summary = fit_summary(fits, bands, s)
    text, metrics = _report(summary, s, failed, len(rows))
    echo_path = out_dir / "wp5_multifreq_bands.csv.gz"
    with gzip.open(echo_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    fits_path, summary_path = out_dir / "fits.csv.gz", out_dir / "fit_summary.csv"
    with gzip.open(fits_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(fits[0]) if fits else ["empty"])
        writer.writeheader()
        writer.writerows(fits)
    _write_csv(summary_path, summary)
    json_path = out_dir / "wp5_multifreq.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed,
                                     "jobs": len(work), "wall_s_this_run": time.time() - started},
                                    indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[echo_path, fits_path, summary_path, json_path], summary=text, metrics=metrics,
                       exit_code=1 if failed else 0)
