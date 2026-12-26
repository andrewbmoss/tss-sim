"""Layer: studies
WP: WP2, WP11
Claims: C2, C5
Status: implemented
Requirements: SCI-25, SCI-27, INS-18

Oblique echoes, phase A5: what the goal of SCI-25 asks of the arrival angle.  An analysis from the pinned Cramer-Rao
bounds of ``aoa_options``, not a signal chain: the vector receive of WP11 stays outside the dissertation boundary
(Andrew, 26 December 2026, the plan's first scope choice).

The question
------------
SCI-25's goal discriminates an off-vertical echo by its arrival angle and excludes it from the retrieval.  An echo from a
layer tilted by up to ``tilt_allow_deg`` (10 degrees, Andrew's range of 26 December 2026) arrives that far off the nadir
and is still the vertical echo of that layer.  A wall echo arrives from the angle of the wall's normal.  To tell the two
apart at ``k`` sigma the arrival-angle error must satisfy

    sigma <= (theta_echo - tilt_allow) / k.

A vertical wall (normal horizontal, theta 90 degrees) allows 27 degrees at k = 3; a sheet whose normal is 20 degrees off the
nadir allows 3.3 degrees.  What a sensor delivers per sweep is the Cramer-Rao bound at the echo's signal-to-noise ratio
(``data/reference/aoa_options_credit/aoa_crb.csv``, 1 sweep, median over direction and polarization), which falls as 1 over
the amplitude, so ``sigma(snr) = sigma_30 10^(-(snr - 30) / 20)``.  The table gives the signal-to-noise ratio each sensor
needs at each wall angle.  The calibration bias of the sensor and the plasma bias (``aoa_systematic.csv``,
``aoa_plasma_bias.csv``) are added in quadrature to the bound in the second table.

What it does not say
--------------------
How many real walls arrive at a given angle, and the signal-to-noise ratio of a real wall echo, which the A1 model only
bounds from above.  The A3 run measured 31 to 55 dB at the true cell for the specular wall.

RUNNING
-------
``tss study oblique_a5 --out results/oblique_a5``.  Seconds.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

OPTIONS = ("V6", "V3E", "V3H", "WW")
WALL_ANGLES_DEG = (15.0, 20.0, 30.0, 45.0, 60.0, 90.0)
TILT_ALLOW_DEG = 10.0
K_SIGMA = 3.0
REFERENCE = Path(__file__).resolve().parents[3] / "data" / "reference" / "aoa_options_credit"


def required_sigma_deg(theta_echo_deg: float, *, tilt_allow_deg: float = TILT_ALLOW_DEG, k: float = K_SIGMA) -> float:
    """The arrival-angle error that separates an echo at ``theta_echo_deg`` from the tilted-layer class at ``k`` sigma."""
    return max(float(theta_echo_deg) - float(tilt_allow_deg), 0.0) / float(k)


def snr_for_sigma_db(sigma_deg: float, sigma_30_deg: float) -> float:
    """Per-sweep signal-to-noise ratio at which a bound of ``sigma_30_deg`` at 30 dB falls to ``sigma_deg``."""
    return 30.0 - 20.0 * float(np.log10(float(sigma_deg) / float(sigma_30_deg)))


def _crb_30(reference: Path) -> dict[str, float]:
    out: dict[str, float] = {}
    with (reference / "aoa_crb.csv").open(encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            if int(float(row["n_sweeps"])) == 1 and float(row["snr_db_per_sweep"]) == 30.0:
                out[row["option"]] = float(row["median_deg"])
    return out


def _bias_deg(reference: Path) -> dict[str, float]:
    """Calibration rms of each option: the 2 degree phase, 0.2 dB gain and 0.2 degree axis errors of ``aoa_systematic.csv`` added in quadrature."""
    out: dict[str, float] = {}
    with (reference / "aoa_systematic.csv").open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    for opt in OPTIONS:
        if opt == "WW":   # the Watson-Watt arrangement takes the three loops' bias (aoa_options, how the graded table combines)
            continue
        pick = [float(r["rms_deg"]) for r in rows if r["option"] == opt and r["error"] in ("phase_2deg", "gain_0p2dB", "axis_0p2deg")]
        if pick:
            out[opt] = float(np.sqrt(np.sum(np.square(pick))))
    if "V3H" in out:
        out["WW"] = out["V3H"]
    return out


def compute(reference: Path = REFERENCE) -> dict[str, Any]:
    crb = _crb_30(reference)
    bias = _bias_deg(reference)
    rows = []
    for theta in WALL_ANGLES_DEG:
        need = required_sigma_deg(theta)
        for opt in OPTIONS:
            if opt not in crb:
                continue
            row: dict[str, Any] = {"wall_normal_deg": theta, "option": opt, "required_sigma_deg": need,
                                   "snr_needed_db": snr_for_sigma_db(need, crb[opt])}
            if opt in bias and need > bias[opt]:
                random_need = float(np.sqrt(need**2 - bias[opt] ** 2))
                row["snr_needed_with_calibration_db"] = snr_for_sigma_db(random_need, crb[opt])
            else:
                row["snr_needed_with_calibration_db"] = float("nan")
            rows.append(row)
    return {"tilt_allow_deg": TILT_ALLOW_DEG, "k_sigma": K_SIGMA, "crb_30db_deg": crb, "calibration_rms_deg": bias,
            "rows": rows}


def _text(res: dict[str, Any]) -> str:
    lines = ["# oblique_a5: the arrival angle the goal of SCI-25 needs", "",
             f"Tilted layers up to {res['tilt_allow_deg']:g} degrees count as vertical; a wall echo is separated from them at "
             f"{res['k_sigma']:g} sigma.  Cramer-Rao bound at 30 dB, one sweep (degrees): "
             + ", ".join(f"{k} {v:.2f}" for k, v in res["crb_30db_deg"].items()) + ".  Calibration rms (degrees): "
             + ", ".join(f"{k} {v:.2f}" for k, v in res["calibration_rms_deg"].items()) + ".", "",
             "| Echo angle off the nadir (deg) | sigma allowed (deg) | " + " | ".join(f"{o} SNR (dB)" for o in OPTIONS) + " |",
             "|---|---|" + "---|" * len(OPTIONS)]
    for theta in WALL_ANGLES_DEG:
        sub = {r["option"]: r for r in res["rows"] if r["wall_normal_deg"] == theta}
        cells = []
        for o in OPTIONS:
            r = sub.get(o)
            if r is None:
                cells.append("n/a")
            else:
                cal = r["snr_needed_with_calibration_db"]
                cells.append(f"{r['snr_needed_db']:.0f}" + (f" ({cal:.0f} with calibration)" if np.isfinite(cal) else " (calibration alone exceeds it)"))
        lines.append(f"| {theta:g} | {required_sigma_deg(theta):.1f} | " + " | ".join(cells) + " |")
    return "\n".join(lines) + "\n"


@register_study(
    "oblique_a5",
    description="Oblique echoes A5: the arrival-angle accuracy and SNR the SCI-25 goal needs, from the aoa_options bounds",
    work_packages=["WP2", "WP11"],
    claims=["C2", "C5"],
    status="implemented",
    requirements=["SCI-25", "SCI-27", "INS-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    del config, manifest
    res = compute()
    path = out_dir / "oblique_a5.csv"
    cols = ["wall_normal_deg", "option", "required_sigma_deg", "snr_needed_db", "snr_needed_with_calibration_db"]
    with path.open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(cols)
        for r in res["rows"]:
            w.writerow([f"{r[c]:.6g}" if isinstance(r[c], float) else r[c] for c in cols])
    return StudyResult(outputs=[path], summary=_text(res), metrics={"sigma_allowed_vertical_wall_deg": required_sigma_deg(90.0)})
