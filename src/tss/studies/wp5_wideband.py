"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15, INS-09

WP5 P4 step A3: the wideband check at signal level, the study ``wp5_wideband``.

Ported from the screen ``Plans/wp5_screening/wideband_check.py`` of the Dissertation folder (D8,
2026-11-24; ``docs/drift-mode.md`` section 10), so that its numbers carry a commit and a
manifest.  The phase and group delay of the moving echo are the functions
:func:`tss.l1_propagation.doppler.doppler_scale_phase` and
:func:`~tss.l1_propagation.doppler.doppler_scale_group_delay_s`; the rest is the screen's.

THE BLOCKS
----------
``screen``
    The exact echo ``s(t - tau(t))`` (phase along the phase path, envelope along the group path)
    against the narrowband model, through de-chirp, in drift mode: 45 Hz, 1.15 s dwell, window
    gated after the echo delay, group range 500 and 1000 km, range rates -550 to +1000 m/s,
    errors scaled to 550 m/s.  Free space at 2 to 20 MHz, and the reference plasma
    (``f_N,sat`` 1.5 MHz) at 3, 5 and 10 MHz, and at ``mu_sat`` 0.5.  ``wideband_widest.csv`` gives
    the widest sub-band whose model error stays under ``limit_mps`` (0.5 m/s, a tenth of the
    SCI-15 goal).
``ionogram``
    The A1 stepped sweep: the range difference, narrowband minus exact, per step.  The geometry
    frozen at the sweep start, as the analytic tier does it, is given beside it.
``signal``
    The chain itself, noise free: a facet through L1, the bare receiver and the drift tier, at
    large range rates.  Condition 1 (L2 carries the phase path) and condition 2 (the processor
    converts at the effective frequency) are each shown by the size of the tier's error against
    what the wrong construction would give: ``(1/mu_sat^2 - 1)`` of the rate on the group path,
    and the centre-frequency conversion of the screen over the tier's own sub-band.

RUNNING
-------
``tss study wp5_wideband --out results/wp5_wideband --strict``; about two minutes.  The
``wp5_wideband`` configuration block sets :class:`Settings`' fields.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import json
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.l1_propagation.doppler import doppler_scale_group_delay_s, doppler_scale_phase
from tss.studies import StudyResult, register_study

__all__ = [
    "BLOCKS",
    "Settings",
    "check0",
    "drift_case",
    "drift_grid",
    "ionogram_case",
    "settings",
    "signal_read",
    "widest_subband",
]

BLOCKS = ("screen", "ionogram", "signal")
C = C_LIGHT
#: The screen's columns, each a model error or an error of the exact echo, in m/s.
ERROR_COLUMNS = ("err_exact_conv_centre", "err_exact_conv_eff", "model_err_nbphase_centre",
                 "model_err_nbphase_eff", "model_err_nbgroup")
