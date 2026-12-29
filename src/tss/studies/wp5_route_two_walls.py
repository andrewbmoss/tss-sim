"""Layer: studies
WP: WP5
Claims: C3
Status: implemented
Requirements: SCI-23

WP5 Phase 6c, depletion walls: how well the entry edge of a depletion is placed from
the sweep sequence of one pass, and what that gives for the drift between two passes
(``docs/route-two.md``, "Depletion walls").

WHAT IS RUN
-----------
A depletion with walls (:class:`WalledDepletion`) in each of the six Chapman
ionospheres of ``wp4_campaign``, clutter on.  A pass is ``sweeps`` consecutive A1
ionograms, back to back, across the entry edge.  The edge falls at a random place
against the sweep grid and, by up to ``jitter`` sweeps either way, at a random place
in the window.  Within a sweep the spacecraft moves about one sweep spacing,
so each sounding frequency is sounded where the spacecraft is at that moment
(:func:`sweep_echoes`).  Every ionogram goes through L1 to L4 and the depletion screen
of WP6 P5, with the tracker's trace (the default) and with the second reading.

Each case has two passes of the same depletion, independent in noise and in the place
of the sweeps.  A share of the cases has a further second pass in which the width has
changed by 10 or 20 per cent about the same centre.

The equatorial evening, where the bubbles are, has 120 cases and is the headline; the
other profiles have 40, and the pool of the six takes 40 of each.

For a rigid depletion the drift speed cancels: the second pass sounds the same
structure from random places, wherever it has moved to.  A few cases check that by
running the second pass again with the depletion actually moved.

WHAT IS COUNTED
---------------
Per sweep, whether the screen flags a crossing, against the sweep's place.  Per pass,
the edge from the flags by three rules (:func:`edge_estimate`): the first flagged
sweep, the first of two flagged in a row, and the change point, on which the verdict
rests.  Beside them ``blind``
takes the middle of the window whatever the flags say: a detector has to beat it.  Per pair, the drift
error ``(e2 - e1) / dt``, ``e`` the edge error against a rigid structure.  The share of all pairs within 50 and 25 m/s
counts the pairs lost to a missed edge.

WHAT IS NOT DONE
----------------
The window of each pass holds the true edge: finding the depletion along the track is
not scored, only placing its edge.  The L1 tier sounds at vertical incidence, so there
is no oblique echo from a wall.  The track crosses the wall at right angles (orbit
classes O2 and O3; a high-inclination track runs nearly along a field-aligned wall), ionograms are back to back (no drift or
Doppler dwells between them), and the sweep's position is known exactly.

RUNNING
-------
``tss study wp5_route_two_walls --out results/wp5_route_two_walls --strict``.  A
``wp5_route_two_walls`` configuration block sets :class:`Settings`' fields.

``configuration`` names the orbit and antenna (default ``leo_500km_single``, the pinned runs) and ``profiles`` the
Chapman profiles to run (default all six).  The 900 km check of WP7 uses ``wp7_a1_900km_5m`` and the equatorial
evening alone.

A long run can be stopped and resumed: set ``checkpoint`` in the configuration block to a JSON-lines path,
and each finished ionogram is kept there.  A rerun with the same settings skips them and gives the rows of an
uninterrupted run.  A checkpoint written under other settings is refused.
"""

from __future__ import annotations

import csv
import dataclasses
import io
import json
import math
import os
import time
import zlib
from collections.abc import Mapping, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import R_EARTH_M
from tss.studies import StudyResult, register_study
from tss.studies.jobs import record_seeds

CONFIGS = ("trace", "second")
"""The screen on the tracker's trace (the default) and on the second reading."""
READINGS = ("trace", "truth")
"""What the ``second`` setting judges: the second reading of the trace (the default), or, as a diagnostic, the true O trace."""
RULES = ("first", "two", "change", "blind")
"""The edge from the flags: first flagged sweep, first of two in a row, change point; ``blind`` ignores them."""
VERDICT_RULE = "change"
"""The rule the SCI-23 verdict rests on, chosen before the full run."""
THRESHOLD_MPS = 50.0
GOAL_MPS = 25.0
_TANH_10_90 = 2.0 * math.atanh(0.8)


@dataclass(frozen=True)
class Settings:
    """The study's numbers; the ``wp5_route_two_walls`` configuration block overrides them."""

    seed: int = 20261213
    seeds: int = 40                   # cases of each profile, and of each in the pool
    headline_profile: str = "eq_evening_max"
    headline_seeds: int = 120         # cases of the headline profile
    processes: int | None = None
    sweeps: int = 9
    jitter: int = 2                   # sweeps either way the window sits off the edge
    speed_mps: float = 7500.0         # SCI-09 and SCI-17: 4.26 s is 32 km
    width_m: float = 300.0e3
    wall_min_m: float = 10.0e3        # 10 to 90 per cent of the wall
    wall_max_m: float = 50.0e3
    position_chunks: int = 8          # places within a sweep at which L1 sounds
    evolve_share: float = 0.6         # of the cases; 30 per cent more passes
    evolve: tuple[float, ...] = (0.1, -0.1, 0.2, -0.2)
    dts_min: tuple[float, ...] = (4.4, 8.7, 10.0)
    shift_cases: int = 4              # per profile, run again with the depletion moved
    shift_mps: float = 250.0          # the fastest of SCI-23's drifts
    shift_dt_min: float = 10.0
    checkpoint: str | None = None     # JSON-lines file: finished ionograms are kept here and not run again
    configuration: str = "leo_500km_single"   # the orbit and antenna; WP7 runs the check at 900 km (wp7_a1_900km_5m)
    profiles: tuple[str, ...] | None = None   # the Chapman profiles to run; None is all six
    noise: bool = True                # False: no thermal noise and no clutter (a WP7 diagnostic, 27 December 2026)
    reading: str = "trace"            # "truth": ``second`` is the screen on the true O trace, not the second reading


