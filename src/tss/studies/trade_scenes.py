"""Layer: studies
WP: WP7
Claims: C2
Status: implemented
Requirements: INS-01a, SCI-05, SCI-07

The IRI scene sets of the WP7 trade study (design note of 24 December 2026, section 4, "The scene set for the
distributions"): for one altitude, orbit class and solar level, scenes drawn along the orbit with the band-edge sampler,
stratified by the plasma frequency at the spacecraft, with the profiles stored so that the chain runs never call MATLAB.

WHAT A SCENE SET IS
-------------------
``draw_scene_set`` samples the orbit class at the altitude with :meth:`tss.platform.orbits.CircularOrbit.sample` (the
sampler of ``tss study min_frequency``, seed 17 by default, so the same epochs and positions the band-edge run of Rev G
drew), asks an L0 backend (IRI-2020 through PHaRLAP, ``model: pharlap``) for the electron density profile of every sample
on the chain's altitude grid in one batch, and reduces each profile to the plasma frequency at the spacecraft.  Two things
come out of that draw.

* **Coverage of the orbit class's samples** (step 1 of the verdict of a distribution requirement): the share of the draw whose
  plasma frequency at the spacecraft is at or above the lower edge of the sweep (INS-01a), by
  (the definition of :func:`tss.studies.min_frequency.coverage_fraction`).  This is the band-edge sampler's number and not the chain's.
* **The scenes**: ``per_band`` scenes (default 20) in each band of the plasma frequency at the spacecraft, the bands of the
  budget tables (``tss.l4_retrieval.budget_tables.FN_BANDS_MHZ``: 0 to 0.33, 0.33 to 1.5, 1.5 to 2.5, 2.5 to 4 and 4 MHz or
  more).  Each scene carries a weight, the probability of its band in the draw divided by the scenes taken from the band, so
  that a share over the scenes is a share over the orbit class.  A band with fewer samples than ``per_band`` gives all of
  them and ``band_available`` says so.

The same scene set is used at every antenna length of the grid, so the antenna effect is a paired difference.

THE REPLAY TIER
---------------
:func:`replay_tier` is an L0 tier for one stored scene.  It answers ``state_at`` with the stored profile through the same
code as every other backend (``Backend.state_at``: electron temperature, collision frequency and the geomagnetic field at the
scene's own position and epoch), carrying IRI's own NmF2 and hmF2 that the batch call returned.  It refuses an altitude grid
other than the one the profile was drawn on, so a scene cannot be read off a grid it was not drawn on.  It is not registered
in the tier registry: it is a study's stand-in for a backend that has already been run, like ``MeasuredTopside``.

HONEST LIMITS
-------------
IRI is a monthly median model, so a scene is the model's answer for a place and time and not a measurement.  With a user R12
(solar minimum 10, maximum 120) the year of the epoch is inert and only the season and local time matter.  The draw is of
``n_draw`` samples (20,000 by default, the band-edge run's size) so that a coverage near 95 per cent has a binomial standard
error of about 0.15 points.
"""

from __future__ import annotations

import datetime as dt
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

BAND_EDGE_HZ = 0.33e6
"""The lower end of the sweep (INS-01a): the start inside the band needs a plasma frequency at the spacecraft at or above it."""
EPOCH0 = "2015-01-01T00:00:00"
"""The epoch of the band-edge plan; with a user R12 it only sets the season."""
_SOLAR_R12 = {"min": 10.0, "max": 120.0}
"""R12 of the two solar levels of the grid (design note, section 3.1)."""


def bands_mhz() -> tuple[tuple[float, float], ...]:
    """The plasma-frequency bands of the budget tables, MHz."""
    from tss.l4_retrieval.budget_tables import FN_BANDS_MHZ

    return tuple(FN_BANDS_MHZ)


def band_index(fn_hz: np.ndarray) -> np.ndarray:
    """The band (0 to 4) of each plasma frequency in Hz, -1 where it is not finite."""
    fn = np.asarray(fn_hz, dtype=float)
    out = np.full(fn.shape, -1, dtype=int)
    for k, (lo, hi) in enumerate(bands_mhz()):
        out[np.isfinite(fn) & (fn / 1e6 >= lo) & (fn / 1e6 < hi)] = k
    return out


