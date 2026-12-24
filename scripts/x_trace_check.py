"""WP6: the X trace in the layered retrieval, against a known profile.

    python scripts/x_trace_check.py exact
    python scripts/x_trace_check.py scenes [--draws 20] [--workers 3] [--out results/x_trace_scenes]

Both modes build the exact group range of a known topside profile, for the O and the X wave, by direct
integration (independent of the lamination), and invert it with :mod:`tss.l1_propagation.lamination_ox`.

* ``exact``: no noise and the true starting frequency, one profile.  O alone, X alone and both, at two steps
  of the frequency grid: the height error of the retrieved levels and the highest level reached.
* ``scenes``: a grid of profiles (foF2, hmF2, topside scale height), a range noise, an O trace that stops at
  a fraction of foF2 (0.53 is the median of TOPIST's O trace on 28 radar-coincident ISIS-2 ionograms) and an X
  trace that runs on to a larger one (0.94 is TOPIST's median), and, for the label tests, a share of the
  columns with the O and X ranges swapped (the tracker's jump) or the whole pass swapped.  For each case it
  prints the median over the draws of the rms height error on the levels both inversions reach, the height
  error at the highest level, and the hmF2 error of the peak fit (:func:`tss.l4_retrieval.peak.complete_to_peak`)
  given the true foF2.

Exploratory.  The profiles are synthetic (an alpha-Chapman layer whose scale height grows with height), the
field falls as the inverse cube of the radius at a fixed angle, the reach fractions are borrowed from the
TOPIST samples and no tracker is in the loop.  Nothing here is a dissertation result; the numbers are in
``docs/error-budget.md`` (last section).
"""

from __future__ import annotations

import argparse
import itertools
import math
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from typing import Any

import numpy as np

RADIUS_EARTH_M = 6.371e6
HS_M = 1.4e6
"""Spacecraft altitude: ISIS-2 (1400 km)."""
FIELD_AT_SPACECRAFT_HZ = 0.7e6
THETA_DEG = 30.0
GROWTH = 0.15
"""Scale height gain per metre of height above the peak (dimensionless)."""


def make_field(theta_deg: float = THETA_DEG, hs_m: float = HS_M) -> Callable[[Any], tuple[np.ndarray, np.ndarray]]:
    theta = np.radians(theta_deg)

    def field(alt_m: Any) -> tuple[np.ndarray, np.ndarray]:
        h = np.atleast_1d(np.asarray(alt_m, dtype=float))
        f_h = FIELD_AT_SPACECRAFT_HZ * ((RADIUS_EARTH_M + hs_m) / (RADIUS_EARTH_M + h)) ** 3
        return f_h, np.full_like(h, theta)

    return field


@dataclass
class Scene:
    """A topside profile, its field, and the exact group range of both modes."""

    fo_hz: float
    hm_m: float
    h0_m: float
    field: Callable[[Any], tuple[np.ndarray, np.ndarray]]
    hs_m: float = HS_M

    def __post_init__(self) -> None:
        self.h_grid = np.linspace(self.hm_m, self.hs_m, 60001)
        self.fn_grid = self.fn(self.h_grid)
        self.f_h_grid = self.field(self.h_grid)[0]

    def fn(self, h_m: np.ndarray) -> np.ndarray:
        """Plasma frequency by height above the peak: an alpha-Chapman layer whose scale height is ``h0 (1 + GROWTH (h - hm)/h0)``."""
        d = np.maximum(np.asarray(h_m, dtype=float) - self.hm_m, 0.0)
        z = np.log1p(GROWTH * d / self.h0_m) / GROWTH
        return self.fo_hz * np.exp(0.25 * (1.0 - z - np.exp(-z)))

    def height_of_level(self, level_hz: np.ndarray) -> np.ndarray:
        return np.interp(level_hz, self.fn_grid[::-1], self.h_grid[::-1])

    def level_of(self, f_hz: np.ndarray, mode: str) -> np.ndarray:
        if mode == "O":
            return np.asarray(f_hz, dtype=float)
        h = self.reflect_height_x(f_hz)
        return self.fn(h)

    def reflect_height_x(self, f_hz: np.ndarray) -> np.ndarray:
        f = np.atleast_1d(np.asarray(f_hz, dtype=float))
        g = self.fn_grid[None, :] ** 2 - f[:, None] * (f[:, None] - self.f_h_grid[None, :])
        # g is positive below the reflection height and negative above it
        idx = np.argmax(g < 0.0, axis=1)
        idx = np.maximum(idx, 1)
        g0, g1 = g[np.arange(f.size), idx - 1], g[np.arange(f.size), idx]
        w = np.where(g0 != g1, g0 / (g0 - g1), 0.0)
        h = self.h_grid[idx - 1] + w * (self.h_grid[idx] - self.h_grid[idx - 1])
        return np.where(np.any(g < 0.0, axis=1), h, np.nan)

    def group_range_m(self, f_hz: np.ndarray, mode: str, n: int = 300) -> np.ndarray:
        from tss.l1_propagation.magnetoionic import group_index

        f = np.atleast_1d(np.asarray(f_hz, dtype=float))
        xg, wg = np.polynomial.legendre.leggauss(n)
        hr = self.height_of_level(f) if mode == "O" else self.reflect_height_x(f)
        out = np.full(f.shape, np.nan)
        for i, fi in enumerate(f):
            if not np.isfinite(hr[i]):
                continue
            smax = math.sqrt(max(self.hs_m - hr[i], 0.0))
            s = 0.5 * smax * (xg + 1.0)
            h = hr[i] + s**2
            f_h, th = self.field(h)
            mu = group_index((self.fn(h) / fi) ** 2, f_h / fi, th, mode)
            out[i] = 0.5 * smax * float(np.sum(wg * np.where(np.isfinite(mu), mu, 0.0) * 2.0 * s))
        return out