def settings(config: Mapping[str, Any]) -> Settings:
    """:class:`Settings` from the study configuration."""
    given = dict(config.get("wp5_route_two_walls", {}) or {})
    unknown = set(given) - {f.name for f in dataclasses.fields(Settings)}
    if unknown:
        raise ValueError(f"unknown wp5_route_two_walls keys {sorted(unknown)}")
    for key, value in given.items():
        if isinstance(value, list):
            given[key] = tuple(value)
    out = Settings(**given)
    from tss.studies import wp4_campaign as w4

    if out.profiles is not None and not set(out.profiles) <= set(w4.PROFILES):
        raise ValueError(f"unknown profiles {sorted(set(out.profiles) - set(w4.PROFILES))}")
    if out.reading not in READINGS:
        raise ValueError(f"reading must be one of {READINGS}, not {out.reading!r}")
    if out.sweeps < 3 or out.sweeps % 2 == 0:
        raise ValueError("sweeps must be odd and at least 3")
    if not 0 <= out.jitter < (out.sweeps - 1) // 2:
        raise ValueError("jitter must leave a sweep on each side of the edge")
    return out


# -- the truth -----------------------------------------------------------------------------


def wall_share(x_m: Any, width_m: float, wall_m: float) -> np.ndarray:
    """The depth of the depletion at ``x_m`` along the track, as a share of its full depth.

    ``x_m`` is from the entry edge, where the share is one half.  Each wall goes from
    10 to 90 per cent over ``wall_m``, and the exit edge is ``width_m`` further on.
    """
    a = float(wall_m) / _TANH_10_90
    x = np.asarray(x_m, dtype=float)
    return 0.5 * (np.tanh(x / a) - np.tanh((x - float(width_m)) / a))


class WalledDepletion:
    """An L0 tier with a walled depletion cut out of another tier's state.

    As :class:`~tss.studies.wp6_depletion.BiteOut` in height; along the track (east,
    from ``edge_lon_deg``) it has a flat floor and two walls in place of the Gaussian
    envelope.
    """

    name = "walled_depletion"
    layer = "l0"

    def __init__(self, inner: Any, *, decades: float, half_height_m: float, centre_alt_m: float,
                 edge_lon_deg: float, lat_deg: float, width_m: float, wall_m: float) -> None:
        self.inner = inner
        self.decades = float(decades)
        self.half_height_m = float(half_height_m)
        self.centre_alt_m = float(centre_alt_m)
        self.edge_lon_deg = float(edge_lon_deg)
        self.lat_deg = float(lat_deg)
        self.width_m = float(width_m)
        self.wall_m = float(wall_m)

    def x_of(self, lon_deg: float) -> float:
        dlon = (float(lon_deg) - self.edge_lon_deg + 180.0) % 360.0 - 180.0
        return float(np.radians(dlon) * R_EARTH_M * np.cos(np.radians(self.lat_deg)))

    def state_at(self, lat_deg: float, lon_deg: float, epoch: str, alt_m: np.ndarray) -> Any:
        base = self.inner.state_at(lat_deg, lon_deg, epoch, alt_m)
        share = float(wall_share(self.x_of(lon_deg), self.width_m, self.wall_m))
        g = np.exp(-(((np.asarray(base.alt_m, dtype=float) - self.centre_alt_m) / self.half_height_m) ** 2))
        factor = 1.0 - (1.0 - 10.0 ** (-self.decades)) * share * g
        return dataclasses.replace(base, ne=base.ne * factor,
                                   source=f"{base.source} + walled_depletion({self.decades:g} decades)")

    def describe(self) -> Mapping[str, Any]:
        return {"layer": "l0", "name": self.name, "decades": self.decades, "half_height_m": self.half_height_m,
                "centre_alt_m": self.centre_alt_m, "edge_lon_deg": self.edge_lon_deg, "lat_deg": self.lat_deg,
                "width_m": self.width_m, "wall_m": self.wall_m, "inner": dict(self.inner.describe())}


# -- cases and passes ----------------------------------------------------------------------


def _seed(s: Settings, *parts: Any) -> int:
    return zlib.crc32("|".join([str(s.seed), *(str(p) for p in parts)]).encode())


def draw_case(profile: str, n: int, s: Settings) -> dict[str, Any]:
    """The depletion of one profile and seed, and where its passes' sweeps fall."""
    from tss.studies import wp4_campaign as w
    from tss.studies.wp6_depletion import SPACECRAFT_ALT_M

    hm, hp = w.PROFILES[profile][3], w.PROFILES[profile][4]
    rng = np.random.default_rng(_seed(s, "case", profile, n))
    hmf2 = min(hm + rng.uniform(-3.0e4, 3.0e4), SPACECRAFT_ALT_M - 6.0e4)
    half = min(rng.uniform(2.0e4, 5.0e4), (SPACECRAFT_ALT_M - hmf2) / 2.5)
    return {"profile": profile, "seed": n, "hmf2_m": float(hmf2), "scale_m": float(hp * rng.uniform(0.8, 1.2)),
            "decades": float(rng.uniform(1.0, 3.0)), "half_height_m": float(half),
            "centre_alt_m": float(rng.uniform(hmf2 + half, SPACECRAFT_ALT_M - half)),
            "wall_m": float(rng.uniform(s.wall_min_m, s.wall_max_m)),
            "phase1": float(rng.uniform()), "phase2": float(rng.uniform()),
            "offset1": int(rng.integers(-s.jitter, s.jitter + 1)),
            "offset2": int(rng.integers(-s.jitter, s.jitter + 1))}


