"""Layer: L1
WP: WP2, WP10
Claims: C2
Status: implemented (planar structures: a tilted layer and a bubble wall)
Requirements: SCI-25, INS-16

Echoes that return to the spacecraft from a direction other than straight below.

Andrew decided on 26 December 2026 that off-vertical echoes are inside the
dissertation and have to be modelled and characterized.  This module is the
truth side of that work (phase A1 of ``Plans/oblique_echo_plan``): it makes the
echoes, and the L3 flag of INS-16 and the L4 retrieval are tested against them.

The one model
-------------
Every structure here is a set of parallel planes of constant plasma frequency
whose normal makes an angle ``tilt_deg`` with the nadir.  A monostatic sounder
hears the plane family along the normal through its own position: a ray leaves
along ``n``, meets every plane at normal incidence, so it does not bend, and it
returns on itself where ``f_N(s) = f``.  With ``s`` the distance along the
normal the ordinary-wave group path is

    P'(f) = integral from 0 to s_r of ds / sqrt(1 - X(s)),    X = (f_N(s) / f)^2,

the same integral as the vertical case with ``s`` for the height, and the echo
arrives from the angle ``tilt_deg`` off the nadir.  The substitution
``s = s_r (1 - t^2)`` removes the square-root singularity at ``s_r`` as in
:func:`tss.l1_propagation.analytic.group_range_m`.  The two-way gain is the
vertical tier's :func:`~tss.l1_propagation.analytic.two_way_gain_db` on the group
path, with the absorption integrated along the same path, so the only
differences from a vertical row are the range, the absorption, the Doppler's
line of sight and the arrival angle.

``TiltedLayer``
    The vertical profile of the state, tilted about the column below the
    spacecraft.  A plane at normal distance ``d`` from the spacecraft is at
    vertical height ``d / cos(tilt)``, so ``P'`` is ``cos(tilt)`` times the
    vertical group path and the echo comes from ``tilt_deg`` off the nadir.
    This replaces the vertical trace, it does not add to it (``replaces_vertical``).

``BubbleWall``
    A depletion wall.  The spacecraft sits inside the depletion with the state's
    local density ``N_in``, the density across the wall rises to ``N_out =
    density_ratio * N_in`` over a scale length ``L`` (a tanh step centred at the
    normal distance ``D``), and the wall's normal is ``tilt_deg`` from the nadir
    (90 for a vertical wall, which is what a field-aligned sheet is at the
    magnetic equator).  Frequencies between the local plasma frequency and
    ``sqrt(density_ratio)`` times it reflect from the wall.  The group path is
    long at the lower edge, where the wave crawls through the depleted region
    (the same band-edge retardation as a vertical echo), falls to about the
    distance to the wall in the middle of the band, and rises again as the
    reflection moves into the wall.  Seen from the ambient side a wall does not reflect, because
    the density falls away from the ray, so only the inside view is modelled.
    These rows add to the vertical trace.

What the model leaves out, stated so that no result is read further than it goes
-------------------------------------------------------------------------------
* The plane is infinite and smooth, so the echo is a specular upper bound: a
  real wall has a finite extent, ripples and a Fresnel zone, which
  ``roughness_loss_db`` lets a study lower by a stated amount.  Nothing here says
  how strong a real wall echo is.
* Ordinary mode and no magnetic field in the dispersion.  That is exact for a
  ray across the field with the wave electric field along it, which is the case
  of a field-aligned wall at the magnetic equator, and approximate elsewhere.
  The X mode is not generated.
* The vertical gradient along the ray is neglected for the wall (the path stays
  at the spacecraft altitude, with the collision frequency there).  For a tilted
  wall that is the same simplification.
* Rows come from one structure at a time.  Two walls, a wall in a tilted layer
  and walls that move between sweeps are composed by the caller.

Rows are flagged ``"clutter:offvertical:<kind>"`` so that L2 synthesises them off
the dispersion trace and truth scoring ignores them, as for the clutter rows of
:mod:`tss.l1_propagation.clutter`.  ``EchoSet.aoa_deg`` carries the off-nadir
angle of arrival in degrees and the azimuth of the structure is in ``source``.
The L3 flag of INS-16 must not read the flag or ``aoa_deg``: they are truth.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Any

import numpy as np

from tss.constants import C_LIGHT, PLASMA_CONST
from tss.interfaces import EchoSet, IonosphereState, PlatformState
from tss.l1_propagation.absorption import NEPER_TO_DB, absorption_coefficient
from tss.l1_propagation.analytic import two_way_gain_db
from tss.l1_propagation.base import collision_frequency_at, density_at, plasma_frequency_at
from tss.l1_propagation.doppler import (
    closing_velocity_mps,
    doppler_shift_hz,
    refractive_index_at_platform,
)

__all__ = [
    "OFFVERTICAL_PREFIX",
    "TiltedLayer",
    "BubbleWall",
    "is_offvertical_flag",
    "short_dipole_two_way_db",
    "wall_echo_geometry",
    "off_vertical_echoes",
    "merge_off_vertical",
    "tilt_vertical_echoes",
    "OffVerticalInjector",
]

#: Flag prefix of a truth row that does not come from straight below.  It starts with ``clutter:`` on purpose, so
#: that L2 and the truth scorer, which key on that prefix, treat the row as off the vertical trace.
OFFVERTICAL_PREFIX = "clutter:offvertical:"

_N_PATH = 2000       # midpoint cells in t on the group-path and absorption integrals
_N_SCAN = 4000       # nodes on the scan for the first crossing of X = 1


def is_offvertical_flag(flag: Any) -> bool:
    """Whether an EchoSet row flag marks an off-vertical truth row."""
    return str(flag).startswith(OFFVERTICAL_PREFIX)


@dataclass(frozen=True)
class TiltedLayer:
    """The state's vertical profile with its isodensity planes tilted ``tilt_deg`` about the column below the spacecraft."""

    tilt_deg: float
    azimuth_deg: float = 0.0
    replaces_vertical: bool = True

    kind = "tilted_layer"

    def __post_init__(self) -> None:
        if not 0.0 <= self.tilt_deg < 90.0:
            raise ValueError("a tilted layer's tilt_deg must be in [0, 90)")


