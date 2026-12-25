"""Layer: studies
WP: WP2
Claims: C2
Status: implemented
Requirements: SCI-07, SCI-09

WP2 Phase 1, the 3-D follow-up to WP6 Phase 4: why the analytic lateral offset of a vertical sounding and PHaRLAP's
disagree on the 3-D IRI grid, and whether the disagreement is the toolkit or the physics.

THE QUESTION
------------
``wp6_p4_lateral`` traced vertical soundings from 500 km through IRI-2020 and IGRF-2020 with PHaRLAP ``raytrace_3d``
and compared the reflection point with the analytic offset (:func:`tss.l1_propagation.magnetoionic.lateral_offset_vector_m`,
Budden 1961, section 13.13).  Through a horizontally uniform ionosphere the two agree within 10 % in 6 of 6
case-and-mode rows.  Through the 3-D IRI grid they agree in 0 of 6.  The analytic offset has no horizontal gradient in
it by design.  This study asks what the difference is made of.

THE TESTS
---------
``scripts/matlab/wp2_p1_iri3d_followup.m`` repeats the set-up of that spot check (the same three latitudes, four sounding
levels, O and X, the same launch and starting wave normal) under ten variants.  This study reads its files.

* **Same trace.**  The ``iri_tol`` and ``hom_tol`` variants must reproduce the pinned ``wp6_p4_lateral`` rays.
* **The toolkit.**  The ray tracer at ``tol = 1e-10`` with steps of 0.001 to 1 km (``iri_tight``, ``hom_tight``) against
  the toolkit's own suggestion of ``1e-8`` with 0.01 to 5 km, and the IRI grid at half the horizontal node spacing
  (``iri_fine``).  If the difference were numerical, these would move it.
* **One gradient is enough.**  ``replay`` puts the uniform profile times ``exp(G_lat(h) y + G_lon(h) x)``, with IRI's
  logarithmic gradient of electron density up the column at the origin, in place of the grid.  ``replay_half`` and
  ``replay_double`` scale that gradient by 0.5 and 2.  If the shift is the first-order effect of the gradient at the
  origin, the replay reproduces the grid's shift and the scaled replays scale it.
* **An independent estimate.**  :func:`first_order_shift_m` integrates the field-free ray equation to first order in
  the gradient, ``mu y' = integral of (d mu / d y) dz``, down the origin's profile to the cutoff.  It uses nothing of the
  ray tracer.  It is compared with PHaRLAP's field-free shift (``nofield_iri`` less ``nofield_hom``).
* **Size.**  The shift against the analytic offset, IRI's logarithmic gradient and the tilt of the isodensity surfaces it
  implies at the reflection height (``atan(|G / (d ln N / dz)|)``), and the gradient at which the shift would be 10 % of
  the offset, taking the shift as linear in the gradient (which the scaled replays test).

The analytic offsets are those of the pinned ``wp6_p4_lateral`` run (``lateral_pin_dir``), so the two studies cannot
disagree about them.

RUNNING
-------
``tss study wp2_p1_iri3d_lateral --out results/wp2_p1_iri3d_lateral --strict`` (about 2 s once the files exist).  The files
come from ``matlab -batch "wp2_p1_iri3d_followup(tss_repo_root('data','bridge','matlab'))"`` on a machine with MATLAB and
PHaRLAP (about 15 s).  Options under ``wp2_p1_iri3d_lateral``: ``bridge_dir``, ``tag``, ``lateral_pin_dir``.
"""

from __future__ import annotations

import csv
import json
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyInputMissing, StudyResult, register_study

TAG = "iri2020_r12-105"
SAT_ALT_KM = 500.0
TOLERANCE = 0.10
PF2_MHZ2_PER_M3 = 80.6163849431291e-12          # f_N^2 [MHz^2] = this * n_e [m^-3]
VARIANTS = ("iri_tol", "hom_tol", "iri_tight", "hom_tight", "iri_fine", "replay", "replay_half", "replay_double",
            "nofield_iri", "nofield_hom")
MODE_NAME = {1: "O", -1: "X", 0: "N"}
LAT_PIN_FILE = "wp6_p4_lateral_pharlap.csv"


