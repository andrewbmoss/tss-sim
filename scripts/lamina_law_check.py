"""WP6: the lamina laws of Jackson (1967) against the default law, with the field and with range noise.

    python scripts/lamina_law_check.py exact
    python scripts/lamina_law_check.py noise [--draws 30] [--workers 3]

Both modes build the exact O group range of a known profile (an exponential topside or an alpha-Chapman
layer) under a field that falls as the inverse cube of the radius, invert it with each lamina law of
``tss.l4_retrieval.lamination.LaminationRetrieval`` (``linear_f`` default, ``log``, ``jackson``) and print
the height error at the retrieved levels against the known profile.

* ``exact``: no noise, the true starting frequency, two steps (0.6 % and 5 %), two field angles.
* ``noise``: steps of 0.6 %, range noise of 100 to 3000 m (one sigma, white), a starting frequency up to one
  step below the truth (one-signed, like the tracker's floor) and the trace thinned to a minimum ratio of
  1.0, 1.02 and 1.05 between kept samples.  Prints the median over the draws of the rms height error.

Exploratory.  The profiles are synthetic and smooth, the field is a dipole-like fall-off at a fixed angle,
and no tracker is in the loop.  Nothing here is a dissertation result.  The reasons and numbers are in
``docs/error-budget.md`` (last section).
"""

from __future__ import annotations

import argparse
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from typing import Any

import numpy as np

LAWS = ("linear_f", "log", "jackson")
RADIUS_EARTH_M = 6.371e6
FIELD_AT_SPACECRAFT_HZ = 0.7e6
"""Electron gyrofrequency at the spacecraft (Hz), about 25 microtesla."""


def make_field(theta_deg: float, hs_m: float) -> Callable[[Any], tuple[np.ndarray, np.ndarray]]:
    """Gyrofrequency (Hz) and field angle (rad) by altitude: inverse cube of the radius, fixed angle."""
    theta = np.radians(theta_deg)

    def field(alt_m: Any) -> tuple[np.ndarray, np.ndarray]:
        alt = np.asarray(alt_m, dtype=float)
        ratio = (RADIUS_EARTH_M + hs_m) / (RADIUS_EARTH_M + alt)
        return FIELD_AT_SPACECRAFT_HZ * ratio**3, np.full(alt.shape, theta)

    return field


def exact_ranges(h_of_f: Callable, dh_dfn: Callable, f0_hz: float, grid_hz: np.ndarray,
                 field: Callable) -> np.ndarray:
    """O group range (m) at each sounding frequency from the profile, by 400-node quadrature in phi."""
    from tss.l1_propagation.magnetoionic import group_index

    nodes, weights = np.polynomial.legendre.leggauss(400)
    out = []
    for fk in grid_hz:
        p0, p1 = np.arcsin(f0_hz / fk), np.pi / 2
        phi = 0.5 * (p1 + p0) + 0.5 * (p1 - p0) * nodes
        fn = fk * np.sin(phi)
        fh, theta = field(h_of_f(fn))
        mu = group_index(np.sin(phi) ** 2, fh / fk, theta, "O")
        out.append(np.sum(mu * np.cos(phi) * dh_dfn(fn) * fk * weights) * 0.5 * (p1 - p0))
    return np.asarray(out)


def exponential(scale_m: float, f0_hz: float, hs_m: float) -> tuple[Callable, Callable]:
    """Height of a plasma frequency and its derivative for an exponential density, scale height scale_m."""
    return (lambda f: hs_m - 2 * scale_m * np.log(f / f0_hz)), (lambda f: 2 * scale_m / f)


def chapman(scale_m: float, hm_m: float, fo_hz: float) -> tuple[Callable, Callable, np.ndarray, np.ndarray]:
    """Alpha-Chapman topside: height of a plasma frequency, its derivative, and the tabulated curve."""
    hh = np.linspace(hm_m, hm_m + 25 * scale_m, 400001)
    z = (hh - hm_m) / scale_m
    fn = fo_hz * np.exp(0.25 * (1 - z - np.exp(-z)))

    def h_of_f(f: Any) -> np.ndarray:
        return np.interp(f, fn[::-1], hh[::-1])

    def dh(f: Any) -> np.ndarray:
        eps = 1e-5 * np.asarray(f)
        return (h_of_f(f - eps) - h_of_f(f + eps)) / (2 * eps)

    return h_of_f, dh, fn, hh