def solar_r12(solar: str) -> float:
    """R12 for ``min`` or ``max``."""
    try:
        return _SOLAR_R12[str(solar)]
    except KeyError:
        raise ValueError(f"solar must be one of {sorted(_SOLAR_R12)}, got {solar!r}") from None


@dataclass
class SceneSet:
    """The scenes of one altitude, orbit class and solar level, with the draw they came from."""

    altitude_km: float
    orbit_class: str
    solar: str
    r12: float
    seed: int
    n_draw: int
    n_finite: int
    covered: int
    per_band: int
    alt_grid_m: np.ndarray
    band_prob: np.ndarray
    band_available: np.ndarray
    lat_deg: np.ndarray
    lon_deg: np.ndarray
    epoch: list[str]
    fn_sat_hz: np.ndarray
    band: np.ndarray
    weight: np.ndarray
    ne: np.ndarray
    extra: np.ndarray
    extra_columns: tuple[str, ...] = field(default_factory=tuple)
    label: str = ""
    #: How the scenes were shared among the bands: ``equal`` (``per_band`` each, the pilot's rule) or ``proportional``
    #: (``total`` scenes shared by band probability with at least ``floor`` in each band that has scenes).
    allocation: str = "equal"
    total: int = 0
    floor: int = 0

    @property
    def n_scenes(self) -> int:
        return int(self.ne.shape[0])

    @property
    def coverage(self) -> float:
        """The share of the draw at or above the band edge."""
        return self.covered / self.n_finite if self.n_finite else float("nan")

    @property
    def started(self) -> np.ndarray:
        """Which scenes have a plasma frequency at the spacecraft at or above the band edge: where the retrieval starts."""
        return np.asarray(self.fn_sat_hz, dtype=float) >= BAND_EDGE_HZ

    def name(self) -> str:
        return f"{self.orbit_class.lower()}_{int(round(self.altitude_km))}km_{self.solar}"

    def describe(self) -> dict[str, Any]:
        """JSON-serialisable record of the draw, for the manifest."""
        return {"name": self.name(), "altitude_km": self.altitude_km, "orbit_class": self.orbit_class, "solar": self.solar,
                "r12": self.r12, "seed": self.seed, "n_draw": self.n_draw, "n_finite": self.n_finite,
                "covered": self.covered, "coverage": self.coverage, "per_band": self.per_band,
                "band_prob": [float(x) for x in self.band_prob], "band_available": [int(x) for x in self.band_available],
                "scenes_per_band": [int(np.sum(self.band == k)) for k in range(len(self.band_prob))],
                "n_scenes": self.n_scenes, "label": self.label,
                **({"allocation": self.allocation, "total": self.total, "floor": self.floor}
                   if self.allocation != "equal" else {})}

    def save(self, path: str | Path) -> None:
        np.savez_compressed(
            path, altitude_km=self.altitude_km, orbit_class=self.orbit_class, solar=self.solar, r12=self.r12,
            seed=self.seed, n_draw=self.n_draw, n_finite=self.n_finite, covered=self.covered, per_band=self.per_band,
            alt_grid_m=self.alt_grid_m, band_prob=self.band_prob, band_available=self.band_available,
            lat_deg=self.lat_deg, lon_deg=self.lon_deg, epoch=np.array(self.epoch), fn_sat_hz=self.fn_sat_hz,
            band=self.band, weight=self.weight, ne=self.ne, extra=self.extra,
            extra_columns=np.array(self.extra_columns), label=self.label,
            allocation=self.allocation, total=self.total, floor=self.floor)

    @classmethod
    def load(cls, path: str | Path) -> SceneSet:
        z = np.load(path, allow_pickle=False)
        return cls(
            altitude_km=float(z["altitude_km"]), orbit_class=str(z["orbit_class"]), solar=str(z["solar"]),
            r12=float(z["r12"]), seed=int(z["seed"]), n_draw=int(z["n_draw"]), n_finite=int(z["n_finite"]),
            covered=int(z["covered"]), per_band=int(z["per_band"]), alt_grid_m=z["alt_grid_m"], band_prob=z["band_prob"],
            band_available=z["band_available"], lat_deg=z["lat_deg"], lon_deg=z["lon_deg"],
            epoch=[str(e) for e in z["epoch"]], fn_sat_hz=z["fn_sat_hz"], band=z["band"], weight=z["weight"], ne=z["ne"],
            extra=z["extra"], extra_columns=tuple(str(c) for c in z["extra_columns"]), label=str(z["label"]),
            allocation=str(z["allocation"]) if "allocation" in z else "equal",
            total=int(z["total"]) if "total" in z else 0, floor=int(z["floor"]) if "floor" in z else 0)