def frequency_grid(f_first_hz: float, f_last_hz: float, step: float) -> np.ndarray:
    n = int(math.ceil(math.log(f_last_hz / f_first_hz) / math.log1p(step))) + 1
    return f_first_hz * (1.0 + step) ** np.arange(n)


def exact_ranges(scene: Scene, *, step: float, top_frac: float = 0.95) -> dict[str, Any]:
    """The noise-free group range of both modes on a common frequency grid that serves every reach up to ``top_frac`` foF2."""
    from tss.l1_propagation.lamination_ox import x_frequency_hz

    f0 = float(scene.fn(np.array([scene.hs_m]))[0])
    f_h_sc = float(scene.field(np.array([scene.hs_m]))[0][0])
    f_h_peak = float(scene.field(np.array([scene.hm_m]))[0][0])
    f_top = max(float(x_frequency_hz(top_frac * scene.fo_hz, f_h_peak)), top_frac * scene.fo_hz)
    freq = frequency_grid(1.04 * f0, 1.02 * f_top, step)
    r_x = scene.group_range_m(freq, "X")
    r_x = np.where(freq > float(x_frequency_hz(f0, f_h_sc)), r_x, np.nan)
    return {"freq_hz": freq, "o_m": scene.group_range_m(freq, "O"), "x_m": r_x, "level_x_hz": scene.level_of(freq, "X"),
            "f0_hz": f0}


def samples(scene: Scene, base: dict[str, Any], *, reach_o: float, reach_x: float, noise_m: float, rng: np.random.Generator,
            swap_share: float = 0.0, swap_all: bool = False) -> dict[str, Any]:
    """The O and X samples of one ionogram, with the labelled columns, from the exact ranges ``base``.

    O is traced up to a plasma frequency of ``reach_o`` foF2 and X up to ``reach_x`` foF2.  ``swap_share`` of the columns
    that have both have their two ranges exchanged (the tracker's jump from one trace to the other), ``swap_all`` exchanges
    the two traces of the whole pass.
    """
    freq = base["freq_hz"]
    r_o = np.where(freq <= reach_o * scene.fo_hz, base["o_m"], np.nan)
    r_x = np.where(base["level_x_hz"] <= reach_x * scene.fo_hz, base["x_m"], np.nan)
    if noise_m > 0.0:
        r_o = r_o + rng.normal(0.0, noise_m, r_o.shape)
        r_x = r_x + rng.normal(0.0, noise_m, r_x.shape)
    lab_o, lab_x = r_o.copy(), r_x.copy()
    both = np.flatnonzero(np.isfinite(r_o) & np.isfinite(r_x))
    if swap_all:
        lab_o, lab_x = r_x.copy(), r_o.copy()
    elif swap_share > 0.0 and both.size:
        pick = rng.choice(both, size=int(round(swap_share * both.size)), replace=False)
        lab_o[pick], lab_x[pick] = r_x[pick], r_o[pick]
    return {"freq_hz": freq, "o_m": lab_o, "x_m": lab_x, "f0_hz": base["f0_hz"]}