@dataclass(frozen=True)
class BubbleWall:
    """A planar depletion wall seen from inside the depletion.

    ``distance_m``
        Normal distance from the spacecraft to the centre of the wall.
    ``scale_length_m``
        Scale length ``L`` of the tanh step ``N(s) = N_in + (N_out - N_in) g(s)``, ``g`` running from 0 at the
        spacecraft to 1 far beyond the wall.
    ``density_ratio``
        ``N_out / N_in`` with ``N_in`` the state's density at the spacecraft.  Above 1.
    ``tilt_deg``
        Angle of the wall's normal from the nadir.  90 is a vertical wall.
    ``azimuth_deg``
        Azimuth of the normal's horizontal part, from north through east.
    ``roughness_loss_db``
        Extra two-way loss for a wall that is not an infinite smooth plane.  Zero is the specular upper bound.
    """

    distance_m: float
    scale_length_m: float = 10.0e3
    density_ratio: float = 10.0
    tilt_deg: float = 90.0
    azimuth_deg: float = 90.0
    roughness_loss_db: float = 0.0
    replaces_vertical: bool = False

    kind = "wall"

    def __post_init__(self) -> None:
        if self.distance_m <= 0.0 or self.scale_length_m <= 0.0:
            raise ValueError("distance_m and scale_length_m must be positive")
        if self.density_ratio <= 1.0:
            raise ValueError("density_ratio is N_out / N_in and must exceed 1: a wall reflects only from inside a depletion")
        if not 0.0 <= self.tilt_deg <= 90.0:
            raise ValueError("a wall's tilt_deg must be in [0, 90]")


Structure = TiltedLayer | BubbleWall


def short_dipole_two_way_db(tilt_deg: float, azimuth_deg: float, dipole_azimuth_deg: float) -> float:
    """Two-way pattern factor of a horizontal short dipole for an arrival from ``(tilt, azimuth)``, dB below broadside.

    The pattern of a short dipole is ``sin(psi)`` in field, ``psi`` the angle between the ray and the dipole axis,
    so the two-way power factor is ``40 log10 sin(psi)``.  Floored at -40 dB.  The nadir is broadside to a horizontal
    dipole, so a vertical echo has 0 dB and the factor is relative to it.
    """
    cos_psi = math.sin(math.radians(tilt_deg)) * math.cos(math.radians(azimuth_deg - dipole_azimuth_deg))
    sin_psi = math.sqrt(max(1.0 - cos_psi * cos_psi, 0.0))
    return float(max(40.0 * math.log10(max(sin_psi, 1e-12)), -40.0))


def _critical_density_m3(f_hz: float) -> float:
    """Electron density at which the plasma frequency equals ``f_hz``."""
    return (float(f_hz) / PLASMA_CONST) ** 2


