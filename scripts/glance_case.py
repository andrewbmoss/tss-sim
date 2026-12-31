"""Layer: support
WP: WP8
Claims: C1, C2, C3
Status: implemented
Requirements: SCI-05, SCI-07

One short simulated case through the whole chain, stored so the "at a glance" figures can show each step of it.

``tss figure glance_chain`` and ``glance_tracker`` and ``glance_retrieval`` read only what this script writes to
``data/reference/glance_case/``: the truth profile, the echoes, the ionogram image and the tracker's masks and priors, the tracked
traces, the retrieved profile with its sigma terms and the peak estimate.  The folder is an illustration, not a cited result: it is one
Chapman case, one seed, the live defaults, and the provenance file records the commit and the settings it was made with.

    python scripts/glance_case.py                      # mid_day_min, seed 1, clutter on, about 20 s
    python scripts/glance_case.py --profile high_night --out data/reference/glance_case_night

It reuses the campaign machinery of ``tss.studies.wp6_campaign`` (same grids, same noise seed rule, same clutter) so the case is a run the
WP6 campaign would make, and re-forms the range spectra from the stored signal once to keep the image the tracker saw.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from dataclasses import replace
from pathlib import Path
from typing import Any

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUT = ROOT / "data" / "reference" / "glance_case"
CAMPAIGN = "baseline"


def _git(*args: str) -> str:
    try:
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def _jsonable(v: Any) -> Any:
    if isinstance(v, np.generic):
        return v.item()
    if isinstance(v, np.ndarray):
        return v.tolist()
    if isinstance(v, dict):
        return {str(k): _jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_jsonable(x) for x in v]
    if isinstance(v, (str, int, float, bool)) or v is None:
        return v
    return str(v)


def run_case(profile: str = "mid_day_min", seed: int = 1, clutter: str = "on") -> dict[str, Any]:
    """Run the chain once and return the arrays and records of every step."""
    from tss.config import load_campaign
    from tss.l1_propagation.lamination import geomagnetic_field_model
    from tss.l3_signal.detect import cfar_detect
    from tss.l3_signal.tracker import (
        _flatten_background,
        column_image,
        onboard_priors,
        ring_columns,
        streak_columns,
    )
    from tss.l5_assessment.scoring import truth_echo_cells
    from tss.pipeline import Pipeline
    from tss.studies import build_instrument, campaign_grids, platform_for, sweep_from_config
    from tss.studies import wp4_campaign as w
    from tss.studies import wp6_campaign as wc

    config = load_campaign(CAMPAIGN).config
    opts = {**wc.DEFAULTS, "isis_sample": 0, "peak": {"enabled": True}}
    wc._init(config, opts)
    conf = wc._S["conf"]
    import io

    sweep, _ = sweep_from_config(config, io.StringIO())
    alt_m, freq_hz = campaign_grids(config)
    lat, lt, *_ = w.PROFILES[profile]
    platform = replace(platform_for(conf, wc.EPOCH), lat_deg=float(lat), lon_deg=w._lon_for_local_time(lt))
    tiers = {**wc._S["shared"], "l0": w._l0_for(profile), "l2": build_instrument(config["tiers"]["l2"], config, conf)}
    kwargs: dict[str, Any] = {"seed": int(seed), "keep_intermediates": True, "uncertainty": wc._S["unc"], "peak": dict(opts["peak"])}
    if wc._S["clutter"][clutter] is not None:
        kwargs["clutter"] = wc._S["clutter"][clutter]
    t0 = time.perf_counter()
    res = Pipeline(tiers, **kwargs).run_configuration(
        str(opts["configuration"]), platform=platform, sweep=sweep, freq_hz=freq_hz, alt_m=alt_m, epoch=wc.EPOCH)
    wall = time.perf_counter() - t0
    out = wc.collect(res, f"chapman:{profile}:{seed}:{clutter}", {"set": "chapman", "case": profile}, tiers["l1"], platform)

    # the image the tracker saw: the same spectra, the same CFAR floors, the same column image and masks
    l3 = tiers["l3"]
    s = l3.tracker_settings
    spectra = l3.spectra(res.signal)
    cfars = [cfar_detect(sp, **l3.detector_settings()) for sp in spectra]
    freq = np.array([float(sp.centre_frequency_hz) for sp in spectra])
    img = column_image(spectra, [float(c.noise_floor_db) for c in cfars], s.grid_m, s.max_range_m)
    r_grid = (np.arange(img.shape[1]) + 0.5) * s.grid_m
    streak = streak_columns(img, s.grid_m, s)
    ring = ring_columns(img, s.grid_m, s) if s.ring_zero else np.zeros(freq.size, dtype=bool)
    img_flat = _flatten_background(img, streak)
    fld, _ = geomagnetic_field_model(float(platform.lat_deg), float(platform.lon_deg), wc.EPOCH, float(platform.alt_m) + 2.0e4)
    f_h_sat = float(np.asarray(fld(np.array([float(platform.alt_m)]))[0])[0])
    pri = onboard_priors(freq, img_flat, streak, f_h_sat, s.grid_m, s, ring=ring if s.ring_zero else None)

    ion, prof, truth = res.ionogram, res.retrieved, res.truth
    cells = truth_echo_cells(res.echoes)
    fl = dict(ion.flags or {})
    tracker = dict(fl.get("tracker") or {})
    arrays: dict[str, np.ndarray] = {
        "truth_alt_m": np.asarray(truth.alt_m, dtype=float), "truth_ne_m3": np.asarray(truth.ne, dtype=float),
        "echo_freq_hz": np.asarray(cells["freq_hz"], dtype=float), "echo_range_m": np.asarray(cells["range_m"], dtype=float),
        "echo_mode": np.asarray([str(m) for m in cells["mode"]]),
        "image_freq_hz": freq, "image_r_m": r_grid, "image_db": img.astype(np.float32), "image_flat_db": img_flat.astype(np.float32),
        "streak_cols": np.asarray(streak, dtype=bool), "ring_cols": np.asarray(ring, dtype=bool),
        "ion_freq_hz": np.asarray(ion.freq_hz, dtype=float), "ion_range_m": np.asarray(ion.virtual_range_m, dtype=float),
        "ion_snr_db": np.asarray(ion.snr_db, dtype=float),
        "ion_quality": np.asarray(fl.get("sample_quality", np.zeros(len(ion.freq_hz))), dtype=float),
        "ion_sigma_m": np.asarray(fl.get("range_sigma_m", np.full(len(ion.freq_hz), np.nan)), dtype=float),
        "ret_alt_m": np.asarray(prof.alt_m, dtype=float), "ret_ne_m3": np.asarray(prof.ne, dtype=float),
        "ret_ne_sigma": np.asarray(prof.ne_sigma if prof.ne_sigma is not None else np.full(len(prof.alt_m), np.nan), dtype=float),
        "ret_alt_sigma_m": np.asarray(prof.alt_sigma_m if prof.alt_sigma_m is not None else np.full(len(prof.alt_m), np.nan), dtype=float),
        "x_pred_m": np.asarray(tracker.get("x_pred_km", []), dtype=float) * 1e3,
    }
    for k, v in out["levels"].items():
        arrays[f"lev_{k}"] = np.asarray(v, dtype=float)
    pf = dict(prof.flags or {})
    unc = dict(pf.get("uncertainty") or {})
    meta = {
        "profile": profile, "seed": seed, "clutter": clutter, "wall_s": wall,
        "sat_alt_m": float(platform.alt_m), "lat_deg": float(platform.lat_deg), "lon_deg": float(platform.lon_deg), "epoch": wc.EPOCH,
        "f_h_sat_hz": f_h_sat, "grid_m": float(s.grid_m),
        "priors": _jsonable(pri), "tracker": _jsonable({k: tracker[k] for k in ("priors", "ox_gap", "cusp", "ground", "echo_run", "settings", "ox_pair") if k in tracker}),
        "run_row": _jsonable({k: v for k, v in out["run"].items() if not isinstance(v, (bytes,))}),
        "start_plasma_hz": float(pf.get("start_plasma_hz", float("nan"))), "starting_value": str(pf.get("starting_value", "")),
        "uncertainty": _jsonable({k: unc[k] for k in ("sigma_terms_m", "f0_sigma_hz", "coverage") if k in unc}),
        "peak": _jsonable(pf.get("peak") or {}),
        "peak_inputs": _jsonable({k: v for k, v in (out.get("peak_inputs") or {}).items() if k in ("alt_m", "ne", "alt_sigma_m")}),
        "defaults": {"tracker_settings": _jsonable(getattr(s, "__dict__", {})) if not hasattr(s, "__dataclass_fields__") else _jsonable({f: getattr(s, f) for f in s.__dataclass_fields__})},
    }
    return {"arrays": arrays, "meta": meta}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--profile", default="mid_day_min")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--clutter", default="on", choices=("on", "off"))
    ap.add_argument("--out", type=Path, default=DEFAULT_OUT)
    a = ap.parse_args(argv)
    case = run_case(a.profile, a.seed, a.clutter)
    a.out.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(a.out / "case.npz", **case["arrays"])
    meta = {**case["meta"], "git": {"commit": _git("rev-parse", "HEAD"), "dirty": bool(_git("status", "--porcelain"))},
            "note": "An illustration for the at-a-glance figures: one Chapman case, one seed, the live defaults.  Not a cited result."}
    (a.out / "case.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    print(f"wrote {a.out}  ({case['meta']['wall_s']:.1f} s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
