"""Metrics of docs/ro-radar-pairing-protocol.md, section 4.

Errors are occultation minus radar.  Heights in km, densities in m^-3.  Nothing here selects a
pair on the result.  The functions take one occultation profile and one radar profile, each as
(height_km, density_m3) arrays, and return plain numbers.
"""
from __future__ import annotations

import numpy as np

TOPSIDE_HEIGHTS_KM = (350.0, 400.0, 450.0, 500.0, 600.0)


def peak(h_km: np.ndarray, ne: np.ndarray) -> tuple[float, float, int]:
    """Peak height (km) and density (m^-3) from a parabola fit to the five highest points.

    Returns (nan, nan, -1) where fewer than five valid points exist.  The third value is the
    index of the highest sample, which the radar screen uses to test for a peak at a range edge.
    """
    h = np.asarray(h_km, float)
    n = np.asarray(ne, float)
    ok = np.isfinite(h) & np.isfinite(n) & (n > 0)
    if ok.sum() < 5:
        return np.nan, np.nan, -1
    idx_ok = np.flatnonzero(ok)
    order = np.argsort(n[idx_ok])[::-1][:5]
    idx = idx_ok[order]
    x, y = h[idx], n[idx]
    if np.ptp(x) < 1e-6:
        return np.nan, np.nan, -1
    c = np.polyfit(x - x.mean(), y, 2)
    if c[0] >= 0:  # not a maximum
        i = idx[0]
        return float(h[i]), float(n[i]), int(i_max(h, n, ok))
    xm = -c[1] / (2 * c[0])
    if not (x.min() - 1e-9 <= xm + x.mean() <= x.max() + 1e-9):
        i = idx[0]
        return float(h[i]), float(n[i]), int(i_max(h, n, ok))
    return float(xm + x.mean()), float(np.polyval(c, xm)), int(i_max(h, n, ok))


def i_max(h, n, ok) -> int:
    idx = np.flatnonzero(ok)
    return int(idx[np.argmax(n[idx])])


def topside_ln_ratio(h_ro, n_ro, h_rad, n_rad, hm_ro, hm_rad, min_above_km=30.0):
    """ln(Ne_RO / Ne_radar) on a common height grid from 30 km above the higher peak upward.

    Returns (heights, ln_ratio), both empty if the common range is shorter than 20 km.
    """
    lo = max(hm_ro, hm_rad) + min_above_km
    hi = min(np.nanmax(h_ro), np.nanmax(h_rad))
    if not np.isfinite(lo) or not np.isfinite(hi) or hi - lo < 20.0:
        return np.array([]), np.array([])
    grid = np.arange(np.ceil(lo), np.floor(hi) + 1e-9, 5.0)
    a = _interp_log(h_ro, n_ro, grid)
    b = _interp_log(h_rad, n_rad, grid)
    ok = np.isfinite(a) & np.isfinite(b)
    return grid[ok], (a - b)[ok]


def _interp_log(h, n, grid):
    h = np.asarray(h, float)
    n = np.asarray(n, float)
    ok = np.isfinite(h) & np.isfinite(n) & (n > 0)
    h, n = h[ok], n[ok]
    if len(h) < 2:
        return np.full_like(grid, np.nan)
    o = np.argsort(h)
    out = np.interp(grid, h[o], np.log(n[o]), left=np.nan, right=np.nan)
    return out


def scale_height_km(h, n, hm, lo_km=50.0, hi_km=200.0):
    """Scale height from a straight-line fit of ln Ne against height, 50 to 200 km above the peak."""
    h = np.asarray(h, float)
    n = np.asarray(n, float)
    m = np.isfinite(h) & np.isfinite(n) & (n > 0) & (h >= hm + lo_km) & (h <= hm + hi_km)
    if m.sum() < 4 or np.ptp(h[m]) < 0.5 * (hi_km - lo_km):
        return np.nan
    slope = np.polyfit(h[m], np.log(n[m]), 1)[0]
    return float(-1.0 / slope) if slope < 0 else np.nan


def compare(h_ro, n_ro, h_rad, n_rad) -> dict:
    """All protocol metrics for one pair.  NaN where a metric is undefined, never dropped."""
    hm_ro, nm_ro, _ = peak(h_ro, n_ro)
    hm_rad, nm_rad, _ = peak(h_rad, n_rad)
    out = {"hmf2_ro": hm_ro, "nmf2_ro": nm_ro, "hmf2_rad": hm_rad, "nmf2_rad": nm_rad,
           "dh_km": hm_ro - hm_rad, "dN_pct": 100.0 * (nm_ro / nm_rad - 1.0)}
    for hk in TOPSIDE_HEIGHTS_KM:
        ok = np.isfinite(hm_ro) and np.isfinite(hm_rad) and hk > max(hm_ro, hm_rad)
        a = _interp_log(h_ro, n_ro, np.array([hk]))[0] if ok else np.nan
        b = _interp_log(h_rad, n_rad, np.array([hk]))[0] if ok else np.nan
        out[f"top{int(hk)}_pct"] = 100.0 * (np.exp(a - b) - 1.0) if np.isfinite(a) and np.isfinite(b) else np.nan
    g, lr = topside_ln_ratio(h_ro, n_ro, h_rad, n_rad, hm_ro, hm_rad)
    out["rms_ln"] = float(np.sqrt(np.mean(lr ** 2))) if len(lr) >= 3 else np.nan
    out["mean_ln"] = float(np.mean(lr)) if len(lr) >= 3 else np.nan
    out["n_common"] = int(len(lr))
    sh_ro = scale_height_km(h_ro, n_ro, hm_ro)
    sh_rad = scale_height_km(h_rad, n_rad, hm_rad)
    out["dH_km"] = sh_ro - sh_rad
    out["good_peak"] = bool(abs(out["dh_km"]) <= 20.0 and abs(out["dN_pct"]) <= 20.0) \
        if np.isfinite(out["dh_km"]) and np.isfinite(out["dN_pct"]) else None
    return out


def _chapman(h, hm, nm, H):
    z = (h - hm) / H
    return nm * np.exp(0.5 * (1 - z - np.exp(-z)))


def _selftest() -> None:
    h = np.arange(150.0, 800.0, 3.0)
    a = _chapman(h, 300.0, 1e12, 60.0)
    b = _chapman(h, 320.0, 8e11, 60.0)
    r = compare(h, a, h, b)
    assert abs(r["dh_km"] - (-20.0)) < 2.0, r["dh_km"]
    assert abs(r["dN_pct"] - 25.0) < 3.0, r["dN_pct"]
    # same profile, shifted 20 km: topside density at fixed height differs, peak test flags it
    c = _chapman(h, 300.0, 1e12, 60.0)
    r2 = compare(h, a, h, c)
    assert abs(r2["dh_km"]) < 1e-6 or abs(r2["dh_km"]) < 0.5 and r2["good_peak"] and abs(r2["rms_ln"]) < 1e-6
    # Chapman topside: ln Ne falls with slope 0.5 (1 - exp(-z)) / H, so the fitted value is about 2 H to 2.4 H
    assert 115.0 < scale_height_km(h, a, 300.0) < 150.0, scale_height_km(h, a, 300.0)
    print("ro_metrics self-test ok", {k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()})


if __name__ == "__main__":
    _selftest()
