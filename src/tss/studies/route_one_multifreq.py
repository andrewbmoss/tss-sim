"""Route one on one compact facet at several frequencies: the tilt lever.

Layer:        study
WP:           WP5
Claims:       C3
Status:       implemented
Requirements: SCI-15

A screening calculation from the verified bias law (TV equation
``c3tiltbias``), ported from ``Plans/wp5_screening/multifreq_lever.py`` of the
Dissertation folder (2026-11-14, TV Table ``c3multifreq``) so that its numbers
carry a commit and a manifest.  The forward model has not been run at several
frequencies on one facet.

A facet is an irregularity of fractional density enhancement ``d`` where the
background plasma frequency is ``f_Nf``.  It reflects totally between ``f_Nf``
and ``f_Nf sqrt(1 + d)``.  Route one at frequency ``f`` returns

    v(f) = w + B g(f),   g = mu_f / mu_sat,   B = v_s sin(alpha),
    mu_f = sqrt(1 - f_Nf^2 / f^2),  mu_sat = sqrt(1 - f_Nsat^2 / f^2),

which is linear in the drift ``w`` and the tilt term ``B``.  For ``n``
frequencies spread evenly from ``1.02 f_Nf`` to 0.995 of the top of the band,
with errors taken as equal and independent between frequencies, the error of
one frequency is multiplied by ``amp_w`` in ``w`` and by ``amp_B`` in ``B``.
The tilt follows as ``B / v_s``.

The error of one frequency
--------------------------
The largest ``total_shared_mps`` of the reference route-one budget
(``data/reference/route_one_credit/route_one_budget.csv``, an input of the
run), without fading and with fading at tau_c 0.5 s, rounded to 0.1 m/s as the
table states them: 7.0 and 32.1 m/s, the conservative choice (both are the
3 MHz, 500 km case).  It takes the oscillator with the sample clock and both
chains on one reference (decisions (gg) and (hh)).  The screening of
2026-11-14 took 12 and 30 m/s; ``sigma_none_mps`` and ``sigma_fading_mps``
override the budget and give that table again.

The random errors of the frequencies are taken as independent although part of
the budget (the range scale, the ephemeris) is common to them and would not be
multiplied, which keeps the result on the pessimistic side.

The study is deterministic.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study
from tss.studies.route_one import PLATFORM_SPEED_MPS, budget_reference_csv, largest_shared_total_mps

__all__ = ["lever", "lever_rows"]

F_N_SAT_HZ = 1.5e6
F_N_FACET_HZ = (2.5e6, 4.0e6)
ENHANCEMENTS = (0.1, 0.2, 0.4, 0.7)
N_FREQUENCIES = (2, 3, 5)
#: The table prints the case of this many frequencies.
TABLE_N = 3


def lever(f_n_sat_hz: float, f_n_facet_hz: float, enhancement: float,
          n_freq: int = TABLE_N) -> tuple[np.ndarray, np.ndarray, float, float]:
    """``(f / f_Nf, g, amp_w, amp_B)`` for one facet and ``n_freq`` frequencies."""
    ratio = np.linspace(1.02, np.sqrt(1.0 + enhancement) * 0.995, int(n_freq))
    f = ratio * f_n_facet_hz
    g = np.sqrt(1.0 - 1.0 / ratio**2) / np.sqrt(1.0 - (f_n_sat_hz / f) ** 2)
    design = np.column_stack([np.ones(int(n_freq)), g])
    cov = np.linalg.inv(design.T @ design)
    return ratio, g, float(np.sqrt(cov[0, 0])), float(np.sqrt(cov[1, 1]))


def lever_rows(sigma_none_mps: float, sigma_fading_mps: float) -> list[dict[str, float]]:
    """Every facet and frequency count, with the errors for the two single-frequency errors."""
    rows = []
    for f_nf in F_N_FACET_HZ:
        for d in ENHANCEMENTS:
            for n in N_FREQUENCIES:
                ratio, g, amp_w, amp_b = lever(F_N_SAT_HZ, f_nf, d, n)
                row = {"f_nsat_mhz": F_N_SAT_HZ / 1e6, "f_nf_mhz": f_nf / 1e6, "enhancement": d, "n_freq": n,
                       "band_lo": float(ratio[0]), "band_hi": float(ratio[-1]), "g_lo": float(g[0]),
                       "g_hi": float(g[-1]), "amp_w": amp_w, "amp_b": amp_b}
                for case, sigma in (("none", float(sigma_none_mps)), ("fading", float(sigma_fading_mps))):
                    row[f"sigma_{case}_mps"] = sigma
                    row[f"drift_err_{case}_mps"] = amp_w * sigma
                    row[f"tilt_term_{case}_mps"] = amp_b * sigma
                    row[f"tilt_err_{case}_deg"] = float(np.degrees(amp_b * sigma / PLATFORM_SPEED_MPS))
                rows.append(row)
    return rows


def _span(rows: list[dict[str, float]], key: str) -> tuple[float, float]:
    values = [r[key] for r in rows]
    return float(min(values)), float(max(values))


def _text(span: tuple[float, float], fmt: str) -> str:
    lo, hi = (format(v, fmt) for v in span)
    return lo if lo == hi else f"{lo} to {hi}"


@register_study(
    "route_one_multifreq",
    description="Route one on one facet at several frequencies: drift and tilt error by enhancement",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    opts = dict(config.get("route_one_multifreq", {}) or {})
    sigma = {}
    budget = None
    for case, faded in (("none", False), ("fading", True)):
        given = opts.get(f"sigma_{case}_mps")
        if given is not None:
            sigma[case] = float(given)
            continue
        if budget is None:
            budget = Path(opts.get("budget_csv", budget_reference_csv()))
            manifest.add_input(budget, role="route-one budget: largest shared-reference totals")
        sigma[case] = round(largest_shared_total_mps(budget, faded=faded), 1)

    rows = lever_rows(sigma["none"], sigma["fading"])
    out_dir = Path(out_dir)
    path = out_dir / "route_one_multifreq.csv"
    columns = list(rows[0])
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(",".join(columns) + "\n")
        for r in rows:
            fh.write(",".join(f"{r[c]:.6g}" for c in columns) + "\n")

    keys = ("g_lo", "g_hi", "amp_w", "amp_b", "drift_err_none_mps", "drift_err_fading_mps",
            "tilt_err_none_deg", "tilt_err_fading_deg")
    metrics: dict[str, Any] = {"sigma_none_mps": sigma["none"], "sigma_fading_mps": sigma["fading"]}
    lines = [f"Route one on one facet at {TABLE_N} frequencies; plasma frequency at the spacecraft "
             f"{F_N_SAT_HZ / 1e6:g} MHz, facets where the background is "
             f"{' and '.join(f'{f / 1e6:g}' for f in F_N_FACET_HZ)} MHz.  Error of one frequency "
             f"{sigma['none']:g} m/s without fading and {sigma['fading']:g} m/s with fading at tau_c 0.5 s.", "",
             "| enhancement | band f/f_Nf | g lowest / highest | factor in drift | factor in tilt term | "
             "drift error, none (m/s) | drift error, fading (m/s) | tilt, none (deg) | tilt, fading (deg) |",
             "|---|---|---|---|---|---|---|---|---|"]
    for d in ENHANCEMENTS:
        chosen = [r for r in rows if r["enhancement"] == d and r["n_freq"] == TABLE_N]
        spans = {k: _span(chosen, k) for k in keys}
        metrics[f"enhancement_{d:g}"] = {k: [round(v, 4) for v in spans[k]] for k in keys}
        lines.append(
            f"| {d:.0%} | {chosen[0]['band_lo']:.2f} to {chosen[0]['band_hi']:.2f} | "
            f"{_text(spans['g_lo'], '.2f')} / {_text(spans['g_hi'], '.2f')} | {_text(spans['amp_w'], '.1f')} | "
            f"{_text(spans['amp_b'], '.1f')} | {_text(spans['drift_err_none_mps'], '.0f')} | "
            f"{_text(spans['drift_err_fading_mps'], '.0f')} | {_text(spans['tilt_err_none_deg'], '.2f')} | "
            f"{_text(spans['tilt_err_fading_deg'], '.2f')} |")
    lines += ["", "A screening calculation from the bias law; the forward model has not been run at several "
              "frequencies on one facet.  The error of one frequency assumes the sample clock and both chains "
              "share one reference (decision (hh), a Rev H item)."]
    return StudyResult(outputs=[path], summary="\n".join(lines), metrics=metrics)