def first_order_shift_m(alt_km: Any, ne_m3: Any, grad_per_km: Any, freq_mhz: float,
                        sat_alt_km: float = SAT_ALT_KM, n: int = 6000) -> tuple[float, float]:
    """Field-free shift of the reflection point from a horizontal gradient, to first order in the gradient.

    The ray starts at ``sat_alt_km`` with a vertical wave normal and goes down the profile ``ne_m3`` to the cutoff,
    ``X = f_N^2 / f^2 = 1``.  With ``mu = sqrt(1 - X)`` and a logarithmic gradient ``G = d ln N / d y`` (per km), the
    horizontal wave-normal component obeys ``d(mu y')/dd = d mu / d y = -X G / (2 mu)`` for depth ``d``, so that
    ``y(d_r) = integral of (1/mu) (integral of d mu / d y)`` to the cutoff depth ``d_r``.  Both integrands are
    integrable at the cutoff, where ``mu`` goes to 0, and the substitution ``d = d_r - w^2`` removes the singularity.
    For ``X`` linear in depth and ``G`` constant the result is ``-G d_r^2 / 2``.

    Returns ``(cutoff_height_km, shift_m)``, the shift positive in the direction in which ``grad_per_km`` is the
    gradient.  Raises ValueError if the profile has no cutoff below the spacecraft.
    """
    alt = np.asarray(alt_km, dtype=float)
    order = np.argsort(alt)
    alt = alt[order]
    x = np.asarray(ne_m3, dtype=float)[order] * PF2_MHZ2_PER_M3 / float(freq_mhz) ** 2
    g = np.asarray(grad_per_km, dtype=float)[order]
    top = alt <= sat_alt_km
    z, xz, gz = alt[top][::-1], x[top][::-1], g[top][::-1]                  # from the spacecraft downward
    hit = np.flatnonzero(xz >= 1.0)
    if hit.size == 0 or hit[0] == 0:
        raise ValueError(f"no cutoff below {sat_alt_km} km at {freq_mhz} MHz")
    i = int(hit[0])
    z_r = float(z[i - 1] + (z[i] - z[i - 1]) * (1.0 - xz[i - 1]) / (xz[i] - xz[i - 1]))
    d_r = sat_alt_km - z_r
    w = (np.arange(n) + 0.5) / n * math.sqrt(d_r)                           # d = d_r - w^2, w from the cutoff outward
    dw = math.sqrt(d_r) / n
    zq = sat_alt_km - (d_r - w**2)
    xq = np.minimum(np.interp(zq, z[::-1], xz[::-1]), 1.0 - 1e-12)
    gq = np.interp(zq, z[::-1], gz[::-1])
    mu = np.sqrt(1.0 - xq)
    mu_y = -xq * gq / (2.0 * mu)
    c = mu_y * 2.0 * w * dw                                                  # d mu / d y, integrated over the step
    xi = np.cumsum(c[::-1])[::-1] - 0.5 * c                                  # integral from the spacecraft to this step
    y_km = float(np.sum(xi / mu * 2.0 * w * dw))
    return z_r, y_km * 1.0e3


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


def load_rays(path: Path) -> dict[tuple[str, float, str, float], dict[str, float]]:
    """The MATLAB rays by (variant, latitude, mode letter, frequency)."""
    out = {}
    for r in _read(path):
        key = (r["variant"], float(r["lat_deg"]), MODE_NAME[int(float(r["ox_mode"]))], round(float(r["freq_mhz"]), 6))
        out[key] = {k: float(v) for k, v in r.items() if k != "variant"}
    return out


def load_gradient(path: Path) -> dict[float, dict[str, np.ndarray]]:
    """IRI's origin column by latitude: height, electron density, logarithmic gradients (per km)."""
    cols: dict[float, dict[str, list[float]]] = {}
    for r in _read(path):
        c = cols.setdefault(float(r["lat_deg"]), {k: [] for k in ("alt_km", "ne_m3", "glat_per_km", "glon_per_km")})
        for k in c:
            c[k].append(float(r[k]))
    return {lat: {k: np.array(v) for k, v in c.items()} for lat, c in cols.items()}


def load_pin(path: Path) -> dict[tuple[str, float, str, float], dict[str, float]]:
    """The pinned ``wp6_p4_lateral`` rays by (variant, latitude, mode, frequency)."""
    out = {}
    for r in _read(path):
        out[(r["variant"], float(r["lat_deg"]), r["mode"], round(float(r["freq_mhz"]), 6))] = {
            k: float(r[k]) for k in ("analytic_north_m", "analytic_east_m", "pharlap_north_m", "pharlap_east_m")}
    return out