REFERENCE_RATE_MPS = 550.0  # the combined rate the errors are scaled to (a 300 m/s platform residual and 250 m/s)


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_wideband`` configuration block overrides them."""

    blocks: tuple[str, ...] = BLOCKS
    widths_khz: tuple[float, ...] = (5.0, 10.0, 20.0, 50.0, 100.0, 150.0, 300.0, 500.0, 1000.0)
    rates_mps: tuple[float, ...] = (-550.0, -100.0, 300.0, 550.0, 1000.0)
    ranges_km: tuple[float, ...] = (500.0, 1000.0)
    limit_mps: float = 0.5
    signal_points: tuple[tuple[float, float], ...] = ((3.0, 0.5), (5.0, 0.5), (10.0, 0.8))
    signal_drifts_mps: tuple[float, ...] = (25.0, 100.0, 300.0, -300.0)


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_wideband", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_wideband keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_wideband.{key} needs a JSON list, such as [1.0]')
        if isinstance(value, list):
            given[key] = tuple(tuple(v) if isinstance(v, list) else v for v in value)
    out = Settings(**given)
    bad = set(out.blocks) - set(BLOCKS)
    if bad:
        raise ValueError(f"unknown blocks {sorted(bad)}")
    return out


# ---------------------------------------------------------------------------
# The screen's model (Plans/wp5_screening/wideband_check.py, D8)
# ---------------------------------------------------------------------------


def mu(f: Any, fn: float) -> Any:
    """Field-free refractive index at the platform."""
    return np.sqrt(np.clip(1.0 - (fn / np.asarray(f, dtype=float)) ** 2, 1e-12, None))


def phi_tx(u: Any, f0: float, k: float) -> Any:
    return 2.0 * np.pi * (f0 * u + 0.5 * k * u * u)


def exact_beat(u: Any, f0: float, k: float, t_seg: float, r0: float, rdot: float, fn: float) -> Any:
    """Beat phase ``phi(u) - phase_rx(u)`` of the exact echo, radians (stationary phase in frequency)."""
    t = t_seg + u
    ue = u - 2.0 * r0 / C
    for _ in range(8):
        fe = f0 + k * ue
        ue = u - doppler_scale_group_delay_s(fe, t, r0, rdot, f_n_sat_hz=fn)
    fe = f0 + k * ue
    tg = doppler_scale_group_delay_s(fe, t, r0, rdot, f_n_sat_hz=fn)
    big_phi = doppler_scale_phase(fe, t, r0, rdot, f_n_sat_hz=fn)
    rx = phi_tx(ue, f0, k) + 2.0 * np.pi * fe * tg - big_phi
    return phi_tx(u, f0, k) - rx


def nb_beat(u: Any, f0: float, k: float, t_seg: float, r0: float, rdot: float, fn: float, f_ref: float,
            t_ref: float, kind: str) -> Any:
    """Beat phase of a narrowband model: ``phase`` (phase path, one Doppler) or ``group`` (tss-sim's stepped row)."""
    tau = float(doppler_scale_group_delay_s(f_ref, t_ref, r0, rdot, f_n_sat_hz=fn))
    fd = -2.0 * f_ref * float(mu(f_ref, fn)) * rdot / C
    if kind == "phase":
        carrier = 2.0 * np.pi * f_ref * tau - float(doppler_scale_phase(f_ref, t_ref, r0, rdot, f_n_sat_hz=fn))
        rx = phi_tx(u - tau, f0, k) + carrier + 2.0 * np.pi * fd * (t_seg + u - t_ref)
    else:  # "group": the stepped row, a record-local Doppler ramp
        rx = phi_tx(u - tau, f0, k) + 2.0 * np.pi * fd * u
    return phi_tx(u, f0, k) - rx


def fit(u: Any, beta: Any) -> tuple[float, float, float]:
    """Beat frequency, intercept at the window centre and the window centre of a straight-line fit."""
    uc = 0.5 * (u[0] + u[-1])
    a = np.polyfit(u - uc, beta, 1)
    return a[0] / (2.0 * np.pi), a[1], uc


def gate(period_s: float, r0: float, n: int = 1500) -> Any:
    lo = 2.0 * r0 / C * 1.02 + 1e-5
    return np.linspace(lo, period_s, n)


def check0() -> float:
    """The stationary-phase echo against a brute-force frequency-domain sum, radians (max phase difference).

    A short chirp in plasma (mu about 0.6) with a range rate of 3 km/s to make the motion terms visible.
    """
    fn, f0, bw, period = 1.5e6, 1.85e6, 50e3, 4e-3
    k = bw / period
    r0, rdot = 30e3, 3000.0
    fs = 2.0e6
    n = 2**15
    tt = np.arange(n) / fs
    s = np.where(tt < period, np.exp(1j * 2.0 * np.pi * 0.5 * k * tt**2), 0.0)
    spectrum = np.fft.fft(s)
    fb = np.fft.fftfreq(n, 1 / fs)
    out = []
    for t_seg in (0.0, 0.5, 1.0):
        u = np.linspace(2 * r0 / C + 0.4e-3, period - 0.4e-3, 9)
        r = []
        for uu in u:
            f = f0 + fb
            # The brute-force sum covers frequencies below f_N, where mu is clipped to zero (an evanescent band).
            big = 4.0 * np.pi * f / C * (r0 + mu(f, fn) * rdot * (t_seg + uu))
            r.append(np.sum(spectrum * np.exp(-1j * big) * np.exp(2j * np.pi * fb * uu)) / n)
        r = np.asarray(r) * np.exp(2j * np.pi * f0 * u)  # restore the carrier
        beta_bf = np.angle(np.exp(1j * phi_tx(u, f0, k)) * np.conj(r))
        beta_sp = exact_beat(u, f0, k, t_seg, r0, rdot, fn)
        out.append(np.angle(np.exp(1j * (beta_bf - beta_sp))))
    arr = np.asarray(out)
    arr -= arr.mean()
    return float(np.max(np.abs(arr)))


def drift_case(fc: float, bw: float, fn: float, rdot: float, r0: float, f_rep: float = 45.0,
               dwell: float = 1.15) -> tuple[dict[str, float], float, float, float]:
    """One drift-mode sub-band: the velocities each model returns, ``f_eff``, the phase drift and offset.

    The velocities are those of the exact echo and the three narrowband constructions, converted at the
    sub-band centre or at the effective frequency; the nominal ramp at the centre frequency is removed
    before unwrapping, as the drift mode removes the predicted platform term before it samples the Doppler.
    """
    period = 1.0 / f_rep
    k = bw / period
    f0 = fc - bw / 2.0
    n_sw = int(round(dwell * f_rep))
    u = gate(period, r0)
    tn = np.arange(n_sw) * period
    a_ex: list[float] = []
    a_nbc: list[float] = []
    a_nbe: list[float] = []
    a_grp: list[float] = []
    fe_c = fc
    for ts in tn:
        _, a, uc = fit(u, exact_beat(u, f0, k, ts, r0, rdot, fn))
        a_ex.append(a)
        tau_c = float(doppler_scale_group_delay_s(fc, ts + uc, r0, rdot, f_n_sat_hz=fn))
        fe_c = f0 + k * (uc - tau_c)
        a_nbc.append(fit(u, nb_beat(u, f0, k, ts, r0, rdot, fn, fc, ts + period / 2, "phase"))[1])
        a_nbe.append(fit(u, nb_beat(u, f0, k, ts, r0, rdot, fn, fe_c, ts + uc, "phase"))[1])
        a_grp.append(fit(u, nb_beat(u, f0, k, ts, r0, rdot, fn, fc, ts + period / 2, "group"))[1])

    ramp = 2.0 * np.pi * (2.0 * fc * float(mu(fc, fn)) * rdot / C) * tn

    def vel(a: list[float], fconv: float) -> float:
        res = np.unwrap(np.asarray(a) - ramp)
        fd = (np.polyfit(tn, res, 1)[0] + 2.0 * np.pi * 2.0 * fc * float(mu(fc, fn)) * rdot / C) / (2.0 * np.pi)
        # The beat phase is minus the received phase, so its slope over the sweeps is +2 f mu Rdot / c and the
        # velocity returned is Rdot (opening).
        return float(C * fd / (2.0 * fconv * float(mu(fconv, fn))))

    v = {
        "exact_conv_centre": vel(a_ex, fc),
        "exact_conv_eff": vel(a_ex, fe_c),
        "nbphase_centre_conv_centre": vel(a_nbc, fc),
        "nbphase_eff_conv_eff": vel(a_nbe, fe_c),
        "nbgroup_conv_centre": vel(a_grp, fc),
    }
    ph = np.unwrap(np.asarray(a_nbc) - np.asarray(a_ex))
    return v, fe_c, float(np.degrees(ph[-1] - ph[0]) / (n_sw - 1)), float(np.degrees(ph[0]))


def a1_steps(f_start: float = 0.33e6, f_stop: float = 20e6, frac: float = 0.05, cap: float = 150e3) -> Any:
    """Step edges of the A1 sweep (INS-02): steps of ``min(frac f, cap)``."""
    e = [f_start]
    while e[-1] < f_stop:
        e.append(min(e[-1] + min(frac * e[-1], cap), f_stop))
    return np.asarray(e)


def ionogram_case(fn: float, rdot: float, r0: float, dwell: float = 26.8e-3) -> list[dict[str, float]]:
    """The A1 sweep's steps: range of the narrowband model minus the exact echo, metres."""
    e = a1_steps()
    rows = []
    for i in range(e.size - 1):
        f0, f1 = e[i], e[i + 1]
        if f0 <= 1.05 * fn:
            continue
        k = (f1 - f0) / dwell
        # Time is measured from the centre of the step and r0 is the range then, so that the dispersion of the
        # delay accumulated before the step (which the tss-sim trace carries) does not enter the comparison.
        ts = -dwell / 2.0
        t_start = i * dwell
        fc = 0.5 * (f0 + f1)
        u = gate(dwell, r0)
        fb_ex, _, uc = fit(u, exact_beat(u, f0, k, ts, r0, rdot, fn))
        fb_step = fit(u, nb_beat(u, f0, k, ts, r0, rdot, fn, fc, 0.0, "phase"))[0]
        fb_sweep = fit(u, nb_beat(u, f0, k, ts, r0, rdot, fn, fc, -(t_start + dwell / 2.0), "phase"))[0]
        r_ex = C * fb_ex / (2 * k)
        fe = f0 + k * (uc - 2 * r0 / C)
        mu_e = float(mu(fe, fn))
        r_formula = r0 + rdot * (ts + uc) / mu_e + mu_e * fe * rdot / k
        rows.append({"f_mhz": fc / 1e6, "k_mhz_s": k / 1e6, "r_exact_m": r_ex,
                     "d_step_m": C * fb_step / (2 * k) - r_ex,
                     "d_sweepfrozen_m": C * fb_sweep / (2 * k) - r_ex,
                     "d_formula_m": r_formula - r_ex})
    return rows


# ---------------------------------------------------------------------------
# The drift-mode grid and its table
# ---------------------------------------------------------------------------

FN_REFERENCE_HZ = 1.5e6


def _cases() -> list[tuple[float, float, str]]:
    cases = [(fc, 0.0, "free space") for fc in (2e6, 3e6, 5e6, 10e6, 20e6)]
    cases += [(fc, FN_REFERENCE_HZ, "fN,sat 1.5 MHz") for fc in (3e6, 5e6, 10e6)]
    cases.append((FN_REFERENCE_HZ / math.sqrt(0.75), FN_REFERENCE_HZ, "mu_sat 0.5"))
    return cases


def drift_grid(s: Settings) -> list[dict[str, Any]]:
    """The screen's grid of drift-mode cases, one row each."""
    recs: list[dict[str, Any]] = []
    for fc, fn, label in _cases():
        for bw_khz in s.widths_khz:
            bw = bw_khz * 1e3
            if bw > 0.4 * fc or fc - bw / 2 <= 1.02 * fn:
                continue
            for r0_km in s.ranges_km:
                for rdot in s.rates_mps:
                    v, fe, dph, ph0 = drift_case(fc, bw, fn, rdot, r0_km * 1e3)
                    rec: dict[str, Any] = {
                        "case": label, "fc_mhz": fc / 1e6, "mu_sat": float(mu(fc, fn)), "b_khz": bw_khz,
                        "r0_km": r0_km, "rdot_mps": rdot, "f_eff_mhz": fe / 1e6,
                        "nbphase_centre_phase_deg_per_sweep": dph, "nbphase_centre_phase_offset_deg": ph0}
                    for key, val in v.items():
                        rec["err_" + key] = val - rdot
                    rec["model_err_nbphase_centre"] = v["nbphase_centre_conv_centre"] - v["exact_conv_centre"]
                    rec["model_err_nbphase_eff"] = v["nbphase_eff_conv_eff"] - v["exact_conv_eff"]
                    rec["model_err_nbgroup"] = v["nbgroup_conv_centre"] - v["exact_conv_centre"]
                    recs.append(rec)
    return recs


def widest_subband(rows: Iterable[Mapping[str, Any]], columns: Sequence[str], *,
                   limit_mps: float) -> list[dict[str, Any]]:
    """The widest sub-band (kHz) per case, frequency and column whose worst error stays under ``limit_mps``.

    The worst error is the maximum over the group ranges and rates, each scaled to the reference rate of
    550 m/s.  It is 0 where no width tried is inside the limit.
    """
    rows = list(rows)
    out: list[dict[str, Any]] = []
    keys = list(dict.fromkeys((r["case"], r["fc_mhz"]) for r in rows))
    for case, fc in keys:
        for column in columns:
            widest = 0.0
            for width in sorted({r["b_khz"] for r in rows if r["case"] == case and r["fc_mhz"] == fc}):
                sel = [r for r in rows if r["case"] == case and r["fc_mhz"] == fc and r["b_khz"] == width]
                worst = max(abs(r[column]) * REFERENCE_RATE_MPS / abs(r["rdot_mps"]) for r in sel)
                if worst < limit_mps:
                    widest = max(widest, float(width))
            out.append({"case": case, "fc_mhz": fc, "column": column, "widest_khz": widest})
    return out


def worst_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Worst scaled error per case, frequency and width, for each column (the screen's printed table)."""
    out = []
    for case, fc in dict.fromkeys((r["case"], r["fc_mhz"]) for r in rows):
        for width in sorted({r["b_khz"] for r in rows if r["case"] == case and r["fc_mhz"] == fc}):
            sel = [r for r in rows if r["case"] == case and r["fc_mhz"] == fc and r["b_khz"] == width]
            out.append({"case": case, "fc_mhz": fc, "b_khz": width, **{
                c: max(abs(r[c]) * REFERENCE_RATE_MPS / abs(r["rdot_mps"]) for r in sel) for c in ERROR_COLUMNS}})
    return out


# ---------------------------------------------------------------------------
# The chain
# ---------------------------------------------------------------------------


def signal_read(f_mhz: float, mu_f: float, drift_mps: float) -> dict[str, Any]:
    """One facet through L1, the bare receiver and the drift tier, noise free, at a large range rate.

    The facet is the A1 facet (``wp5_tilt_map``: 2 km, plasma, the reference profile) untilted and drifting
    at ``drift_mps`` along the line of sight (positive away from the platform, the screen's opening rate).
    The row gives the tier's error with the errors of the two wrong constructions beside it.
    """
    from tss.l3_signal.drift import DriftProcessing
    from tss.studies import wp5_route_one as W
    from tss.studies import wp5_tilt_map as T

    scene = dataclasses.replace(T.scene(f_mhz, mu_f, 0.0), drift_mps=float(drift_mps))
    got = W._straight(W.scene_setup(scene))
    prod = DriftProcessing(prior=W._prior("plasma"), estimator="joint_fading").process_sequence(got["base"])
    k = got["sweep"].k_f_hz_per_s
    j = W._facet_echo(prod, 2.0 * k * float(prod.products["range_beat_m"][0]) / C, k)
    sub_band = float(got["sweep"].f_stop_hz - got["sweep"].f_start_hz)
    row: dict[str, Any] = {"f_mhz": f_mhz, "mu_f": mu_f, "drift_mps": drift_mps, "sub_band_khz": sub_band / 1e3,
                           "read_mps": math.nan, "err_mps": math.nan, "rel_err": math.nan, "mu_sat": math.nan,
                           "range_m": math.nan, "group_path_error_mps": math.nan,
                           "centre_conversion_error_mps": math.nan}
    if j is None:
        return row
    read = float(prod.products["drift_mps"][j])
    mu_sat = float(prod.products["mu_sat"][j])
    range_m = float(prod.products["range_m"][j])
    centre = drift_case(f_mhz * 1e6, sub_band, FN_REFERENCE_HZ, float(drift_mps), range_m)[0]
    row.update(read_mps=read, err_mps=read - drift_mps, rel_err=(read - drift_mps) / drift_mps, mu_sat=mu_sat,
               range_m=range_m, group_path_error_mps=(1.0 / mu_sat**2 - 1.0) * drift_mps,
               centre_conversion_error_mps=centre["exact_conv_centre"] - drift_mps)
    return row


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)


def _g(x: Any) -> str:
    return f"{x:.3g}" if isinstance(x, float) else str(x)


@register_study(
    "wp5_wideband",
    description="WP5 P4 A3: the wideband check, exact echo against the narrowband model, and the chain at large rates",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15", "INS-09"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    s = settings(config)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    metrics: dict[str, Any] = {"check0_deg": float(np.degrees(check0()))}
    buf = io.StringIO()

    def say(*parts: str) -> None:
        print(*parts, file=buf)

    say("# wp5_wideband: the wideband check at signal level", "",
        f"Check 0, stationary-phase echo against the frequency-domain sum: {metrics['check0_deg']:.3f} degrees.")

    if "screen" in s.blocks:
        grid = drift_grid(s)
        worst = worst_table(grid)
        widest = widest_subband(grid, ERROR_COLUMNS, limit_mps=s.limit_mps)
        for name, rows in (("wideband_drift.csv", grid), ("wideband_worst.csv", worst),
                           ("wideband_widest.csv", widest)):
            _write_csv(out_dir / name, rows)
            outputs.append(out_dir / name)
        say("", "## Drift mode, 45 Hz, 1.15 s", "",
            "Worst error in m/s over the rates and group ranges, scaled to 550 m/s.  (1) the exact echo converted at "
            "the sub-band centre; (2) at the effective frequency; (3) narrowband model error at the centre; (4) at the "
            "effective frequency; (5) the stepped construction on the group path.", "",
            "| case | MHz | kHz | (1) | (2) | (3) | (4) | (5) |", "|" + "---|" * 8)
        for w in worst:
            say(f"| {w['case']} | {w['fc_mhz']:.2f} | {w['b_khz']:g} | " + " | ".join(_g(w[c]) for c in ERROR_COLUMNS)
                + " |")
        say("", f"## Widest sub-band (kHz) with the error under {s.limit_mps:g} m/s at 550 m/s", "",
            "| case | MHz | " + " | ".join(f"({i + 1})" for i in range(len(ERROR_COLUMNS))) + " |",
            "|" + "---|" * (2 + len(ERROR_COLUMNS)))
        for case, fc in dict.fromkeys((w["case"], w["fc_mhz"]) for w in widest):
            sel = {w["column"]: w["widest_khz"] for w in widest if w["case"] == case and w["fc_mhz"] == fc}
            say(f"| {case} | {fc:.2f} | " + " | ".join(f"{sel[c]:g}" for c in ERROR_COLUMNS) + " |")
        for fc in (3.0, 5.0, 10.0):
            sel = [w for w in widest if w["case"] == "fN,sat 1.5 MHz" and abs(w["fc_mhz"] - fc) < 1e-9
                   and w["column"] == "model_err_nbphase_eff"]
            if sel:
                metrics[f"widest_khz_reference_plasma_{fc:g}MHz"] = sel[0]["widest_khz"]
        metrics["group_path_error_mps_at_5MHz_550"] = max(
            (w["model_err_nbgroup"] for w in worst if w["case"] == "fN,sat 1.5 MHz" and abs(w["fc_mhz"] - 5.0) < 1e-9
             and w["b_khz"] == 150.0), default=math.nan)

    if "ionogram" in s.blocks:
        irows: list[dict[str, Any]] = []
        for fn in (0.0, FN_REFERENCE_HZ):
            for r0 in (500e3, 1000e3):
                for rdot in (-1000.0, -300.0, 300.0, 1000.0):
                    for r in ionogram_case(fn, rdot, r0):
                        irows.append({**r, "fn_mhz": fn / 1e6, "r0_km": r0 / 1e3, "rdot_mps": rdot})
        _write_csv(out_dir / "wideband_ionogram.csv", irows)
        outputs.append(out_dir / "wideband_ionogram.csv")
        say("", "## Ionogram mode, the A1 stepped sweep", "",
            "Range difference, narrowband minus exact, in metres, worst over the steps.", "",
            "| fN MHz | group range km | rate m/s | per-step geometry | bias formula | frozen at the sweep start |",
            "|" + "---|" * 6)
        for fn in (0.0, FN_REFERENCE_HZ):
            for r0 in (500.0, 1000.0):
                for rdot in (-1000.0, -300.0, 300.0, 1000.0):
                    sel = [r for r in irows if r["fn_mhz"] == fn / 1e6 and r["r0_km"] == r0 and r["rdot_mps"] == rdot]
                    say(f"| {fn / 1e6:g} | {r0:g} | {rdot:+g} | {max(abs(r['d_step_m']) for r in sel):.2f} | "
                        f"{max(abs(r['d_formula_m']) for r in sel):.2f} | "
                        f"{max(abs(r['d_sweepfrozen_m']) for r in sel):.0f} |")
        ref = [r for r in irows if r["fn_mhz"] == FN_REFERENCE_HZ / 1e6]
        metrics["ionogram_step_geometry_max_m"] = float(max(abs(r["d_step_m"]) for r in ref))
        metrics["ionogram_frozen_geometry_max_m"] = float(max(abs(r["d_sweepfrozen_m"]) for r in ref))

    if "signal" in s.blocks:
        srows = [signal_read(f, m, d) for f, m in s.signal_points for d in s.signal_drifts_mps]
        _write_csv(out_dir / "wideband_signal.csv", srows)
        outputs.append(out_dir / "wideband_signal.csv")
        say("", "## The chain, noise free", "",
            "The tier's error against the two wrong constructions: the group path (condition 1) and the "
            "conversion at the sub-band centre (condition 2).", "",
            "| MHz | mu_f | rate m/s | read | error | group path would err | centre conversion would err |",
            "|" + "---|" * 7)
        for r in srows:
            say(f"| {r['f_mhz']:g} | {r['mu_f']:g} | {r['drift_mps']:g} | {_g(r['read_mps'])} | {_g(r['err_mps'])} | "
                f"{_g(r['group_path_error_mps'])} | {_g(r['centre_conversion_error_mps'])} |")
        ok = [r for r in srows if math.isfinite(r["err_mps"])]
        metrics["signal_formed"] = f"{len(ok)}/{len(srows)}"
        if ok:
            metrics["signal_max_abs_err_mps"] = float(max(abs(r["err_mps"]) for r in ok))
            metrics["signal_max_err_over_group_path"] = float(
                max(abs(r["err_mps"] / r["group_path_error_mps"]) for r in ok))
            metrics["signal_max_err_over_centre_conversion"] = float(
                max(abs(r["err_mps"] / r["centre_conversion_error_mps"]) for r in ok))

    json_path = out_dir / "wp5_wideband.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics}, indent=2, default=str),
                         encoding="utf-8")
    outputs.append(json_path)
    return StudyResult(outputs=outputs, summary=buf.getvalue(), metrics=metrics)