def invert(scene: Scene, s: dict[str, Any], *, use_x: bool) -> Any:
    from tss.l1_propagation.lamination_ox import lamina_thicknesses_ox_m

    fo = np.isfinite(s["o_m"])
    fx = np.isfinite(s["x_m"]) & use_x
    f_all = np.concatenate((s["freq_hz"][fo], s["freq_hz"][fx]))
    r_all = np.concatenate((s["o_m"][fo], s["x_m"][fx]))
    is_x = np.concatenate((np.zeros(int(fo.sum()), dtype=bool), np.ones(int(fx.sum()), dtype=bool)))
    return lamina_thicknesses_ox_m(f_all, r_all, is_x, s["f0_hz"], scene.hs_m, scene.field)


def level_errors_m(scene: Scene, lam: Any) -> tuple[np.ndarray, np.ndarray]:
    """Retrieved height less the true height of each retrieved level, and the levels (Hz)."""
    h = scene.hs_m - lam.depth_m
    return h - scene.height_of_level(lam.level_hz), lam.level_hz


def hmf2_error_m(scene: Scene, lam: Any, *, with_fo: bool) -> float:
    """hmF2 error of the peak fit on the retrieved profile, with the true foF2 as the prior (or none)."""
    from tss.constants import density_from_plasma_frequency
    from tss.interfaces import DensityProfile, Ionogram
    from tss.l4_retrieval.peak import complete_to_peak

    if lam.n < 9:
        return float("nan")
    alt = scene.hs_m - lam.depth_m
    ne = density_from_plasma_frequency(lam.level_hz)
    order = np.argsort(alt)
    prof = DensityProfile(alt_m=alt[order], ne=ne[order], flags={"spacecraft_alt_m": scene.hs_m})
    flags: dict[str, Any] = {"tracker": {"cusp": {"fo_hz": scene.fo_hz, "rms_m": 1.0e3}}} if with_fo else {}
    iono = Ionogram(freq_hz=np.array([1.0e6, 2.0e6]), virtual_range_m=np.zeros((2, 1)), snr_db=np.zeros((2, 1)),
                    modes=("O",), flags=flags)
    try:
        _, est = complete_to_peak(prof, iono)
    except Exception:  # a fit that fails is a NaN, counted by the caller
        return float("nan")
    hm = getattr(est, "hmf2_m", float("nan"))
    return float(hm - scene.hm_m) if hm is not None and np.isfinite(hm) else float("nan")


def exact() -> None:
    field = make_field()
    scene = Scene(fo_hz=7.0e6, hm_m=300.0e3, h0_m=45.0e3, field=field)
    rng = np.random.default_rng(0)
    print("exact ranges, true starting frequency, foF2 7.0 MHz, hmF2 300 km")
    print(f"{'step':>6} {'traces':>8} {'n':>4} {'top/foF2':>9} {'rms km':>8} {'max km':>8} {'hmF2 err km':>12}")
    for step in (0.02, 0.05):
        for label, use_o, use_x in (("O", True, False), ("X", False, True), ("O+X", True, True)):
            s = samples(scene, exact_ranges(scene, step=step), reach_o=0.95, reach_x=0.95, noise_m=0.0, rng=rng)
            if not use_o:
                s["o_m"] = np.full_like(s["o_m"], np.nan)
            lam = invert(scene, s, use_x=use_x)
            err, lv = level_errors_m(scene, lam)
            print(f"{step:6.2f} {label:>8} {lam.n:4d} {lv.max() / scene.fo_hz:9.3f} {np.sqrt(np.mean(err**2)) / 1e3:8.2f} "
                  f"{np.max(np.abs(err)) / 1e3:8.2f} {hmf2_error_m(scene, lam, with_fo=True) / 1e3:12.1f}")


CASES = [
    # name, use_x, reach_o, reach_x, swap_share, swap_all
    ("O only, O stops at 0.53", False, 0.53, 0.94, 0.0, False),
    ("O only, O reaches 0.94", False, 0.94, 0.94, 0.0, False),
    ("O+X, O 0.53, X 0.94", True, 0.53, 0.94, 0.0, False),
    ("O+X, 5% of columns swapped", True, 0.53, 0.94, 0.05, False),
    ("O+X, 20% of columns swapped", True, 0.53, 0.94, 0.20, False),
    ("O+X, pass swapped", True, 0.53, 0.94, 0.0, True),
    ("O only, 20% of columns swapped", False, 0.53, 0.94, 0.20, False),
]


_BASE: dict[tuple[float, float, float, float], dict[str, Any]] = {}