def passes_of(case: Mapping[str, Any], index: int, s: Settings) -> list[dict[str, Any]]:
    """The passes of one case: two of the rigid depletion, and for some a second one again.

    ``index`` numbers the cases of one profile.  A share of the cases repeats the second pass with the width
    changed (``evolved``), and the first ``shift_cases`` repeat it with the depletion moved (``shifted``).
    Both keep the second pass's sweeps and noise, so they differ by the change alone.
    """
    second = {"evolve": 0.0, "phase": case["phase2"], "offset": case["offset2"]}
    out = [{"pass": "first", "evolve": 0.0, "phase": case["phase1"], "offset": case["offset1"]},
           {"pass": "second", **second}]
    share = float(s.evolve_share)
    if s.evolve and int((index + 1) * share) > int(index * share):
        k = int(index * share)
        out.append({**second, "pass": "evolved",
                    "evolve": float(s.evolve[(k + list_index(case)) % len(s.evolve)])})
    if index < s.shift_cases:
        out.append({**second, "pass": "shifted",
                    "shift_m": float(s.shift_mps) * 60.0 * float(s.shift_dt_min)})
    return out


def list_index(case: Mapping[str, Any]) -> int:
    """The profile's place in the campaign's list, so that the changes are spread over the profiles."""
    from tss.studies import wp4_campaign as w

    return list(w.PROFILES).index(case["profile"])


def sweep_centres_m(phase: float, spacing_m: float, n: int, offset: int = 0) -> np.ndarray:
    """Where the middle of each sweep of a pass is, from the entry edge of the rigid depletion.

    The middle sweep is ``offset`` spacings past the edge, within half a spacing; ``phase`` in [0, 1) says where.
    """
    k = np.arange(n) - (n - 1) // 2
    return (k + int(offset) + float(phase) - 0.5) * float(spacing_m)


def evolved_geometry(width_m: float, wall_m: float, evolve: float) -> tuple[float, float, float]:
    """``(entry edge, width, wall)`` after the width has changed by ``evolve`` about the same centre."""
    width = float(width_m) * (1.0 + float(evolve))
    return 0.5 * (float(width_m) - width), width, float(wall_m) * (1.0 + float(evolve))


# -- one sweep -----------------------------------------------------------------------------


def _join_echoes(parts: Sequence[Any]) -> Any:
    n = [np.shape(p.freq_hz)[0] for p in parts]
    cut: dict[str, Any] = {}
    for f in dataclasses.fields(parts[0]):
        v = getattr(parts[0], f.name)
        if isinstance(v, np.ndarray) and v.shape[:1] == (n[0],):
            cut[f.name] = np.concatenate([getattr(p, f.name) for p in parts])
    return dataclasses.replace(parts[0], **cut)


def sweep_echoes(l1: Any, l0: Any, platform: Any, freq_hz: np.ndarray, sweep: Any, *, x_mid_m: float,
                 speed_mps: float, chunks: int, epoch: str, alt_m: np.ndarray, edge_lon_deg: float,
                 rng: np.random.Generator) -> Any:
    """The echoes of one sweep, each frequency sounded where the spacecraft is when it is sent.

    The sweep's frequencies are split by their time of transmission into ``chunks`` equal parts of the sweep,
    and L1 sounds each part at the middle of its time.  ``x_mid_m`` is the spacecraft's place at mid sweep.
    """
    from tss import sweep_law

    duration = sweep_law.active_duration_s(sweep)
    t = np.clip(sweep_law.time_at_frequency_s(sweep, freq_hz), 0.0, duration * (1.0 - 1.0e-9))
    part = np.minimum((t / duration * int(chunks)).astype(int), int(chunks) - 1)
    east_m = R_EARTH_M * math.cos(math.radians(float(platform.lat_deg)))
    out = []
    for k in range(int(chunks)):
        mine = np.asarray(freq_hz, dtype=float)[part == k]
        if not mine.size:
            continue
        x = float(x_mid_m) + float(speed_mps) * ((k + 0.5) / int(chunks) - 0.5) * duration
        here = dataclasses.replace(platform, lon_deg=float(edge_lon_deg) + math.degrees(x / east_m))
        state = l0.state_at(float(here.lat_deg), float(here.lon_deg), epoch, alt_m)
        out.append(l1.echoes(state, here, mine, rng))
    return _join_echoes(out)


def trace_check(own_m: Any, truth_m: Any) -> dict[str, Any]:
    """How much of the true O trace the tracker read, and how well, at the soundings of one ionogram.

    ``read_share`` is the share of the soundings with a true O echo at which the tracker has an O range;
    ``far_share`` the share of those readings more than 20 km from the true range (the limit of ``wp6_depletion``).
    """
    from tss.studies.wp6_depletion import TRUE_READING_M

    own, truth = np.asarray(own_m, dtype=float), np.asarray(truth_m, dtype=float)
    has = np.isfinite(truth)
    both = has & np.isfinite(own)
    err = np.abs(own[both] - truth[both])
    n_truth, n_read = int(np.count_nonzero(has)), int(np.count_nonzero(both))
    return {"n_truth": n_truth, "n_read": n_read,
            "read_share": n_read / n_truth if n_truth else float("nan"),
            "far_share": float(np.mean(err > TRUE_READING_M)) if n_read else float("nan"),
            "median_abs_err_m": float(np.median(err)) if n_read else float("nan")}


