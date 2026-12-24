"""Score the O and the X path of the tracker against TOPIST's two traces, with the pairing off and in its forms (not held out).

    python scripts/ox_xo_score.py --sample b --out runs/ox_xo_b
    python scripts/ox_xo_score.py --summarise runs/ox_xo_a runs/ox_xo_b

Both TOPIST samples have been looked at while the pairing was built, so every number here is *not held out*.  Each scored pass (a
TOPIST file with quality 2 or better and an ionogram) is tracked with the census tracker settings and ``ox_pair`` off, then in four forms:

* ``replace``  : ``ox_pair`` (the paths rebuilt from the two curves);
* ``swap``     : ``ox_pair`` with ``ox_pair_swap``;
* ``keep``     : ``ox_pair`` with ``ox_pair_keep`` (a column the chosen curve does not reach is not blanked);
* ``repair``   : ``keep`` with ``ox_pair_tracked`` (curves from the tracked samples only).

Every TOPIST sample of a trace (O or X) is put in one class by the tracked path of that trace: ``found`` (a tracked sample within one
cell), ``other`` (the tracked sample is on TOPIST's other trace), ``near`` (not found, within three cells of the trace), ``stray``
(further off, on neither trace) and ``none`` (no tracked sample at that frequency).  For the X trace the samples above TOPIST's O
trace's highest frequency (the X trace continues past the O peak, where the tracker's ``peak_stop`` ends the search) are counted apart as
``past_peak`` and are not in the in-range shares.  No threshold or setting is chosen here.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

from tss.data import isis_os2
from tss.l3_signal.isis_tracking import track_ionogram
from tss.studies import wp6_scaled_f2 as sf
from tss.studies.isr_echo_census import TRACKER
from tss.studies.ox_jump_sort import CELL_M, _on

CLASSES = ("found", "other", "near", "stray", "none")
VARIANTS = {
    "off": {},
    "replace": {"ox_pair": True},
    "swap": {"ox_pair": True, "ox_pair_swap": True},
    "keep": {"ox_pair": True, "ox_pair_keep": True},
    "repair": {"ox_pair": True, "ox_pair_tracked": True, "ox_pair_keep": True},
}
PCLASSES = ("on_trace", "on_other", "near", "stray", "no_truth")


def classify(freq_hz: np.ndarray, tracked_m: np.ndarray, f_t: np.ndarray, r_t: np.ndarray, f_other: np.ndarray, r_other: np.ndarray,
             *, keep: np.ndarray | None = None) -> dict[str, int]:
    """The class of every sample of one TOPIST trace (``f_t``, ``r_t``) given one tracked path (module docstring); ``keep`` picks samples."""
    idx = sf.nearest_line(np.asarray(freq_hz, dtype=float), np.asarray(f_t, dtype=float) * 1e6)
    cell_km = CELL_M / 1e3
    out = dict.fromkeys(CLASSES, 0)
    for k in range(f_t.size):
        if keep is not None and not keep[k]:
            continue
        if idx[k] < 0 or not math.isfinite(tracked_m[idx[k]]):
            out["none"] += 1
            continue
        r = tracked_m[idx[k]] / 1e3
        e = abs(r - r_t[k])
        if e <= cell_km:
            out["found"] += 1
        elif _on(f_other, r_other, float(f_t[k]), r, cell_km):
            out["other"] += 1
        elif e <= 3 * cell_km:
            out["near"] += 1
        else:
            out["stray"] += 1
    return out


def precision(freq_hz: np.ndarray, tracked_m: np.ndarray, f_t: np.ndarray, r_t: np.ndarray, f_other: np.ndarray, r_other: np.ndarray,
              keep: np.ndarray) -> dict[str, int]:
    """The class of every tracked sample of one path (``keep`` picks them by frequency) against TOPIST's trace ``f_t, r_t``:
    ``on_trace`` (within one cell of it), ``on_other`` (within one cell of the other trace), ``near`` (within three cells), ``stray``,
    and ``no_truth`` (the trace has no sample at that frequency, TOPIST's range of it ends or has not begun)."""
    cell_km = CELL_M / 1e3
    out = dict.fromkeys(PCLASSES, 0)
    lo, hi = (float(f_t.min()) * 0.98, float(f_t.max()) * 1.02) if f_t.size > 1 else (1.0, 0.0)
    for i in np.flatnonzero(np.isfinite(tracked_m) & keep):
        f = float(freq_hz[i]) / 1e6
        if f < lo or f > hi:
            out["no_truth"] += 1
            continue
        r = tracked_m[i] / 1e3
        if _on(f_t, r_t, f, r, cell_km):
            out["on_trace"] += 1
        elif _on(f_other, r_other, f, r, cell_km):
            out["on_other"] += 1
        elif abs(float(np.interp(f, f_t[np.argsort(f_t)], r_t[np.argsort(f_t)])) - r) <= 3 * cell_km:
            out["near"] += 1
        else:
            out["stray"] += 1
    return out


def score_pass(res, rec) -> dict[str, dict[str, int]]:
    f_o, r_o = rec.o_trace_mhz_km
    f_x, r_x = rec.x_trace_mhz_km
    f_o, r_o, f_x, r_x = (np.asarray(v, dtype=float) for v in (f_o, r_o, f_x, r_x))
    peak = float(f_o.max()) if f_o.size else float("nan")
    rng = np.asarray(res.range_m, dtype=float)
    freq = np.asarray(res.freq_hz, dtype=float)
    past = f_x > peak
    out = {"o": classify(freq, rng[:, 0], f_o, r_o, f_x, r_x),
           "x": classify(freq, rng[:, 1], f_x, r_x, f_o, r_o, keep=~past),
           "x_past_peak": classify(freq, rng[:, 1], f_x, r_x, f_o, r_o, keep=past)}
    inb = freq / 1e6 <= peak
    out["p_o"] = precision(freq, rng[:, 0], f_o, r_o, f_x, r_x, np.ones(freq.size, dtype=bool))
    out["p_x"] = precision(freq, rng[:, 1], f_x, r_x, f_o, r_o, inb)
    out["p_x_past_peak"] = precision(freq, rng[:, 1], f_x, r_x, f_o, r_o, ~inb)
    return out


def _boot(d: list[float], n: int = 4000, seed: int = 1) -> list[float]:
    v = np.asarray(d, dtype=float)
    g = np.random.default_rng(seed)
    m = [float(g.choice(v, v.size).mean()) for _ in range(n)]
    return [round(float(np.percentile(m, 2.5)), 3), round(float(np.percentile(m, 97.5)), 3)]


def summarise(passes: list[dict]) -> dict:
    """Per variant and trace: the pooled share of every class (all samples of all passes) and the mean over passes of the found share;
    and the paired difference of the found share against ``off`` with a bootstrap interval over passes."""
    out: dict = {"n_passes": len(passes)}
    for trace in ("o", "x", "x_past_peak"):
        t: dict = {}
        for tag in VARIANTS:
            n = sum(sum(p[tag][trace][c] for c in CLASSES) for p in passes)
            pooled = {c: round(sum(p[tag][trace][c] for p in passes) / n, 3) if n else float("nan") for c in CLASSES}
            per = [p[tag][trace]["found"] / m for p in passes if (m := sum(p[tag][trace][c] for c in CLASSES)) > 0]
            t[tag] = {"n_samples": n, "pooled": pooled, "mean_found_per_pass": round(float(np.mean(per)), 3) if per else float("nan")}
            if tag != "off":
                d = [p[tag][trace]["found"] / m - p["off"][trace]["found"] / m for p in passes
                     if (m := sum(p[tag][trace][c] for c in CLASSES)) > 0]
                t[tag]["paired_vs_off"] = {"mean": round(float(np.mean(d)), 3), "ci95": _boot(d), "better": sum(x > 0.02 for x in d),
                                           "worse": sum(x < -0.02 for x in d), "same": sum(abs(x) <= 0.02 for x in d)}
        out[trace] = t
    for trace in ("p_o", "p_x", "p_x_past_peak"):
        out[trace] = {tag: {"n_samples": (n := sum(sum(p[tag][trace][c] for c in PCLASSES) for p in passes)),
                            "pooled": {c: round(sum(p[tag][trace][c] for p in passes) / n, 3) if n else float("nan") for c in PCLASSES},
                            "of_those_with_truth_on_trace": round(sum(p[tag][trace]["on_trace"] for p in passes)
                                                                  / max(n - sum(p[tag][trace]["no_truth"] for p in passes), 1), 3)}
                      for tag in VARIANTS}
    return out


def main(argv: list[str] | None = None) -> int:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if argv is None and len(sys.argv) > 2 and sys.argv[1] == "--summarise":
        allp: list[dict] = []
        for d in sys.argv[2:]:
            allp += json.loads((Path(d) / "passes.json").read_text())["passes"]
            print(d, json.dumps(summarise(json.loads((Path(d) / "passes.json").read_text())["passes"]), indent=1))
        print("both", json.dumps(summarise(allp), indent=1))
        return 0
    import ox_heldout  # noqa: PLC0415 - the loader of the two samples lives there

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True)
    ap.add_argument("--sample", choices=("a", "b"), default="b")
    a = ap.parse_args(argv)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    rows, notes = ox_heldout.load(sample=a.sample)
    res_rows = []
    for r in rows:
        if not r["scored"]:
            continue
        ion = isis_os2.read_os2(r["os2"])
        one = {"name": r["name"], "run": r["run"], "n_o": int(r["rec"].o_trace_mhz_km[0].size), "n_x": int(r["rec"].x_trace_mhz_km[0].size)}
        for tag, extra in VARIANTS.items():
            res = track_ionogram(ion, ion.dipole_field, **{**TRACKER, **extra})
            one[tag] = score_pass(res, r["rec"])
            np.savez_compressed(out / f"{r['name']}.{tag}.npz", freq_hz=np.asarray(res.freq_hz), range_m=np.asarray(res.range_m))
            one[tag]["decision"] = str(res.info.get("ox_pair", {}).get("decision"))
        res_rows.append(one)
        print(r["name"], flush=True)
    (out / "passes.json").write_text(json.dumps({"unreadable": notes, "passes": res_rows}, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
