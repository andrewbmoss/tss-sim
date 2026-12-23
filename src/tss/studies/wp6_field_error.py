"""Layer: studies
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-05, SCI-07, SCI-18

WP6 Phase 3: the height bias of a retrieval whose field model is wrong (``Plans/WP6_plan.md``, P3 and D5).

THE QUESTION
------------
The magnetoionic lamination needs the gyrofrequency and the angle between the field and the vertical along the
path.  It takes them from a reference field (IGRF).  A real reference field is in error, so the retrieval's group
index is in error and so are the heights.  Review 5 listed the field-model error as outside the SCI-07 budget.  This
study puts a number on it: the retrieval is given a perturbed field and the truth is not changed.

THE MAGNITUDES (D5 A)
---------------------
Beggan (2022), "Evidence-based uncertainty estimates for the International Geomagnetic Reference Field", Earth
Planets Space 74:17, doi 10.1186/s40623-022-01572-y, Table 1: the residuals of IGRF-13 against ground repeat stations
and observatory annual means, 1980 to 2021.  Total intensity F: standard deviation 178 nT (95.4 % interval 432 nT).
Inclination I: standard deviation 0.29 deg (95.4 % interval 0.52 deg).  The paper finds the residuals Laplacian and
mostly from the unmodelled crustal field; the standard deviation is larger than the 68.3 % interval (103 nT, 0.12 deg),
so it is the conservative one-sigma.  These are surface values.  Choices made here (WP6 P3, 2026-12-07, with Andrew
away; recorded in ``docs/error-budget.md``):

* The magnitude error is taken as a fraction of the field, ``178 nT / F_surface`` at the site (IGRF at the ground
  below the spacecraft), and that fraction is applied at every height.  The crustal field that dominates the
  residuals falls off with height faster than the main field, so the fraction at 500 to 1000 km should be no larger
  than at the ground.  This is an assumption, not a measurement.
* The direction error is the inclination's.  For a vertical sounding the angle between the field and the vertical is
  the complement of the magnitude of the inclination, so an inclination error is a tilt in the plane of the field and
  the vertical (``azimuth_deg`` 0 or 180 of :func:`tss.l1_propagation.lamination.perturbed_field`).  The declination
  error tilts across that plane and changes the angle at second order only, so it is left out.
* The paper evaluates IGRF-13; the simulator's field is IGRF-14 (ppigrf 2.1.0).  The figures are taken to hold for it.
* Each error is applied at plus and minus its size, alone (the two are not combined in one run).

THE CASES
---------
**Chapman (by latitude).**  The six Chapman classes of ``wp4_campaign``, each placed at latitudes 0 to 80 deg in
steps of 10 deg on the prime meridian (54 truths), the spacecraft at 500 km, epoch 2026-01-01.  The L1 analytic tier
with the magnetoionic group index and the truth's own IGRF field makes exact ordinary-mode ranges on the campaign's
stepped sweep (no noise, no instrument, no tracker), and the magnetoionic lamination retrieves the profile with the
true starting value.  The unperturbed retrieval is given the truth's own field; each perturbed one the same field
through :func:`perturbed_field`.  The term is the perturbed heights less the unperturbed ones at equal plasma
frequency, so the lamina law cancels.  The angle at the spacecraft is reported with each case, which gives the table
by angle as well as by latitude.

**Exponential (by angle).**  The exponential topside of ``field_inversion`` (H = 150 km, 800 km, a uniform field of
0.9 MHz) at angles 5 to 90 deg, exact traces by quadrature: the height shift per 1 % of magnitude and per 1 deg of
tilt, as sensitivities.

**Dipole against IGRF (D5 B), once.**  The Chapman cases retrieved with the centred dipole of
:func:`tss.l1_propagation.lamination.geomagnetic_field_model` (``prefer="dipole"``) against the IGRF truth.  This is
the gross upper bound, far larger than a real IGRF error.

The density effect is the height shift times the logarithmic density gradient of the truth at each level,
``|dh| / L`` with ``L = Ne / |dNe/dh|``: the density error at matched height.

RUNNING
-------
``tss study wp6_field_error --out results/wp6_field_error --strict``.  54 truths, each one set of echoes and 10
retrievals; about a minute.  Options under ``wp6_field_error``: ``latitudes_deg``, ``profiles``.
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

EPOCH = "2026-01-01T12:00:00Z"
LON_DEG = 0.0
LATITUDES_DEG = (0.0, 10.0, 20.0, 30.0, 40.0, 50.0, 60.0, 70.0, 80.0)
SAT_ALT_M = 5.0e5
L1_ECHO_SEED = 0

SOURCE = ("Beggan (2022), Earth Planets Space 74:17, doi 10.1186/s40623-022-01572-y, Table 1: IGRF-13 residuals against "
          "ground repeat stations and observatories, 1980-2021")
F_ERR_NT = {"sd": 178.0, "ci954": 432.0}
"""Total-intensity error at the ground, nT: the standard deviation (one sigma here) and the 95.4 % interval."""
I_ERR_DEG = {"sd": 0.29, "ci954": 0.52}
"""Inclination error at the ground, degrees: the standard deviation and the 95.4 % interval."""

EXP_ANGLES_DEG = (5.0, 10.0, 30.0, 50.0, 70.0, 90.0)
UNIT_MAG_FRAC = 0.01
UNIT_DIR_DEG = 1.0


def surface_field_nt(lat_deg: float, lon_deg: float, epoch: str = EPOCH) -> float:
    """The IGRF total intensity at the ground, nT."""
    from tss.l0_ionosphere import geomag

    b, _ = geomag.field_ned_t(lat_deg, lon_deg, np.array([0.0]), epoch, prefer="igrf")
    return float(np.sqrt(np.sum(np.asarray(b, dtype=float) ** 2)) * 1e9)


def perturbations(f_surface_nt: float) -> dict[str, dict[str, float]]:
    """The perturbations applied to one site: magnitude and inclination, each at plus and minus, at one sigma and 95.4 %."""
    out: dict[str, dict[str, float]] = {}
    for level in ("sd", "ci954"):
        m = F_ERR_NT[level] / f_surface_nt
        d = I_ERR_DEG[level]
        out[f"magnitude+ {level}"] = {"magnitude_frac": m}
        out[f"magnitude- {level}"] = {"magnitude_frac": -m}
        out[f"toward vertical {level}"] = {"direction_deg": d, "azimuth_deg": 0.0}
        out[f"away from vertical {level}"] = {"direction_deg": d, "azimuth_deg": 180.0}
    return out


def state_field(state: Any):
    """The truth's own field along the vertical, as a field model."""
    from tss.l1_propagation import magnetoionic

    def model(alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        f_h, theta = magnetoionic.field_at(state, np.asarray(alt_m, dtype=float))
        return np.asarray(f_h, dtype=float), np.asarray(theta, dtype=float)

    return model


def _by_plasma(prof: Any) -> tuple[np.ndarray, np.ndarray]:
    ne = np.asarray(prof.ne, dtype=float)
    alt = np.asarray(prof.alt_m, dtype=float)
    k = np.argsort(ne)
    return ne[k], alt[k]


def shift_summary(base: Any, other: Any, truth: Any, *, f0_hz: float) -> dict[str, float]:
    """Height shift of ``other`` against ``base`` at equal plasma frequency, below the spacecraft point, and its density effect."""
    from tss.constants import plasma_frequency

    ne0, h0 = _by_plasma(base)
    ne1, h1 = _by_plasma(other)
    if ne0.size != ne1.size or not np.allclose(ne0, ne1, rtol=1e-9):
        raise ValueError("the two retrievals do not share their levels")
    below = plasma_frequency(ne0) > f0_hz * (1.0 + 1e-6)
    dh = (h1 - h0)[below]
    if dh.size == 0:
        return {"n_levels": 0}
    t_alt = np.asarray(truth.alt_m, dtype=float)
    t_ne = np.asarray(truth.ne, dtype=float)
    grad = np.gradient(np.log(np.clip(t_ne, 1.0, None)), t_alt)
    dens = np.abs(dh) * np.abs(np.interp(h0[below], t_alt, grad))
    deep = int(np.argmin(h0[below]))
    return {"n_levels": int(dh.size), "median_m": float(np.median(dh)), "deepest_m": float(dh[deep]),
            "max_abs_m": float(np.max(np.abs(dh))), "density_median_frac": float(np.median(dens)),
            "density_max_frac": float(np.max(dens))}


def chapman_case(profile: str, lat_deg: float, lamina_law: str = "linear_f") -> list[dict[str, Any]]:
    """One truth: the rows of every perturbation and of the dipole field (``lamina_law``: the retrieval's law, default ``linear_f``)."""
    from tss.interfaces import Ionogram, PlatformState
    from tss.l1_propagation.lamination import geomagnetic_field_model, perturbed_field
    from tss.l4_retrieval.lamination import MagnetoionicLaminationRetrieval
    from tss.registry import build
    from tss.studies import wp4_campaign as w
    from tss.studies.wp6_first_lamina import sweep_grid

    truth = w._l0_for(profile).state_at(lat_deg, LON_DEG, EPOCH, np.arange(9.0e4, 2.0e6 + 1.0, 5.0e3))
    platform = PlatformState(alt_m=SAT_ALT_M, lat_deg=lat_deg, lon_deg=LON_DEG, velocity_ned_mps=np.zeros(3), epoch=EPOCH)
    l1 = build("l1", "analytic", modes=["O"])
    f0 = float(l1.plasma_frequency_at(truth, SAT_ALT_M))
    echoes = l1.echoes(truth, platform, sweep_grid(), np.random.default_rng(L1_ECHO_SEED))
    o = np.asarray(echoes.mode) == "O"
    f = np.asarray(echoes.freq_hz, dtype=float)[o]
    r = 0.5 * 299_792_458.0 * np.asarray(echoes.group_delay_s, dtype=float)[o]
    ok = np.isfinite(r) & (f > f0 * (1.0 + 1e-9))
    vr = np.full((f.size, 1), np.nan)
    vr[ok, 0] = r[ok]
    ion = Ionogram(freq_hz=f, virtual_range_m=vr, snr_db=np.where(np.isfinite(vr), 30.0, np.nan), modes=("O",), flags={})
    field = state_field(truth)
    f_h_sat, theta_sat = field(np.array([SAT_ALT_M]))
    f_surf = surface_field_nt(lat_deg, LON_DEG)
    head = {"profile": profile, "lat_deg": lat_deg, "theta_deg": float(np.degrees(theta_sat[0])), "f_h_sat_hz": float(f_h_sat[0]),
            "f_surface_nt": f_surf, "f0_hz": f0, "n_echoes": int(ok.sum())}
    if ok.sum() < 3:
        return [{**head, "case": "none", "status": "too_few_echoes"}]
    base = MagnetoionicLaminationRetrieval(start_plasma_hz=f0, field=field, lamina_law=lamina_law).invert(ion, platform)
    rows = []
    cases: dict[str, Any] = {name: perturbed_field(field, **kw) for name, kw in perturbations(f_surf).items()}
    dip, _ = geomagnetic_field_model(lat_deg, LON_DEG, EPOCH, SAT_ALT_M + 1.0e4, prefer="dipole")
    cases["dipole"] = dip
    for name, model in cases.items():
        prof = MagnetoionicLaminationRetrieval(start_plasma_hz=f0, field=model, lamina_law=lamina_law).invert(ion, platform)
        kw = perturbations(f_surf).get(name, {})
        rows.append({**head, "case": name, "status": "ok", "magnitude_frac": kw.get("magnitude_frac", math.nan),
                     "direction_deg": kw.get("direction_deg", math.nan) * (1.0 if kw.get("azimuth_deg", 0.0) == 0.0 else -1.0)
                     if "direction_deg" in kw else math.nan,
                     **shift_summary(base, prof, truth, f0_hz=f0)})
    return rows


def exponential_sensitivity() -> list[dict[str, Any]]:
    """Height shift per 1 % of magnitude and per 1 deg of tilt toward the vertical, exponential topside, by angle."""
    from tss.l1_propagation.lamination import (
        constant_field,
        lamina_thicknesses_magnetoionic_m,
        perturbed_field,
    )
    from tss.studies import field_inversion as fi

    alt_sat = fi.ALT_SAT_M
    f = fi.F_SAT_HZ * 1.05 ** np.arange(1, 80)
    f = f[f <= fi.F_SAT_HZ * np.exp((alt_sat - 3.0e5) / (2.0 * fi.SCALE_HEIGHT_M))]
    rows = []
    for th in EXP_ANGLES_DEG:
        theta = math.radians(th)
        trace = fi.exponential_trace_m(f, theta)
        base = constant_field(fi.F_H_HZ, theta)
        d0 = np.cumsum(lamina_thicknesses_magnetoionic_m(trace, f, fi.F_SAT_HZ, alt_sat, base))
        row: dict[str, Any] = {"theta_deg": th, "n_levels": int(f.size)}
        for name, kw in (("per_pct_magnitude", {"magnitude_frac": UNIT_MAG_FRAC}),
                         ("per_deg_toward_vertical", {"direction_deg": UNIT_DIR_DEG, "azimuth_deg": 0.0})):
            d1 = np.cumsum(lamina_thicknesses_magnetoionic_m(trace, f, fi.F_SAT_HZ, alt_sat, perturbed_field(base, **kw)))
            dh = d0 - d1                         # retrieved less true height
            row[f"{name}_median_m"] = float(np.median(dh))
            row[f"{name}_deepest_m"] = float(dh[-1])
            row[f"{name}_max_abs_m"] = float(np.max(np.abs(dh)))
        rows.append(row)
    return rows


def as_list(value: Any) -> list[Any]:
    """A list option from the configuration or from ``--set key=[a,b]`` (a string)."""
    if value is None:
        return []
    if isinstance(value, str):
        return [v.strip() for v in value.strip().strip("[]").split(",") if v.strip()]
    return list(value)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


def by_latitude(rows: list[dict[str, Any]], level: str) -> list[dict[str, Any]]:
    """Per latitude, over the six profiles: the angle at the spacecraft, and the largest shift of each error at that level.

    For each truth the shift of an error is the larger of its plus and minus runs; the table gives the median and the
    largest over the profiles, for the median over levels and for the deepest level.
    """
    out = []
    for lat in sorted({r["lat_deg"] for r in rows}):
        rr = [r for r in rows if r["lat_deg"] == lat and r.get("status") == "ok"]
        if not rr:
            continue
        row: dict[str, Any] = {"lat_deg": lat, "theta_deg": float(np.median([r["theta_deg"] for r in rr])),
                               "magnitude_frac": float(np.median([abs(r["magnitude_frac"]) for r in rr if r["case"] == f"magnitude+ {level}"]))}
        for kind, names in (("magnitude", (f"magnitude+ {level}", f"magnitude- {level}")),
                            ("direction", (f"toward vertical {level}", f"away from vertical {level}")), ("dipole", ("dipole",))):
            per_truth: dict[str, list[float]] = {"median_m": [], "deepest_m": [], "density_median_frac": []}
            signed: list[float] = []
            for prof in sorted({r["profile"] for r in rr}):
                sel = [r for r in rr if r["profile"] == prof and r["case"] in names and r.get("n_levels", 0) > 0]
                if not sel:
                    continue
                for k in per_truth:
                    per_truth[k].append(max(abs(r[k]) for r in sel))
                if kind == "dipole":
                    signed.append(sel[0]["median_m"])
            for k, v in per_truth.items():
                row[f"{kind}_{k}_median"] = float(np.median(v)) if v else math.nan
                row[f"{kind}_{k}_max"] = float(np.max(v)) if v else math.nan
            if kind == "dipole" and signed:
                row["dipole_median_m_signed_median"] = float(np.median(signed))
        out.append(row)
    return out


def _summary(rows: list[dict[str, Any]], expo: list[dict[str, Any]], tables: dict[str, list[dict[str, Any]]]) -> str:
    lines = [f"Magnitudes from {SOURCE}: F {F_ERR_NT['sd']:.0f} nT (one sigma, the standard deviation) and {F_ERR_NT['ci954']:.0f} nT (95.4 %), "
             f"I {I_ERR_DEG['sd']} deg and {I_ERR_DEG['ci954']} deg; the magnitude as a fraction of the IGRF surface field at the site, "
             "applied at every height; the inclination as a tilt in the plane of the field and the vertical.  Heights are the perturbed "
             "retrieval less the unperturbed one at equal plasma frequency (positive: too high), exact traces, true start.", ""]
    for level, label in (("sd", "one sigma (standard deviation)"), ("ci954", "95.4 % interval")):
        lines += [f"### By latitude, {label}: |height shift| over the six Chapman profiles (median / largest), m", "",
                  "| Latitude | Angle at 500 km | Magnitude error | Magnitude: median over levels | Magnitude: deepest level | "
                  "Inclination: median over levels | Inclination: deepest level | Density, magnitude (median) | Density, inclination (median) |",
                  "|---|---|---|---|---|---|---|---|---|"]
        for t in tables[level]:
            lines.append(f"| {t['lat_deg']:.0f} | {t['theta_deg']:.1f} deg | {100 * t['magnitude_frac']:.2f} % | "
                         f"{t['magnitude_median_m_median']:.1f} / {t['magnitude_median_m_max']:.1f} | {t['magnitude_deepest_m_median']:.1f} / {t['magnitude_deepest_m_max']:.1f} | "
                         f"{t['direction_median_m_median']:.1f} / {t['direction_median_m_max']:.1f} | {t['direction_deepest_m_median']:.1f} / {t['direction_deepest_m_max']:.1f} | "
                         f"{100 * t['magnitude_density_median_frac_median']:.3f} % | {100 * t['direction_density_median_frac_median']:.3f} % |")
        lines.append("")
    lines += ["### Dipole against IGRF (D5 B, the gross bound): |height shift| over the six profiles (median / largest), and the signed median", "",
              "| Latitude | Median over levels (m) | Deepest level (m) | Signed, median over profiles (m) | Density (median) |", "|---|---|---|---|---|"]
    for t in tables["sd"]:
        lines.append(f"| {t['lat_deg']:.0f} | {t['dipole_median_m_median']:.0f} / {t['dipole_median_m_max']:.0f} | "
                     f"{t['dipole_deepest_m_median']:.0f} / {t['dipole_deepest_m_max']:.0f} | {t.get('dipole_median_m_signed_median', math.nan):+.0f} | "
                     f"{100 * t['dipole_density_median_frac_median']:.2f} % |")
    lines += ["", "### Exponential topside (field_inversion's: H 150 km, 800 km, 0.9 MHz uniform): sensitivity, m", "",
              "| Angle | Per 1 % magnitude: median over levels | deepest | Per 1 deg toward the vertical: median over levels | deepest |",
              "|---|---|---|---|---|"]
    for e in expo:
        lines.append(f"| {e['theta_deg']:.0f} deg | {e['per_pct_magnitude_median_m']:+.1f} | {e['per_pct_magnitude_deepest_m']:+.1f} | "
                     f"{e['per_deg_toward_vertical_median_m']:+.1f} | {e['per_deg_toward_vertical_deepest_m']:+.1f} |")
    bad = [r for r in rows if r.get("status") != "ok"]
    lines += ["", f"{len({(r['profile'], r['lat_deg']) for r in rows})} truths, {len(rows)} rows; {len(bad)} rows without a retrieval.", ""]
    return "\n".join(lines)


@register_study(
    "wp6_field_error",
    description="WP6 P3: the height bias of a retrieval given a perturbed field (IGRF error) and a dipole (the gross bound)",
    work_packages=["WP6"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-05", "SCI-07", "SCI-18"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.l0_ionosphere import geomag
    from tss.studies import wp4_campaign as w

    opts = dict(config.get("wp6_field_error", {}) or {})
    lats = tuple(float(x) for x in as_list(opts.get("latitudes_deg")) or LATITUDES_DEG)
    profiles = [str(x) for x in as_list(opts.get("profiles"))] or list(w.PROFILES)
    law = str(opts.get("lamina_law") or "linear_f")   # off by default: the law of the retrieval (the table of an optional law)
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "l1_echoes": L1_ECHO_SEED}
    _, prov = geomag.field_ned_t(40.0, 0.0, np.array([5.0e5]), EPOCH, prefer="igrf")
    rows: list[dict[str, Any]] = []
    for p in profiles:
        for lat in lats:
            rows += chapman_case(p, lat, law)
    expo = exponential_sensitivity()
    tables = {level: by_latitude(rows, level) for level in ("sd", "ci954")}
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "wp6_field_error_cases.csv", rows)
    _write_csv(out_dir / "wp6_field_error_exponential.csv", expo)
    _write_csv(out_dir / "wp6_field_error_by_latitude.csv", [{"level": k, **t} for k, v in tables.items() for t in v])
    (out_dir / "wp6_field_error.json").write_text(json.dumps(
        {"lamina_law": law, "source": SOURCE, "f_err_nt": F_ERR_NT, "i_err_deg": I_ERR_DEG, "epoch": EPOCH, "lon_deg": LON_DEG, "latitudes_deg": list(lats),
         "profiles": profiles, "sat_alt_m": SAT_ALT_M, "field_provenance": prov, "by_latitude": tables, "exponential": expo},
        indent=1, default=float) + "\n", encoding="utf-8")
    outputs = [out_dir / n for n in ("wp6_field_error_cases.csv", "wp6_field_error_exponential.csv", "wp6_field_error_by_latitude.csv",
                                     "wp6_field_error.json")]
    metrics = {f"lat_{t['lat_deg']:.0f}": {k: t[k] for k in ("theta_deg", "magnitude_median_m_max", "direction_median_m_max",
                                                               "dipole_median_m_max")} for t in tables["sd"]}
    return StudyResult(outputs=outputs, summary=_summary(rows, expo, tables), metrics=metrics)
