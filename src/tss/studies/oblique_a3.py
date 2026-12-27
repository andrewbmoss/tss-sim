"""Layer: studies
WP: WP2, WP10
Claims: C2
Status: implemented
Requirements: SCI-25, INS-16

Oblique echoes, phases A3 and A4: what a bubble wall and a tilted layer do to the retrieval, and how often the
single-antenna flag of INS-16 notices.

WHAT IS RUN
-----------
Six Chapman ionospheres of ``wp4_campaign`` (the nominal parameters, no jitter), clutter on, the A1 stepped sweep at 500
km, the rebaseline chain (L2 baseline, L3 baseline with the tracker, L4 magnetoionic lamination).  Between L1 and L2 an
:class:`tss.l1_propagation.offvertical.OffVerticalInjector` puts one structure into the echo set:

* **level**: nothing, three noise seeds per profile.  The control, and the false-alarm count of the flag.
* **wall**: a planar bubble wall at a normal distance of 20, 50, 100, 200 or 400 km from the spacecraft, a density
  ratio ``N_out / N_in`` of 3, 10 or 100, scale length 10 km, vertical wall.  The spacecraft is inside the depletion and the
  state's profile is the inside one.
* **tilt**: the isodensity planes tilted by 2, 5 or 10 degrees (every echo scaled by cos tilt, O and X).

Each wall or tilt case shares its noise seed with a level case of the same profile, so a difference is the structure's.

WHAT IS COUNTED
---------------
``visible``  the wall echo is at least 10 dB over the noise at its true cell on at least three sounding frequencies.
``on_wall``  tracked O samples within 15 km of a wall echo at that frequency and farther than 15 km from the vertical
             echo; a profile is **contaminated** when there are three or more.
``error``    median height error at matched density below the spacecraft (``wp6_depletion._height_error_m``), and the change
             against the paired level case.
``flag``     :func:`tss.l3_signal.offvertical_flag.off_vertical_flag`, with the rules fixed in advance, not fitted to this set.

The wall is an infinite smooth plane, so its echoes are a specular upper bound (``docs/oblique-echoes.md``): a detection
rate here is the rate for the strongest wall the model can make, and nothing says how many real walls are that strong.
The tracker's own dwell and rate search are in the chain, so the traced trace is what the instrument would give.

RUNNING
-------
``tss study oblique_a3 --out results/oblique_a3 --set simulator_preset=rebaseline --strict``.  About 130 chain runs of
about 14 s each (measured in a four-core container), so about 8 minutes on four cores.
"""

from __future__ import annotations

import io
import json
import os
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.studies import StudyResult, register_study

PROFILES = ("mid_day_max", "mid_day_min", "mid_night_min", "eq_evening_max", "high_night", "smoke")
DISTANCES_KM = (20.0, 50.0, 100.0, 200.0, 400.0)
RATIOS = (3.0, 10.0, 100.0)
TILTS_DEG = (2.0, 5.0, 10.0)
#: Test seeds: the flag's revision 2 was made after seeing seeds 11 to 13 (``DEV_SEEDS``), so the pinned run that is cited
#: for it uses these.
SEEDS = (21, 22, 23)
#: Development seeds, on which revision 1 of the flag was scored and revision 2 was made.  Pinned separately as
#: ``oblique_a3_dev`` (``--set oblique_a3.seeds=[11,12,13]``).
DEV_SEEDS = (11, 12, 13)
SCALE_LENGTH_KM = 10.0
VISIBLE_SNR_DB = 10.0
VISIBLE_COLUMNS = 3
ON_ECHO_M = 15.0e3
CONTAMINATED_SAMPLES = 3

DEFAULTS: dict[str, Any] = {"workers": None, "profiles": list(PROFILES), "distances_km": list(DISTANCES_KM),
                            "ratios": list(RATIOS), "tilts_deg": list(TILTS_DEG), "seeds": list(SEEDS),
            "pair_all": False, "extra_level_seeds": [], "confirmed_by": None}