def run_sweep(case: Mapping[str, Any], pas: Mapping[str, Any], k: int, s: Settings,
              config: Mapping[str, Any]) -> dict[str, Any]:
    """One ionogram of one pass, screened both ways: one row."""
    from tss import sweep_law
    from tss.config import load_yaml, resolve_path
    from tss.l3_signal import second_reading
    from tss.l4_retrieval.depletion import screen_depletion
    from tss.pipeline import build_tiers
    from tss.registry import build
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp4_campaign as w
    from tss.studies.wp6_depletion import drop_unbounded_delays

    conf = load_yaml(resolve_path(s.configuration, subdir="configurations"))
    lat, lt, fo = w.PROFILES[case["profile"]][:3]
    edge_lon = w._lon_for_local_time(lt)
    platform = dataclasses.replace(platform_for(conf, w.EPOCH), lat_deg=float(lat), lon_deg=edge_lon)
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)

    spacing = float(s.speed_mps) * sweep_law.active_duration_s(sweep)
    offset = int(pas.get("offset", 0))
    x_mid = float(sweep_centres_m(pas["phase"], spacing, s.sweeps, offset)[k])   # from the depletion, wherever it is
    moved = float(pas.get("shift_m", 0.0))
    edge, width, wall = evolved_geometry(s.width_m, case["wall_m"], pas["evolve"])
    kw: dict[str, Any] = {"hmf2_m": case["hmf2_m"], "plasma_scale_height_m": case["scale_m"]}
    if fo is not None:
        kw["nmf2"] = w._nm_from_fo(fo)
    east_m = R_EARTH_M * math.cos(math.radians(float(lat)))
    l0 = WalledDepletion(build("l0", "chapman", **kw), decades=case["decades"],
                         half_height_m=case["half_height_m"], centre_alt_m=case["centre_alt_m"],
                         edge_lon_deg=edge_lon + math.degrees((moved + edge) / east_m), lat_deg=float(lat),
                         width_m=width, wall_m=wall)

    tiers = build_tiers({key: config["tiers"][key] for key in ("l1", "l3", "l4")})
    l2 = build_instrument(config["tiers"]["l2"], config, conf)
    clutter = w._clutter_for(dict(config), "on") if s.noise else None
    if not s.noise:
        l2.thermal_noise = False
    # the noise of an evolved or a shifted pass is that of the second pass
    name = "first" if pas["pass"] == "first" else "second"
    stream = _seed(s, "noise", case["profile"], case["seed"], name, k)
    here = dataclasses.replace(platform, lon_deg=edge_lon + math.degrees((moved + x_mid) / east_m))
    state = l0.state_at(float(lat), float(here.lon_deg), w.EPOCH, alt_m)
    echoes = sweep_echoes(tiers["l1"], l0, platform, freq_hz, sweep, x_mid_m=moved + x_mid, speed_mps=s.speed_mps,
                          chunks=s.position_chunks, epoch=w.EPOCH, alt_m=alt_m, edge_lon_deg=edge_lon,
                          rng=np.random.default_rng([stream, 0]))
    truth_echoes = drop_unbounded_delays(echoes)      # before the clutter: the true O echo of each sounding
    if clutter is not None:
        echoes = clutter.augment(echoes, state, here, freq_hz, np.random.default_rng([stream, 1]))
    echoes = drop_unbounded_delays(echoes)
    signal = l2.receive(echoes, sweep, np.random.default_rng([stream, 2]))
    ionogram = tiers["l3"].form_ionogram(signal, here)
    profile = tiers["l4"].invert(ionogram, here)

    traced = int(np.count_nonzero(np.isfinite(np.asarray(ionogram.virtual_range_m, dtype=float)[:, 0])))
    first = screen_depletion(profile, ionogram)
    got_trace = (first.flags or {}).get("depletion") or {}
    flag_trace = bool(got_trace.get("detected"))
    flag_second, got_second = flag_trace, got_trace
    extra: dict[str, Any] = {}
    if s.reading == "truth":
        # A diagnostic: ``second`` is the same screen on the true O trace, everything else (the levels inverted from
        # the tracker's trace, the starting value, the geometry) as it was.  The rows say how well the tracker read it.
        from tss.studies.wp6_depletion import true_o_range_m

        truth = true_o_range_m(truth_echoes, ionogram.freq_hz)
        extra = trace_check(np.asarray(ionogram.virtual_range_m, dtype=float)[:, 0], truth)
        if not (profile.flags or {}).get("no_trace"):
            got_second = (screen_depletion(profile, ionogram, reading=truth).flags or {}).get("depletion") or {}
            flag_second = bool(got_second.get("detected"))
    elif not (profile.flags or {}).get("no_trace"):
        model = second_reading.load_model()
        f0 = (profile.flags or {}).get("start_plasma_hz")
        judged = second_reading.second_reading(tiers["l3"], signal, here, ionogram, f0_hz=f0, model=model)
        again = screen_depletion(profile, ionogram, reading=judged, **dict(model["signatures"]))
        got_second = (again.flags or {}).get("depletion") or {}
        flag_second = bool(got_second.get("detected"))
    return {"profile": case["profile"], "seed": case["seed"], "pass": pas["pass"],
            "evolve": pas["evolve"], "shift_m": moved, "k": k, "rel": k - (s.sweeps - 1) // 2 + offset,
            "x_m": x_mid, "edge_m": edge,
            "share": float(wall_share(x_mid - edge, width, wall)), "wall_m": case["wall_m"],
            "decades": case["decades"], "n_trace": traced, "flag_trace": flag_trace, "flag_second": flag_second,
            "sig_trace": "+".join(got_trace.get("signatures", [])),
            "sig_second": "+".join(got_second.get("signatures", [])), **extra}


# -- the edge ------------------------------------------------------------------------------


