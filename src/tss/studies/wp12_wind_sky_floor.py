"""The quiet sky floor at 0.1 to 1 MHz from Wind/WAVES RAD1 (WP12 P2, tier T2).

Layer:        study
WP:           WP12
Claims:       C1
Status:       implemented
Requirements: SCI-20

P1 bracketed the sky at the 0.33 MHz band edge at 1e7 to 4e7 K.  This study measures it.  Wind is far from
the ionosphere, so what its RAD1 receiver sees below the solar and auroral bursts is the Galactic
background, and its quiet floor is the reference the 5 m dipole is scored against.

Method.  For each day of the sample (:mod:`tss.data.wind_waves`) and each survey frequency in 0.1 to 1.04 MHz,
take the 5th percentile of the unique L2 samples of the SP channel (X plus Z with a 90 degree phase shift, so
the Z antenna adds in quadrature and the sum does not depend on the unknown X to Z correlation; at 0.6 to
1.04 MHz the quiet S and SP levels agree to the 6 percent telemetry step, which bounds the correlation at
about 0.13).  A (day, frequency) is kept if the day is quiet there: the median is within 1.5 times the
5th percentile, there are 200 or more samples, and the floor is at least twice the receiver noise.  The
chain follows Hillan et al. (2010, JGR 115, A06102):

    V_a^2 = (P - V_REC^2) / (G_R1^2 Gamma_x^2 (1 + 1/R^2)) - V_QTN^2,
    I = V_a^2 / (Z kappa L_eff^2),     T = I lambda^2 / (2 k),

with ``V_REC^2`` the receiver noise read from their Fig. 2, ``G_R1 = 1.43 +/- 0.18``, ``Gamma_x = 0.86``
(Table 1), ``R`` the Z to X ratio of their Eq. 5 (4.5 in flight, 6.5 pre-flight) and ``V_QTN^2`` their Eq. 10.
What the data fix is the product ``kappa L_eff^2``.  ``kappa`` is ``8 pi / 9`` in their Eqs. 16 to 18 and
``4 pi / 3`` for an unpolarised isotropic intensity of both polarisations; ``L_eff`` is bounded by
``sqrt(2/3) L <= L_eff <= L`` with ``L = 50 m`` (their Eq. 20).  The two ends of the product, a factor 2.25
apart, are carried as a bound, not fitted.

What is independent of the sky models.  Before the first break of the X antenna (4 August 2000, era A) the
chain gives an absolute floor, whose lowest value is at ``kappa L_eff^2`` at its upper end and whose highest is
at its lower end.  Neither uses the Cane or the Novaco and Brown spectrum.  After the breaks (4 August 2000 and
25 September 2002, eras B and C) the antenna is shorter and ``kappa L_eff^2`` is not known, so the floor
is scaled by the sky itself at 0.62 to 1.04 MHz (the mean of Cane and Novaco and Brown, which agree there to
10 percent): era B and C are anchored to the models at 1 MHz and measured in shape below it.  The scale that
the anchor needs, compared with the physical range, is itself a check on the chain.

The L2 samples are taken at one fixed spin phase for each frequency (the 91.6 s sweep is 32 spins of
2.8629 s), so a modulation of the sky over a spin shifts the level by up to the L3 modulation rate tau.  The
quiet-percentile ``tau`` from ``WI_WA_RAD1_L3_DF`` for the same day is the spin-phase term of the budget.  The L3
flux is not used: its scale is anchored to Novaco and Brown.

Direction.  Noise adds power, so a floor above the sky is the usual error; a floor below it is possible only
through the calibration terms.  The budget gives each term with the direction in which it moves the sky, and
the 5 m dipole is exposed to a sky below the stated floor.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

# -- constants ---------------------------------------------------------------------------------

K_B = 1.380649e-23
C_LIGHT = 299792458.0
Z0_OHM = 376.730313

#: Hillan et al. (2010), Table 1 and the text of sections 2 and 3.
G_R1 = 1.43
G_R1_SIGMA = 0.18
GAMMA_X = 0.86
R_SUM = (4.5, 6.5)

#: RAD1 receiver noise, V^2/Hz, read from Fig. 2 of Hillan et al. (2010) (0.011 to 0.013 uV/sqrt(Hz), flat
#: 0.28 to 1.04 MHz); the read has an uncertainty of 15 percent.
V2_REC = 1.5e-16
V2_REC_REL = 0.15

#: Quasi-thermal noise on the X dipole, Hillan Eq. 10 (f above f_p), with the solar wind of their section 3.2.
QTN_T_K = 1.5e5
QTN_FP_HZ = 24.9e3

#: Dipole-to-sky kernels, ``V_a^2 = Z kappa L_eff^2 I``.
KAPPA_HILLAN = 8.0 * np.pi / 9.0
KAPPA_UNPOLARISED = 4.0 * np.pi / 3.0

#: Half-length of the X dipole, m, and its lower physical bound ``sqrt(2/3) L``.
L_X_M = 50.0
L_X_MIN_M = L_X_M * np.sqrt(2.0 / 3.0)

#: The two ends of ``kappa L_eff^2`` that the physics allows, m^2.
K_LOW = KAPPA_HILLAN * L_X_MIN_M**2
K_HIGH = KAPPA_UNPOLARISED * L_X_M**2

#: Dates after which the X antenna is shorter.  Sources: Hillan et al. (2010, JGR 115, A06102, Sect. 4.1 and 5.1) give
#: 4 August 2000 (micrometeoroid impact, Kellogg personal communication 2007, L_eff about 20 m shorter); the draft L3 DF
#: note of Bonnin, Hoang and Cecconi (12 April 2022) gives 4 August 2000 and 25 September 2002 from the daily 5th
#: percentile; Malaspina et al. (2014, GRL 41, 266) give 3 August 2000 and 24 September 2002.  Differences of one day
#: between the sources were not tested.
BREAK_1 = date(2000, 8, 4)
BREAK_2 = date(2002, 9, 25)

#: Selection of a quiet (day, frequency).
MAX_MEDIAN_OVER_FLOOR = 1.5
MIN_SAMPLES = 200
MIN_FLOOR_OVER_REC = 2.0
FLOOR_PERCENTILE = 5.0

#: Frequencies (kHz) the sample is binned to; every survey frequency maps to the nearest within 5 percent.
TARGET_KHZ = (104, 136, 150, 176, 196, 224, 256, 280, 332, 380, 428, 484, 544, 624, 708, 804, 920, 1040)
BIN_TOLERANCE = 0.05

#: The band over which the floor is scaled to the sky models after the breaks, kHz.
ANCHOR_KHZ = (624, 708, 804, 920, 1040)

#: Below this the quasi-thermal noise and the receiver make the floor an upper limit on the sky, kHz.
SKY_LIMIT_KHZ = 250

#: Quiet percentile of the L3 modulation rate.
TAU_PERCENTILE = 25.0

#: The P1 bracket at 0.33 MHz, K.
BRACKET_K = (1.0e7, 4.0e7)

#: Frequencies of the headline table, kHz.
HEADLINE_KHZ = (280, 332, 428, 624, 1040)

#: Manning and Dulk (2001), Fig. 1, the Wind piece read from the figure: log10 T between 7.20 and 7.35 at 0.2 to 0.45 MHz
#: (the read has an uncertainty of 0.05 dex).
MANNING_DULK_LOG10_T = (7.20, 7.35)
MANNING_DULK_RANGE_MHZ = (0.2, 0.45)


# -- the chain -----------------------------------------------------------------------------------


def era(day: date) -> str:
    """``A`` before 4 Aug 2000, ``B`` to 25 Sep 2002, ``C`` after."""
    if day < BREAK_1:
        return "A"
    if day < BREAK_2:
        return "B"
    return "C"


def novaco_brown_i(f_hz: np.ndarray | float) -> np.ndarray:
    """Novaco and Brown (1978) as given by Hillan et al. (2010) Eq. 15, W m^-2 Hz^-1 sr^-1."""
    x = np.asarray(f_hz, dtype=float) / 1.0e6
    r = 3.28 * x**-0.643
    return 1.38e-19 * x**-0.76 * np.exp(-r)


def brightness_temperature_k(i_wm2hzsr: np.ndarray | float, f_hz: np.ndarray | float) -> np.ndarray:
    """Rayleigh-Jeans brightness temperature of an intensity, K."""
    lam = C_LIGHT / np.asarray(f_hz, dtype=float)
    return np.asarray(i_wm2hzsr, dtype=float) * lam**2 / (2.0 * K_B)


def qtn_v2hz(f_hz: np.ndarray | float, *, scale: float = 1.0) -> np.ndarray:
    """Quasi-thermal noise voltage on the X dipole above the plasma frequency, V^2/Hz (Hillan Eq. 10, L = 50 m)."""
    f = np.asarray(f_hz, dtype=float)
    return scale * 5.0e-13 * QTN_T_K * QTN_FP_HZ**2 / (L_X_M * f**3)


def antenna_referred_v2hz(
    psd_sp_v2hz: np.ndarray | float,
    f_hz: np.ndarray | float,
    *,
    r_sum: float = 4.5,
    g_r1: float = G_R1,
    v2_rec: float = V2_REC,
    qtn_scale: float = 1.0,
) -> np.ndarray:
    """The sky's mean-square voltage on the X antenna alone, V^2/Hz, from an SP-channel level.

    SP is the X antenna plus the Z antenna with a 90 degree shift, so the Z power adds in quadrature:
    ``P = V_REC^2 + G^2 Gamma_x^2 (V_x^2 + V_QTN^2)(1 + 1/R^2)``, with ``V_x`` the sky (Hillan Eqs. 3 to 5, 8).
    """
    p = np.asarray(psd_sp_v2hz, dtype=float)
    return (p - v2_rec) / (g_r1**2 * GAMMA_X**2 * (1.0 + 1.0 / r_sum**2)) - qtn_v2hz(f_hz, scale=qtn_scale)


def floor_temperature_k(
    psd_sp_v2hz: np.ndarray | float,
    f_hz: np.ndarray | float,
    *,
    k_geometry: float,
    r_sum: float = 4.5,
    g_r1: float = G_R1,
    v2_rec: float = V2_REC,
    qtn_scale: float = 1.0,
) -> np.ndarray:
    """Sky brightness temperature, K, for the product ``k_geometry = kappa L_eff^2`` (m^2)."""
    va2 = antenna_referred_v2hz(psd_sp_v2hz, f_hz, r_sum=r_sum, g_r1=g_r1, v2_rec=v2_rec, qtn_scale=qtn_scale)
    return brightness_temperature_k(va2 / (Z0_OHM * k_geometry), f_hz)


def nearest_target_khz(f_khz: float) -> int | None:
    """The target frequency for a survey frequency, or None if none is within the tolerance."""
    t = np.asarray(TARGET_KHZ, dtype=float)
    j = int(np.argmin(np.abs(t - f_khz)))
    return int(t[j]) if abs(t[j] - f_khz) <= BIN_TOLERANCE * t[j] else None


def model_temperatures_k(f_khz: float) -> dict[str, float]:
    """Cane (Cane and Dulk polar value in :mod:`tss.l2_instrument.noise`), Novaco and Brown, Franklin and MacLean."""
    from tss.l2_instrument import linkbudget as lb
    from tss.l2_instrument import noise

    f_hz = f_khz * 1e3
    return {
        "cane": float(np.asarray(noise.cane_dulk_temperature_k(f_khz / 1e3)).ravel()[0]),
        "novaco_brown": float(brightness_temperature_k(novaco_brown_i(f_hz), f_hz)),
        "franklin": float(np.asarray(lb.sky_temperature(f_khz / 1e3, "franklin")).ravel()[0]),
    }


@dataclass(frozen=True)
class FloorRow:
    """One (day, frequency): the floor level and what was needed to accept it."""

    day: date
    f_khz: int
    n: int
    p5_sp: float
    p5_s: float
    median_over_floor: float
    tau_quiet: float
    accepted: bool


def day_rows(
    l2: Any, l3: Any | None, *, percentile: float = FLOOR_PERCENTILE, max_ratio: float = MAX_MEDIAN_OVER_FLOOR
) -> list[FloorRow]:
    """Floor statistics for each target frequency of one day (``l2`` is a ``L2Day``, ``l3`` an ``L3Day``)."""
    rows: list[FloorRow] = []
    seen: dict[int, float] = {}
    for fk in l2.freq_khz:
        tgt = nearest_target_khz(float(fk))
        if tgt is None:
            continue
        # keep the closer of two survey frequencies that map to one target
        if tgt in seen and abs(seen[tgt] - tgt) <= abs(fk - tgt):
            continue
        seen[tgt] = float(fk)
    for tgt, fk in sorted(seen.items()):
        j = int(np.argmin(np.abs(l2.freq_khz - fk)))
        num = l2.num[:, j]
        sp = l2.psd_sp_v2hz[:, j]
        s = l2.psd_s_v2hz[:, j]
        ok = np.isfinite(sp) & np.isfinite(s) & (sp > 0) & (num < 4_000_000_000)
        _, idx = np.unique(num[ok], return_index=True)
        sp_u, s_u = sp[ok][idx], s[ok][idx]
        n = int(sp_u.size)
        if n < 10:
            continue
        p5 = float(np.percentile(sp_u, percentile))
        p5s = float(np.percentile(s_u, percentile))
        med = float(np.median(sp_u))
        tau = float("nan")
        if l3 is not None:
            m = np.abs(l3.freq_khz - fk) < 0.02 * fk
            t = l3.modulation_rate[m]
            t = t[np.isfinite(t)]
            if t.size >= 20:
                tau = float(np.percentile(t, TAU_PERCENTILE))
        accepted = bool(
            n >= MIN_SAMPLES and med <= max_ratio * p5 and p5 >= MIN_FLOOR_OVER_REC * V2_REC
        )
        rows.append(FloorRow(l2.day, tgt, n, p5, p5s, med / p5, tau, accepted))
    return rows


# -- the sample ---------------------------------------------------------------------------------

_NAME = re.compile(r"_(\d{4})(\d{2})(\d{2})_v\d+\.cdf$")


def _day_of(path: Path) -> date:
    m = _NAME.search(path.name)
    if m is None:
        raise ValueError(f"not a Wind/WAVES daily file: {path.name}")
    return date(int(m.group(1)), int(m.group(2)), int(m.group(3)))


def collect_rows(
    root: Path, *, percentile: float = FLOOR_PERCENTILE, max_ratio: float = MAX_MEDIAN_OVER_FLOOR
) -> list[FloorRow]:
    """Reduce every L2 day under ``root`` (with its L3 day where there is one)."""
    from tss.data import wind_waves as ww

    l3_files = {_day_of(p): p for p in sorted((root / "l3df").glob("*/*.cdf"))}
    rows: list[FloorRow] = []
    for p in sorted((root / "l2").glob("*/*.cdf")):
        d = _day_of(p)
        try:
            l2 = ww.read_l2(p, d)
        except Exception:        # an empty or unreadable day is skipped; sample.json records what was fetched
            continue
        l3 = ww.read_l3df(l3_files[d], d) if d in l3_files else None
        rows.extend(day_rows(l2, l3, percentile=percentile, max_ratio=max_ratio))
    return rows


def anchored_k_geometry(rows: list[FloorRow], *, r_sum: float = 4.5) -> dict[date, float]:
    """For each day with at least three accepted anchor frequencies, the ``kappa L_eff^2`` that makes the floor at
    0.62 to 1.04 MHz equal to the mean of the Cane and Novaco and Brown models (geometric mean over frequency)."""
    out: dict[date, float] = {}
    for d in sorted({r.day for r in rows}):
        ratios = []
        for r in rows:
            if r.day != d or not r.accepted or r.f_khz not in ANCHOR_KHZ:
                continue
            m = model_temperatures_k(r.f_khz)
            t_model = 0.5 * (m["cane"] + m["novaco_brown"])
            t_unit = float(floor_temperature_k(r.p5_sp, r.f_khz * 1e3, k_geometry=1.0, r_sum=r_sum))
            ratios.append(t_unit / t_model)
        if len(ratios) >= 3:
            out[d] = float(np.exp(np.mean(np.log(ratios))))
    return out


def _percentiles(x: np.ndarray, q: tuple[float, ...] = (10, 50, 90)) -> list[float]:
    return [float(np.percentile(x, p)) for p in q]


def era_tables(rows: list[FloorRow], k_anchor: dict[date, float]) -> dict[str, Any]:
    """Per era and frequency the floor over the accepted days.

    Era A: the absolute floor at the two ends of ``kappa L_eff^2``.  Every era: the floor at the era's median
    anchored scale.  ``tau_quiet`` is the median quiet modulation rate, ``n_days`` the days kept.
    """
    out: dict[str, Any] = {}
    for e in ("A", "B", "C"):
        er = [r for r in rows if era(r.day) == e and r.accepted]
        days = sorted({r.day for r in er})
        ka = np.array([k_anchor[d] for d in days if d in k_anchor])
        entry: dict[str, Any] = {"n_days": len(days)}
        if ka.size:
            entry["k_anchor_median_m2"] = float(np.median(ka))
            entry["k_anchor_p10_p90_m2"] = [float(np.percentile(ka, 10)), float(np.percentile(ka, 90))]
            entry["l_eff_if_unpolarised_kernel_m"] = float(np.sqrt(np.median(ka) / KAPPA_UNPOLARISED))
        per_f: dict[str, Any] = {}
        for f in TARGET_KHZ:
            fr = [r for r in er if r.f_khz == f]
            if len(fr) < 3:
                continue
            p5 = np.array([r.p5_sp for r in fr])
            tau = np.array([r.tau_quiet for r in fr])
            f_hz = f * 1e3
            rec: dict[str, Any] = {
                "n_days": len(fr),
                "tau_quiet_median": float(np.nanmedian(tau)) if np.isfinite(tau).any() else None,
                "models_k": model_temperatures_k(f),
            }
            if e == "A":
                at_high = floor_temperature_k(p5, f_hz, k_geometry=K_HIGH)       # the lowest the chain allows
                at_low = floor_temperature_k(p5, f_hz, k_geometry=K_LOW)         # the highest the chain allows
                rec["t_k_at_k_high_p10_p50_p90"] = _percentiles(at_high)
                rec["t_k_at_k_low_p10_p50_p90"] = _percentiles(at_low)
            if ka.size:
                at_anchor = floor_temperature_k(p5, f_hz, k_geometry=float(np.median(ka)))
                rec["t_k_anchored_p10_p50_p90"] = _percentiles(at_anchor)
            per_f[str(f)] = rec
        entry["by_khz"] = per_f
        out[e] = entry
    return out


def after_break_additive_fit(rows: list[FloorRow], era_after: str = "C") -> dict[str, Any] | None:
    """Is the floor after the break the era A floor scaled down, plus a flat additive term?

    Fits ``P_after(f) = b + s (P_A(f) - V_REC^2)`` over the target frequencies from 0.33 MHz, with the medians
    over days of the SP floor.  A scale ``s`` near the ratio of the squared effective lengths and a flat ``b``
    that is a few times the receiver noise say the shape difference below 0.5 MHz is extra non-sky power.
    """
    fs, p_a, p_x = [], [], []
    for f in TARGET_KHZ:
        if f < 332:
            continue
        a = [r.p5_sp for r in rows if r.accepted and era(r.day) == "A" and r.f_khz == f]
        x = [r.p5_sp for r in rows if r.accepted and era(r.day) == era_after and r.f_khz == f]
        if len(a) >= 3 and len(x) >= 3:
            fs.append(f)
            p_a.append(float(np.median(a)))
            p_x.append(float(np.median(x)))
    if len(fs) < 5:
        return None
    pa = np.array(p_a) - V2_REC
    design = np.vstack([np.ones_like(pa), pa]).T
    coef = np.linalg.lstsq(design, np.array(p_x), rcond=None)[0]
    resid = (np.array(p_x) - design @ coef) / np.array(p_x)
    return {
        "era": era_after, "f_khz": fs, "b_v2hz": float(coef[0]), "b_over_v2_rec": float(coef[0] / V2_REC),
        "scale": float(coef[1]), "rms_relative_residual": float(np.sqrt(np.mean(resid**2))),
    }


def s_over_sp_by_era(rows: list[FloorRow], f_khz_list: tuple[int, ...] = (224, 332, 428, 624)) -> dict[str, Any]:
    """Median ratio of the S to the SP floor per era: 1 where X and Z are uncorrelated, up to about 1.4 if they are not."""
    out: dict[str, Any] = {}
    for e in ("A", "B", "C"):
        out[e] = {}
        for f in f_khz_list:
            v = [r.p5_s / r.p5_sp for r in rows if r.accepted and era(r.day) == e and r.f_khz == f]
            if len(v) >= 3:
                out[e][str(f)] = float(np.median(v))
    return out


def sensitivity(root: Path, f_khz_list: tuple[int, ...] = HEADLINE_KHZ) -> dict[str, Any]:
    """Era A floor (median over days, at the lowest kappa L_eff^2) for other choices of the percentile and the
    quiet-day cut, K, with the number of days kept."""
    out: dict[str, Any] = {}
    for ratio in (1.25, 1.5, 2.0, 3.0):
        for pct in (1.0, 5.0, 10.0):
            rows = collect_rows(root, percentile=pct, max_ratio=ratio)
            entry = {}
            for f in f_khz_list:
                v = [r.p5_sp for r in rows if r.accepted and era(r.day) == "A" and r.f_khz == f]
                if len(v) >= 3:
                    t = float(np.median(floor_temperature_k(v, f * 1e3, k_geometry=K_HIGH)))
                    entry[str(f)] = {"t_k": t, "n_days": len(v)}
            out[f"max_ratio_{ratio:g}_percentile_{pct:g}"] = entry
    return out


def band_edge_margins_db(budget: dict[str, Any], lengths_m: tuple[float, ...] = (5.0, 10.0)) -> dict[str, Any]:
    """The sky-dominance margin at 0.33 MHz (dB, as in the ``sky_noise_bracket`` study) at the central, low and
    high edges of the era A budget, for short dipoles of the given tip-to-tip lengths."""
    from tss.l2_instrument import antenna as ant

    out: dict[str, Any] = {}
    for length in lengths_m:
        eta = float(np.asarray(ant.short_dipole_efficiency(0.33e6, length)[0]).ravel()[0])
        out[f"{length:g}"] = {
            key: float(np.asarray(ant.sky_dominance_margin_db(eta, budget[f"{key}_k"])).ravel()[0])
            for key in ("low", "central", "high")
        }
    return out


def budget_at(rows: list[FloorRow], f_khz: int) -> dict[str, Any] | None:
    """The uncertainty budget of the era A floor at one frequency.

    The central value is the median over days at ``kappa L_eff^2 = K_HIGH``, the lowest the chain allows.  Each
    term gives the factor on the sky temperature (low, high).  ``kernel`` is a bound (a uniform range), the others are
    1-sigma and combine in quadrature.
    """
    er = [r for r in rows if era(r.day) == "A" and r.accepted and r.f_khz == f_khz]
    if len(er) < 3:
        return None
    p5 = np.array([r.p5_sp for r in er])
    f_hz = f_khz * 1e3
    base = float(np.median(floor_temperature_k(p5, f_hz, k_geometry=K_HIGH)))

    def ratio(**kw: Any) -> float:
        return float(np.median(floor_temperature_k(p5, f_hz, k_geometry=K_HIGH, **kw))) / base

    terms: dict[str, tuple[float, float]] = {
        "calibration_G_R1": tuple(sorted((ratio(g_r1=G_R1 + G_R1_SIGMA), ratio(g_r1=G_R1 - G_R1_SIGMA)))),
        "receiver_noise": tuple(sorted((ratio(v2_rec=V2_REC * (1 + V2_REC_REL)), ratio(v2_rec=V2_REC * (1 - V2_REC_REL))))),
        "qtn_zero_to_double": tuple(sorted((ratio(qtn_scale=0.0), ratio(qtn_scale=2.0)))),
        "z_ratio_R_4p5_to_6p5": tuple(sorted((1.0, ratio(r_sum=6.5)))),
    }
    t_days = floor_temperature_k(p5, f_hz, k_geometry=K_HIGH)
    lo_d, _, hi_d = _percentiles(t_days)
    terms["day_to_day_p10_p90"] = (lo_d / base, hi_d / base)
    tau = np.array([r.tau_quiet for r in er])
    tau_m = float(np.nanmedian(tau)) if np.isfinite(tau).any() else float("nan")
    if np.isfinite(tau_m):
        terms["spin_phase_tau"] = (1.0 / (1.0 + tau_m), 1.0 / (1.0 - tau_m))
    kernel = (1.0, K_HIGH / K_LOW)
    rss_low = float(np.sqrt(sum((1 - lo) ** 2 for lo, _ in terms.values())))
    rss_high = float(np.sqrt(sum((hi - 1) ** 2 for _, hi in terms.values())))
    return {
        "f_khz": f_khz,
        "n_days": len(er),
        "central_k": base,
        "terms_factor_low_high": {k: [float(a), float(b)] for k, (a, b) in terms.items()},
        "kernel_bound_factor_low_high": list(kernel),
        "rss_fraction_low": rss_low,
        "rss_fraction_high": rss_high,
        "low_k": base * (1.0 - rss_low),
        "high_k": base * kernel[1] * (1.0 + rss_high),
        "tau_quiet_median": tau_m,
    }


# -- outputs -----------------------------------------------------------------------------------


def _draw(out_dir: Path, tables: dict[str, Any], rows: list[FloorRow], k_anchor: dict[date, float]) -> Path | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:       # matplotlib is optional here
        return None

    fig, ax = plt.subplots(1, 3, figsize=(16.5, 6.4), gridspec_kw={"width_ratios": [1.5, 1.1, 0.9]})
    a = ax[0]
    fa = [(int(k), v) for k, v in tables["A"]["by_khz"].items()]
    fa = [(f, v) for f, v in fa if f >= SKY_LIMIT_KHZ]
    x = np.array([f for f, _ in fa]) / 1e3
    lo = np.array([v["t_k_at_k_high_p10_p50_p90"][1] for _, v in fa])
    hi = np.array([v["t_k_at_k_low_p10_p50_p90"][1] for _, v in fa])
    a.fill_between(x, lo, hi, color="C0", alpha=0.25, label="Wind, before 4 Aug 2000: allowed range of $\\kappa L_{eff}^2$")
    a.plot(x, lo, "C0-o", ms=4, label="Wind, before 4 Aug 2000, $\\kappa L_{eff}^2$ at the physical maximum")
    c = [(int(k), v) for k, v in tables["C"]["by_khz"].items() if int(k) >= SKY_LIMIT_KHZ and "t_k_anchored_p10_p50_p90" in v]
    a.errorbar([f / 1e3 for f, _ in c], [v["t_k_anchored_p10_p50_p90"][1] for _, v in c],
               yerr=[[v["t_k_anchored_p10_p50_p90"][1] - v["t_k_anchored_p10_p50_p90"][0] for _, v in c],
                     [v["t_k_anchored_p10_p50_p90"][2] - v["t_k_anchored_p10_p50_p90"][1] for _, v in c]],
               fmt="s", color="C3", ms=4, capsize=2, label="Wind, after 25 Sep 2002, scaled to the models at 0.6-1 MHz (extra non-sky power below 0.5 MHz)")
    fm = np.geomspace(0.25, 1.04, 60)
    mods = [model_temperatures_k(f * 1e3) for f in fm]
    a.plot(fm, [m["cane"] for m in mods], "k--", lw=1, label="Cane (polar)")
    a.plot(fm, [m["novaco_brown"] for m in mods], "k:", lw=1, label="Novaco and Brown")
    a.plot(fm, [m["franklin"] for m in mods], color="0.5", lw=1, label="Franklin and MacLean, continued")
    a.add_patch(plt.Rectangle((MANNING_DULK_RANGE_MHZ[0], 10 ** MANNING_DULK_LOG10_T[0]),
                              MANNING_DULK_RANGE_MHZ[1] - MANNING_DULK_RANGE_MHZ[0],
                              10 ** MANNING_DULK_LOG10_T[1] - 10 ** MANNING_DULK_LOG10_T[0],
                              fill=False, ec="C2", lw=1.5, label="Manning and Dulk Fig. 1 (read)"))
    a.errorbar([0.33], [np.sqrt(BRACKET_K[0] * BRACKET_K[1])],
               yerr=[[np.sqrt(BRACKET_K[0] * BRACKET_K[1]) - BRACKET_K[0]], [BRACKET_K[1] - np.sqrt(BRACKET_K[0] * BRACKET_K[1])]],
               fmt="none", ecolor="C1", elinewidth=5, alpha=0.5, label="P1 bracket at 0.33 MHz")
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlim(0.24, 1.1)
    a.set_ylim(0.8e7, 7e7)
    a.set_xlabel("frequency (MHz)")
    a.set_ylabel("sky brightness temperature (K)")
    a.set_title("Quiet sky floor, medians over days")
    a.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    ticks = [0.25, 0.3, 0.4, 0.5, 0.6, 0.8, 1.0]
    a.set_xticks(ticks)
    a.set_xticklabels([f"{t:g}" for t in ticks])
    a.minorticks_off()
    a.grid(True, which="both", alpha=0.25)

    b = ax[1]
    for e, colour, k_high_basis in (("A", "C0", True), ("B", "C1", False), ("C", "C3", False)):
        pts = [(r.day, float(floor_temperature_k(r.p5_sp, 332e3, k_geometry=K_HIGH if k_high_basis else
                                                  float(np.median([v for d, v in k_anchor.items() if era(d) == e] or [np.nan])))))
               for r in rows if r.f_khz == 332 and r.accepted and era(r.day) == e]
        if pts:
            b.plot([d for d, _ in pts], [t for _, t in pts], "o", color=colour, ms=3,
                   label={"A": "before 4 Aug 2000 ($\\kappa L_{eff}^2$ at maximum)", "B": "to 25 Sep 2002 (scaled)", "C": "after (scaled)"}[e])
    b.axhspan(*BRACKET_K, color="C1", alpha=0.12, label="P1 bracket")
    b.set_yscale("log")
    b.set_ylim(0.8e7, 7e7)
    b.set_title("Floor at 0.33 MHz, by day")
    b.set_ylabel("K")
    b.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=1, frameon=False)
    b.grid(True, which="both", alpha=0.25)
    b.tick_params(axis="x", rotation=30)

    c3 = ax[2]
    for e, colour in (("A", "C0"), ("C", "C3")):
        pts = [(int(k), v["tau_quiet_median"]) for k, v in tables[e]["by_khz"].items() if v.get("tau_quiet_median") is not None]
        if pts:
            c3.plot([f / 1e3 for f, _ in pts], [t for _, t in pts], "o-", color=colour, ms=3, label=f"era {e}")
    c3.set_xscale("log")
    c3.set_xlabel("frequency (MHz)")
    c3.set_title("Quiet spin modulation rate, L3 DF\n(spin-phase term)")
    c3.legend(fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.12), frameon=False)
    c3.set_xticks([0.1, 0.2, 0.3, 0.5, 1.0])
    c3.set_xticklabels(["0.1", "0.2", "0.3", "0.5", "1"])
    c3.minorticks_off()
    c3.grid(True, which="both", alpha=0.25)
    fig.tight_layout()
    path = out_dir / "wp12_wind_sky_floor.png"
    fig.savefig(path, dpi=160)
    plt.close(fig)
    return path


def _summary(
    tables: dict[str, Any], budgets: dict[str, Any], n_days: int, additive: dict[str, Any], s_sp: dict[str, Any],
    sens: dict[str, Any],
    margins: dict[str, Any],
) -> str:
    lines = [
        f"Wind/WAVES RAD1 quiet floor, {n_days} days (L2 SP channel, 5th percentile, quiet days per frequency).",
        "",
        "Era A (before 4 Aug 2000), absolute chain, no Cane or Novaco and Brown input.  `lowest` is "
        f"kappa L_eff^2 = {K_HIGH:.0f} m^2, `highest` is {K_LOW:.0f} m^2 (factor {K_HIGH / K_LOW:.2f}).  Medians over days, K:",
        "",
        "| f (MHz) | days | lowest | highest | Cane | Novaco and Brown | Franklin and MacLean | tau (quiet) | era C scaled |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for f in HEADLINE_KHZ:
        a = tables["A"]["by_khz"].get(str(f))
        if a is None:
            continue
        c = tables["C"]["by_khz"].get(str(f), {}).get("t_k_anchored_p10_p50_p90")
        m = a["models_k"]
        tau = a["tau_quiet_median"]
        lines.append(
            f"| {f / 1e3:.3f} | {a['n_days']} | {a['t_k_at_k_high_p10_p50_p90'][1]:.2e} | {a['t_k_at_k_low_p10_p50_p90'][1]:.2e} "
            f"| {m['cane']:.2e} | {m['novaco_brown']:.2e} | {m['franklin']:.2e} | "
            f"{'-' if tau is None else format(tau, '.3f')} | {'-' if c is None else format(c[1], '.2e')} |"
        )
    ea = tables["A"]
    lines += [
        "",
        f"Scale the models need: era A {ea.get('k_anchor_median_m2', float('nan')):.0f} m^2 against the physical "
        f"maximum {K_HIGH:.0f} m^2; era C {tables['C'].get('k_anchor_median_m2', float('nan')):.0f} m^2 "
        f"(L_eff {tables['C'].get('l_eff_if_unpolarised_kernel_m', float('nan')):.1f} m for the unpolarised kernel; "
        "Hillan et al. find 27 to 30 m).",
        "",
        "Budget of the era A floor (central value at the lowest kappa L_eff^2; low and high edges include the kernel bound):",
        "",
        "| f (MHz) | central (K) | low (K) | high (K) |",
        "|---|---|---|---|",
    ]
    for f in HEADLINE_KHZ:
        b = budgets.get(str(f))
        if b:
            lines.append(f"| {f / 1e3:.3f} | {b['central_k']:.2e} | {b['low_k']:.2e} | {b['high_k']:.2e} |")
    fit = additive.get("C")
    if fit is not None:
        lines += [
            "",
            f"After the breaks the floor is the era A floor times {fit['scale']:.3f} plus {fit['b_v2hz']:.2e} V^2/Hz "
            f"({fit['b_over_v2_rec']:.1f} times the receiver noise), flat in frequency, to {100 * fit['rms_relative_residual']:.1f} percent rms "
            f"over {fit['f_khz'][0] / 1e3:.2f} to {fit['f_khz'][-1] / 1e3:.2f} MHz.  The S to SP ratio at 0.33 MHz is "
            f"{s_sp['A'].get('332', float('nan')):.2f} before and {s_sp['C'].get('332', float('nan')):.2f} after, so the extra power is "
            "correlated between X and Z: it is not sky.  The scaled floors after the breaks therefore carry that power below about "
            "0.5 MHz and the era A floor is the primary result.",
        ]
    b33 = budgets.get("332")
    if b33:
        m33 = tables["A"]["by_khz"]["332"]["models_k"]
        t33 = [v["332"]["t_k"] for v in sens.values() if "332" in v]
        lines += [
            "",
            f"At 0.33 MHz the quiet floor is {b33['central_k']:.2e} K at the lowest kappa L_eff^2 (median of {b33['n_days']} days), "
            f"{b33['central_k'] / m33['cane']:.2f} of Cane and {b33['central_k'] / m33['novaco_brown']:.2f} of Novaco and Brown.  "
            f"With the budget the sky is between {b33['low_k']:.2e} K and {b33['high_k']:.2e} K; the P1 bracket was "
            f"{BRACKET_K[0]:.0e} to {BRACKET_K[1]:.0e} K.  Over the 12 choices of percentile and quiet-day cut the central value runs "
            f"{min(t33):.2e} to {max(t33):.2e} K.  The kernel bound is one-sided: the chain cannot give less than the central value "
            "unless the calibration is high, and non-Galactic power only adds, so a sky below the central value needs the "
            "calibration terms of the budget, not noise.",
        ]
    if margins:
        lines += ["", "Sky-dominance margin at 0.33 MHz (dB) at the low, central and high edges of that range, as in `sky_noise_bracket`:", ""]
        for length, m in margins.items():
            lines.append(f"* {length} m dipole: {m['low']:+.1f}, {m['central']:+.1f}, {m['high']:+.1f}")
    lines += [
        "",
        f"Below {SKY_LIMIT_KHZ} kHz the quasi-thermal noise and the receiver make the floor an upper limit on the sky; "
        "above it the floor is the sky less whatever non-Galactic power is left in the 5th percentile.  The L2 samples "
        "are at a fixed spin phase, so each level carries the spin-phase term in the budget; the L3 flux is not used.",
    ]
    return "\n".join(lines)


# -- the study ----------------------------------------------------------------------------------


@register_study(
    "wp12_wind_sky_floor",
    description="Quiet sky floor 0.25-1 MHz from Wind/WAVES RAD1 (Hillan chain, SP channel, L3 spin-phase term)",
    work_packages=["WP12"],
    claims=["C1"],
    status="implemented",
    requirements=["SCI-20"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.data import cache
    from tss.data.wind_waves import SOURCE

    root = cache.source_dir(SOURCE, create=False)
    if not (root / "l2").is_dir():
        raise FileNotFoundError(f"no Wind/WAVES files under {root}; run `tss fetch {SOURCE}` first")
    if manifest is not None:
        for sub, role in (("l2", "Wind/WAVES RAD1 L2 survey (CDAWeb)"), ("l3df", "Wind/WAVES RAD1 L3 DF (CDAWeb)")):
            for path in sorted((root / sub).glob("*/*.cdf")):
                manifest.add_input(path, role=role)
    rows = collect_rows(root)
    k_anchor = anchored_k_geometry(rows)
    tables = era_tables(rows, k_anchor)
    budgets = {str(f): budget_at(rows, f) for f in HEADLINE_KHZ}
    additive = {e: after_break_additive_fit(rows, e) for e in ("B", "C")}
    s_sp = s_over_sp_by_era(rows)
    sens = sensitivity(root)
    margins = band_edge_margins_db(budgets["332"]) if budgets.get("332") else {}
    n_days = len({r.day for r in rows})

    days_csv = out_dir / "wp12_wind_sky_floor_days.csv"
    with open(days_csv, "w", encoding="utf-8") as fh:
        fh.write("day,era,f_khz,n,p5_sp_v2hz,p5_s_v2hz,median_over_floor,tau_quiet,accepted\n")
        for r in rows:
            fh.write(
                f"{r.day.isoformat()},{era(r.day)},{r.f_khz},{r.n},{r.p5_sp:.4e},{r.p5_s:.4e},"
                f"{r.median_over_floor:.3f},{r.tau_quiet:.4f},{int(r.accepted)}\n"
            )
    floor_csv = out_dir / "wp12_wind_sky_floor.csv"
    with open(floor_csv, "w", encoding="utf-8") as fh:
        fh.write("era,f_khz,n_days,t_lowest_k,t_highest_k,t_scaled_k,t_scaled_p10_k,t_scaled_p90_k,"
                 "cane_k,novaco_brown_k,franklin_k,tau_quiet\n")
        for e in ("A", "B", "C"):
            for f, v in tables[e]["by_khz"].items():
                lowest = v.get("t_k_at_k_high_p10_p50_p90", [float("nan")] * 3)[1]
                highest = v.get("t_k_at_k_low_p10_p50_p90", [float("nan")] * 3)[1]
                sc = v.get("t_k_anchored_p10_p50_p90", [float("nan")] * 3)
                m = v["models_k"]
                tau = v["tau_quiet_median"]
                fh.write(
                    f"{e},{f},{v['n_days']},{lowest:.4e},{highest:.4e},{sc[1]:.4e},{sc[0]:.4e},{sc[2]:.4e},"
                    f"{m['cane']:.4e},{m['novaco_brown']:.4e},{m['franklin']:.4e},{'' if tau is None else format(tau, '.4f')}\n"
                )
    outputs = [days_csv, floor_csv]
    fig = _draw(out_dir, tables, rows, k_anchor)
    if fig is not None:
        outputs.append(fig)

    metrics = {
        "n_days": n_days,
        "k_range_m2": [K_LOW, K_HIGH],
        "era": tables,
        "budget_era_a": budgets,
        "after_break_additive_fit": additive,
        "s_over_sp_floor": s_sp,
        "sensitivity_era_a": sens,
        "margin_db_at_0p33_mhz": margins,
        "bracket_k": list(BRACKET_K),
        "settled": False,
    }
    return StudyResult(outputs=outputs, summary=_summary(tables, budgets, n_days, additive, s_sp, sens, margins), metrics=metrics)