def _profile(structure: Structure, state: IonosphereState, h_sat_m: float, *, interp: str = "linear"
             ) -> tuple[Callable[[np.ndarray], np.ndarray], Callable[[np.ndarray], np.ndarray], float]:
    """``(ne(s), nu(s), s_max)`` along the normal from the spacecraft."""
    if isinstance(structure, TiltedLayer):
        cos_t = math.cos(math.radians(structure.tilt_deg))
        h_bottom = float(np.min(np.asarray(state.alt_m, dtype=float)))
        nu_at = collision_frequency_at

        def ne_of_s(s: np.ndarray) -> np.ndarray:
            return density_at(state, h_sat_m - np.asarray(s, dtype=float) / cos_t, interp=interp)

        def nu_of_s(s: np.ndarray) -> np.ndarray:
            return nu_at(state, h_sat_m - np.asarray(s, dtype=float) / cos_t, interp=interp)

        return ne_of_s, nu_of_s, max(h_sat_m - h_bottom, 0.0) * cos_t

    n_in = float(density_at(state, h_sat_m, interp=interp))
    nu_sat = float(collision_frequency_at(state, h_sat_m, interp=interp))
    d, length = structure.distance_m, structure.scale_length_m
    n_out = structure.density_ratio * n_in
    t0 = math.tanh(-d / length)

    def ne_wall(s: np.ndarray) -> np.ndarray:
        g = (np.tanh((np.asarray(s, dtype=float) - d) / length) - t0) / (1.0 - t0)
        return n_in + (n_out - n_in) * g

    def nu_wall(s: np.ndarray) -> np.ndarray:
        return np.full(np.shape(s), nu_sat)

    return ne_wall, nu_wall, d + 10.0 * length


def _first_crossing(ne_of_s: Callable[[np.ndarray], np.ndarray], n_crit: float, s_max: float) -> float | None:
    """Smallest ``s`` in ``(0, s_max]`` with ``ne(s) = n_crit``, or ``None``.  The echo needs ``ne(0) < n_crit``."""
    if s_max <= 0.0:
        return None
    grid = np.linspace(0.0, s_max, _N_SCAN)
    ne = np.asarray(ne_of_s(grid), dtype=float)
    if ne[0] >= n_crit:
        return None
    above = np.nonzero(ne >= n_crit)[0]
    if above.size == 0:
        return None
    k = int(above[0])
    lo, hi = float(grid[k - 1]), float(grid[k])
    for _ in range(60):
        mid = 0.5 * (lo + hi)
        if float(ne_of_s(np.array([mid]))[0]) >= n_crit:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def _path(ne_of_s: Callable[[np.ndarray], np.ndarray], nu_of_s: Callable[[np.ndarray], np.ndarray],
          f_hz: float, s_r: float) -> tuple[float, float]:
    """One-way group path (m) and two-way absorption (dB) out to the reflection distance ``s_r``."""
    t = (np.arange(_N_PATH, dtype=float) + 0.5) / _N_PATH
    s = s_r * (1.0 - t**2)
    ne = np.asarray(ne_of_s(s), dtype=float)
    x = ne / _critical_density_m3(f_hz)
    jac = 2.0 * s_r * t
    p_group = float(np.sum(jac / np.sqrt(np.clip(1.0 - x, 1e-12, None))) / _N_PATH)
    kappa = absorption_coefficient(f_hz, ne, np.asarray(nu_of_s(s), dtype=float))
    one_way_np = float(np.sum(kappa * jac) / _N_PATH)
    return p_group, 2.0 * one_way_np * NEPER_TO_DB


def _direction_ned(tilt_deg: float, azimuth_deg: float) -> np.ndarray:
    """Unit vector from the spacecraft toward the structure, north-east-down."""
    th, az = math.radians(tilt_deg), math.radians(azimuth_deg)
    return np.array([math.sin(th) * math.cos(az), math.sin(th) * math.sin(az), math.cos(th)], dtype=float)