def edge_estimate(flags: Sequence[bool], centres_m: Sequence[float], spacing_m: float, rule: str) -> float:
    """The entry edge from the flags of one pass, NaN when none is found.

    An edge found at sweep ``m`` is put half a spacing before its middle, between the last sweep outside and
    the first inside.  ``first`` takes the first flagged sweep and ``two`` the first of two flagged in a row
    (the last sweep counts alone).  ``change`` takes the split that the fewest flags disagree with, the mean
    the splits where several do; the split after the last sweep means no edge.  ``blind`` is the middle of the
    window, whatever the flags.
    """
    f = np.asarray(flags, dtype=bool)
    c = np.asarray(centres_m, dtype=float)
    n = f.size
    if rule == "blind":
        return float(c[(n - 1) // 2])
    if rule == "first":
        hit = np.flatnonzero(f)
    elif rule == "two":
        both = f & np.append(f[1:], True)
        hit = np.flatnonzero(both)
    elif rule == "change":
        cost = np.array([int(f[:m].sum()) + int((~f[m:]).sum()) for m in range(n + 1)])
        best = np.flatnonzero(cost == cost.min())
        if best[-1] == n and best.size == 1:
            return float("nan")
        best = best[best < n]
        return float(np.mean(c[best]) - 0.5 * float(spacing_m))
    else:
        raise ValueError(f"unknown edge rule {rule!r}")
    return float(c[hit[0]] - 0.5 * float(spacing_m)) if hit.size else float("nan")


def pass_edges(rows: Sequence[Mapping[str, Any]], spacing_m: float) -> list[dict[str, Any]]:
    """The edge error of every pass, detector setting and rule, against the rigid depletion's entry edge."""
    by: dict[tuple, list[Mapping[str, Any]]] = {}
    for r in rows:
        by.setdefault((r["profile"], r["seed"], r["pass"]), []).append(r)
    out = []
    for (profile, seed, name), sweeps in by.items():
        sweeps = sorted(sweeps, key=lambda r: r["k"])
        for config in CONFIGS:
            flags = [r[f"flag_{config}"] for r in sweeps]
            for rule in RULES:
                got = edge_estimate(flags, [r["x_m"] for r in sweeps], spacing_m, rule)
                out.append({"profile": profile, "seed": seed, "pass": name, "evolve": sweeps[0]["evolve"],
                            "config": config, "rule": rule, "error_m": got,
                            "true_shift_m": sweeps[0]["edge_m"]})
    return out


def pair_errors(edges: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The edge difference of each pair: the first pass with the second, rigid or evolved."""
    by: dict[tuple, dict[str, Mapping[str, Any]]] = {}
    for e in edges:
        by.setdefault((e["profile"], e["seed"], e["config"], e["rule"]), {})[e["pass"]] = e
    out = []
    for (profile, seed, config, rule), got in by.items():
        for name in ("second", "evolved"):
            if "first" not in got or name not in got:
                continue
            d = got[name]["error_m"] - got["first"]["error_m"]
            out.append({"profile": profile, "seed": seed, "config": config, "rule": rule,
                        "kind": "rigid" if name == "second" else "evolved", "evolve": got[name]["evolve"],
                        "difference_m": d})
    return out


def shift_check(rows: Sequence[Mapping[str, Any]], spacing_m: float) -> list[dict[str, Any]]:
    """The second pass with the depletion moved against the second pass itself: the same flags and edges?"""
    by = {(r["profile"], r["seed"], r["pass"], r["k"]): r for r in rows}
    edges = {(e["profile"], e["seed"], e["pass"], e["config"], e["rule"]): e["error_m"]
             for e in pass_edges(rows, spacing_m)}
    out = []
    for config in CONFIGS:
        sweeps = [(r, by[(r["profile"], r["seed"], "second", r["k"])]) for r in rows if r["pass"] == "shifted"]
        if not sweeps:
            continue
        passes = [(v, edges[(key[0], key[1], "second", key[3], key[4])]) for key, v in edges.items()
                  if key[2] == "shifted" and key[3] == config and key[4] == VERDICT_RULE]
        out.append({"config": config, "n_sweeps": len(sweeps),
                    "same_flag": float(np.mean([a[f"flag_{config}"] == b[f"flag_{config}"] for a, b in sweeps])),
                    "n_passes": len(passes),
                    "same_edge": float(np.mean([a == b or (math.isnan(a) and math.isnan(b)) for a, b in passes]))})
    return out


def _spread(err: np.ndarray) -> dict[str, float]:
    e = err[np.isfinite(err)]
    if not e.size:
        return dict.fromkeys(("bias", "std", "robust", "p68_abs", "p95_abs"), math.nan)
    return {"bias": float(np.mean(e)), "std": float(np.std(e, ddof=1)) if e.size > 1 else math.nan,
            "robust": float(1.4826 * np.median(np.abs(e - np.median(e)))),
            "p68_abs": float(np.percentile(np.abs(e), 68)), "p95_abs": float(np.percentile(np.abs(e), 95))}


def summarise(rows: Sequence[Mapping[str, Any]], s: Settings, spacing_m: float) -> dict[str, list[dict[str, Any]]]:
    """Flag rate against sweep place, edge error, and the pair scores."""
    edges = pass_edges(rows, spacing_m)
    pairs = pair_errors(edges)
    names = [*dict.fromkeys(r["profile"] for r in rows), "all"]
    per_sweep, per_pass, per_pair = [], [], []
    for profile in names:
        def member(r: Mapping[str, Any], profile: str = profile) -> bool:
            # The pool takes the same number of cases from every profile.
            return r["seed"] < s.seeds if profile == "all" else r["profile"] == profile

        mine = [r for r in rows if member(r) and r["pass"] in ("first", "second")]
        for config in CONFIGS:
            for rel in sorted({r["rel"] for r in mine}):
                at = [r for r in mine if r["rel"] == rel]
                per_sweep.append({"profile": profile, "config": config, "offset": rel, "n": len(at),
                                  "flagged": float(np.mean([r[f"flag_{config}"] for r in at])),
                                  "x_mean_m": float(np.mean([r["x_m"] for r in at]))})
            for rule in RULES:
                sel = [e for e in edges if member(e) and e["config"] == config
                       and e["rule"] == rule and e["pass"] in ("first", "second")]
                err = np.array([e["error_m"] for e in sel])
                per_pass.append({"profile": profile, "config": config, "rule": rule, "n": int(err.size),
                                 "found": float(np.mean(np.isfinite(err))),
                                 **{f"{k}_m": v for k, v in _spread(err).items()}})
                for kind, size in (("rigid", 0.0), ("evolved", 0.1), ("evolved", 0.2)):
                    got = [p for p in pairs if member(p) and p["config"] == config
                           and p["rule"] == rule and p["kind"] == kind
                           and (kind == "rigid" or abs(abs(p["evolve"]) - size) < 1.0e-9)]
                    if not got:
                        continue
                    d = np.array([p["difference_m"] for p in got])
                    for dt_min in s.dts_min:
                        # One sample of shift errors scaled by 1 / interval: the rows for
                        # the intervals are not independent measurements (code review C-M01).
                        u = d / (60.0 * float(dt_min))
                        spread = _spread(u)
                        per_pair.append({
                            "profile": profile, "config": config, "rule": rule, "kind": kind,
                            "width_change": size, "dt_min": float(dt_min), "n": int(u.size),
                            "both_found": float(np.mean(np.isfinite(u))),
                            **{f"{k}_mps": v for k, v in spread.items()},
                            "within_threshold_of_all": float(np.mean(np.nan_to_num(np.abs(u), nan=np.inf)
                                                                     <= THRESHOLD_MPS)),
                            "within_goal_of_all": float(np.mean(np.nan_to_num(np.abs(u), nan=np.inf) <= GOAL_MPS))})
    out = {"sweeps": per_sweep, "passes": per_pass, "pairs": per_pair, "shift_check": shift_check(rows, spacing_m)}
    if any("n_truth" in r for r in rows):        # a true-trace diagnostic: how well the tracker read the true echoes
        out["trace_check"] = trace_check_table(rows)
    return out


def trace_check_table(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """The tracker's reading of the true O trace, by place of the sweep against the edge (pooled over cases)."""
    out = []
    for rel in sorted({r["rel"] for r in rows if "n_truth" in r}):
        at = [r for r in rows if "n_truth" in r and r["rel"] == rel and r["pass"] in ("first", "second")]
        if not at:
            continue
        n_truth = float(sum(r["n_truth"] for r in at))
        n_read = float(sum(r["n_read"] for r in at))
        err = [r["median_abs_err_m"] for r in at if np.isfinite(r["median_abs_err_m"])]
        out.append({"offset": rel, "n": len(at), "read_share": n_read / n_truth if n_truth else float("nan"),
                    "median_of_median_abs_err_m": float(np.median(err)) if err else float("nan"),
                    "flag_trace": float(np.mean([r["flag_trace"] for r in at])),
                    "flag_truth": float(np.mean([r["flag_second"] for r in at]))})
    return out


# -- the study -----------------------------------------------------------------------------


def jobs(s: Settings) -> list[tuple[dict[str, Any], dict[str, Any], int]]:
    """``(case, pass, sweep)`` of every ionogram."""
    from tss.studies import wp4_campaign as w

    out = []
    for profile in (s.profiles or w.PROFILES):
        for n in range(s.headline_seeds if profile == s.headline_profile else s.seeds):
            case = draw_case(profile, n, s)
            for pas in passes_of(case, n, s):
                out += [(case, pas, k) for k in range(s.sweeps)]
    return out


def _worker(args: tuple) -> tuple[dict[str, Any], float]:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    t0 = time.process_time()
    row = run_sweep(*args)
    return row, time.process_time() - t0


def _plain(value: Any) -> Any:
    """JSON's fallback for numpy scalars and arrays in a row."""
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(f"cannot write {type(value).__name__} to a checkpoint")


def _code_state() -> dict[str, Any]:
    """The commit and the dirty files of the code that computes the rows (code review C-M04)."""
    from tss.provenance import git_state

    state = git_state()
    return {"commit": state.get("commit"), "dirty": state.get("dirty"),
            "dirty_files": sorted(state.get("dirty_files") or [])}


def _without_checkpoint(value: Any) -> Any:
    """``value`` with every ``checkpoint`` key removed: where the file is kept does not change a row."""
    if isinstance(value, Mapping):
        return {k: _without_checkpoint(v) for k, v in value.items() if k != "checkpoint"}
    return value


def checkpoint_key(s: Settings, config: Mapping[str, Any], n_jobs: int) -> str:
    """A fingerprint of everything that decides the rows, so a checkpoint is only read by the run that wrote it.

    The commit and the dirty files are part of it, so a run stopped at one commit is not resumed at another and
    the manifest's single commit stays true of every row.  The checkpoint path is not part of it.
    """
    given = dataclasses.asdict(s)
    for name in ("checkpoint", "processes"):     # where it is kept and how many workers do not change a row
        given.pop(name)
    blob = json.dumps({"settings": given, "config": _without_checkpoint(config), "jobs": n_jobs,
                       "code": _code_state()}, sort_keys=True, default=str)
    return f"{zlib.crc32(blob.encode()):08x}-{len(blob)}"


def _read_checkpoint(path: Path, key: str) -> dict[int, tuple[dict[str, Any], float]]:
    done: dict[int, tuple[dict[str, Any], float]] = {}
    if not path.exists():
        return done
    with path.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh):
            try:
                rec = json.loads(line)
            except json.JSONDecodeError:    # the line cut short when the run was stopped
                continue
            if n == 0:
                if rec.get("key") != key:
                    raise ValueError(f"{path} was written by a different run (settings, configuration or commit changed);"
                                     " move it aside or delete it")
                continue
            done[int(rec["i"])] = (rec["row"], float(rec["cpu"]))
    return done


def run_jobs(work: Sequence[tuple], worker: Any, workers: int, label: str, s: Settings,
             config: Mapping[str, Any]) -> tuple[list[dict[str, Any]], float]:
    """Run every job and return ``(rows, cpu_s)`` in job order.

    With ``s.checkpoint`` set, each finished row is appended to that JSON-lines file as it arrives, and a run that
    finds the file skips the rows already in it.  The rows are the same as an uninterrupted run's: a job's row
    depends only on its arguments, and JSON keeps a float exactly.  The ionograms take hours, and a stopped run
    otherwise starts again.
    """
    path = Path(s.checkpoint) if s.checkpoint else None
    key = checkpoint_key(s, config, len(work))
    done = _read_checkpoint(path, key) if path else {}
    fh = None
    if path:
        path.parent.mkdir(parents=True, exist_ok=True)
        fresh = not path.exists() or path.stat().st_size == 0
        fh = path.open("a", encoding="utf-8")
        if fresh:
            fh.write(json.dumps({"key": key}) + "\n")
        elif not path.read_bytes().endswith(b"\n"):    # a line cut short: end it so the next row has its own
            fh.write("\n")
        fh.flush()
    results: dict[int, tuple[dict[str, Any], float]] = dict(done)
    todo = [i for i in range(len(work)) if i not in done]
    if done:
        print(f"{label}: {len(done)}/{len(work)} ionograms taken from the checkpoint", flush=True)
    t0 = time.perf_counter()

    def keep(i: int, row: dict[str, Any], sec: float) -> None:
        results[i] = (row, sec)
        if fh:
            fh.write(json.dumps({"i": i, "row": row, "cpu": sec}, default=_plain) + "\n")
            fh.flush()
        if len(results) % 250 == 0:
            print(f"{label}: {len(results)}/{len(work)} ionograms, {(time.perf_counter() - t0) / 60:.1f} min",
                  flush=True)

    try:
        if workers == 1 or len(todo) <= 1:
            for i in todo:
                keep(i, *worker(work[i]))
        else:
            with ProcessPoolExecutor(max_workers=workers) as ex:
                futures = {ex.submit(worker, work[i]): i for i in todo}
                for fut in as_completed(futures):
                    keep(futures[fut], *fut.result())
    finally:
        if fh:
            fh.close()
    return [results[i][0] for i in range(len(work))], sum(results[i][1] for i in range(len(work)))


def compute(config: Mapping[str, Any]) -> dict[str, Any]:
    from tss import sweep_law
    from tss.studies import sweep_from_config

    s = settings(config)
    work = [(case, pas, k, s, dict(config)) for case, pas, k in jobs(s)]
    workers = max(1, min(int(s.processes or max((os.cpu_count() or 2) - 2, 1)), len(work)))
    t0 = time.perf_counter()
    rows, cpu = run_jobs(work, _worker, workers, "wp5_route_two_walls", s, config)
    order = {"first": 0, "second": 1, "evolved": 2, "shifted": 3}
    rows.sort(key=lambda r: (r["profile"], r["seed"], order[r["pass"]], r["k"]))
    sweep, _ = sweep_from_config(config, io.StringIO())
    duration = sweep_law.active_duration_s(sweep)
    spacing = s.speed_mps * duration
    return {"settings": dataclasses.asdict(s), "workers": workers, "n_ionograms": len(work),
            "wall_s": time.perf_counter() - t0, "job_cpu_s": cpu, "sweep_s": duration, "spacing_m": spacing,
            "summary": summarise(rows, s, spacing), "rows": rows}


def _csv(path: Path, rows: Sequence[Mapping[str, Any]]) -> Path:
    with path.open("w", encoding="utf-8", newline="") as fh:
        if rows:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            for r in rows:
                w.writerow({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()})
    return path


def _group_tables(summary: Mapping[str, Sequence[Mapping[str, Any]]], group: str, title: str) -> list[str]:
    """The flag, edge and drift tables of one group of cases: a profile, or ``all`` for the pool."""
    def shown(r: Mapping[str, Any]) -> bool:
        return r["profile"] == group and not (r["rule"] == "blind" and r["config"] != CONFIGS[0])

    at = [r for r in summary["sweeps"] if r["profile"] == group and r["config"] == CONFIGS[0]]
    lines = [f"## {title}", "", "Share of sweeps flagged, by place (0 is the sweep at the edge).", "",
             "| setting | " + " | ".join(f"{r['offset']:+d}" for r in at) + " |", "|" + "---|" * (len(at) + 1),
             "| sweeps counted | " + " | ".join(str(r["n"]) for r in at) + " |"]
    for config in CONFIGS:
        got = [r for r in summary["sweeps"] if r["profile"] == group and r["config"] == config]
        lines.append(f"| {config} | " + " | ".join(f"{r['flagged']:.2f}" for r in got) + " |")
    lines += ["", "Edge error of one pass, km.", "",
              "| setting | rule | passes | found | bias | std | robust | 95th |", "|" + "---|" * 8]
    for r in filter(shown, summary["passes"]):
        lines.append(f"| {r['config']} | {r['rule']} | {r['n']} | {r['found']:.2f} | {r['bias_m'] / 1e3:.1f}"
                     f" | {r['std_m'] / 1e3:.1f} | {r['robust_m'] / 1e3:.1f} | {r['p95_abs_m'] / 1e3:.1f} |")
    lines += ["", "Drift error of a pair, m/s.", "",
              "| setting | rule | case | dt (min) | pairs | both found | std | 68th | 95th | within 50 of all"
              " | within 25 |", "|" + "---|" * 11]
    for r in filter(shown, summary["pairs"]):
        case = "rigid" if r["kind"] == "rigid" else f"width {100 * r['width_change']:.0f} %"
        lines.append(f"| {r['config']} | {r['rule']} | {case} | {r['dt_min']:g} | {r['n']} | {r['both_found']:.2f}"
                     f" | {r['std_mps']:.0f} | {r['p68_abs_mps']:.0f} | {r['p95_abs_mps']:.0f}"
                     f" | {r['within_threshold_of_all']:.2f} | {r['within_goal_of_all']:.2f} |")
    return [*lines, ""]


def _diagnostic_note(s: Mapping[str, Any]) -> list[str]:
    """The lines that say a run is a WP7 diagnostic and not the chain as it flies (none for the default run)."""
    if s["noise"] and s["reading"] == "trace":
        return []
    out = ["**Diagnostic run**, not a result of the chain as it flies.  "
           + ("No thermal noise and no clutter.  " if not s["noise"] else "")]
    if s["reading"] == "truth":
        out[0] += ("`second` is the same screen on the TRUE O trace, not the second reading; the levels are still"
                   " inverted from the tracker's trace.  `trace` is the screen on the tracker's trace.  The"
                   " `trace_check` table says how much of the true O trace the tracker read.")
    return [out[0], ""]


def _text(res: Mapping[str, Any]) -> str:
    summary, s = res["summary"], res["settings"]
    lines = [
        "# wp5_route_two_walls: the entry edge of a depletion from two passes", "",
        f"{res['n_ionograms']} ionograms on {res['workers']} workers, {res['wall_s'] / 60:.1f} min wall,"
        f" {res['job_cpu_s'] / max(res['n_ionograms'], 1):.1f} CPU-s each.  Sweep {res['sweep_s']:.2f} s,"
        f" {res['spacing_m'] / 1e3:.1f} km apart.", "",
        f"The verdict rests on the screen on the tracker's trace (`trace`, the default) with the `{VERDICT_RULE}`",
        f"rule, on the {s['headline_seeds']} cases of `{s['headline_profile']}`.  The pool of the six profiles",
        f"({s['seeds']} cases each) is beside it.  `second` is the improved case: the second reading is a small",
        "network trained on simulated cases of the same kind, and its result on other ionospheres or recorded",
        "data is not shown.  Each window holds the true edge: finding the depletion along the track is not scored,",
        "only placing its edge.  `blind` takes the middle of the window whatever the flags say.", "",
        *_diagnostic_note(s),
        "For a rigid depletion the drift speed does not enter, so the drift errors below hold at 75, 150 and",
        "250 m/s alike.", "",
    ]
    lines += _group_tables(summary, s["headline_profile"], f"Headline: {s['headline_profile']}")
    lines += _group_tables(summary, "all", "The six profiles pooled")
    lines += ["## Edge error by profile, km", "",
              "| profile | setting | rule | passes | found | bias | std |", "|" + "---|" * 7]
    for r in summary["passes"]:
        if r["profile"] != "all" and r["rule"] != "blind":
            lines.append(f"| {r['profile']} | {r['config']} | {r['rule']} | {r['n']} | {r['found']:.2f}"
                         f" | {r['bias_m'] / 1e3:.1f} | {r['std_m'] / 1e3:.1f} |")
    lines += ["", "## Check of the rigid shortcut: the second pass again with the depletion moved", ""]
    for r in summary["shift_check"]:
        lines.append(f"* `{r['config']}`: the same flag in {r['same_flag']:.2f} of {r['n_sweeps']} ionograms,"
                     f" the same edge in {r['same_edge']:.2f} of {r['n_passes']} passes.")
    if summary.get("trace_check"):
        lines += ["", "## How much of the true O trace the tracker read (by sweep place against the edge)", "",
                  "| place | ionograms | read share | median error (m) | `trace` flagged | truth flagged |",
                  "|" + "---|" * 6]
        for r in summary["trace_check"]:
            lines.append(f"| {r['offset']:+d} | {r['n']} | {r['read_share']:.2f}"
                         f" | {r['median_of_median_abs_err_m']:.0f} | {r['flag_trace']:.2f} | {r['flag_truth']:.2f} |")
    return "\n".join(lines)


@register_study(
    "wp5_route_two_walls",
    description="WP5 P6c: the entry edge of a depletion from the sweep sequence, and the drift from two passes",
    work_packages=("WP5",),
    claims=("C3",),
    status="implemented",
    requirements=("SCI-23",),
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(config)
    record_seeds(manifest, res)
    rows = res.pop("rows")
    outputs = [_csv(out_dir / "wp5_route_two_walls_rows.csv", rows)]
    for name, table in res["summary"].items():
        outputs.append(_csv(out_dir / f"wp5_route_two_walls_{name}.csv", table))
    jpath = out_dir / "wp5_route_two_walls.json"
    jpath.write_text(json.dumps(res, indent=2, default=str), encoding="utf-8")
    metrics: dict[str, Any] = {"n_ionograms": res["n_ionograms"]}
    for r in res["summary"]["pairs"]:
        if (r["profile"] == res["settings"]["headline_profile"] and r["rule"] == VERDICT_RULE
                and r["kind"] == "rigid" and r["dt_min"] == 8.7):
            metrics[f"within_threshold_{r['config']}"] = r["within_threshold_of_all"]
    return StudyResult(outputs=[*outputs, jpath], summary=_text(res), metrics=metrics)