def _iso(when: dt.datetime) -> str:
    return when.strftime("%Y-%m-%dT%H:%M:%SZ")


def allocate_counts(available: Any, prob: Any, *, rule: str = "equal", per_band: int = 20, total: int = 100,
                    floor: int = 5) -> np.ndarray:
    """How many scenes each band gets.

    ``equal``: ``min(per_band, available)`` in every band, the rule of the P2 pilot.

    ``proportional``: ``total`` scenes shared by the band probabilities ``prob``, with at least ``min(floor, available)``
    in every band that has scenes and at most ``available``.  A band whose proportional share is below the floor is held
    at the floor and the rest share what remains (so the weights, which are the band probability over its scenes, are
    equal outside the floor bands).  Fractions go by the largest remainder.  Where the floors alone come to more than
    ``total`` every band gets its floor, and the set is larger than ``total``.
    """
    avail = np.asarray(available, dtype=int)
    p = np.asarray(prob, dtype=float)
    if rule == "equal":
        return np.minimum(avail, int(per_band))
    if rule != "proportional":
        raise ValueError(f"allocation rule must be 'equal' or 'proportional', got {rule!r}")
    nb = avail.size
    lo = np.minimum(int(floor), avail)
    n = np.zeros(nb, dtype=int)
    fixed = avail <= 0
    free = ~fixed
    for _ in range(nb + 1):
        left = int(total) - int(n[fixed].sum())
        pf = p[free].sum()
        if not free.any() or pf <= 0.0:
            break
        ideal = np.where(free, p / pf * left, 0.0)
        low = free & (ideal < lo)
        high = free & (ideal > avail)
        if not (low.any() or high.any()):
            break
        n[low], n[high & ~low] = lo[low], avail[high & ~low]
        fixed = fixed | low | high
        free = ~fixed
    left = int(total) - int(n[fixed].sum())
    if free.any() and left > 0 and p[free].sum() > 0.0:
        ideal = np.where(free, p / p[free].sum() * left, 0.0)
        base = np.floor(ideal).astype(int)
        base = np.where(free, np.minimum(np.maximum(base, lo), avail), n)
        order = np.argsort(-(ideal - np.floor(ideal)))
        n = np.where(free, base, n)
        short = int(total) - int(n.sum())
        for k in order:
            if short <= 0:
                break
            if free[k] and n[k] < avail[k]:
                n[k] += 1
                short -= 1
    elif free.any():
        n = np.where(free, lo, n)
    return n


def effective_size(prob: Any, counts: Any, *, started_from: int = 1) -> float:
    """Kish's effective size ``(sum w)^2 / sum w^2`` of the scenes of bands ``started_from`` upward.

    The weight of a scene is its band probability over the scenes taken in that band (bands 1 to 4 are where the
    retrieval starts).  It is what the share verdict of a cell has to work with.
    """
    p = np.asarray(prob, dtype=float)[started_from:]
    n = np.asarray(counts, dtype=float)[started_from:]
    ok = n > 0
    sw = float(np.sum(p[ok]))
    sw2 = float(np.sum(n[ok] * (p[ok] / n[ok]) ** 2))
    return sw * sw / sw2 if sw2 > 0.0 else 0.0