def build_rows(rays: dict, grad: dict, pin: dict) -> list[dict[str, Any]]:
    """One row per latitude, mode and frequency with every variant's reflection point and what follows from them."""
    rows: list[dict[str, Any]] = []
    for (_, lat, mode, f) in sorted(k for k in rays if k[0] == "iri_tol"):
        base, hom = rays[("iri_tol", lat, mode, f)], rays[("hom_tol", lat, mode, f)]

        def get(v: str, lat: float = lat, mode: str = mode, f: float = f) -> dict[str, float]:
            return rays[(v, lat, mode, f)]

        an = pin[("iri3d", lat, mode, f)]
        col = grad[lat]
        h = base["refl_height_km"]
        g_lat, g_lon = (float(np.interp(h, col["alt_km"], col[k])) for k in ("glat_per_km", "glon_per_km"))
        dlnn = float(np.interp(h, col["alt_km"], np.gradient(np.log(col["ne_m3"]), col["alt_km"])))
        shift = (base["north_m"] - hom["north_m"], base["east_m"] - hom["east_m"])
        row: dict[str, Any] = {
            "lat_deg": lat, "mode": mode, "freq_mhz": f, "refl_height_km": h,
            "analytic_north_m": an["analytic_north_m"], "analytic_east_m": an["analytic_east_m"],
            "uniform_north_m": hom["north_m"], "uniform_east_m": hom["east_m"],
            "iri3d_north_m": base["north_m"], "iri3d_east_m": base["east_m"],
            "shift_north_m": shift[0], "shift_east_m": shift[1],
            "pin_iri3d_north_m": pin[("iri3d", lat, mode, f)]["pharlap_north_m"],
            "pin_iri3d_east_m": pin[("iri3d", lat, mode, f)]["pharlap_east_m"],
            "pin_uniform_north_m": pin[("homogeneous", lat, mode, f)]["pharlap_north_m"],
            "pin_uniform_east_m": pin[("homogeneous", lat, mode, f)]["pharlap_east_m"],
            "tight_iri_north_m": get("iri_tight")["north_m"], "tight_iri_east_m": get("iri_tight")["east_m"],
            "tight_uniform_north_m": get("hom_tight")["north_m"], "tight_uniform_east_m": get("hom_tight")["east_m"],
            "fine_iri_north_m": get("iri_fine")["north_m"], "fine_iri_east_m": get("iri_fine")["east_m"],
            "glat_pct_per_100km": g_lat * 1.0e4, "glon_pct_per_100km": g_lon * 1.0e4,
            "tilt_deg": math.degrees(math.atan(abs(g_lat / dlnn))) if dlnn else math.nan,
            "ray_label": base["ray_label"],
        }
        for v in ("replay_half", "replay", "replay_double"):
            row[f"{v}_shift_north_m"] = get(v)["north_m"] - hom["north_m"]
            row[f"{v}_shift_east_m"] = get(v)["east_m"] - hom["east_m"]
        mag_an = math.hypot(an["analytic_north_m"], an["analytic_east_m"])
        mag_sh = math.hypot(*shift)
        row["shift_over_analytic"] = mag_sh / mag_an if mag_an else math.nan
        row["gradient_for_10pct_pct_per_100km"] = (abs(g_lat) * 1.0e4 * TOLERANCE * mag_an / mag_sh) if mag_sh else math.nan
        row["residual_north_m"] = an["analytic_north_m"] + shift[0] - base["north_m"]
        row["residual_east_m"] = an["analytic_east_m"] + shift[1] - base["east_m"]
        if mode == "O":
            nf, nh = rays[("nofield_iri", lat, "N", f)], rays[("nofield_hom", lat, "N", f)]
            row["nofield_shift_north_m"] = nf["north_m"] - nh["north_m"]
            row["nofield_shift_east_m"] = nf["east_m"] - nh["east_m"]
            col_n = (col["alt_km"], col["ne_m3"])
            z_r, est_n = first_order_shift_m(*col_n, col["glat_per_km"], f)
            _, est_e = first_order_shift_m(*col_n, col["glon_per_km"], f)
            row["estimate_cutoff_km"] = z_r
            row["nofield_refl_height_km"] = nf["refl_height_km"]
            row["estimate_north_m"], row["estimate_east_m"] = est_n, est_e
        rows.append(row)
    return rows


