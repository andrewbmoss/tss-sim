"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-15

WP5 P4 step B3: the field-aligned branch of the drift tier at signal level, the study ``wp5_sheet``.

Decision D2 (Andrew, 2026-12-01): the full B3, a branch of the tier for sheets
(:mod:`tss.l3_signal.novel.sheet_branch`), tested for false accepts on the 12 extended plates and the halo cases, then
with noise, fading, an error in the field model's direction, and a spread of the rotation ``phi`` of the sheet about
B.  Decision D3 (option C): the sweep of ``phi`` is the headline, ``phi_max(dip, heading)`` from the closed form with
signal-level runs at a few values.

THE BLOCKS
----------
``grid``
    Free space, 5 MHz, platform 500 km above the sheet, noise free through the bare receiver: dip 0, 10, 30 degrees,
    heading from magnetic north 0, 2, 5, 10, 15, 45, 90 degrees, rotation -5, 0, 2, 5, 10, 30, 50 degrees (the TV's
    grid of ``field_aligned_verify`` and the three rotations of the order of the equatorial bubbles in
    ``docs/field-alignment.md``).  The branch takes ``phi`` as given and as zero; the closed-form error of ``phi``
    assumed zero (:func:`tss.l3_signal.novel.sheet_branch.phi_error_mps`) is recorded beside the measured one.
``false_accept``
    What the branch must not accept: the 12 extended plates of the campaign (``C_extended``: an 80 km tapered plate
    at 5 MHz, free space and plasma, tilts 0, 0.5, 1 degree, drifts 0 and 25 m/s) and halo cases (the M3 halo scene
    at K = 10, 3 and 0, ``halo_draws`` draws each), noise free and at the link SNR, against every branch
    configuration of the grid's dips and of headings 0, 2, 5, 15, 45, 90 degrees.  The branch only sees what route
    one declined as extended.