def wall_echo_geometry(
    state: IonosphereState,
    platform: PlatformState,
    structure: Structure,
    f_hz: float | np.ndarray,
    *,
    interp: str = "linear",
) -> dict[str, np.ndarray]:
    """Group path, reflection distance and altitude, absorption and arrival angle for each frequency.

    Returns arrays parallel to ``f_hz``: ``s_reflect_m`` (distance along the normal to the reflection point),
    ``p_group_m`` (one-way group path), ``absorption_db`` (two-way), ``reflection_alt_m``, ``aoa_deg`` (off-nadir
    angle, constant for a planar structure).  NaN where there is no echo: the frequency is at or below the local plasma
    frequency, or above the structure's highest reflecting frequency.
    """
    freqs = np.atleast_1d(np.asarray(f_hz, dtype=float))
    h_sat = float(platform.alt_m)
    ne_of_s, nu_of_s, s_max = _profile(structure, state, h_sat, interp=interp)
    cos_nadir = math.cos(math.radians(structure.tilt_deg))
    out = {k: np.full(freqs.shape, np.nan) for k in ("s_reflect_m", "p_group_m", "absorption_db", "reflection_alt_m")}
    for i, f in enumerate(freqs):
        s_r = _first_crossing(ne_of_s, _critical_density_m3(float(f)), s_max)
        if s_r is None:
            continue
        p_group, a_db = _path(ne_of_s, nu_of_s, float(f), s_r)
        out["s_reflect_m"][i] = s_r
        out["p_group_m"][i] = p_group
        out["absorption_db"][i] = a_db
        out["reflection_alt_m"][i] = h_sat - s_r * cos_nadir
    out["aoa_deg"] = np.where(np.isfinite(out["p_group_m"]), float(structure.tilt_deg), np.nan)
    return out


def off_vertical_echoes(
    state: IonosphereState,
    platform: PlatformState,
    freq_hz: np.ndarray,
    rng: np.random.Generator | None = None,
    *,
    structure: Structure,
    dipole_azimuth_deg: float | None = None,
    interp: str = "linear",
) -> EchoSet:
    """Echo set containing the off-vertical returns of one structure only.

    Meant to be added to the vertical echo set with :func:`merge_off_vertical`, so that a study can run with and without
    the structure and compare the two retrievals.  ``rng`` is accepted for the protocol and not drawn from: the model is
    deterministic.  ``dipole_azimuth_deg`` adds the two-way pattern of a horizontal short dipole along that azimuth
    (:func:`short_dipole_two_way_db`); left ``None``, no pattern is applied, as for the vertical rows.
    """
    del rng
    freqs = np.atleast_1d(np.asarray(freq_hz, dtype=float))
    geo = wall_echo_geometry(state, platform, structure, freqs, interp=interp)
    keep = np.isfinite(geo["p_group_m"])
    f_keep = freqs[keep]
    n = int(f_keep.size)

    h_sat = float(platform.alt_m)
    f_n_sat = float(plasma_frequency_at(state, h_sat, interp=interp))
    u = _direction_ned(structure.tilt_deg, structure.azimuth_deg)
    v_close = 0.0
    if platform.velocity_ned_mps is not None:
        v_close = closing_velocity_mps(np.asarray(platform.velocity_ned_mps, dtype=float), u)
    mu_sat = refractive_index_at_platform(f_keep, f_n_sat) if n else np.array([])
    doppler = np.asarray(doppler_shift_hz(v_close, f_keep, mu_sat=mu_sat), dtype=float) if n else np.array([])

    pattern = 0.0
    if dipole_azimuth_deg is not None:
        pattern = short_dipole_two_way_db(structure.tilt_deg, structure.azimuth_deg, float(dipole_azimuth_deg))
    extra_loss = float(getattr(structure, "roughness_loss_db", 0.0))
    amp = np.array([two_way_gain_db(float(f), float(p), float(a))
                    for f, p, a in zip(f_keep, geo["p_group_m"][keep], geo["absorption_db"][keep], strict=True)],
                   dtype=float)
    amp = amp + pattern - extra_loss

    flag = f"{OFFVERTICAL_PREFIX}{structure.kind}"
    delay = 2.0 * geo["p_group_m"][keep] / C_LIGHT
    source = (f"tss.l1_propagation.offvertical ({structure.kind}, tilt {structure.tilt_deg:g} deg, "
              f"azimuth {structure.azimuth_deg:g} deg"
              + (f", distance {structure.distance_m / 1e3:g} km, scale {structure.scale_length_m / 1e3:g} km, "
                 f"ratio {structure.density_ratio:g}" if isinstance(structure, BubbleWall) else "") + ")")
    return EchoSet(
        freq_hz=f_keep,
        mode=np.full(n, "O", dtype=object),
        group_delay_s=delay,
        amplitude_db=amp,
        absorption_db=geo["absorption_db"][keep],
        doppler_hz=doppler,
        aoa_deg=geo["aoa_deg"][keep],
        reflection_alt_m=geo["reflection_alt_m"][keep],
        flags=np.full(n, flag, dtype=object),
        source=source,
        phase_delay_s=delay.copy(),
    )