def draw_scene_set(backend: Any, *, altitude_km: float, orbit_class: str, solar: str, alt_grid_m: np.ndarray,
                   n_draw: int = 20000, per_band: int = 20, seed: int = 17, epoch0: str = EPOCH0,
                   duration_days: float = 365.25, chunk: int = 20000, allocation: str = "equal", total: int = 100,
                   floor: int = 5, extend_total: int = 0) -> SceneSet:
    """Draw the orbit class's samples, run ``backend`` over them in batches and keep ``per_band`` scenes per band.

    ``allocation="proportional"`` shares ``total`` scenes by band probability with ``floor`` at least in each band
    (:func:`allocate_counts`) instead; ``per_band`` is then not used.

    ``extend_total`` (proportional only) makes the set a superset of the set drawn with ``total=extend_total`` at the same seed: the
    scenes of that smaller set are picked exactly as before (same random stream, so they are the stored ones), and each band's
    further scenes are drawn without replacement from the members it left, from a second stream (``seed + 2``).  Each band keeps a uniform random
    sample, so the band weights (band probability over its scenes) stay valid.  A band with fewer scenes in the larger allocation than in the smaller
    one raises ``ValueError``.

    ``backend`` is an L0 backend with ``profiles(lat, lon, when, alt_grid_m)`` and, optionally, ``extra`` (the per-point
    IRI quantities of the last call; collected chunk by chunk).  The orbit sample is the band-edge sampler's, so a draw at
    ``seed=17`` with ``n_draw=20000`` has the epochs and positions of the Rev G run at the same altitude and class.
    """
    from tss.constants import plasma_frequency
    from tss.l0_ionosphere.backends import EXTRA_COLUMNS
    from tss.platform.orbits import orbit_classes

    h_sat = float(altitude_km) * 1e3
    alt = np.asarray(alt_grid_m, dtype=float)
    if alt.max() < h_sat:
        raise ValueError("the altitude grid does not reach the spacecraft altitude")
    orbit = orbit_classes(h_sat)[str(orbit_class)]
    s = orbit.sample(int(n_draw), duration_days=duration_days, seed=int(seed))
    start = dt.datetime.fromisoformat(str(epoch0).replace("Z", ""))
    when = [start + dt.timedelta(seconds=float(t)) for t in s["t_seconds"]]
    n = int(n_draw)
    ne = np.empty((n, alt.size))
    extra_parts: list[np.ndarray] = []
    for a in range(0, n, int(chunk)):
        b = min(a + int(chunk), n)
        ne[a:b] = backend.profiles(s["lat_deg"][a:b], s["lon_deg"][a:b], when[a:b], alt)
        ex = getattr(backend, "extra", None)
        if ex is not None:
            ex = np.atleast_2d(np.asarray(ex, dtype=float))
            if ex.shape[0] != b - a:
                raise RuntimeError(f"the backend returned {ex.shape[0]} extra rows for a chunk of {b - a} profiles")
            extra_parts.append(ex)
    extra = np.vstack(extra_parts) if len(extra_parts) == math.ceil(n / int(chunk)) else np.full((n, len(EXTRA_COLUMNS)), np.nan)
    i_sat = int(np.argmin(np.abs(alt - h_sat)))
    with np.errstate(invalid="ignore"):
        fn = plasma_frequency(np.where(ne[:, i_sat] > 0.0, ne[:, i_sat], np.nan))
    band = band_index(fn)
    finite = np.isfinite(fn)
    n_finite = int(finite.sum())
    covered = int(np.sum(fn[finite] >= BAND_EDGE_HZ))
    rng = np.random.default_rng(int(seed) + 1)
    nb = len(bands_mhz())
    pick: list[int] = []
    avail = np.zeros(nb, dtype=int)
    prob = np.zeros(nb)
    weight_of: dict[int, float] = {}
    for k in range(nb):
        avail[k] = int(np.sum(band == k))
        prob[k] = avail[k] / n_finite if n_finite else 0.0
    counts = allocate_counts(avail, prob, rule=allocation, per_band=int(per_band), total=int(total), floor=int(floor))
    base = counts
    rng_more = np.random.default_rng(int(seed) + 2)
    if extend_total:
        if allocation != "proportional":
            raise ValueError("extend_total needs the proportional allocation")
        base = allocate_counts(avail, prob, rule=allocation, per_band=int(per_band), total=int(extend_total), floor=int(floor))
        if np.any(base > counts):
            raise ValueError(f"the allocation of {total} scenes has a band with fewer scenes than that of {extend_total}")
    for k in range(nb):
        members = np.flatnonzero(band == k)
        if not members.size:
            continue
        take = np.sort(rng.choice(members, size=int(base[k]), replace=False))
        if counts[k] > base[k]:
            more = rng_more.choice(np.setdiff1d(members, take), size=int(counts[k] - base[k]), replace=False)
            take = np.sort(np.concatenate([take, more]))
        pick += [int(i) for i in take]
        for i in take:
            weight_of[int(i)] = prob[k] / take.size
    pick.sort()
    idx = np.array(pick, dtype=int)
    return SceneSet(
        altitude_km=float(altitude_km), orbit_class=str(orbit_class), solar=str(solar), r12=solar_r12(solar), seed=int(seed),
        n_draw=n, n_finite=n_finite, covered=covered, per_band=int(per_band), alt_grid_m=alt, band_prob=prob,
        band_available=avail, lat_deg=np.asarray(s["lat_deg"], dtype=float)[idx], lon_deg=np.asarray(s["lon_deg"], dtype=float)[idx],
        epoch=[_iso(when[i]) for i in idx], fn_sat_hz=fn[idx], band=band[idx], weight=np.array([weight_of[int(i)] for i in idx]),
        ne=ne[idx], extra=extra[idx], extra_columns=tuple(EXTRA_COLUMNS), label=str(getattr(backend, "label", "")),
        allocation=str(allocation), total=int(total) if allocation != "equal" else 0, floor=int(floor) if allocation != "equal" else 0)