def draw_cases(opts: dict[str, Any]) -> list[dict[str, Any]]:
    """The cases.  By default each wall of a profile takes one of the seeds in turn.  With ``pair_all`` every wall is run
    with every seed, and ``extra_level_seeds`` adds clean cases on further seeds (more false-alarm cases for the same
    cost as one chain run each)."""
    seeds = [int(s) for s in opts["seeds"]]
    extra = [int(s) for s in (opts.get("extra_level_seeds") or [])]
    cases: list[dict[str, Any]] = []
    for p in opts["profiles"]:
        for k, s in enumerate(seeds + extra):
            cases.append({"kind": "level", "profile": p, "seed": s, "seed_index": k})
    for p in opts["profiles"]:
        n = 0
        for d in opts["distances_km"]:
            for ratio in opts["ratios"]:
                for k in (range(len(seeds)) if opts.get("pair_all") else [n % len(seeds)]):
                    cases.append({"kind": "wall", "profile": p, "seed": seeds[k], "seed_index": k,
                                  "distance_km": float(d), "ratio": float(ratio)})
                n += 1
        for tilt in opts["tilts_deg"]:
            cases.append({"kind": "tilt", "profile": p, "seed": seeds[0], "seed_index": 0, "tilt_deg": float(tilt)})
    return cases


def confirmed_mask(rows_csv: str | Path, case: dict[str, Any]) -> Any:
    """A ``keep`` function for the wall of ``case``: true where ray tracing returned an echo at the nearest traced frequency.

    ``rows_csv`` is the ``oblique_a2_rows.csv`` of an ``oblique_a2`` run that covers the wall's profile, distance and density
    ratio.  A wall row of A1 is kept when the PHaRLAP fan of the same structure found a returning ray at the traced frequency
    nearest to it (in the logarithm of the frequency).  The A1 range is kept, rows are only dropped, and an echo that only
    ray tracing finds is not added.
    """
    import csv

    sid = f"{case['profile']}_d{case['distance_km']:g}_r{case['ratio']:g}"
    pts = sorted((float(r["freq_mhz"]), int(float(r["pharlap_status"])) == 0)
                 for r in csv.DictReader(open(rows_csv, newline="", encoding="utf-8")) if r["structure_id"] == sid)
    if not pts:
        raise KeyError(f"{sid} is not in {rows_csv}")
    lf = np.log(np.array([p[0] for p in pts]) * 1e6)
    ok = np.array([p[1] for p in pts])

    def keep(freq_hz: np.ndarray) -> np.ndarray:
        k = np.abs(np.log(np.asarray(freq_hz, dtype=float))[:, None] - lf[None, :]).argmin(axis=1)
        return ok[k]

    return keep


def _structure(case: dict[str, Any]) -> Any:
    from tss.l1_propagation import offvertical as ov

    if case["kind"] == "wall":
        return ov.BubbleWall(distance_m=case["distance_km"] * 1e3, scale_length_m=SCALE_LENGTH_KM * 1e3,
                             density_ratio=case["ratio"])
    if case["kind"] == "tilt":
        return ov.TiltedLayer(tilt_deg=case["tilt_deg"])
    return None


