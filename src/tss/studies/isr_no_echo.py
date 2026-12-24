"""Layer: studies
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-01

Does the tracker's ``no_echo_reject`` switch drop the ionograms with no visible echo, and only those?

The cases and the hand-read echo ends are those of ``isr_echo_census``: an ionogram has an echo where
``echo_end_mhz`` is filled in, which is **one reader's judgement by eye**, and that is why this study is
``partial``.  The passes whose files
have data are split into two halves, alternately in the order of satellite, day and radar.  The rule
(the statistic and its two thresholds) was chosen on the ``design`` half as the one that drops most of the
ionograms without an echo and none with one; the ``test`` half was not used to choose it.

Each ionogram is run through two trackers, the ISIS adapter as it is (``default``) and with the four F4 switches and
the peak stop on (``f4``).  For each, ``no_echo.csv`` records the longest run the rule reads, whether the switch
rejects the ionogram, the foF2 given with the switch off, and the share of the tracked path (switch off) that lies
on visible echo, so that a rejection of an ionogram that has an echo can be checked against where the path was.

``tss study isr_no_echo --strict --set isr_no_echo.data_dir=<folder of *.os2bin>``; subfolders are searched.
Outputs: ``no_echo.csv`` (one row per ionogram with data and tracker) and ``summary.json``.
"""

from __future__ import annotations

import csv
import math
import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyInputMissing, StudyResult, register_study
from tss.studies.isr_echo_census import (
    NO_CUSP_FIT,
    TRACKER,
    coherent_echo,
    on_echo_share,
    read_cases,
)

TRACKERS: dict[str, dict[str, Any]] = {"default": {}, "f4": TRACKER}
DEFAULTS: dict[str, Any] = {"cases": "config/studies/isr_echo_census_cases.csv", "data_dir": None, "workers": None}


def mark_halves(rows: list[dict[str, Any]]) -> None:
    """Sets ``half`` to ``design`` or ``test``: whole passes (satellite, day, radar), alternately."""
    order = sorted({(r["satellite"], r["day"], r["radar"]) for r in rows})
    for r in rows:
        r["half"] = "design" if order.index((r["satellite"], r["day"], r["radar"])) % 2 == 0 else "test"