``robust``
    Sheets at dip 10 degrees, headings 0, 5, 15 and rotations 0, 5, 10, and the dip 0 and 30 meridional ones, at 10,
    15, 20 dB per sweep and the link SNR, without fading and with Rayleigh specular fading at 0.1, 0.5 and 1.0 s,
    ``seeds`` draws each.  Treatments: ``given`` (the branch told ``phi``), ``assume`` (told zero), and ``igrf``
    (``phi`` given, the field model's heading and dip wrong by the stated errors, at the link SNR).
``plasma``
    The two plasma sheets of the campaign (dip 10, headings 0 and 15, rotation 5), noise free: the branch with the
    profile and the sheet's depth.

WHAT IS GIVEN TO THE BRANCH
---------------------------
The dip and heading (field model), the platform's height above the sheet (the measured range in free space, the
sheet's depth in the plasma) and the rotation that places the platform on the reference normal at time zero
(``start_rotation_deg``, the scene's own, which the range history stands in for: the TV's trial takes it too).  The
rotation about B that the estimator removes is the scene's for ``given`` and zero for ``assume``.  The errors of
the field model are applied to the dip and heading the branch is given and to nothing else.

RUNNING
-------
``tss study wp5_sheet --out results/wp5_sheet --strict``.  Each job writes ``parts/<job>.json`` as it ends, so a run
that stops is resumed by the same command from the same commit.  The ``wp5_sheet`` configuration block
(``--set wp5_sheet.seeds=4``; lists as JSON) sets :class:`Settings`' fields.
"""

from __future__ import annotations

import csv
import dataclasses
import gzip
import json
import math
import multiprocessing
import os
import time
from collections.abc import Mapping
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.l3_signal.drift import DriftProcessing
from tss.l3_signal.novel.sheet_branch import (
    SheetBranch,
    phi_accuracy_deg,
    phi_error_mps,
    phi_max_deg,
)
from tss.platform import orbits as _orbits
from tss.studies import StudyResult, register_study
from tss.studies import wp5_route_one as W
from tss.studies.jobs import resume_key
from tss.studies.wp5_campaign import SCENES, Scene

__all__ = [
    "BLOCKS",
    "ROW_FIELDS",
    "SJob",
    "Settings",
    "jobs",
    "orbit_fraction",
    "run_job",
    "settings",
    "sheet_scene",
    "window_table",
]

BLOCKS = ("grid", "false_accept", "robust", "plasma")
LIMITS = {"goal": 50.0, "threshold": 100.0}
V_S = W.V_S
ROW_FIELDS = (
    "block", "key", "seed", "dip_deg", "heading_deg", "phi_deg", "treatment", "level_db", "tau_c_s",
    "igrf_heading_err_deg", "igrf_dip_err_deg", "echo", "echo_class", "accepted", "accepted_wide", "slope_ratio",
    "predicted_ratio",
    "truth_mps", "drift_mps", "err_mps", "predicted_err_mps", "range_m",
)


@dataclass(frozen=True)
class SJob:
    """One unit of work: a block, a scene (or echo) key and a seed."""

    block: str
    key: str
    seed: int = 0

    @property
    def job_id(self) -> str:
        return f"{self.block}__{self.key.replace(':', '-')}__s{self.seed}"


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_sheet`` configuration block overrides them."""

    seed: int = 20261203
    seeds: int = 16
    processes: int = 14
    blocks: tuple[str, ...] = BLOCKS
    dips_deg: tuple[float, ...] = (0.0, 10.0, 30.0)
    headings_deg: tuple[float, ...] = (0.0, 2.0, 5.0, 10.0, 15.0, 45.0, 90.0)
    phis_deg: tuple[float, ...] = (-5.0, 0.0, 2.0, 5.0, 10.0, 30.0, 50.0)
    halo_draws: int = 10
    halo_cases: tuple[str, ...] = ("K10", "K3", "K0")
    accept_headings_deg: tuple[float, ...] = (0.0, 2.0, 5.0, 15.0, 45.0, 90.0)
    levels: tuple[Any, ...] = ("none", "link")
    robust_scenes: tuple[tuple[float, float, float], ...] = (
        (10.0, 0.0, 0.0), (10.0, 0.0, 5.0), (10.0, 0.0, 10.0),
        (10.0, 5.0, 0.0), (10.0, 5.0, 5.0), (10.0, 5.0, 10.0),
        (10.0, 15.0, 0.0), (10.0, 15.0, 5.0), (10.0, 15.0, 10.0),
        (0.0, 0.0, 5.0), (30.0, 0.0, 5.0),
    )
    robust_levels: tuple[Any, ...] = (10.0, 15.0, 20.0, "link")
    fading: tuple[Any, ...] = (None, 0.1, 0.5, 1.0)
    igrf_heading_err_deg: tuple[float, ...] = (-2.0, -1.0, -0.5, 0.5, 1.0, 2.0)
    igrf_dip_err_deg: tuple[float, ...] = (-2.0, -1.0, 1.0, 2.0)
    oscillator_main: float = 5.8e-8  # INS-26 threshold, as in wp5_route_one


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_sheet", {}) or {})
    known = {f.name for f in dataclasses.fields(Settings)}
    unknown = set(given) - known
    if unknown:
        raise ValueError(f"unknown wp5_sheet keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(getattr(Settings(), key), tuple) and isinstance(value, str):
            raise ValueError(f'wp5_sheet.{key} needs a JSON list, such as ["a"]')
        if isinstance(value, list):
            given[key] = tuple(value)
    for key in ("levels", "robust_levels"):
        if key in given:
            given[key] = tuple(v if isinstance(v, str) else float(v) for v in given[key])
    if "fading" in given:
        given["fading"] = tuple(None if v in (None, "none") else float(v) for v in given["fading"])
    if "robust_scenes" in given:
        given["robust_scenes"] = tuple(tuple(float(x) for x in v) for v in given["robust_scenes"])
    for key in ("dips_deg", "headings_deg", "phis_deg", "accept_headings_deg", "igrf_heading_err_deg",
                "igrf_dip_err_deg"):
        if key in given:
            given[key] = tuple(float(v) for v in given[key])
    out = Settings(**given)
    bad = set(out.blocks) - set(BLOCKS)
    if bad:
        raise ValueError(f"unknown blocks {sorted(bad)}")
    return out


def _key(dip: float, heading: float, phi: float) -> str:
    return f"d{dip:g}_h{heading:g}_p{phi:g}"


def _parse(key: str) -> tuple[float, float, float]:
    d, h, p = key.split("_")
    return float(d[1:]), float(h[1:]), float(p[1:])


def sheet_scene(dip: float, heading: float, phi: float, *, plasma: bool = False) -> Scene:
    """The campaign scene of one sheet."""
    medium = "plasma" if plasma else "free"
    return Scene(scene_id=f"SH_{medium}_{_key(dip, heading, phi)}", group="S_sheet", echo_class_truth="field_aligned",
                 medium=medium, f_mhz=5.0, dip_deg=float(dip), heading_deg=float(heading), rotation_deg=float(phi))


def _plates() -> list[str]:
    return [sc.scene_id for sc in SCENES if sc.group == "C_extended"]


def jobs(s: Settings) -> list[SJob]:
    """Every job of the study, in block order."""
    out: list[SJob] = []
    if "grid" in s.blocks:
        out += [SJob("grid", _key(d, h, p)) for d in s.dips_deg for h in s.headings_deg for p in s.phis_deg]
    if "false_accept" in s.blocks:
        out += [SJob("false_accept", f"plate:{pid}") for pid in _plates()]
        out += [SJob("false_accept", f"halo:{c}", n) for c in s.halo_cases for n in range(s.halo_draws)]
    if "robust" in s.blocks:
        out += [SJob("robust", _key(*sc), n) for sc in s.robust_scenes for n in range(s.seeds)]
    if "plasma" in s.blocks:
        out += [SJob("plasma", _key(10.0, h, 5.0)) for h in (0.0, 15.0)]
    return out


# ---------------------------------------------------------------------------
# The closed-form exit: the heading window, the angle accuracy, the share of an orbit
# ---------------------------------------------------------------------------


def _window_deg(dip: float, phi: float, limit: float) -> float:
    """Largest heading from the meridian out to which assuming ``phi = 0`` stays within ``limit`` (for ``+/-phi``)."""
    best = 0.0
    for h in np.linspace(0.0, 90.0, 901):
        e = max(abs(phi_error_mps(dip, float(h), phi)), abs(phi_error_mps(dip, float(h), -phi)))
        if e > limit:
            return best
        best = float(h)
    return math.inf


def window_table(s: Settings, *, phi_scenarios: tuple[float, ...] = (5.0, 10.0, 30.0, 50.0),
                 aoa_headings: tuple[float, ...] = (2.0, 5.0, 15.0, 45.0), aoa_phi: float = 5.0) -> list[dict[str, Any]]:
    """Per dip and SCI-15 limit: ``phi_max`` on the meridian, the heading window for each rotation, the angle accuracy."""
    out = []
    for dip in s.dips_deg:
        for name, limit in LIMITS.items():
            out.append({
                "dip_deg": dip, "limit": name, "limit_mps": limit,
                "phi_max_meridian_deg": phi_max_deg(dip, 0.0, limit),
                "window_deg": {phi: _window_deg(dip, phi, limit) for phi in (*phi_scenarios, 10.0, 50.0)},
                "aoa_deg": {h: phi_accuracy_deg(dip, h, aoa_phi, limit) for h in (*aoa_headings, 5.0, 15.0)},
            })
    return out


def orbit_fraction(window_by_dip: Mapping[float, float], *, inclination_deg: float = 97.4, altitude_m: float = 600e3,
                   n_orbits: int = 15, points_per_orbit: int = 120, epoch: str = "2026-06-01T12:00:00Z",
                   dips_deg: tuple[float, ...] = (0.0, 10.0, 30.0)) -> dict[str, Any]:
    """The share of a circular orbit whose track lies within the window of the magnetic meridian.

    Samples ``n_orbits`` revolutions (about a day, so all longitudes); the heading from geographic north is the
    orbit's, the declination and dip are the field model's at the orbit (IGRF through ``ppigrf`` when it answers,
    else the dipole), and the window is that of the nearest tabulated dip, at ``|dip|``.  The heading is folded to
    0 to 90 degrees, since an ascending and a descending pass differ by the sign of the error only.
    """
    from tss.l0_ionosphere.geomag import field_ned_t

    inc = math.radians(inclination_deg)
    # The orbit of ``tss.platform.orbits`` (semi-major axis RE + h), so the period is the platform's.
    period = 2.0 * math.pi * math.sqrt((_orbits.RE + altitude_m) ** 3 / _orbits.MU)
    omega_e = 7.2921159e-5
    headings: list[float] = []
    dips: list[float] = []
    model = ""
    for k in range(n_orbits * points_per_orbit):
        t = k / points_per_orbit * period
        u = 2.0 * math.pi * k / points_per_orbit  # argument of latitude
        lat = math.degrees(math.asin(math.sin(inc) * math.sin(u)))
        lon = math.degrees(math.atan2(math.cos(inc) * math.sin(u), math.cos(u)) - omega_e * t)
        lon = (lon + 180.0) % 360.0 - 180.0
        # Heading from geographic north of the inertial track, less the Earth's rotation's drag on it (small, ignored).
        beta = math.degrees(math.atan2(math.cos(inc), math.sqrt(max(math.cos(math.radians(lat)) ** 2
                                                                    - math.cos(inc) ** 2, 1e-12))))
        if math.cos(u) < 0.0:
            beta = 180.0 - beta
        b, prov = field_ned_t(lat, lon, altitude_m, epoch)
        model = prov["model"]
        decl = math.degrees(math.atan2(float(b[1, 0]), float(b[0, 0])))
        dip = math.degrees(math.atan2(float(b[2, 0]), math.hypot(float(b[0, 0]), float(b[1, 0]))))
        psi = (beta - decl + 180.0) % 360.0 - 180.0
        headings.append(min(abs(psi), 180.0 - abs(psi)))
        dips.append(abs(dip))
    h, d = np.array(headings), np.array(dips)
    nearest = np.array([min(dips_deg, key=lambda x: abs(x - v)) for v in d])
    inside = np.array([hv <= window_by_dip[nd] for hv, nd in zip(h, nearest, strict=True)])
    return {"fraction": float(inside.mean()), "model": model, "points": int(h.size),
            "heading_median_deg": float(np.median(h)), "heading_p90_deg": float(np.percentile(h, 90))}


# ---------------------------------------------------------------------------
# One job
# ---------------------------------------------------------------------------


def _ws(s: Settings) -> W.Settings:
    return W.Settings(seed=s.seed, processes=s.processes, oscillator_main=s.oscillator_main)


def _branch(dip: float, heading: float, phi: float, start: float, *, dip_err: float = 0.0, heading_err: float = 0.0,
            plasma: Any = None) -> SheetBranch:
    kwargs: dict[str, Any] = {}
    if plasma is not None:
        kwargs = {"profile": plasma[0], "height_m": plasma[1]}
    return SheetBranch(dip_deg=dip + dip_err, heading_deg=heading + heading_err, phi_deg=phi, start_rotation_deg=start,
                       **kwargs)


WIDE = (0.5, 0.12)  # the wider acceptance band: tolerance of the predicted ratio, floor


def _in_band(slope: float, predicted: float, tolerance: float, floor: float) -> bool:
    return bool(math.isfinite(slope) and math.isfinite(predicted)
                and abs(slope - predicted) <= max(tolerance * predicted, floor))


def _read(got: dict[str, Any], seq: Any, branch: SheetBranch | None, *, reference: bool) -> dict[str, Any]:
    """Run the tier with ``branch`` and read the sheet's echo (the strongest, or the one at the reference beat).

    The tier is given a branch that accepts every echo it declined as extended, so that the estimate and the
    slope ratio are recorded; whether the slope is the sheet's is then judged here against the branch's own
    tolerance (``accepted``) and a wider one (``accepted_wide``).  The decision is the tier's slope test and
    nothing else, so the offline judgement is the tier's.
    """
    setup = got["setup"]
    blank = {"echo_class": "", "accepted": False, "accepted_wide": False, "slope_ratio": math.nan,
             "predicted_ratio": math.nan, "drift_mps": math.nan, "range_m": math.nan}
    recording = None if branch is None else dataclasses.replace(branch, slope_tolerance=math.inf)
    prod = DriftProcessing(prior=W._prior(setup.medium), sheet_branch=recording).process_sequence(seq)
    if not len(prod.echo_id):
        return blank
    if reference and "fb" in got:
        j = W._facet_echo(prod, got["fb"], got["sweep"].k_f_hz_per_s)
        if j is None:
            return blank
    else:
        j = int(np.argmax(prod.flags["detection"]["excess_db"]))
    p = {n: v[j] for n, v in prod.products.items()}
    cls = str(p.get("echo_class", ""))
    slope = float(p["slope_ratio"])
    pred = float(p["sheet_predicted_slope"]) if "sheet_predicted_slope" in p else math.nan
    on = cls == "field_aligned_sheet" and branch is not None
    return {"echo_class": cls, "accepted": on and _in_band(slope, pred, branch.slope_tolerance, branch.slope_floor),
            "accepted_wide": on and _in_band(slope, pred, *WIDE), "slope_ratio": slope, "predicted_ratio": pred,
            "drift_mps": float(p["drift_mps"]), "range_m": float(p["range_m"])}


def _row(job: SJob, **kw: Any) -> dict[str, Any]:
    blank = {n: math.nan for n in ROW_FIELDS}
    blank.update(block=job.block, key=job.key, seed=job.seed, treatment="", echo="", echo_class="", accepted=False,
                 accepted_wide=False)
    blank.update(kw)
    return {n: blank[n] for n in ROW_FIELDS}


def _grid(job: SJob, s: Settings) -> list[dict[str, Any]]:
    dip, heading, phi = _parse(job.key)
    setup = W.scene_setup(sheet_scene(dip, heading, phi))
    got = W._straight(setup)
    out = []
    for treatment, assumed in (("given", phi), ("assume", 0.0)):
        r = _read(got, got["base"], _branch(dip, heading, assumed, phi), reference=False)
        err = r["drift_mps"] - setup.truth_mps
        out.append(_row(job, dip_deg=dip, heading_deg=heading, phi_deg=phi, treatment=treatment, level_db="none",
                        truth_mps=setup.truth_mps, err_mps=err,
                        predicted_err_mps=phi_error_mps(dip, heading, phi) if treatment == "assume" else 0.0, **r))
    return out


def _echo_set(job: SJob, s: Settings) -> tuple[dict[str, Any], str]:
    """L1 and the receiver's records of a false-accept echo: a plate of the campaign or a halo draw."""
    kind, name = job.key.split(":", 1)
    if kind == "plate":
        setup = W.scene_setup({sc.scene_id: sc for sc in SCENES}[name])
        return W._straight(setup), name
    cases = {"K10": 10.0, "K3": 3.0, "K0": 0.0}
    base = W.scene_setup({sc.scene_id: sc for sc in SCENES}[W.HALO_SCENE])
    halo = {"k": cases[name], "ratio": 2.0, "n_points": 200, "seed": W._seed(_ws(s), "sheet_halo", name, job.seed)}
    return W._straight(dataclasses.replace(base, facet={**base.facet, "halo": halo})), f"halo_{name}"


def _false_accept(job: SJob, s: Settings) -> list[dict[str, Any]]:
    got, echo = _echo_set(job, s)
    out = []
    for level in s.levels:
        if level == "none":
            seq = got["base"]
        else:
            records = W._instrument(s.oscillator_main, thermal=True).receive_sequence(
                got["echoes"], got["sweep"], got["setup"].t_s,
                np.random.default_rng(W._seed(_ws(s), job.job_id, "fa")))
            seq = dataclasses.replace(got["base"], records=records)
        for dip in s.dips_deg:
            for heading in s.accept_headings_deg:
                r = _read(got, seq, _branch(dip, heading, 0.0, 0.0), reference=False)
                out.append(_row(job, dip_deg=dip, heading_deg=heading, treatment="false_accept", level_db=level,
                                echo=echo, **r))
    return out


def _robust(job: SJob, s: Settings) -> list[dict[str, Any]]:
    dip, heading, phi = _parse(job.key)
    ws = _ws(s)
    setup = W.scene_setup(sheet_scene(dip, heading, phi))
    got = W._reference(W._straight(setup), ws)
    out = []
    for tau in s.fading:
        for level in s.robust_levels:
            seed = W._seed(ws, job.job_id, tau, level)
            if level == "link":
                records = W._instrument(s.oscillator_main, thermal=True, tau_c_s=tau).receive_sequence(
                    got["echoes"], got["sweep"], setup.t_s, np.random.default_rng(seed))
                seq = dataclasses.replace(got["base"], records=records)
            else:
                records = W._instrument(s.oscillator_main, tau_c_s=tau).receive_sequence(
                    got["echoes"], got["sweep"], setup.t_s, np.random.default_rng(seed))
                seq = W._noisy(got["base"], got, records, float(level), seed + 1)
            common = dict(dip_deg=dip, heading_deg=heading, phi_deg=phi, level_db=level, tau_c_s=math.nan if tau is None
                          else tau, truth_mps=setup.truth_mps)
            for treatment, assumed in (("given", phi), ("assume", 0.0)):
                r = _read(got, seq, _branch(dip, heading, assumed, phi), reference=True)
                out.append(_row(job, treatment=treatment, err_mps=r["drift_mps"] - setup.truth_mps,
                                predicted_err_mps=phi_error_mps(dip, heading, phi) if treatment == "assume" else 0.0,
                                igrf_heading_err_deg=0.0, igrf_dip_err_deg=0.0, **common, **r))
            if level == "link":
                errs = [(he, 0.0) for he in s.igrf_heading_err_deg] + [(0.0, de) for de in s.igrf_dip_err_deg]
                for he, de in errs:
                    r = _read(got, seq, _branch(dip, heading, phi, phi, dip_err=de, heading_err=he), reference=True)
                    out.append(_row(job, treatment="igrf", err_mps=r["drift_mps"] - setup.truth_mps,
                                    igrf_heading_err_deg=he, igrf_dip_err_deg=de, **common, **r))
    return out


def _plasma(job: SJob, s: Settings) -> list[dict[str, Any]]:
    from tss.studies import field_aligned_verify as fa

    dip, heading, phi = _parse(job.key)
    setup = W.scene_setup(sheet_scene(dip, heading, phi, plasma=True))
    got = W._straight(setup)
    depth = float(setup.facet["height_m"])
    out = []
    for treatment, assumed in (("given", phi), ("assume", 0.0)):
        branch = _branch(dip, heading, assumed, phi, plasma=(fa.PROFILE, depth))
        r = _read(got, got["base"], branch, reference=False)
        out.append(_row(job, dip_deg=dip, heading_deg=heading, phi_deg=phi, treatment=treatment, level_db="none",
                        truth_mps=setup.truth_mps, err_mps=r["drift_mps"] - setup.truth_mps, **r))
    return out


def run_job(job: SJob, s: Settings, cache: Mapping[str, Any]) -> list[dict[str, Any]]:
    """The rows of one job."""
    del cache
    return {"grid": _grid, "false_accept": _false_accept, "robust": _robust, "plasma": _plasma}[job.block](job, s)


# ---------------------------------------------------------------------------
# Tables
# ---------------------------------------------------------------------------


def _fmt(x: Any, spec: str = ".2f") -> str:
    if isinstance(x, float):
        return "-" if math.isnan(x) else format(x, spec)
    return str(x)


def accept_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """False accepts per echo kind, level, dip and heading."""
    groups: dict[tuple, list[dict[str, Any]]] = {}
    for r in rows:
        if r["block"] != "false_accept":
            continue
        kind = "plate" if r["echo"].startswith("C_") else r["echo"]
        groups.setdefault((kind, str(r["level_db"]), r["dip_deg"], r["heading_deg"]), []).append(r)
    return [{"echo": k[0], "level_db": k[1], "dip_deg": k[2], "heading_deg": k[3], "n": len(v),
             "accepted": sum(bool(r["accepted"]) for r in v),
             "accepted_wide": sum(bool(r["accepted_wide"]) for r in v)}
            for k, v in sorted(groups.items(), key=lambda kv: str(kv[0]))]


def robust_table(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Availability and error per scene, treatment, level, fading time and field-model error."""
    groups: dict[tuple, list[dict[str, Any]]] = {}
    for r in rows:
        if r["block"] != "robust":
            continue
        tau = "none" if isinstance(r["tau_c_s"], float) and math.isnan(r["tau_c_s"]) else r["tau_c_s"]
        groups.setdefault((r["dip_deg"], r["heading_deg"], r["phi_deg"], r["treatment"], str(r["level_db"]), tau,
                           r["igrf_heading_err_deg"], r["igrf_dip_err_deg"]), []).append(r)
    out = []
    for k, v in sorted(groups.items(), key=lambda kv: str(kv[0])):
        err = np.array([r["err_mps"] for r in v if r["accepted"] and math.isfinite(r["err_mps"])], dtype=float)
        wide = np.array([r["err_mps"] for r in v if r["accepted_wide"] and math.isfinite(r["err_mps"])], dtype=float)
        # Route one reads a noisy sheet as a compact facet now and then; its drift is then silently wrong.
        silent = np.array([r["drift_mps"] - r["truth_mps"] for r in v if r["echo_class"] == "compact_facet"
                           and math.isfinite(r["drift_mps"])], dtype=float)
        out.append({"dip_deg": k[0], "heading_deg": k[1], "phi_deg": k[2], "treatment": k[3], "level_db": k[4],
                    "tau_c_s": k[5], "igrf_heading_err_deg": k[6], "igrf_dip_err_deg": k[7], "n": len(v),
                    "accepted": int(err.size), "availability": err.size / len(v),
                    "accepted_wide": int(wide.size), "availability_wide": wide.size / len(v),
                    "rms_wide_mps": float(np.sqrt(np.mean(wide**2))) if wide.size else math.nan,
                    "read_as_compact": int(silent.size),
                    "read_as_compact_rms_mps": float(np.sqrt(np.mean(silent**2))) if silent.size else math.nan,
                    "bias_mps": float(err.mean()) if err.size else math.nan,
                    "rms_mps": float(np.sqrt(np.mean(err**2))) if err.size else math.nan,
                    "spread_mps": float(err.std()) if err.size else math.nan,
                    "max_abs_mps": float(np.max(np.abs(err))) if err.size else math.nan})
    return out


def _report(rows: list[dict[str, Any]], s: Settings, failed: list[str], windows: list[dict[str, Any]],
            orbit: list[dict[str, Any]]) -> tuple[str, dict[str, Any]]:
    lines = ["# wp5_sheet: the field-aligned branch at signal level", "",
             f"{len(rows)} rows; seeds per robust case {s.seeds}.  Definitions in the module "
             "`tss.studies.wp5_sheet`; every row in `wp5_sheet_rows.csv.gz`."]
    metrics: dict[str, Any] = {"rows": len(rows), "jobs_failed": len(failed), "seeds": s.seeds}
    grid = [r for r in rows if r["block"] == "grid"]
    if grid:
        given = [r for r in grid if r["treatment"] == "given" and r["accepted"]]
        assume = [r for r in grid if r["treatment"] == "assume" and r["accepted"]]
        diff = [abs(r["err_mps"] - r["predicted_err_mps"]) for r in assume if abs(r["predicted_err_mps"]) < 100.0]
        lines += ["", "## Noise free (free space)", "",
                  f"* accepted: {len(given)} of {sum(r['treatment'] == 'given' for r in grid)} sheets;",
                  f"* phi given: largest error {_fmt(max((abs(r['err_mps']) for r in given), default=math.nan))} m/s;",
                  f"* phi assumed zero: largest difference from the closed form {_fmt(max(diff, default=math.nan))} "
                  "m/s where the error is under 100 m/s."]
        metrics["grid_accepted"] = len(given)
        metrics["grid_given_max_abs_err_mps"] = max((abs(r["err_mps"]) for r in given), default=math.nan)
    acc = accept_table(rows)
    if acc:
        lines += ["", "## False accepts: echoes route one declined, against every branch configuration", "",
                  "| echo | level | accepted of runs | configurations with any accept |", "|---|---|---|---|"]
        by: dict[tuple, list[dict[str, Any]]] = {}
        for a in acc:
            by.setdefault((a["echo"], a["level_db"]), []).append(a)
        for (echo, level), v in by.items():
            hits = sorted({(a["dip_deg"], a["heading_deg"]) for a in v if a["accepted"]})
            lines.append(f"| {echo} | {level} | {sum(a['accepted'] for a in v)}/{sum(a['n'] for a in v)} | "
                         f"{', '.join(f'dip {d:g} psi {h:g}' for d, h in hits) or 'none'} |")
    rob = robust_table(rows)
    if rob:
        lines += ["", "## With noise and fading (dip 10, heading 0, phi 5 shown)", "",
                  "| treatment | level | tau_c s | igrf d(psi), d(dip) | accepted | wide band | bias m/s | spread m/s "
                  "| read as compact |", "|---|---|---|---|---|---|---|---|---|"]
        for t in rob:
            if (t["dip_deg"], t["heading_deg"], t["phi_deg"]) == (10.0, 0.0, 5.0):
                lines.append(f"| {t['treatment']} | {t['level_db']} | {t['tau_c_s']} | "
                             f"{t['igrf_heading_err_deg']:g}, {t['igrf_dip_err_deg']:g} | {t['accepted']}/{t['n']} | "
                             f"{t['accepted_wide']}/{t['n']} | {_fmt(t['bias_mps'])} | {_fmt(t['spread_mps'])} | "
                             f"{t['read_as_compact']} |")
    if windows:
        lines += ["", "## The heading window and the angle accuracy (closed form)", "",
                  "| dip | limit | phi_max on the meridian, deg | window for phi = 10, 30, 50 deg | phi accuracy at 5 deg "
                  "and 15 deg off the meridian (phi = 5 deg), deg |", "|---|---|---|---|---|"]
        for w in windows:
            lines.append(f"| {w['dip_deg']:g} | {w['limit']} | {_fmt(w['phi_max_meridian_deg'], '.1f')} | "
                         + ", ".join(_fmt(w["window_deg"][p], ".1f") for p in (10.0, 30.0, 50.0)) + " | "
                         + ", ".join(_fmt(w["aoa_deg"][h], ".2f") for h in (5.0, 15.0)) + " |")
    if orbit:
        lines += ["", f"## Share of the reference orbit inside the window ({orbit[0]['model']}, "
                      f"{orbit[0]['points']} points, 600 km, inclination 97.4 degrees; median heading off the "
                      f"magnetic meridian {orbit[0]['heading_median_deg']:.1f} deg, 90th percentile "
                      f"{orbit[0]['heading_p90_deg']:.1f} deg)", "", "| phi of the sheets | limit | share of the orbit |",
                  "|---|---|---|"]
        for o in orbit:
            lines.append(f"| {o['phi_deg']:g} deg | {o['limit']} | {o['fraction']:.1%} |")
            metrics[f"orbit_share_phi{o['phi_deg']:g}_{o['limit']}"] = o["fraction"]
    if failed:
        lines += ["", "## Failed jobs", ""] + [f"- {f}" for f in failed]
    return "\n".join(lines) + "\n", metrics


# ---------------------------------------------------------------------------
# The run
# ---------------------------------------------------------------------------


def _worker_job(args: tuple[SJob, Settings, Path]) -> tuple[str, float, str]:
    job, s, part = args
    t0 = time.time()
    try:
        W._write_json(part, run_job(job, s, {}))
    except Exception as exc:  # noqa: BLE001 - one job's failure must not lose the others; it is reported
        return job.job_id, time.time() - t0, f"{type(exc).__name__}: {exc}"
    return job.job_id, time.time() - t0, ""


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]) if rows else ["empty"])
        writer.writeheader()
        writer.writerows(rows)


@register_study(
    "wp5_sheet",
    description="WP5 P4 B3: the field-aligned branch of the drift tier: false accepts, noise, fading, field model "
                "error and the rotation about B",
    work_packages=["WP5"],
    claims=["C3"],
    status="implemented",
    requirements=["SCI-15"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    s = settings(config)
    out_dir = Path(out_dir)
    parts = out_dir / "parts"
    parts.mkdir(parents=True, exist_ok=True)
    W._check_parts(out_dir, resume_key(), _ws(s))
    meta = out_dir / "parts_meta_sheet.json"
    wanted = json.loads(json.dumps({k: v for k, v in dataclasses.asdict(s).items() if k != "processes"}, default=str))
    if meta.exists() and json.loads(meta.read_text(encoding="utf-8")) != wanted:
        raise RuntimeError(f"{out_dir} holds parts made with other wp5_sheet settings; choose a new --out")
    W._write_json(meta, wanted)
    work = jobs(s)
    manifest.seeds.update({"study": s.seed, "seeds_per_case": s.seeds})
    todo = [j for j in work if not (parts / W._file_name(j)).exists()]
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ[name] = "1"
    pool = (ProcessPoolExecutor(s.processes, mp_context=multiprocessing.get_context("spawn"))
            if s.processes > 1 else None)
    started = time.time()
    failed: list[str] = []
    try:
        order = sorted(range(len(todo)), key=lambda i: (-("plasma" == todo[i].block), todo[i].seed, todo[i].job_id))
        args = [(todo[i], s, parts / W._file_name(todo[i])) for i in order]
        clock = time.time()
        for n, (job_id, seconds, error) in enumerate(W._map(pool, _worker_job, args), start=1):
            if error:
                failed.append(f"{job_id}: {error}")
                print(f"FAILED {job_id}: {error}", flush=True)
            if n % 20 == 0 or n == len(args) or n <= 3 or error:
                W._write_json(out_dir / "progress.json", {
                    "done": n, "of": len(args), "failed": len(failed), "elapsed_s": time.time() - clock,
                    "remaining_s_by_rate": (time.time() - clock) / n * (len(args) - n), "last_job_s": seconds})
    finally:
        if pool is not None:
            pool.shutdown(cancel_futures=True)

    rows: list[dict[str, Any]] = []
    for job in work:
        part = parts / W._file_name(job)
        if part.exists():
            rows += json.loads(part.read_text(encoding="utf-8"))
    windows = window_table(s)
    orbit: list[dict[str, Any]] = []
    try:
        for phi in (5.0, 10.0):
            for limit in LIMITS:
                win = {w["dip_deg"]: w["window_deg"][phi] for w in windows if w["limit"] == limit}
                got = orbit_fraction({d: (90.0 if math.isinf(v) else v) for d, v in win.items()}, dips_deg=s.dips_deg)
                orbit.append({"phi_deg": phi, "limit": limit, **got})
    except Exception as exc:  # noqa: BLE001 - the orbit share is a by-product; the study's rows stand without it
        print(f"orbit share not computed: {type(exc).__name__}: {exc}", flush=True)
    text, metrics = _report(rows, s, failed, windows, orbit)
    rows_path = out_dir / "wp5_sheet_rows.csv.gz"
    with gzip.open(rows_path, "wt", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(ROW_FIELDS))
        writer.writeheader()
        writer.writerows(rows)
    acc_path, rob_path, win_path = out_dir / "false_accept.csv", out_dir / "robust.csv", out_dir / "window.csv"
    _write_csv(acc_path, accept_table(rows))
    _write_csv(rob_path, robust_table(rows))
    _write_csv(win_path, [{"dip_deg": w["dip_deg"], "limit": w["limit"], "phi_max_meridian_deg": w["phi_max_meridian_deg"],
                           **{f"window_phi{p:g}_deg": v for p, v in w["window_deg"].items()},
                           **{f"aoa_psi{h:g}_deg": v for h, v in w["aoa_deg"].items()}} for w in windows])
    json_path = out_dir / "wp5_sheet.json"
    json_path.write_text(json.dumps({"settings": dataclasses.asdict(s), "metrics": metrics, "failed": failed,
                                     "orbit": orbit, "jobs": len(work), "wall_s_this_run": time.time() - started},
                                    indent=2, default=str), encoding="utf-8")
    return StudyResult(outputs=[rows_path, acc_path, rob_path, win_path, json_path], summary=text, metrics=metrics,
                       exit_code=1 if failed else 0)