def merge_off_vertical(base: EchoSet, extra: EchoSet, *, replace_vertical: bool = False) -> EchoSet:
    """Add ``extra`` (from :func:`off_vertical_echoes`) to ``base``, the vertical echo set.

    With ``replace_vertical`` the base rows of the O mode that are real echoes (not evanescent, penetrating or
    clutter) are dropped first, which is what a tilted layer does: its echo is the vertical trace, shifted.  The X mode
    of a tilted layer is not generated, so its rows are dropped as well.
    """
    n0 = int(np.size(base.freq_hz))
    keep = np.ones(n0, dtype=bool)
    if replace_vertical:
        fl = np.asarray(base.flags, dtype=object) if base.flags is not None else np.array([""] * n0, dtype=object)
        keep = np.array([str(x).startswith("clutter:") for x in fl], dtype=bool)

    def cat(a: Any, b: Any, fill: Any = np.nan, dtype: Any = float) -> np.ndarray | None:
        if a is None and b is None:
            return None
        n_a, n_b = int(keep.sum()), int(np.size(extra.freq_hz))
        left = np.full(n_a, fill, dtype=dtype) if a is None else np.asarray(a)[keep]
        right = np.full(n_b, fill, dtype=dtype) if b is None else np.asarray(b)
        return np.concatenate([left, right])

    base_flags = base.flags if base.flags is not None else np.array([""] * n0, dtype=object)
    return replace(
        base,
        freq_hz=np.concatenate([np.asarray(base.freq_hz, dtype=float)[keep], np.asarray(extra.freq_hz, dtype=float)]),
        mode=np.concatenate([np.asarray(base.mode, dtype=object)[keep], np.asarray(extra.mode, dtype=object)]),
        group_delay_s=np.concatenate([np.asarray(base.group_delay_s, dtype=float)[keep],
                                      np.asarray(extra.group_delay_s, dtype=float)]),
        amplitude_db=np.concatenate([np.asarray(base.amplitude_db, dtype=float)[keep],
                                     np.asarray(extra.amplitude_db, dtype=float)]),
        absorption_db=np.concatenate([np.asarray(base.absorption_db, dtype=float)[keep],
                                      np.asarray(extra.absorption_db, dtype=float)]),
        doppler_hz=cat(base.doppler_hz, extra.doppler_hz),
        aoa_deg=cat(base.aoa_deg, extra.aoa_deg),
        reflection_alt_m=cat(base.reflection_alt_m, extra.reflection_alt_m),
        flags=np.concatenate([np.asarray(base_flags, dtype=object)[keep], np.asarray(extra.flags, dtype=object)]),
        phase_delay_s=cat(base.phase_delay_s if base.phase_delay_s is not None else base.group_delay_s,
                          extra.phase_delay_s if extra.phase_delay_s is not None else extra.group_delay_s),
        source=f"{base.source} + {extra.source}",
    )


def tilt_vertical_echoes(echoes: EchoSet, tilt_deg: float, azimuth_deg: float = 0.0) -> EchoSet:
    """A vertical tier's echo set with its isodensity planes tilted ``tilt_deg``: every echo row, O and X.

    The cos(tilt) law of :class:`TiltedLayer` holds for any planar-stratified path, so the group and phase delays and
    the absorption of each real echo row are multiplied by ``cos(tilt)``, the spreading gain follows the shorter range,
    and ``aoa_deg`` is the tilt.  Rows that are not echoes (evanescent, penetrating) and clutter rows are left alone.
    The Doppler of each row is kept as the vertical tier gave it: the change of the line of sight with the tilt is
    not modelled here.  Unlike :func:`off_vertical_echoes` this keeps the magnetoionic group delay and the X mode of
    the tier it is given, so a tilted-layer run through the chain has both traces.
    """
    c = math.cos(math.radians(float(tilt_deg)))
    n = int(np.size(echoes.freq_hz))
    flags = (np.asarray(echoes.flags, dtype=object) if echoes.flags is not None else np.array([""] * n, dtype=object))
    delay = np.asarray(echoes.group_delay_s, dtype=float)
    real = np.isfinite(delay) & np.array([str(x) == "" or str(x) == "x_group_delay_field_free" for x in flags], dtype=bool)
    amp = np.asarray(echoes.amplitude_db, dtype=float).copy()
    ab = np.asarray(echoes.absorption_db, dtype=float).copy()
    new_delay = delay.copy()
    new_delay[real] = delay[real] * c
    amp[real] = amp[real] - 20.0 * math.log10(c) + ab[real] * (1.0 - c)
    ab[real] = ab[real] * c
    phase = echoes.phase_delay_s
    new_phase = None if phase is None else np.where(real, np.asarray(phase, dtype=float) * c, np.asarray(phase, dtype=float))
    aoa = np.full(n, np.nan) if echoes.aoa_deg is None else np.asarray(echoes.aoa_deg, dtype=float).copy()
    aoa[real] = float(tilt_deg)
    return replace(echoes, group_delay_s=new_delay, amplitude_db=amp, absorption_db=ab, aoa_deg=aoa,
                   phase_delay_s=new_phase,
                   source=f"{echoes.source} + tilted layer ({tilt_deg:g} deg toward {azimuth_deg:g} deg)")


