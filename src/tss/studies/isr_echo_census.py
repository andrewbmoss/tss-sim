"""Layer: studies
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-01

What the radar-coincident ISIS ionograms can test, and how far the tracker follows the echo in them.

The cases are the ISIS-1 and ISIS-2 ionograms that coincide with an incoherent scatter radar run that spans the
F2 peak (15 minutes, 500 km).  ``config/studies/isr_echo_census_cases.csv`` holds one row for each:

``satellite``, ``file``, ``station_dir``, ``year``, ``sha256``
    the OS2 file of the NASA SPDF (``scripts/fetch_isis_os2_cases.py`` downloads them);
``radar``, ``distance_km``, ``time_utc``, ``experiment_url``, ``radar_nmf2_m3``
    the coinciding Madrigal experiment and the density at the peak of its profile;
``echo_end_mhz``
    the highest frequency of visible ionospheric echo, **read by eye** from the ionogram with no overlay by one
    reader (Claude, 23 December 2026); empty where no ionospheric echo is visible, and for a file with no
    frequency values.  This column is a judgement, not a measurement, and it is why the study is ``partial``.

The tracker is the ISIS adapter with the four F4 switches and the peak stop (all off by default elsewhere).  It is
run twice on each ionogram: once as it is, for its cusp foF2, and once with the cusp fit disabled, for the path it
followed before that fit removes samples at or above its foF2.

WHAT IS COMPUTED
----------------
* the class of each ionogram (:func:`classify`): whether the visible echo reaches ``reach_fraction`` of the radar's
  foF2, ends lower, is absent, or cannot reach because the recorded sweep stops short;
* the share of tracked samples beyond 200 km that lie on visible echo.  "Visible echo" is a rule
  (:func:`coherent_echo`), independent of the hand reading;
* the highest tracked frequency against the hand-read end of the echo;
* the cusp foF2 against the highest tracked frequency and against the radar.

Neither measure says which echo branch (O, X or a multiple) was followed, or how much of the echo was missed.

``tss study isr_echo_census --strict --set isr_echo_census.data_dir=<folder of *.os2bin>``; subfolders are searched.
Outputs: ``census.csv`` (one row per ionogram), ``summary.json`` and ``examples.npz`` (the images and paths of the
six example panels of ``tss figure isr_echo_examples``).
"""

from __future__ import annotations

import csv
import math
import os
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyInputMissing, StudyResult, register_study

#: The F4 switches and the peak stop.
TRACKER: dict[str, Any] = {
    "fn_prior": "moving_trace",
    "streak_bridge": True,
    "xo_order": "predicted",
    "ground_min_frac_hsat": 9.0,
    "peak_stop": True,
}
NO_CUSP_FIT = 10**9
"""``cusp_min_samples`` this large leaves the path as the search and the peak stop made it."""

NEAR_KM = 200.0
"""Samples and echo nearer than this are resonances and the start of the trace, and are not scored."""

EXAMPLES: dict[str, str] = {
    "1978154T184401": "a",
    "1981267T072848": "b",
    "1978134T194031": "c",
    "1981300T234723": "d",
    "1979083T165304": "e",
    "1981350T082943": "f",
}
"""The example panels, keyed by the start of the file name."""

DEFAULTS: dict[str, Any] = {
    "cases": "config/studies/isr_echo_census_cases.csv",
    "data_dir": None,
    "reach_fraction": 0.85,
    "workers": None,
}

REACHES = "reaches"
ENDS_BELOW = "ends_below"
NO_ECHO = "no_echo"
SWEEP_SHORT = "sweep_short"
NO_FREQUENCIES = "no_frequencies"


def classify(has_columns: bool, echo_end_mhz: float, radar_fof2_mhz: float, sweep_top_mhz: float,
             fraction: float) -> str:
    """The class of one ionogram.  ``echo_end_mhz`` is ``nan`` where no echo was seen."""
    if not has_columns:
        return NO_FREQUENCIES
    need = fraction * radar_fof2_mhz
    if math.isfinite(echo_end_mhz) and echo_end_mhz >= need:
        return REACHES
    if sweep_top_mhz < need:
        return SWEEP_SHORT
    return ENDS_BELOW if math.isfinite(echo_end_mhz) else NO_ECHO