def one_draw(args: tuple[float, float, float, float, float, int, int]) -> list[dict[str, float]]:
    fo, hm, h0, noise_m, step, seed, _ = args
    scene = Scene(fo_hz=fo, hm_m=hm, h0_m=h0, field=make_field())
    base = _BASE.get((fo, hm, h0, step)) or _BASE.setdefault((fo, hm, h0, step), exact_ranges(scene, step=step))
    out = []
    for name, use_x, reach_o, reach_x, p, whole in CASES:
        rng = np.random.default_rng(seed)
        s = samples(scene, base, reach_o=reach_o, reach_x=reach_x, noise_m=noise_m, rng=rng, swap_share=p, swap_all=whole)
        try:
            lam = invert(scene, s, use_x=use_x)
        except ValueError:
            out.append({"case": name, "ok": 0.0})
            continue
        err, lv = level_errors_m(scene, lam)
        common = lv <= 0.5 * fo
        out.append({
            "case": name, "ok": 1.0, "n": float(lam.n), "top_frac": float(lv.max() / fo),
            "rms_low_m": float(np.sqrt(np.mean(err[common] ** 2))) if common.any() else float("nan"),
            "err_top_m": float(err[np.argmax(lv)]),
            "nonpos": float(np.count_nonzero(lam.thickness_m <= 0.0)),
            "skipped": float(sum(len(v) for v in lam.skipped.values())),
            "hm_err_fo_m": hmf2_error_m(scene, lam, with_fo=True),
            "hm_err_nofo_m": hmf2_error_m(scene, lam, with_fo=False),
        })
    return out


def scenes(draws: int, workers: int, out: str | None, noise_m: float, step: float) -> None:
    grid = list(itertools.product((4.0e6, 7.0e6, 10.0e6), (250.0e3, 320.0e3, 400.0e3), (35.0e3, 55.0e3)))
    jobs = [(fo, hm, h0, noise_m, step, 1000 * k + d, d) for k, (fo, hm, h0) in enumerate(grid) for d in range(draws)]
    if workers > 1:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(one_draw, jobs, chunksize=4))
    else:
        results = [one_draw(j) for j in jobs]
    rows = [r for res in results for r in res]
    print(f"{len(jobs)} scenes ({len(grid)} profiles x {draws} draws), range noise {noise_m / 1e3:.1f} km, grid step {100 * step:.1f} %")
    print(f"{'case':36} {'n':>5} {'top/foF2':>8} {'rms<0.5fo km':>12} {'top err km':>10} {'hmF2 err km (median, p90 abs) true foF2':>40} {'no foF2':>9} {'nonpos':>6} {'skip':>5}")
    table = []
    for name, *_ in CASES:
        sel = [r for r in rows if r["case"] == name and r["ok"] > 0]
        if not sel:
            print(f"{name:36} (no inversion)")
            continue

        def med(k: str, sel: list[dict[str, float]] = sel) -> float:
            return float(np.nanmedian([r[k] for r in sel]))

        hm = np.array([r["hm_err_fo_m"] for r in sel])
        hm_n = np.array([r["hm_err_nofo_m"] for r in sel])
        p90 = float(np.nanpercentile(np.abs(hm), 90)) if np.isfinite(hm).any() else float("nan")
        print(f"{name:36} {med('n'):5.0f} {med('top_frac'):8.2f} {med('rms_low_m') / 1e3:12.2f} {med('err_top_m') / 1e3:10.2f} "
              f"{np.nanmedian(hm) / 1e3:20.1f} {p90 / 1e3:9.1f} {np.nanmedian(hm_n) / 1e3:9.1f} {med('nonpos'):6.1f} {med('skipped'):5.1f}")
        table.append((name, med("n"), med("top_frac"), med("rms_low_m"), med("err_top_m"), float(np.nanmedian(hm)), p90,
                      float(np.nanmedian(hm_n)), med("nonpos"), med("skipped")))
    if out:
        import csv
        import pathlib

        path = pathlib.Path(out)
        path.mkdir(parents=True, exist_ok=True)
        with open(path / "x_trace_scenes.csv", "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["case", "n", "top_frac", "rms_low_m", "err_top_m", "hmf2_err_median_m", "hmf2_err_p90abs_m",
                        "hmf2_err_nofo_median_m", "nonpositive", "skipped"])
            w.writerows(table)
        print(f"wrote {path / 'x_trace_scenes.csv'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    sub.add_parser("exact")
    sc = sub.add_parser("scenes")
    sc.add_argument("--draws", type=int, default=20)
    sc.add_argument("--workers", type=int, default=1)
    sc.add_argument("--noise-m", type=float, default=500.0)
    sc.add_argument("--step", type=float, default=0.03)
    sc.add_argument("--out", default=None)
    a = ap.parse_args()
    if a.mode == "exact":
        exact()
    else:
        scenes(a.draws, a.workers, a.out, a.noise_m, a.step)


if __name__ == "__main__":
    main()