def height_errors(R: np.ndarray, grid_hz: np.ndarray, f0_hz: float, hs_m: float, field: Callable,
                  truth: Callable, law: str) -> np.ndarray:
    """Height error (m) at each level for one law; raises ValueError where the solver refuses."""
    from tss.l1_propagation import lamination as lam

    if law == "linear_f":
        t = lam.lamina_thicknesses_magnetoionic_m(R, grid_hz, f0_hz, hs_m, field)
    else:
        t = lam.lamina_thicknesses_magnetoionic_law_m(R, grid_hz, f0_hz, hs_m, field, law)[0]
    return hs_m - np.cumsum(t) - truth(grid_hz)


def fmt(e: np.ndarray) -> str:
    return (f"first {e[0] / 1e3:+7.2f}  median {np.median(e) / 1e3:+7.2f}  "
            f"rms {np.sqrt(np.mean(e**2)) / 1e3:6.2f}  max {np.max(np.abs(e)) / 1e3:6.2f} km")


def case_of(label: str, step: float) -> dict[str, Any]:
    """Profile, starting frequency, grid and spacecraft altitude for ``exp_<ratio>`` or ``chap_<ratio>``."""
    ratio = float(label.split("_")[1])
    if label.startswith("exp"):
        hs, f0 = 1400e3, 1.0e6
        h_of_f, dh = exponential(500e3, f0, hs)
        grid = ratio * f0 * (1 + step) ** np.arange(0, 100)
    else:
        hs = 900e3
        h_of_f, dh, fn, hh = chapman(80e3, 300e3, 8e6)
        f0 = float(np.interp(hs, hh, fn))
        grid = ratio * f0 * (1 + step) ** np.arange(0, 400)
        grid = grid[grid < 7.9e6]
    return {"h_of_f": h_of_f, "dh": dh, "f0": f0, "grid": grid, "hs": hs}


def run_exact() -> None:
    for theta in (20.0, 60.0):
        print(f"##### field angle from vertical {theta} deg")
        for step in (0.006, 0.05):
            print(f"--- step {step * 100:.1f} % ---")
            for label in ("exp_1.2", "exp_2.0", "chap_1.02", "chap_1.2", "chap_1.6"):
                c = case_of(label, step)
                field = make_field(theta, c["hs"])
                R = exact_ranges(c["h_of_f"], c["dh"], c["f0"], c["grid"], field)
                row = {law: height_errors(R, c["grid"], c["f0"], c["hs"], field, c["h_of_f"], law) for law in LAWS}
                print(f"{label:10s} " + " | ".join(f"{k}: {fmt(v)}" for k, v in row.items()))


def noise_job(args: tuple[str, float, float, int, int]) -> tuple[str, float, float, int, dict, dict]:
    label, sigma_m, thin_ratio, draws, seed = args
    step = 0.006
    c = case_of(label, step)
    grid = c["grid"]
    field = make_field(30.0, c["hs"])
    R = exact_ranges(c["h_of_f"], c["dh"], c["f0"], grid, field)
    if thin_ratio > 1.0:
        keep = [0]
        for i in range(1, grid.size):
            if grid[i] / grid[keep[-1]] >= thin_ratio:
                keep.append(i)
        grid, R = grid[keep], R[keep]
    rng = np.random.default_rng(seed)
    rms: dict[str, list[float]] = {law: [] for law in LAWS}
    bad = dict.fromkeys(LAWS, 0)
    for _ in range(draws):
        noisy = R + rng.normal(0.0, sigma_m, R.size)
        f0 = c["f0"] * (1 - step * rng.uniform(0.0, 1.0))
        for law in LAWS:
            try:
                e = height_errors(noisy, grid, f0, c["hs"], field, c["h_of_f"], law)
                rms[law].append(float(np.sqrt(np.mean(e**2))))
            except ValueError:
                bad[law] += 1
    return label, sigma_m, thin_ratio, grid.size, {k: float(np.median(v)) if v else float("nan") for k, v in rms.items()}, bad


def run_noise(draws: int, workers: int) -> None:
    jobs = [(label, sigma, thin, draws, 1000 * i + j)
            for i, label in enumerate(("chap_1.02", "chap_1.2", "exp_1.2", "exp_2.0"))
            for j, (sigma, thin) in enumerate((s, t) for s in (100.0, 300.0, 1000.0, 3000.0) for t in (1.0, 1.02, 1.05))]
    with ProcessPoolExecutor(max_workers=workers) as pool:
        for label, sigma, thin, n, med, bad in pool.map(noise_job, jobs):
            cells = "  ".join(f"{k} {v / 1e3:6.2f} km (refused {bad[k]})" for k, v in med.items())
            print(f"{label:10s} sigma {sigma:5.0f} m  thin {thin:4.2f}  n {n:3d}: {cells}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mode", choices=("exact", "noise"))
    parser.add_argument("--draws", type=int, default=30)
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    if args.mode == "exact":
        run_exact()
    else:
        run_noise(args.draws, args.workers)


if __name__ == "__main__":
    main()