def _job(job: tuple[dict[str, str], str]) -> list[dict[str, Any]]:
    from tss.data import isis_os2
    from tss.l3_signal.isis_tracking import columns_from_ionogram, track_ionogram

    case, path = job
    ion = isis_os2.read_os2(path)
    spectra = columns_from_ionogram(ion)[0]
    if not spectra:
        return []
    order = np.argsort([s.centre_frequency_hz for s in spectra])
    freq = np.array([spectra[i].centre_frequency_hz for i in order]) / 1e6
    rng = np.asarray(spectra[0].range_m, dtype=float) / 1e3
    mask = coherent_echo(np.array([np.asarray(spectra[i].power_db)[0][: rng.size] for i in order]), rng)
    rows = []
    for name, settings in TRACKERS.items():
        path_res = track_ionogram(ion, ion.dipole_field, cusp_min_samples=NO_CUSP_FIT, **settings)
        n, share = on_echo_share(np.asarray(path_res.freq_hz) / 1e6, np.asarray(path_res.range_m[:, 0]) / 1e3,
                                 mask, freq, rng)
        off = track_ionogram(ion, ion.dipole_field, **settings).info["cusp"]
        on = track_ionogram(ion, ion.dipole_field, no_echo_reject=True, **settings).info
        rows.append({
            "tracker": name, "satellite": case["satellite"], "day": case["time_utc"][:10], "radar": case["radar"],
            "file": case["file"], "half": "",
            "has_echo": int(bool(case["echo_end_mhz"])), "echo_run": on["echo_run"], "rejected": int(on["no_echo"]),
            "tracked_samples": n, "share_on_echo": round(share, 3),
            "fof2_off_mhz": round(float(off["fo_hz"]) / 1e6, 3) if off else float("nan"),
        })
    return rows


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Per tracker and half: the ionograms with an echo that are rejected, and those without one that are caught."""

    def count(sel: list[dict[str, Any]]) -> dict[str, Any]:
        echo = [r for r in sel if r["has_echo"]]
        blank = [r for r in sel if not r["has_echo"]]
        return {"with_echo": len(echo), "with_echo_rejected": sum(r["rejected"] for r in echo),
                "without_echo": len(blank), "without_echo_rejected": sum(r["rejected"] for r in blank),
                "without_echo_given_a_fof2_off": sum(math.isfinite(r["fof2_off_mhz"]) for r in blank),
                "without_echo_given_a_fof2_on": sum(math.isfinite(r["fof2_off_mhz"]) and not r["rejected"]
                                                    for r in blank)}

    def median_share(sel: list[dict[str, Any]]) -> float:
        v = [r["share_on_echo"] for r in sel if math.isfinite(r["share_on_echo"])]
        return float(np.median(v)) if v else float("nan")

    out: dict[str, Any] = {}
    for name in TRACKERS:
        mine = [r for r in rows if r["tracker"] == name]
        echo = [r for r in mine if r["has_echo"]]
        rejected = [r for r in echo if r["rejected"]]
        out[name] = {
            "all": count(mine),
            **{h: count([r for r in mine if r["half"] == h]) for h in ("design", "test")},
            "rejected_with_echo": {
                "n": len(rejected),
                "n_without_a_sample_to_score": sum(r["tracked_samples"] == 0 for r in rejected),
                "median_share_on_echo": median_share(rejected),
                "n_share_at_least_0p5": sum(r["share_on_echo"] >= 0.5 for r in rejected),
            },
            "median_share_on_echo_kept": median_share([r for r in echo if not r["rejected"]]),
        }
    return out


def _summary_text(m: dict[str, Any]) -> str:
    lines = []
    for name, t in m.items():
        for h in ("design", "test", "all"):
            c = t[h]
            lines.append(f"- {name}, {h}: rejects {c['with_echo_rejected']} of {c['with_echo']} with an echo and "
                         f"{c['without_echo_rejected']} of {c['without_echo']} without.")
        r = t["rejected_with_echo"]
        lines.append(f"  Of the {r['n']} with an echo it rejects, the path was at least half on the echo in "
                     f"{r['n_share_at_least_0p5']}.")
    return "\n".join([*lines, "", "Caveats: whether there is an echo was read by eye by one reader; the rule was "
                      "chosen on the design half; it has not been tried on FMCW scenes."])


@register_study(
    "isr_no_echo",
    description="WP6: the no_echo_reject switch on the radar-coincident ISIS ionograms",
    work_packages=["WP6"],
    claims=["C2"],
    status="partial",
    requirements=["SCI-01"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.data import cache
    from tss.studies.jobs import write_json

    opts = {**DEFAULTS, **dict(config.get("isr_no_echo", {}) or {})}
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
        if manifest.inputs[-1]["sha256"] != case["sha256"]:
            raise ValueError(f"{case['file']} is not the file the echo end was read from (sha256 differs)")

    jobs = [(c, str(found[c["file"]])) for c in cases]
    workers = int(opts["workers"] or max((os.cpu_count() or 2) - 2, 1))
    workers = max(1, min(workers, len(jobs)))
    if workers == 1:
        results = [_job(j) for j in jobs]
    else:
        with ProcessPoolExecutor(max_workers=workers) as ex:
            results = list(ex.map(_job, jobs, chunksize=1))

    rows = [r for part in results for r in part]
    mark_halves(rows)
    csv_path = out_dir / "no_echo.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    metrics = summarise(rows)
    summary_path = out_dir / "summary.json"
    write_json(summary_path, metrics)
    return StudyResult(outputs=[csv_path, summary_path], summary=_summary_text(metrics), metrics=metrics)
