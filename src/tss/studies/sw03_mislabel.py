"""SW-03: the density error that a mode mislabel injects.

Layer:        study
WP:           WP8
Claims:       C2
Status:       implemented
Requirements: SW-03, SCI-05, SCI-14

Rev H gives SW-03 a unit test: "A mode-mislabel case, with the X trace read as O, shall be injected and the resulting
systematic density error reported, since SCI-05 rests on correct mode identification."  This study is that test.

For each synthetic scene (an alpha-Chapman layer with a growing scale height and a field that falls as the inverse cube of
the radius, the scene of ``scripts/x_trace_check.py``) the exact group range of both modes is built by direct integration,
independently of the lamination.  Four cases are then inverted with the ordinary-mode lamination, the inversion the
chain applies to the trace that it labels O:

* ``control``: the O trace labelled O, which gives the error of the inversion itself.
* ``x_read_as_o``: the X trace of the whole pass labelled O, which is the case Rev H names.
* ``swap_<share>``: the O and X ranges exchanged in a share of the columns that carry both, which is the tracker's jump from
  one trace to the other.  Samples that then fall out of order are left out by the inversion and counted.

The density error is the retrieved density at the retrieved height over the true density at that height, less one.  An O
inversion assumes that a sounding frequency f reflects at a plasma frequency f.  The X wave reflects at the lower plasma
frequency sqrt(f (f - f_H)), so the density is overestimated by f_H / (f - f_H) to first order, which is positive at every
level and largest where f is near the gyrofrequency f_H.  The median and the largest error over the retrieved levels are
reported, and so is the height error of the levels.

Nothing here has a tracker or noise in the loop, so the numbers are the systematic part of the error alone.  The profiles are
synthetic.  The result is a bound on what a mislabel does to the inversion and not a rate of mislabels, which the tracker
studies give (the labelling error of ``docs/m2.md``).
"""

from __future__ import annotations

import importlib.util
import itertools
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

#: The scenes: foF2 (Hz), hmF2 (m), topside scale height at the peak (m).
FO_HZ = (5.0e6, 7.0e6, 9.0e6)
HM_M = (250.0e3, 350.0e3)
H0_M = (35.0e3, 55.0e3)
STEP = 0.03
REACH = 0.95
SWAP_SHARES = (0.1, 0.25, 0.5)
DRAWS = 5
SEED = 20261231
THRESHOLD = 0.15
"""SCI-05 threshold, fractional density error (Rev H: 15 % absolute)."""


def _scene_module() -> Any:
    from tss.config import repo_root

    path = repo_root() / "scripts" / "x_trace_check.py"
    spec = importlib.util.spec_from_file_location("x_trace_check", path)
    if spec is None or spec.loader is None:  # pragma: no cover
        raise RuntimeError(f"cannot load {path}")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["x_trace_check"] = mod        # a dataclass looks its module up here
    spec.loader.exec_module(mod)
    return mod


def density_errors(xs: Any, scene: Any, lam: Any) -> tuple[np.ndarray, np.ndarray]:
    """Fractional density error and height error (m) at each retrieved level."""
    h = scene.hs_m - lam.depth_m
    true_level = scene.fn(h)
    err = (np.asarray(lam.level_hz, dtype=float) / true_level) ** 2 - 1.0
    return err, h - scene.height_of_level(lam.level_hz)


def run_scene(xs: Any, scene: Any, rng: np.random.Generator) -> list[dict[str, Any]]:
    """The cases of one scene.  A swap share is drawn ``DRAWS`` times."""
    base = xs.exact_ranges(scene, step=STEP)
    cases: list[tuple[str, float, int, dict[str, Any]]] = [
        ("control", 0.0, 1, {}),
        ("x_read_as_o", 1.0, 1, {"swap_all": True}),
    ]
    cases += [(f"swap_{share:g}", share, DRAWS, {"swap_share": share}) for share in SWAP_SHARES]
    rows: list[dict[str, Any]] = []
    for name, share, draws, kw in cases:
        for d in range(draws):
            s = xs.samples(scene, base, reach_o=REACH, reach_x=REACH, noise_m=0.0, rng=rng, **kw)
            lam = xs.invert(scene, s, use_x=False)
            if lam.n == 0:
                continue
            err, dh = density_errors(xs, scene, lam)
            rows.append({
                "case": name, "share": share, "draw": d, "fo_mhz": scene.fo_hz / 1e6, "hm_km": scene.hm_m / 1e3,
                "h0_km": scene.h0_m / 1e3, "levels": int(lam.n), "skipped": int(sum(len(v) for v in lam.skipped.values())),
                "density_error_median": float(np.median(err)), "density_error_min": float(np.min(err)),
                "density_error_max": float(np.max(err)), "height_error_median_km": float(np.median(dh)) / 1e3,
                "height_error_max_km": float(np.max(np.abs(dh))) / 1e3,
            })
    return rows