def coherent_echo(power_db: np.ndarray, range_km: np.ndarray) -> np.ndarray:
    """Cells of a (frequency, range) image in decibels that belong to an echo running along frequency.

    A cell is strong at 15 dB over its column's median.  Columns strong over more than a quarter of their cells
    (interference) and range cells strong at more than 35 % of frequencies (calibration lines) are dropped.  A strong
    cell is kept if at least 4 of the 27 cells in the 9 frequencies by 3 range cells around it are strong, and it is
    beyond :data:`NEAR_KM`.
    """
    from scipy.ndimage import uniform_filter

    img = np.nan_to_num(np.asarray(power_db, dtype=float), nan=0.0, neginf=0.0)
    strong = img - np.median(img, axis=1, keepdims=True) >= 15.0
    strong[strong.mean(axis=1) > 0.25, :] = False
    strong[:, strong.mean(axis=0) > 0.35] = False
    count = uniform_filter(strong.astype(float), size=(9, 3), mode="constant") * 27.0
    keep = strong & (count >= 4.0 - 1e-9)
    keep[:, np.asarray(range_km) < NEAR_KM] = False
    return keep


def on_echo_share(freq_mhz: np.ndarray, range_km: np.ndarray, mask: np.ndarray, mask_freq_mhz: np.ndarray,
                  mask_range_km: np.ndarray, *, tol_km: float = 45.0) -> tuple[int, float]:
    """The tracked samples beyond :data:`NEAR_KM`, and the share of them within ``tol_km`` of a cell of ``mask``
    at their frequency or a neighbouring one."""
    ok = np.isfinite(range_km) & np.isfinite(freq_mhz) & (np.nan_to_num(range_km) >= NEAR_KM)
    n = int(ok.sum())
    hit = 0
    for f, r in zip(freq_mhz[ok], range_km[ok], strict=True):
        i = int(np.argmin(np.abs(mask_freq_mhz - f)))
        near = mask[max(i - 1, 0):i + 2].any(axis=0)
        hit += bool(near[np.abs(mask_range_km - r) <= tol_km].any())
    return n, hit / n if n else float("nan")


