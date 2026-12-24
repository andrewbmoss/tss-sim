"""Does the O and X reading agree across the ionograms of a run?  (diagnostic for ``tss.l3_signal.ox_pass``)

Layer: L3
WP: WP6
Claims: C2
Status: partial
Requirements: SCI-05

The 170 radar-coincident ISIS ionograms (``config/studies/isr_echo_census_cases.csv``) come in runs of consecutive ionograms 14 to
22 s apart.  There is no scaled O trace for them, so this is not a score.  It asks what the pass-level decision needs to be true:

* how many ionograms the single-ionogram test decides (``ox_pair``), and how many a run decides once the tests are pooled;
* leave-one-out: where an ionogram decides for itself, does the pooled test of the *other* ionograms of its run say the same?

Not a run for the dissertation: nothing under ``data/reference`` is read or written.  Usage::

    python scripts/ox_pass_runs.py --radar-dir <folder of *.os2bin> --out <folder>

Tracker: the census tracker (``tss.studies.isr_echo_census.TRACKER``) with ``ox_pair`` on.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np


def _track(path: str) -> dict:
    from tss.data import isis_os2
    from tss.l3_signal.isis_tracking import track_ionogram
    from tss.studies.isr_echo_census import TRACKER

    ion = isis_os2.read_os2(path)
    if not np.any(np.isfinite(ion.freq_mhz)):
        return {"file": Path(path).name, "skipped": True}
    t = (ion.doy * 24.0 + ion.hour) * 3600.0 + ion.minute * 60.0 + ion.second
    try:
        res = track_ionogram(ion, ion.dipole_field, **{**TRACKER, "ox_pair": True})
    except Exception as exc:  # noqa: BLE001 - a file the tracker cannot take is a result
        return {"file": Path(path).name, "skipped": True, "error": repr(exc)}
    info = res.info.get("ox_pair", {})
    keep = ("decision", "n_both", "res_lower_is_o_m", "res_upper_is_o_m", "o_is_lower")
    return {"file": Path(path).name, "skipped": False, "key": f"{ion.satellite}-{ion.year}", "t_s": t,
            **{k: info.get(k) for k in keep}}


def _share(ion, res) -> dict:
    """The share of the tracked O path on the other echo, as in ``ox_jump_sort`` (only where the one-profile test says which echo is O)."""
    from tss.l3_signal import ox_jumps as oj
    from tss.l3_signal.isis_tracking import columns_from_ionogram

    f_img, r_img, img = oj.image_from_spectra(columns_from_ionogram(ion)[0])
    f = np.asarray(res.freq_hz, dtype=float)
    r = np.asarray(res.range_m[:, 0], dtype=float)
    pair = oj.pair_summary(f, r, power_db=img, image_freq_hz=f_img, image_range_m=r_img, f_start_hz=float(res.info["priors"]["f_n_hz"]),
                           h_sat_m=float(ion.alt_km) * 1e3, fld=ion.dipole_field, f_min_hz=1.8e6)
    return {"o_is": pair["o_is"], "on_x_share": pair["on_x_share"]}


def _run_pooled(paths: list[str]) -> list[dict]:
    from tss.data import isis_os2
    from tss.l3_signal.ox_pass import track_runs
    from tss.studies.isr_echo_census import TRACKER

    pairs = [(p, isis_os2.read_os2(p)) for p in paths]
    pairs = [(p, i) for p, i in pairs if np.any(np.isfinite(i.freq_mhz))]
    good = [i for _p, i in pairs]
    out: list[dict] = []
    try:
        results, _recs = track_runs(good, max_gap_s=1.0e9, **TRACKER)     # the run is given: one call per run
    except Exception as exc:  # noqa: BLE001
        return [{"file": Path(p).name, "error": repr(exc)} for p in paths]
    for (p, ion), res in zip(pairs, results, strict=True):
        try:
            out.append({"file": Path(p).name, **_share(ion, res)})
        except Exception as exc:  # noqa: BLE001
            out.append({"file": Path(p).name, "error": repr(exc)})
    return out


def _stat(rows: list[dict]) -> dict:
    v = [r["on_x_share"] for r in rows if r.get("o_is") not in (None, 0.0) and r.get("on_x_share") is not None and np.isfinite(r["on_x_share"])]
    return {"n_o_identified": len(v), "median": float(np.median(v)) if v else None, "mean": float(np.mean(v)) if v else None,
            "over_20_percent": int(sum(x > 0.2 for x in v))}


def main() -> None:
    from tss.l3_signal.ox_pass import pool_orientation, runs_by_time
    from tss.studies.isr_echo_census import read_cases

    ap = argparse.ArgumentParser()
    ap.add_argument("--radar-dir", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cases", default="config/studies/isr_echo_census_cases.csv")
    ap.add_argument("--max-gap-s", type=float, default=60.0)
    a = ap.parse_args()
    files = {p.name: p for p in sorted(Path(a.radar_dir).rglob("*.os2bin"))}
    cases = read_cases(Path(a.cases))
    paths = [str(files[c["file"]]) for c in cases]
    with ProcessPoolExecutor(max_workers=6) as ex:
        rows = list(ex.map(_track, paths))
    ok = [r for r in rows if not r["skipped"]]
    runs = runs_by_time([r["t_s"] for r in ok], [r["key"] for r in ok], a.max_gap_s)
    out = {"n_ionograms": len(ok), "n_skipped": len(rows) - len(ok), "max_gap_s": a.max_gap_s}
    out["runs_by_size"] = {str(n): sum(1 for r in runs if len(r) == n) for n in sorted({len(r) for r in runs})}
    out["single_decided"] = sum(1 for r in ok if r["decision"] == "profile")
    out["single_decided_in_runs_of_3_or_more"] = sum(1 for r in runs if len(r) >= 3 for k in r if ok[k]["decision"] == "profile")
    pooled_decided = 0
    loo_n = loo_agree = 0
    conflict_n = 0
    run_rows = []
    for r in runs:
        infos = [{k: ok[i][k] for k in ("n_both", "res_lower_is_o_m", "res_upper_is_o_m") if ok[i][k] is not None} for i in r]
        pooled = pool_orientation(infos)
        if pooled["o_lower"] is not None:
            pooled_decided += len(r)
        own = [ok[i]["o_is_lower"] for i in r if ok[i]["decision"] == "profile"]
        if own and len(set(own)) > 1:
            conflict_n += 1
        for j, i in enumerate(r):
            if ok[i]["decision"] != "profile" or len(r) < 3:
                continue
            others = pool_orientation(infos[:j] + infos[j + 1:])
            if others["o_lower"] is not None:
                loo_n += 1
                loo_agree += int(others["o_lower"] == ok[i]["o_is_lower"])
        run_rows.append({"files": [ok[i]["file"] for i in r], "n": len(r), "pooled_o_lower": pooled["o_lower"],
                         "own": [str(ok[i]["decision"]) + ":" + str(ok[i]["o_is_lower"]) for i in r]})
    out["ionograms_in_runs_the_pooled_test_decides"] = pooled_decided
    out["runs_where_deciding_ionograms_disagree"] = conflict_n
    out["runs_with_deciding_ionograms"] = sum(1 for r in run_rows if any(o.startswith("profile") for o in r["own"]))
    out["leave_one_out"] = {"tested": loo_n, "agree": loo_agree}
    # the radar measure of ``ox_jump_sort`` (share of the tracked O path on the other echo, where the test says which echo is O), with
    # the runs of the pass-level decision.  The runs are the ones found above; the file order is the case list's.
    run_paths = [[str(files[ok[i]["file"]]) for i in r] for r in runs]
    with ProcessPoolExecutor(max_workers=6) as ex:
        pooled_rows = [row for part in ex.map(_run_pooled, run_paths) for row in part]
    out["on_other_echo_share_pass_level"] = _stat(pooled_rows)
    out["n_pooled_errors"] = sum(1 for r in pooled_rows if "error" in r)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    (Path(a.out) / "pooled_rows.json").write_text(json.dumps(pooled_rows, indent=1), encoding="utf-8")
    (Path(a.out) / "summary.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    (Path(a.out) / "runs.json").write_text(json.dumps(run_rows, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