def _aggregate(rows: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for case in sorted({r["case"] for r in rows}):
        sel = [r for r in rows if r["case"] == case]
        med = np.array([r["density_error_median"] for r in sel])
        out[case] = {
            "runs": len(sel),
            "density_error_median_of_medians": float(np.median(med)),
            "density_error_median_range": [float(med.min()), float(med.max())],
            "density_error_max": float(max(r["density_error_max"] for r in sel)),
            "share_of_runs_median_over_threshold": float(np.mean(med > THRESHOLD)),
            "height_error_median_km": float(np.median([r["height_error_median_km"] for r in sel])),
            "levels_median": float(np.median([r["levels"] for r in sel])),
            "skipped_median": float(np.median([r["skipped"] for r in sel])),
        }
    return out


@register_study(
    "sw03_mislabel",
    description="SW-03: the systematic density error when the X trace is read as O (mode-mislabel injection)",
    work_packages=["WP8"],
    claims=["C2"],
    status="implemented",
    requirements=["SW-03", "SCI-05", "SCI-14"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    xs = _scene_module()
    seed = int(config.get("seed", SEED))
    if manifest is not None:
        manifest.seeds = {**dict(getattr(manifest, "seeds", {}) or {}), "swap_columns": seed}
    rng = np.random.default_rng(seed)
    rows: list[dict[str, Any]] = []
    for fo, hm, h0 in itertools.product(FO_HZ, HM_M, H0_M):
        scene = xs.Scene(fo_hz=fo, hm_m=hm, h0_m=h0, field=xs.make_field())
        rows += run_scene(xs, scene, rng)
    agg = _aggregate(rows)
    path = out_dir / "sw03_mislabel.json"
    path.write_text(json.dumps({"threshold": THRESHOLD, "scenes": len(FO_HZ) * len(HM_M) * len(H0_M), "aggregate": agg,
                                "rows": rows}, indent=2), encoding="utf-8")
    ctl, inj = agg["control"], agg["x_read_as_o"]
    lines = ["| case | runs | median density error | range of the medians | largest error | runs over 15 % | median height error (km) |",
             "|---|---|---|---|---|---|---|"]
    for name, a in agg.items():
        lo, hi = a["density_error_median_range"]
        lines.append(f"| {name} | {a['runs']} | {100 * a['density_error_median_of_medians']:+.1f} % | {100 * lo:+.1f} to {100 * hi:+.1f} % | "
                     f"{100 * a['density_error_max']:+.0f} % | {100 * a['share_of_runs_median_over_threshold']:.0f} % | "
                     f"{a['height_error_median_km']:+.1f} |")
    table = "\n".join(lines)
    (out_dir / "sw03_mislabel.md").write_text(table + "\n", encoding="utf-8")
    summary = (
        f"X read as O: the density is too high, by a median of {100 * inj['density_error_median_of_medians']:+.0f} % "
        f"({100 * inj['density_error_median_range'][0]:+.0f} to {100 * inj['density_error_median_range'][1]:+.0f} % over "
        f"{agg['control']['runs']} scenes) and by up to {100 * inj['density_error_max']:+.0f} % at a level, against "
        f"{100 * ctl['density_error_median_of_medians']:+.1f} % for the O trace labelled correctly.  The SCI-05 threshold is "
        f"{100 * THRESHOLD:.0f} %.  Noise-free synthetic scenes, no tracker.\n\n" + table
    )
    metrics = {"threshold": THRESHOLD, **{k: v for k, v in agg.items()}}
    return StudyResult(outputs=[path, out_dir / "sw03_mislabel.md"], summary=summary, metrics=metrics)