def subset_echoes(e: EchoSet, mask: np.ndarray) -> EchoSet:
    """The rows of ``e`` where ``mask`` is true (every per-row array is cut, ``interference`` is kept)."""
    m = np.asarray(mask, dtype=bool)

    def cut(a: Any) -> Any:
        return None if a is None else np.asarray(a)[m]

    return replace(e, freq_hz=cut(e.freq_hz), mode=cut(e.mode), group_delay_s=cut(e.group_delay_s),
                   amplitude_db=cut(e.amplitude_db), absorption_db=cut(e.absorption_db), doppler_hz=cut(e.doppler_hz),
                   aoa_deg=cut(e.aoa_deg), reflection_alt_m=cut(e.reflection_alt_m), flags=cut(e.flags),
                   phase_delay_s=cut(e.phase_delay_s))


class OffVerticalInjector:
    """A clutter-hook object that adds the off-vertical rows of one structure to the echo set.

    The pipeline calls ``augment(echoes, state, platform, freq_hz, rng)`` between L1 and L2 on whatever it holds as its
    clutter generator, so wrapping the real generator in this class puts a structure into a run without changing the
    pipeline.  A tilted layer scales the vertical tier's own rows (:func:`tilt_vertical_echoes`, O and X); a wall adds
    rows.  ``inner`` (a :class:`~tss.l1_propagation.clutter.ClutterGenerator`, or ``None``) runs first.  The
    off-vertical rows are added after it, so the clutter generator never sees them: its spread-F rows and its ground
    echo follow the vertical trace.  ``structure=None`` passes the inner generator's output through unchanged, which makes
    the level case of a comparison the same code path.

    ``keep`` (a wall only) is a function of the wall rows' frequencies in hertz that returns a boolean array; the rows where it
    is false are dropped before the merge.  It is how a study keeps only the wall echoes that ray tracing confirms
    (``oblique_a3`` with ``confirmed_by``).
    """

    def __init__(self, structure: Structure | None, inner: Any = None, *, dipole_azimuth_deg: float | None = None,
                 interp: str = "linear", keep: Any = None) -> None:
        self.keep = keep
        self.structure = structure
        self.inner = inner
        self.dipole_azimuth_deg = dipole_azimuth_deg
        self.interp = interp
        self.last_report: dict[str, Any] = {}

    def augment(self, echoes: EchoSet, state: IonosphereState, platform: PlatformState,
                freq_hz: np.ndarray, rng: np.random.Generator) -> EchoSet:
        out = echoes if self.inner is None else self.inner.augment(echoes, state, platform, freq_hz, rng)
        self.last_report = dict(getattr(self.inner, "last_report", {}) or {})
        if self.structure is None:
            self.last_report["offvertical_rows"] = 0
            return out
        if isinstance(self.structure, TiltedLayer):
            tilted = tilt_vertical_echoes(out, self.structure.tilt_deg, self.structure.azimuth_deg)
            self.last_report["offvertical_rows"] = int(np.count_nonzero(np.isfinite(np.asarray(tilted.aoa_deg))))
            return tilted
        extra = off_vertical_echoes(state, platform, freq_hz, structure=self.structure,
                                    dipole_azimuth_deg=self.dipole_azimuth_deg, interp=self.interp)
        if self.keep is not None and np.size(extra.freq_hz):
            extra = subset_echoes(extra, np.asarray(self.keep(np.asarray(extra.freq_hz, dtype=float)), dtype=bool))
        self.last_report["offvertical_rows"] = int(np.size(extra.freq_hz))
        return merge_off_vertical(out, extra)