def read_cases(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _job(job: tuple[dict[str, str], str, float, str]) -> tuple[dict[str, Any], dict[str, np.ndarray] | None]:
    """One ionogram: ``(case, path, reach_fraction, example panel letter or "")``."""
    from tss.constants import plasma_frequency
    from tss.data import isis_os2
    from tss.l3_signal.isis_tracking import columns_from_ionogram, track_ionogram

    case, path, fraction, panel = job
    ion = isis_os2.read_os2(path)
    spectra = columns_from_ionogram(ion)[0]
    fof2 = float(plasma_frequency(float(case["radar_nmf2_m3"]))) / 1e6
    end = float(case["echo_end_mhz"]) if case["echo_end_mhz"] else float("nan")
    row: dict[str, Any] = {
        "satellite": case["satellite"], "file": case["file"], "radar": case["radar"],
        "distance_km": case["distance_km"], "time_utc": case["time_utc"], "radar_fof2_mhz": round(fof2, 3),
        "sweep_top_mhz": float("nan"), "echo_end_mhz": end, "data_class": NO_FREQUENCIES,
        "tracked_samples": 0, "share_on_echo": float("nan"), "tracked_end_mhz": float("nan"),
        "tracker_fof2_mhz": float("nan"),
    }
    if not spectra:
        return row, None

    order = np.argsort([s.centre_frequency_hz for s in spectra])
    freq = np.array([spectra[i].centre_frequency_hz for i in order]) / 1e6
    rng = np.asarray(spectra[0].range_m, dtype=float) / 1e3
    image = np.array([np.asarray(spectra[i].power_db)[0][: rng.size] for i in order], dtype=np.float32)

    path_res = track_ionogram(ion, ion.dipole_field, cusp_min_samples=NO_CUSP_FIT, **TRACKER)
    f_path = np.asarray(path_res.freq_hz, dtype=float) / 1e6
    r_path = np.asarray(path_res.range_m[:, 0], dtype=float) / 1e3
    cusp = track_ionogram(ion, ion.dipole_field, **TRACKER).info["cusp"]
    fo = float(cusp["fo_hz"]) / 1e6 if cusp else float("nan")

    n, share = on_echo_share(f_path, r_path, coherent_echo(image, rng), freq, rng)
    finite = np.isfinite(r_path)
    top = float(freq.max())
    row.update(
        sweep_top_mhz=round(top, 3), data_class=classify(True, end, fof2, top, fraction),
        tracked_samples=n, share_on_echo=round(share, 3),
        tracked_end_mhz=round(float(f_path[finite].max()), 3) if finite.any() else float("nan"),
        tracker_fof2_mhz=round(fo, 3),
    )
    example = None
    if panel:
        show = freq <= 1.25 * fof2
        level = image[show] - np.median(image[show], axis=1, keepdims=True)
        example = {
            f"{panel}_freq_mhz": freq[show].astype(np.float32),
            f"{panel}_range_km": rng.astype(np.float32),
            f"{panel}_level_db": np.clip(level, 0.0, 40.0).astype(np.uint8),
            f"{panel}_path_mhz": f_path[finite].astype(np.float32),
            f"{panel}_path_km": r_path[finite].astype(np.float32),
        }
    return row, example


def _within(value: float, reference: float) -> str:
    if not math.isfinite(value):
        return "none"
    q = value / reference
    return "within" if 0.85 <= q <= 1.15 else ("high" if q > 1.15 else "low")


def summarise(rows: list[dict[str, Any]], fraction: float) -> dict[str, Any]:
    """The counts the dissertation quotes, from the rows of ``census.csv``."""
    classes = (REACHES, ENDS_BELOW, NO_ECHO, SWEEP_SHORT, NO_FREQUENCIES)
    passes = {(r["satellite"], r["time_utc"][:10], r["radar"]) for r in rows}
    reaching = [r for r in rows if r["data_class"] == REACHES]
    echo = [r for r in rows if math.isfinite(r["echo_end_mhz"]) and r["data_class"] != NO_FREQUENCIES]
    blank = [r for r in rows if not math.isfinite(r["echo_end_mhz"]) and r["data_class"] != NO_FREQUENCIES]
    ends = Counter(_within(r["tracked_end_mhz"], r["echo_end_mhz"]) for r in echo)
    shares = [r["share_on_echo"] for r in echo if math.isfinite(r["share_on_echo"])]
    blank_shares = [r["share_on_echo"] for r in blank if math.isfinite(r["share_on_echo"])]
    fitted = [r for r in echo if math.isfinite(r["tracker_fof2_mhz"]) and math.isfinite(r["tracked_end_mhz"])]
    return {
        "n": len(rows),
        "n_by_satellite": dict(Counter(r["satellite"] for r in rows)),
        "classes": {c: sum(r["data_class"] == c for r in rows) for c in classes},
        "classes_by_satellite": {s: {c: sum(r["data_class"] == c and r["satellite"] == s for r in rows) for c in classes}
                                 for s in sorted({r["satellite"] for r in rows})},
        "reach_fraction": fraction,
        "n_reaching_at": {f"{t:.2f}": sum(r["data_class"] != NO_FREQUENCIES and r["echo_end_mhz"] >= t * r["radar_fof2_mhz"]
                                          for r in rows) for t in (0.80, 0.85, 0.90)},
        "passes": len(passes),
        "passes_reaching": len({(r["satellite"], r["time_utc"][:10], r["radar"]) for r in reaching}),
        "echo": {
            "n": len(echo),
            "median_share_on_echo": float(np.median(shares)) if shares else float("nan"),
            "n_share_at_least_0p8": sum(s >= 0.8 for s in shares),
            "tracked_end_within_15pct": ends["within"], "tracked_end_short": ends["low"],
            "tracked_end_past": ends["high"], "no_tracked_end": ends["none"],
            "n_end_and_share": sum(_within(r["tracked_end_mhz"], r["echo_end_mhz"]) == "within"
                                   and r["share_on_echo"] >= 0.8 for r in echo),
        },
        "no_echo_with_data": {
            "n": len(blank),
            "n_given_a_fof2": sum(math.isfinite(r["tracker_fof2_mhz"]) for r in blank),
            "median_share_on_echo": float(np.median(blank_shares)) if blank_shares else float("nan"),
        },
        "fof2_over_tracked_end": {
            "n": len(fitted),
            "n_more_than_15pct_above": sum(r["tracker_fof2_mhz"] > 1.15 * r["tracked_end_mhz"] for r in fitted),
        },
        "reaching_fof2_vs_radar": dict(Counter(_within(r["tracker_fof2_mhz"], r["radar_fof2_mhz"]) for r in reaching)),
        "all_fof2_vs_radar": dict(Counter(_within(r["tracker_fof2_mhz"], r["radar_fof2_mhz"]) for r in rows)),
    }


def _summary_text(m: dict[str, Any]) -> str:
    c, e, b, f = m["classes"], m["echo"], m["no_echo_with_data"], m["fof2_over_tracked_end"]
    v = m["reaching_fof2_vs_radar"]
    return "\n".join([
        f"{m['n']} radar-coincident ISIS ionograms, {m['passes']} passes.",
        "",
        f"- Echo reaches {m['reach_fraction']} of the radar foF2: {c[REACHES]} (in {m['passes_reaching']} passes).  "
        f"Ends lower: {c[ENDS_BELOW]}.  No echo seen: {c[NO_ECHO]}.  Sweep stops short: {c[SWEEP_SHORT]}.  "
        f"No frequency values: {c[NO_FREQUENCIES]}.",
        f"- With an echo ({e['n']}): median share of tracked samples on it {e['median_share_on_echo']:.2f}; tracked end "
        f"within 15 % of the visible end on {e['tracked_end_within_15pct']}, short on {e['tracked_end_short']}, past it on "
        f"{e['tracked_end_past']}; both that and at least 0.8 on echo on {e['n_end_and_share']}.",
        f"- No echo but data ({b['n']}): a foF2 is given on {b['n_given_a_fof2']}.",
        f"- The cusp foF2 is more than 15 % above the tracked end on {f['n_more_than_15pct_above']} of {f['n']}.",
        f"- Where the echo reaches: foF2 within 15 % of the radar {v.get('within', 0)}, high {v.get('high', 0)}, "
        f"low {v.get('low', 0)}, none {v.get('none', 0)}.",
        "",
        "Caveats: the end of each echo was read by eye by one reader; the end can belong to the X trace; neither "
        "measure says which branch was followed or how much echo was missed; the radar is up to 500 km away; the "
        "tracker here has the F4 switches and the peak stop on, which are off by default.",
    ])


@register_study(
    "isr_echo_census",
    description="WP6: what the radar-coincident ISIS ionograms can test, and how far the tracker follows their echo",
    work_packages=["WP6"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.data import cache
    from tss.studies.jobs import write_json

    opts = {**DEFAULTS, **dict(config.get("isr_echo_census", {}) or {})}
    cases_path = Path(opts["cases"])
    cases_path = cases_path if cases_path.is_absolute() else repo_root() / cases_path
    cases = read_cases(cases_path)
    data_dir = Path(opts["data_dir"]) if opts["data_dir"] else cache.source_dir("spdf_isis_os2") / "files"
    found = {p.name: p for p in sorted(data_dir.rglob("*.os2bin"))}
    missing = [c["file"] for c in cases if c["file"] not in found]
    if missing:
        raise StudyInputMissing(
            f"{len(missing)} of {len(cases)} OS2 files are not under {data_dir} (first: {missing[0]}); "
            "fetch them with scripts/fetch_isis_os2_cases.py")

    manifest.add_input(cases_path, role="case list and hand-read echo ends")
    for case in cases:
        manifest.add_input(found[case["file"]], role="ISIS OS2 ionogram (SPDF)")
        digest = manifest.inputs[-1]["sha256"]
        if digest != case["sha256"]:
            raise ValueError(f"{case['file']} is not the file the echo end was read from (sha256 differs)")

    fraction = float(opts["reach_fraction"])
    jobs = [(c, str(found[c["file"]]), fraction,
             next((v for k, v in EXAMPLES.items() if c["file"].startswith(k)), "")) for c in cases]
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    workers = max(1, min(workers, len(jobs)))
    if workers == 1:
        results = [_job(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_job, jobs, chunksize=1))

    rows = [r for r, _ in results]
    census_path = out_dir / "census.csv"
    with census_path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    metrics = summarise(rows, fraction)
    summary_path = out_dir / "summary.json"
    write_json(summary_path, metrics)
    outputs = [census_path, summary_path]
    arrays: dict[str, np.ndarray] = {}
    for _, example in results:
        arrays.update(example or {})
    if arrays:
        examples_path = out_dir / "examples.npz"
        np.savez_compressed(examples_path, **arrays)
        outputs.append(examples_path)
    return StudyResult(outputs=outputs, summary=_summary_text(metrics), metrics=metrics)