def run_case(case: dict[str, Any], config: dict[str, Any]) -> dict[str, Any]:
    from tss.config import load_yaml, resolve_path
    from tss.l1_propagation import offvertical as ov
    from tss.l3_signal.offvertical_flag import off_vertical_flag
    from tss.pipeline import build_tiers
    from tss.registry import build
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp4_campaign as w
    from tss.studies import wp6_depletion as dep

    conf = load_yaml(resolve_path("leo_500km_single", subdir="configurations"))
    lat, lt, fo, hm, hp, _d = w.PROFILES[case["profile"]]
    lon = w._lon_for_local_time(lt)
    platform = replace(platform_for(conf, w.EPOCH), lat_deg=float(lat), lon_deg=lon)
    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    kw: dict[str, Any] = {"hmf2_m": hm, "plasma_scale_height_m": hp}
    if fo is not None:
        kw["nmf2"] = w._nm_from_fo(fo)
    l0 = build("l0", "chapman", **kw)
    state = l0.state_at(float(lat), lon, w.EPOCH, alt_m)
    truth = l0.state_at(float(lat), lon, w.EPOCH, np.arange(float(platform.alt_m), hm, -500.0)[::-1])

    tiers = build_tiers({k: config["tiers"][k] for k in ("l1", "l3", "l4")})
    l2 = build_instrument(config["tiers"]["l2"], config, conf)
    confirmed = (config.get("oblique_a3", {}) or {}).get("confirmed_by")
    keep = confirmed_mask(confirmed, case) if (confirmed and case["kind"] == "wall") else None
    injector = ov.OffVerticalInjector(_structure(case), w._clutter_for(dict(config), "on"), keep=keep)
    seed = int(case["seed"])
    echoes = tiers["l1"].echoes(state, platform, freq_hz, np.random.default_rng([seed, 0]))
    echoes = injector.augment(echoes, state, platform, freq_hz, np.random.default_rng([seed, 1]))
    echoes = dep.drop_unbounded_delays(echoes)
    signal = l2.receive(echoes, sweep, np.random.default_rng([seed, 2]))
    ionogram = tiers["l3"].form_ionogram(signal, platform)
    profile = tiers["l4"].invert(ionogram, platform)

    f_ion = np.asarray(ionogram.freq_hz, dtype=float)
    r_o = np.asarray(ionogram.virtual_range_m, dtype=float)[:, 0]
    flags = np.array([str(x) for x in np.asarray(echoes.flags, dtype=object)])
    ef = np.asarray(echoes.freq_hz, dtype=float)
    er = np.asarray(echoes.group_delay_s, dtype=float) * C_LIGHT / 2.0
    mode = np.asarray(echoes.mode).astype(str)
    is_wall = np.array([ov.is_offvertical_flag(x) for x in flags])
    is_vert = (mode == "O") & (flags == "") & np.isfinite(er)

    visible = 0
    if is_wall.any():
        snr = np.asarray(tiers["l3"].snr_at(signal, ef[is_wall], er[is_wall]), dtype=float)
        visible = int(np.count_nonzero(snr >= VISIBLE_SNR_DB))
    on_wall = on_vert = 0
    for f, r in zip(f_ion, r_o, strict=True):
        if not np.isfinite(r):
            continue
        near = np.abs(ef - f) < 2.0e3
        d_wall = np.abs(er[near & is_wall] - r)
        d_vert = np.abs(er[near & is_vert] - r)
        wall_hit = d_wall.size > 0 and float(d_wall.min()) <= ON_ECHO_M
        vert_hit = d_vert.size > 0 and float(d_vert.min()) <= ON_ECHO_M
        on_wall += int(wall_hit and not vert_hit)
        on_vert += int(vert_hit)
    verdict = off_vertical_flag(f_ion, r_o, profile_flags=profile.flags)
    return {**case, "n_trace": int(np.count_nonzero(np.isfinite(r_o))), "wall_rows": int(is_wall.sum()),
            "wall_visible_columns": visible, "visible": bool(visible >= VISIBLE_COLUMNS),
            "on_wall": on_wall, "on_vertical": on_vert, "contaminated": bool(on_wall >= CONTAMINATED_SAMPLES),
            "levels": int(np.size(profile.alt_m)), "error_m": dep._height_error_m(profile, truth),
            "flag": bool(verdict["flag"]), "signatures": "+".join(verdict["signatures"])}


def wilson(k: int, n: int, z: float = 1.959964) -> tuple[float, float]:
    """Wilson score interval (95 %) for k successes in n trials."""
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1.0 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * float(np.sqrt(p * (1 - p) / n + z * z / (4 * n * n))) / d
    return (max(c - h, 0.0), min(c + h, 1.0))


def bootstrap_median_ci(v: list[float], n_boot: int = 2000, seed: int = 20261227) -> tuple[float, float]:
    """Percentile bootstrap 95 % interval of the median (a fixed seed, so the interval reproduces)."""
    a = np.asarray([x for x in v if np.isfinite(x)], dtype=float)
    if a.size == 0:
        return (float("nan"), float("nan"))
    rng = np.random.default_rng(seed)
    meds = np.median(a[rng.integers(0, a.size, size=(n_boot, a.size))], axis=1)
    return (float(np.percentile(meds, 2.5)), float(np.percentile(meds, 97.5)))


