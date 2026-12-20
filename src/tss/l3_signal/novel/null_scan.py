"""Layer: L3
WP: WP5
Claims: C3
Status: partial (one receive channel, free-space transverse field; smoke trial)
Requirements: SCI-15

Receive-null scan for the along-track tilt of an echo's wave normal (candidate C4).

WHY
---
Route one reads the drift as ``v_s mu_f sin(a) / mu_sat`` plus a random part; the
along-track tilt ``a`` of the reflecting structure is the bias it cannot remove.  Rolling
the spacecraft so that one dipole of the crossed pair looks to nadir in the orbit plane
puts the receive null on the wave normal when the pitch angle ``beta`` equals ``a``.  The
receive voltage is proportional to ``sin(beta - a)`` and the transmit dipole's pattern
toward the echo to ``cos(beta - a)``, so the per-sweep voltage is::

    V_n = g_n sin(beta_n - a) cos(beta_n - a) + w_n

``g_n`` is the echo's complex gain (here the specular fading of ``l2_instrument.fading``
and the oscillator, as the signal-level chain gives them) and ``w_n`` is complex white
noise.  The SNR per sweep is ``|g|^2 / sigma^2``: the SNR the echo would have on a dipole
aligned with its field.  The drift error is ``v_s sigma_a`` (no plasma factor).

This module is the three estimators of the screening script
(``Dissertation/Plans/wp5_screening/null_scan.py``, 24 November 2026) as library code:

``coherent``
    the gain piecewise constant over windows; the gains fitted by least squares in each;
``power``
    ``|V|^2`` fitted with ``P sin^2 cos^2 + N``, incoherent;
``kalman``
    exact maximum likelihood with the gain an AR(1) process of known decorrelation time
    (a scalar complex Kalman filter gives the likelihood of each trial angle).

NOT MODELLED
------------
The plasma's longitudinal field component, the elliptical O and X polarisation, the
boom's dynamics, and an error in the pitch angle other than a constant offset
(``attitude_error``).  They add a known bias and a cross-track term (trade study 2026-11-14).

SOURCES
-------
Screening script above; heritage: ISIS 1 arrival directions from the spin modulation of
its sounder dipole (James 1980) and DE 1 wave-normal directions (Sonwalkar and Inan 1986).
"""

from __future__ import annotations

import math

import numpy as np
from scipy.optimize import minimize_scalar

__all__ = [
    "ESTIMATORS",
    "REPETITION_HZ",
    "dither_angle",
    "estimate",
    "gain_process",
    "shape",
    "voltages",
]

ESTIMATORS = ("coherent", "power", "kalman")
REPETITION_HZ = 45.0


def shape(beta: np.ndarray, alpha: np.ndarray | float) -> np.ndarray:
    """Receive times transmit pattern toward an echo ``alpha`` off the nadir: ``sin(d) cos(d)``, d = beta - alpha."""
    d = np.asarray(beta) - alpha
    return np.sin(d) * np.cos(d)


def dither_angle(t_s: np.ndarray, *, amplitude_rad: float, rate_hz: float, centre_rad: float = 0.0) -> np.ndarray:
    """Pitch dither ``beta(t) = centre + A sin(2 pi f t)``, rad."""
    return centre_rad + amplitude_rad * np.sin(2.0 * math.pi * rate_hz * np.asarray(t_s))


def gain_process(n: int, tau_c_s: float | None, rng: np.random.Generator,
                 rep_hz: float = REPETITION_HZ) -> np.ndarray:
    """A complex gain of unit mean power, for stand-alone tests: constant (random phase) or Rayleigh AR(1)."""
    w = (rng.standard_normal(n) + 1j * rng.standard_normal(n)) / math.sqrt(2.0)
    if tau_c_s is None:
        return np.full(n, np.exp(2j * math.pi * rng.random()))
    rho = math.exp(-1.0 / (rep_hz * tau_c_s))
    x = np.empty(n, dtype=complex)
    x[0] = w[0]
    s = math.sqrt(1.0 - rho * rho)
    for k in range(1, n):
        x[k] = rho * x[k - 1] + s * w[k]
    return x


def voltages(gain: np.ndarray, beta: np.ndarray, alpha_rad: float, snr_db: float,
             rng: np.random.Generator) -> np.ndarray:
    """``V_n = g_n sin(beta_n - alpha) cos(beta_n - alpha) + w_n`` at ``snr_db`` per sweep on an aligned dipole."""
    sigma = 10.0 ** (-snr_db / 20.0)
    noise = sigma * (rng.standard_normal(gain.size) + 1j * rng.standard_normal(gain.size)) / math.sqrt(2.0)
    return gain * shape(beta, alpha_rad) + noise