# -- the replay tier ------------------------------------------------------------------------------

_REPLAY_CLASS: Any = None


def _replay_class() -> Any:
    global _REPLAY_CLASS
    if _REPLAY_CLASS is not None:
        return _REPLAY_CLASS
    from tss.l0_ionosphere.backends import Backend

    class ReplayIonosphere(Backend):
        """One stored scene of a :class:`SceneSet`, as an L0 tier (not registered)."""

        provenance = "a stored profile of a batch IRI-2020 call (tss.studies.trade_scenes)"

        def __init__(self, scene: SceneSet, i: int, *, geomagnetic_model: str = "auto") -> None:
            super().__init__(geomagnetic_model=geomagnetic_model)
            self.alt_grid_m = np.asarray(scene.alt_grid_m, dtype=float)
            self.ne_row = np.asarray(scene.ne[i], dtype=float)
            self.lat_deg = float(scene.lat_deg[i])
            self.lon_deg = float(scene.lon_deg[i])
            self.extra_row = np.asarray(scene.extra[i], dtype=float)
            self.extra_columns = tuple(scene.extra_columns)
            self.extra = self.extra_row[None, :]
            self.label = f"{scene.label} scene {i} of {scene.name()}"

        def profiles(self, lat_deg, lon_deg, when, alt_grid_m, **opts):  # noqa: ANN001, ARG002
            alt = np.asarray(alt_grid_m, dtype=float)
            if alt.shape != self.alt_grid_m.shape or not np.allclose(alt, self.alt_grid_m):
                raise ValueError("a stored scene can only be read on the altitude grid it was drawn on")
            return self.ne_row[None, :].copy()

        def _extra_for_point(self, index: int) -> dict[str, float]:
            from tss.constants import plasma_frequency

            out = {name: float(self.extra_row[j]) for j, name in enumerate(self.extra_columns)
                   if np.isfinite(self.extra_row[j])}
            if np.isfinite(out.get("nmf2", np.nan)):
                out["fof2_hz"] = float(plasma_frequency(out["nmf2"]))
            return out

        def describe(self) -> dict[str, Any]:
            return {"name": "replay_iri_scene", "label": self.label, "lat_deg": self.lat_deg, "lon_deg": self.lon_deg}

    _REPLAY_CLASS = ReplayIonosphere
    return _REPLAY_CLASS


def replay_tier(scene: SceneSet, i: int, *, geomagnetic_model: str = "auto") -> Any:
    """The L0 tier of scene ``i`` of ``scene``."""
    return _replay_class()(scene, int(i), geomagnetic_model=geomagnetic_model)