def _rate(k: int, n: int) -> dict[str, Any]:
    lo, hi = wilson(k, n)
    return {"k": int(k), "n": int(n), "rate": (k / n if n else float("nan")), "lo": lo, "hi": hi}


def _rates(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The rates the flag is judged on, with Wilson intervals, and the median height-error change with a bootstrap one."""
    lv = [r for r in rows if r["kind"] == "level"]
    w = [r for r in rows if r["kind"] == "wall"]
    con = [r for r in w if r["contaminated"]]
    oth = [r for r in w if not r["contaminated"]]
    ci = bootstrap_median_ci([r["error_change_m"] for r in con])
    return {
        "false_alarm_clean": _rate(sum(bool(r["flag"]) for r in lv), len(lv)),
        "detected_contaminated": _rate(sum(bool(r["flag"]) for r in con), len(con)),
        "flagged_other_walls": _rate(sum(bool(r["flag"]) for r in oth), len(oth)),
        "contaminated_walls": _rate(len(con), len(w)),
        "median_error_change_contaminated_m": {"n": len(con), "median": _med([r["error_change_m"] for r in con]),
                                                "lo": ci[0], "hi": ci[1]},
    }


NEAR_KM = (20.0, 50.0)


def _wall_rates(ws: list[dict[str, Any]]) -> dict[str, Any]:
    """Contamination, flag detection and the median height-error change of a set of wall cases, with intervals."""
    con = [r for r in ws if r["contaminated"]]
    oth = [r for r in ws if not r["contaminated"]]
    ci = bootstrap_median_ci([r["error_change_m"] for r in con])
    return {
        "contaminated": _rate(len(con), len(ws)),
        "detected_contaminated": _rate(sum(bool(r["flag"]) for r in con), len(con)),
        "flagged_other_walls": _rate(sum(bool(r["flag"]) for r in oth), len(oth)),
        "median_error_change_contaminated_m": {"n": len(con), "median": _med([r["error_change_m"] for r in con]),
                                                "lo": ci[0], "hi": ci[1]},
    }


def rates_by_distance(rows: list[dict[str, Any]], near_km: tuple[float, ...] = NEAR_KM) -> dict[str, Any]:
    """The wall rates split by wall distance, and for the near walls together.

    A1 holds up best for the near walls (A2: 92 % and 74 % agreement at 20 and 50 km, against 28 % at 200 km), so the near
    group is the headline and the pooled rates are the upper-bound reading.
    """
    walls = [r for r in rows if r["kind"] == "wall"]
    out: dict[str, Any] = {f"{d:g} km": _wall_rates([r for r in walls if r["distance_km"] == d])
                           for d in sorted({r["distance_km"] for r in walls})}
    near = [r for r in walls if r["distance_km"] in near_km]
    out["near " + " and ".join(f"{d:g}" for d in near_km) + " km"] = _wall_rates(near)
    out["all"] = _wall_rates(walls)
    return out


def _med(v: list[float]) -> float:
    a = np.asarray([x for x in v if np.isfinite(x)], dtype=float)
    return float(np.median(a)) if a.size else float("nan")


def _share(rows: list[dict[str, Any]], key: str = "flag") -> float:
    return float(np.mean([bool(r[key]) for r in rows])) if rows else float("nan")


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    level = {(r["profile"], r["seed"]): r for r in rows if r["kind"] == "level"}
    for r in rows:
        ref = level.get((r["profile"], r["seed"]))
        r["error_change_m"] = (r["error_m"] - ref["error_m"]) if ref is not None else float("nan")
    walls = [r for r in rows if r["kind"] == "wall"]
    tilts = [r for r in rows if r["kind"] == "tilt"]
    lv = [r for r in rows if r["kind"] == "level"]
    out: dict[str, Any] = {
        "level": {"n": len(lv), "false_alarm": _share(lv), "median_error_m": _med([r["error_m"] for r in lv]),
                  "signatures": _count([r["signatures"] for r in lv if r["flag"]])},
        "wall_all": _wall_block(walls),
        "wall_by_distance": {f"{d:g} km": _wall_block([r for r in walls if r["distance_km"] == d])
                             for d in sorted({r["distance_km"] for r in walls})},
        "wall_by_ratio": {f"{q:g}": _wall_block([r for r in walls if r["ratio"] == q])
                          for q in sorted({r["ratio"] for r in walls})},
        "tilt": {f"{t:g} deg": {"n": len([r for r in tilts if r["tilt_deg"] == t]),
                                "median_error_change_m": _med([r["error_change_m"] for r in tilts if r["tilt_deg"] == t]),
                                "flag": _share([r for r in tilts if r["tilt_deg"] == t])}
                 for t in sorted({r["tilt_deg"] for r in tilts})},
        "rates": _rates(rows),
        "rates_by_distance": rates_by_distance(rows),
    }
    return out


def _count(items: list[str]) -> dict[str, int]:
    out: dict[str, int] = {}
    for it in items:
        for part in it.split("+"):
            out[part] = out.get(part, 0) + 1
    return out


def _wall_block(rs: list[dict[str, Any]]) -> dict[str, Any]:
    vis = [r for r in rs if r["visible"]]
    con = [r for r in rs if r["contaminated"]]
    return {"n": len(rs), "visible": len(vis), "contaminated": len(con),
            "flag_all": _share(rs), "flag_visible": _share(vis), "flag_contaminated": _share(con),
            "flag_visible_not_contaminated": _share([r for r in vis if not r["contaminated"]]),
            "median_error_change_m_all": _med([r["error_change_m"] for r in rs]),
            "median_error_change_m_contaminated": _med([r["error_change_m"] for r in con]),
            "median_on_wall": _med([float(r["on_wall"]) for r in rs]),
            "signatures": _count([r["signatures"] for r in rs if r["flag"]])}


def _worker(args: tuple) -> dict[str, Any]:
    for name in ("OMP_NUM_THREADS", "MKL_NUM_THREADS", "OPENBLAS_NUM_THREADS", "NUMEXPR_NUM_THREADS"):
        os.environ.setdefault(name, "1")
    return run_case(*args)


def compute(config: dict[str, Any]) -> dict[str, Any]:
    opts = {**DEFAULTS, **dict(config.get("oblique_a3", {}) or {})}
    cases = draw_cases(opts)
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 1, 1))
    workers = max(1, min(workers, len(cases)))
    t0 = time.perf_counter()
    if workers == 1:
        rows = [run_case(c, config) for c in cases]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            rows = list(ex.map(_worker, [(c, config) for c in cases]))
    summary = summarise(rows)
    return {"options": {k: opts[k] for k in DEFAULTS if k != "workers"}, "workers": workers,
            "wall_s": time.perf_counter() - t0, "summary": summary, "rows": rows}


def _text(res: dict[str, Any]) -> str:
    s = res["summary"]
    km = lambda x: f"{x / 1e3:.1f}" if np.isfinite(x) else "n/a"   # noqa: E731
    pc = lambda x: f"{100 * x:.0f} %" if np.isfinite(x) else "n/a"  # noqa: E731
    w = s["wall_all"]
    lines = ["# oblique_a3: wall and tilt through the chain, and the single-antenna flag", "",
             f"{len(res['rows'])} chain runs on {res['workers']} workers, {res['wall_s'] / 60:.1f} min.  The wall is an infinite "
             "smooth plane (a specular upper bound); the flag is revision 2 (docs/oblique-echoes.md)." + (
                 f"  **Wall echoes are kept only where ray tracing confirms them** ({res['options']['confirmed_by']})."
                 if res["options"].get("confirmed_by") else ""), "",
             f"**Level cases** ({s['level']['n']}): flag false alarm {pc(s['level']['false_alarm'])}, median height error "
             f"{km(s['level']['median_error_m'])} km, rules that fired {s['level']['signatures']}.", "",
             f"**Walls** ({w['n']}): echo visible in {w['visible']}, profile contaminated in {w['contaminated']}; flag on all "
             f"{pc(w['flag_all'])}, on visible {pc(w['flag_visible'])}, on contaminated {pc(w['flag_contaminated'])}; median "
             f"height-error change {km(w['median_error_change_m_all'])} km (contaminated "
             f"{km(w['median_error_change_m_contaminated'])} km).", "",
             "**Rates with 95 % Wilson intervals** (the median change with a bootstrap interval):", ""]
    rt = s["rates"]
    for key, label in (("false_alarm_clean", "clean cases flagged"), ("detected_contaminated", "contaminated walls flagged"),
                       ("flagged_other_walls", "other walls flagged"), ("contaminated_walls", "walls that contaminate")):
        r = rt[key]
        lines.append(f"* {label}: {r['k']} of {r['n']}, {100 * r['rate']:.0f} % ({100 * r['lo']:.0f} to {100 * r['hi']:.0f} %)")
    m = rt["median_error_change_contaminated_m"]
    lines += [f"* median height-error change, contaminated walls: {km(m['median'])} km, n = {m['n']} "
              f"({km(m['lo'])} to {km(m['hi'])} km)", "",
              "| Wall distance | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |",
              "|---|---|---|---|---|---|---|"]
    for k, b in s["wall_by_distance"].items():
        lines.append(f"| {k} | {b['n']} | {b['visible']} | {b['contaminated']} | {pc(b['flag_contaminated'])} | "
                     f"{pc(b['flag_all'])} | {km(b['median_error_change_m_contaminated'])} |")
    lines += ["", "| N_out / N_in | n | visible | contaminated | flag, contaminated | flag, all | error change, contaminated (km) |",
              "|---|---|---|---|---|---|---|"]
    for k, b in s["wall_by_ratio"].items():
        lines.append(f"| {k} | {b['n']} | {b['visible']} | {b['contaminated']} | {pc(b['flag_contaminated'])} | "
                     f"{pc(b['flag_all'])} | {km(b['median_error_change_m_contaminated'])} |")
    lines += ["", "| Tilt | n | median height-error change (km) | flag |", "|---|---|---|---|"]
    for k, b in s["tilt"].items():
        lines.append(f"| {k} | {b['n']} | {km(b['median_error_change_m'])} | {pc(b['flag'])} |")
    return "\n".join(lines) + "\n"


@register_study(
    "oblique_a3",
    description="Oblique echoes A3 and A4: wall and tilt through the chain, and the single-antenna INS-16 flag",
    work_packages=["WP2", "WP10"],
    claims=["C2"],
    status="implemented",
    requirements=["SCI-25", "INS-16"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    res = compute(dict(config))
    if res["options"].get("confirmed_by"):
        manifest.add_input(Path(res["options"]["confirmed_by"]), role="ray-traced echo confirmation (oblique_a2 rows)")
    manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "oblique_a3": res["options"]["seeds"]}
    rows = res["rows"]
    cols = sorted({k for r in rows for k in r}, key=lambda k: ["kind", "profile", "seed", "seed_index"].index(k)
                  if k in ("kind", "profile", "seed", "seed_index") else 99)
    csv = out_dir / "oblique_a3_cases.csv"
    with csv.open("w", encoding="utf-8") as fh:
        fh.write(",".join(cols) + "\n")
        for r in rows:
            fh.write(",".join(f"{r.get(c, ''):.6g}" if isinstance(r.get(c), float) else str(r.get(c, "")) for c in cols) + "\n")
    js = out_dir / "oblique_a3.json"
    js.write_text(json.dumps({k: v for k, v in res.items() if k != "rows"}, indent=2, default=str), encoding="utf-8")
    w = res["summary"]["wall_all"]
    return StudyResult(outputs=[csv, js], summary=_text(res),
                       metrics={"flag_contaminated": w["flag_contaminated"],
                                "false_alarm": res["summary"]["level"]["false_alarm"]})