def _rng(vals: list[float]) -> tuple[float, float]:
    vals = [v for v in vals if math.isfinite(v)]
    return (min(vals), max(vals)) if vals else (math.nan, math.nan)


def checks(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The numbers the summary and the Technical Volume cite."""
    def hyp(r: dict, a: str, b: str, c: str, d: str) -> float:
        return math.hypot(r[a] - r[c], r[b] - r[d])

    out: dict[str, Any] = {"n_rays": len(rows)}
    out["reproduces_pin_max_m"] = max(max(hyp(r, "iri3d_north_m", "iri3d_east_m", "pin_iri3d_north_m", "pin_iri3d_east_m"),
                                          hyp(r, "uniform_north_m", "uniform_east_m", "pin_uniform_north_m", "pin_uniform_east_m"))
                                      for r in rows)
    for mode in ("O", "X"):
        sel = [r for r in rows if r["mode"] == mode]
        out[f"tolerance_max_m_{mode}"] = max(max(hyp(r, "tight_iri_north_m", "tight_iri_east_m", "iri3d_north_m", "iri3d_east_m"),
                                                  hyp(r, "tight_uniform_north_m", "tight_uniform_east_m", "uniform_north_m", "uniform_east_m"))
                                              for r in sel)
        out[f"grid_max_m_{mode}"] = max(hyp(r, "fine_iri_north_m", "fine_iri_east_m", "iri3d_north_m", "iri3d_east_m") for r in sel)
    rel = [math.hypot(r["replay_shift_north_m"] - r["shift_north_m"], r["replay_shift_east_m"] - r["shift_east_m"])
           / math.hypot(r["shift_north_m"], r["shift_east_m"]) for r in rows]
    out["replay_rel_diff_max"], out["replay_rel_diff_median"] = max(rel), float(np.median(rel))
    out["replay_half_ratio_range"] = _rng([r["replay_half_shift_north_m"] / r["replay_shift_north_m"] for r in rows])
    out["replay_double_ratio_range"] = _rng([r["replay_double_shift_north_m"] / r["replay_shift_north_m"] for r in rows])
    o_rows = [r for r in rows if r["mode"] == "O"]
    out["estimate_north_ratio_range"] = _rng([r["estimate_north_m"] / r["nofield_shift_north_m"] for r in o_rows])
    out["estimate_east_ratio_range"] = _rng([r["estimate_east_m"] / r["nofield_shift_east_m"] for r in o_rows
                                             if abs(r["nofield_shift_east_m"]) >= 50.0])
    out["estimate_cutoff_max_abs_diff_km"] = max(abs(r["estimate_cutoff_km"] - r["nofield_refl_height_km"]) for r in o_rows)
    out["sum_residual_max_m"] = max(math.hypot(r["residual_north_m"], r["residual_east_m"]) for r in rows)
    out["n_within_10pct_uniform"] = sum(math.hypot(r["analytic_north_m"] - r["uniform_north_m"], r["analytic_east_m"] - r["uniform_east_m"])
                                        <= TOLERANCE * math.hypot(r["uniform_north_m"], r["uniform_east_m"]) for r in rows)
    out["n_within_10pct_iri3d"] = sum(math.hypot(r["analytic_north_m"] - r["iri3d_north_m"], r["analytic_east_m"] - r["iri3d_east_m"])
                                      <= TOLERANCE * math.hypot(r["iri3d_north_m"], r["iri3d_east_m"]) for r in rows)
    size = []
    for lat in sorted({r["lat_deg"] for r in rows}):
        for mode in ("O", "X"):
            sel = [r for r in rows if r["lat_deg"] == lat and r["mode"] == mode]
            size.append({"lat_deg": lat, "mode": mode, "n": len(sel),
                         "shift_over_analytic": _rng([r["shift_over_analytic"] for r in sel]),
                         "shift_km": _rng([math.hypot(r["shift_north_m"], r["shift_east_m"]) / 1e3 for r in sel]),
                         "analytic_km": _rng([math.hypot(r["analytic_north_m"], r["analytic_east_m"]) / 1e3 for r in sel]),
                         "glat_pct_per_100km": _rng([r["glat_pct_per_100km"] for r in sel]),
                         "tilt_deg": _rng([r["tilt_deg"] for r in sel]),
                         "gradient_for_10pct": _rng([r["gradient_for_10pct_pct_per_100km"] for r in sel]),
                         "n_within_10pct_iri3d": sum(math.hypot(r["analytic_north_m"] - r["iri3d_north_m"],
                                                                r["analytic_east_m"] - r["iri3d_east_m"])
                                                     <= TOLERANCE * math.hypot(r["iri3d_north_m"], r["iri3d_east_m"]) for r in sel)})
    out["size"] = size
    out["n_rows_all_within_10pct_iri3d"] = sum(s["n_within_10pct_iri3d"] == s["n"] for s in size)
    out["n_rows"] = len(size)
    out["n_rows_all_within_10pct_uniform"] = sum(
        all(math.hypot(r["analytic_north_m"] - r["uniform_north_m"], r["analytic_east_m"] - r["uniform_east_m"])
            <= TOLERANCE * math.hypot(r["uniform_north_m"], r["uniform_east_m"])
            for r in rows if r["lat_deg"] == s["lat_deg"] and r["mode"] == s["mode"]) for s in size)
    return out


def _summary(c: dict[str, Any]) -> str:
    f = lambda t, d=2: f"{t[0]:.{d}f} to {t[1]:.{d}f}"                          # noqa: E731
    lines = [
        "The analytic lateral offset has no horizontal gradient in it.  PHaRLAP on the 3-D IRI grid adds one.  The "
        "distances are on the ground, positive toward magnetic north; the spacecraft is at 500 km, 21 March 2026 12 UT, "
        f"R12 105.  {c['n_rays']} rays (three latitudes, O and X, four sounding levels each).", "",
        "### The disagreement is the gradient term", "",
        f"* Reproduction: the same trace as the pinned `wp6_p4_lateral` run, to {c['reproduces_pin_max_m']:.3f} m at most.",
        f"* Through the uniform ionosphere the analytic offset is within 10 % of PHaRLAP's in {c['n_within_10pct_uniform']} of {c['n_rays']} rays "
        f"({c['n_rows_all_within_10pct_uniform']} of {c['n_rows']} case-and-mode rows); through the 3-D IRI grid in {c['n_within_10pct_iri3d']} of "
        f"{c['n_rays']} ({c['n_rows_all_within_10pct_iri3d']} of {c['n_rows']} rows).",
        f"* The shift is the 3-D reflection point less the uniform one for the same ray.  The analytic offset plus the shift is "
        f"PHaRLAP's 3-D reflection point to {c['sum_residual_max_m']:.0f} m at most, which is by construction the difference between "
        "the analytic offset and the uniform trace.  So the whole of the disagreement is the shift.", "",
        "### It is not the toolkit", "",
        f"* Ray tracer at `tol = 1e-10`, steps 0.001 to 1 km, against the toolkit's `1e-8`, 0.01 to 5 km: the reflection point "
        f"moves by {c['tolerance_max_m_O']:.0f} m at most for the O wave and {c['tolerance_max_m_X']:.0f} m for the X wave.",
        f"* IRI grid at half the horizontal node spacing (0.125 deg): {c['grid_max_m_O']:.0f} m at most for O and {c['grid_max_m_X']:.0f} m for X.", "",
        "### It is IRI's gradient at the origin, to first order", "",
        f"* Replacing the grid by the uniform profile times `exp(G y + G' x)`, with IRI's gradient up the origin column: the "
        f"shift is reproduced to {100 * c['replay_rel_diff_max']:.1f} % at most (median {100 * c['replay_rel_diff_median']:.1f} %).",
        f"* Halving that gradient gives {f(c['replay_half_ratio_range'], 3)} of the shift and doubling it {f(c['replay_double_ratio_range'], 3)} times "
        "the shift, so the shift is linear in the gradient to a few percent when it is halved and shows a second-order term when it is doubled, "
        "most at 15 deg N and the deepest level.",
        f"* Independent estimate, no magnetic field, first order in the gradient (`first_order_shift_m`, nothing of the ray tracer): "
        f"{f(c['estimate_north_ratio_range'], 2)} of PHaRLAP's field-free shift in the north direction and "
        f"{f(c['estimate_east_ratio_range'], 2)} in the east, in 12 of 12 cases, with the cutoff height within "
        f"{c['estimate_cutoff_max_abs_diff_km']:.2f} km of PHaRLAP's field-free reflection height.  It is high by 10 to 17 % throughout, and the cause was not isolated "
        "(the second-order terms it leaves out and a gradient from one node each way are the candidates).  It has no magnetic field, so it is a check of PHaRLAP's response to a gradient and not a model of the X wave.", "",
        "### How large it is", "",
        "| Latitude | Mode | Shift / offset | Shift (km) | Offset (km) | IRI gradient (% per 100 km) | Isodensity tilt (deg) | Gradient for a 10 % shift (% per 100 km) | Within 10 % |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for s in c["size"]:
        lines.append(f"| {s['lat_deg']:.0f} deg N | {s['mode']} | {f(s['shift_over_analytic'])} | {f(s['shift_km'], 1)} | {f(s['analytic_km'], 1)} | "
                     f"{f(s['glat_pct_per_100km'], 1)} | {f(s['tilt_deg'], 1)} | {f(s['gradient_for_10pct'], 1)} | {s['n_within_10pct_iri3d']} of {s['n']} |")
    lines += ["", "The gradient is the north-south logarithmic gradient of electron density at the reflection height, IRI's, from a "
              "central difference over one node each way (28 km).  The isodensity tilt is the slope of the surfaces of constant "
              "electron density that gradient implies at that height.  IRI is a monthly median model, so its gradients are "
              "climatological and not the gradients of any one pass."]
    return "\n".join(lines) + "\n"


@register_study(
    "wp2_p1_iri3d_lateral",
    description="WP2 P1 follow-up: why the analytic lateral offset and PHaRLAP differ on the 3-D IRI grid",
    work_packages=["WP2", "WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-07", "SCI-09"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root

    opts = dict(config.get("wp2_p1_iri3d_lateral", {}) or {})
    tag = str(opts.get("tag", TAG))
    bridge = Path(opts.get("bridge_dir") or repo_root() / "data" / "bridge" / "matlab")
    pin_dir = Path(opts.get("lateral_pin_dir") or repo_root() / "data" / "reference" / "wp6_p4_lateral")
    files = [bridge / f"wp2p1_iri3d_rays_{tag}.csv", bridge / f"wp2p1_iri3d_gradient_{tag}.csv"]
    missing = [p for p in files + [pin_dir / LAT_PIN_FILE] if not p.is_file()]
    if missing:
        raise StudyInputMissing(
            "missing: " + ", ".join(str(p) for p in missing) + ".  Trace the rays on the machine with MATLAB and PHaRLAP:\n"
            "    matlab -batch \"addpath('scripts/matlab'); wp2_p1_iri3d_followup(tss_repo_root('data','bridge','matlab'))\"")
    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    for p in files + [files[0].with_suffix(".json")]:
        if p.is_file():
            manifest.add_input(p, role="PHaRLAP raytrace_3d follow-up (scripts/matlab/wp2_p1_iri3d_followup.m)")
            if p.parent.resolve() != out_dir.resolve():
                shutil.copy2(p, out_dir / p.name)
                outputs.append(out_dir / p.name)
    manifest.add_input(pin_dir / LAT_PIN_FILE, role="analytic offsets and the first PHaRLAP rays: pinned wp6_p4_lateral")
    rows = build_rows(load_rays(files[0]), load_gradient(files[1]), load_pin(pin_dir / LAT_PIN_FILE))
    c = checks(rows)
    _write_csv(out_dir / "wp2_p1_iri3d_rows.csv", rows)
    (out_dir / "wp2_p1_iri3d_lateral.json").write_text(json.dumps({"tag": tag, "checks": c}, indent=1, default=float) + "\n", encoding="utf-8")
    outputs += [out_dir / "wp2_p1_iri3d_rows.csv", out_dir / "wp2_p1_iri3d_lateral.json"]
    metrics = {k: c[k] for k in ("n_rays", "reproduces_pin_max_m", "tolerance_max_m_O", "tolerance_max_m_X", "grid_max_m_O",
                                 "grid_max_m_X", "replay_rel_diff_max", "sum_residual_max_m", "n_within_10pct_uniform",
                                 "n_within_10pct_iri3d")}
    metrics["estimate_north_ratio_min"], metrics["estimate_north_ratio_max"] = c["estimate_north_ratio_range"]
    return StudyResult(outputs=outputs, summary=_summary(c), metrics=metrics)