def _refine(cost, lo: float, hi: float) -> float:
    grid = np.linspace(lo, hi, 61)
    c = [cost(a) for a in grid]
    a0 = grid[int(np.argmin(c))]
    step = grid[1] - grid[0]
    return float(minimize_scalar(cost, bounds=(a0 - step, a0 + step), method="bounded",
                                 options={"xatol": 1e-7}).x)


def _coherent(v: np.ndarray, beta: np.ndarray, window: int, lo: float, hi: float) -> float:
    if v.size < window:
        raise ValueError(f"the coherent window of {window} sweeps is longer than the record of {v.size}")
    nw = max(1, v.size // window)
    vv = v[: nw * window].reshape(nw, window)
    bb = beta[: nw * window].reshape(nw, window)

    def cost(a: float) -> float:
        s = shape(bb, a)
        return -float(np.sum(np.abs(np.sum(s * vv, axis=1)) ** 2 / (np.sum(s * s, axis=1) + 1e-30)))

    return _refine(cost, lo, hi)


def _power(v: np.ndarray, beta: np.ndarray, lo: float, hi: float) -> float:
    p = np.abs(v) ** 2

    def cost(a: float) -> float:
        s2 = shape(beta, a) ** 2
        x = np.vstack([s2, np.ones_like(s2)]).T
        coef = np.linalg.lstsq(x, p, rcond=None)[0]
        return float(np.sum((x @ coef - p) ** 2))

    return _refine(cost, lo, hi)


def _kalman_ll(v: np.ndarray, beta: np.ndarray, alphas: np.ndarray, rho: float, sigma2: float) -> np.ndarray:
    """Log-likelihood of each trial angle, the gain an AR(1) process (scalar complex Kalman filter)."""
    m = np.zeros(alphas.shape, dtype=complex)
    p = np.ones(alphas.shape)
    ll = np.zeros(alphas.shape)
    q = 1.0 - rho * rho
    for k in range(v.size):
        if k:
            m = rho * m
            p = rho * rho * p + q
        s = shape(beta[k], alphas)
        big_s = s * s * p + sigma2
        e = v[k] - s * m
        ll -= np.log(big_s) + (e.real**2 + e.imag**2) / big_s
        kg = p * s / big_s
        m = m + kg * e
        p = (1.0 - kg * s) * p
    return ll


def _kalman(v: np.ndarray, beta: np.ndarray, lo: float, hi: float, tau_c_s: float | None, sigma2: float,
            rep_hz: float) -> float:
    rho = 1.0 if tau_c_s is None else math.exp(-1.0 / (rep_hz * tau_c_s))
    grid = np.linspace(lo, hi, 81)
    centre = grid[int(np.argmax(_kalman_ll(v, beta, grid, rho, sigma2)))]
    step = grid[1] - grid[0]
    fine = centre + np.linspace(-step, step, 41)
    ll = _kalman_ll(v, beta, fine, rho, sigma2)
    i = int(np.clip(np.argmax(ll), 1, fine.size - 2))
    den = ll[i - 1] - 2.0 * ll[i] + ll[i + 1]
    off = float(np.clip(0.5 * (ll[i - 1] - ll[i + 1]) / (den if den != 0 else -1.0), -1.0, 1.0)) if den < 0 else 0.0
    return float(fine[i] + off * (fine[1] - fine[0]))


def estimate(v: np.ndarray, beta: np.ndarray, *, snr_db: float, tau_c_s: float | None, lo_rad: float,
             hi_rad: float, estimators: tuple[str, ...] = ESTIMATORS,
             rep_hz: float = REPETITION_HZ) -> dict[str, float]:
    """The tilt each estimator reads from the voltages ``v`` at pitch angles ``beta``, rad.

    ``tau_c_s`` is the decorrelation time the estimator is told (``None``: no fading), ``snr_db`` the noise it is
    told, ``beta`` the pitch it believes (an attitude error is the difference from the true pitch).
    """
    out: dict[str, float] = {}
    sigma2 = 10.0 ** (-snr_db / 10.0)
    window = v.size if tau_c_s is None else max(3, int(round(0.5 * tau_c_s * rep_hz)))
    for name in estimators:
        if name == "coherent":
            out[name] = _coherent(v, beta, window, lo_rad, hi_rad)
        elif name == "power":
            out[name] = _power(v, beta, lo_rad, hi_rad)
        elif name == "kalman":
            out[name] = _kalman(v, beta, lo_rad, hi_rad, tau_c_s, sigma2, rep_hz)
        else:
            raise ValueError(f"unknown estimator {name!r}")
    return out
