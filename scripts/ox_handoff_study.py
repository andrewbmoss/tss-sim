"""Can the samples above the end of the O trace be handed to X?  Two checks on the paths ``scripts/ox_xo_score.py`` saved (not held out).

    python scripts/ox_handoff_study.py oracle  runs/ox_xo2_a runs/ox_xo2_b [--variant off]
    python scripts/ox_handoff_study.py scan    runs/ox_xo2_a runs/ox_xo2_b [--variant off]

``oracle``: the O path is ended at TOPIST's highest O frequency (times 1.02) and every tracked O sample above it becomes an X sample.  TOPIST's
top is used here only to find the ceiling of the idea: nothing in flight knows it.

``scan``: an end of the O path that only the ionogram supplies.  Candidate cuts run through the upper part of the tracked O path; for
each, the samples below are inverted to a profile (:func:`tss.l3_signal.tracker.predict_x_range_m`, after the smoothing of
:func:`tss.l3_signal.ox_pair.smooth_curve`) and the samples above are compared with the X trace that profile implies.  The cut with
the most matches (within ``TOL_M``; at least ``H_MIN`` of them and at least twice as many as mismatches) wins; the tracked O samples above
it that match become X samples and the O path ends there.  Both are scored as ``ox_xo_score.py`` scores a path, and the true O samples
that the form loses (found with the pairing off, not found after) are counted.
"""

from __future__ import annotations

import argparse
import collections
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ox_heldout  # noqa: E402
import ox_xo_score as sc  # noqa: E402
from tss.data import isis_os2  # noqa: E402
from tss.l3_signal.ox_pair import smooth_curve  # noqa: E402
from tss.l3_signal.tracker import predict_x_range_m  # noqa: E402
from tss.studies import wp6_scaled_f2 as sf  # noqa: E402

NEAR_M = 250.0e3
H_MIN = 8
TOL_M = 60.0e3
STEP = 3
RATIO = 2.0


def scan_cut(f: np.ndarray, r_o: np.ndarray, h_sat_m: float, fld) -> tuple[int, np.ndarray, np.ndarray] | None:
    """The sample index at which the O path ends, the columns above it that match the X the profile below implies, and the prediction."""
    idx = np.flatnonzero(np.isfinite(r_o) & (r_o >= NEAR_M))
    if idx.size < 2 * H_MIN:
        return None
    best = None
    for c in range(max(int(0.3 * idx.size), H_MIN), idx.size - H_MIN, STEP):
        low, up = idx[: c + 1], idx[c + 1:]
        rl = np.full(f.size, np.nan)
        rl[low] = r_o[low]
        sm = smooth_curve(rl)
        use = np.isfinite(sm)
        if use.sum() < 5:
            continue
        pred = predict_x_range_m(f[use], sm[use], 0.999 * float(f[low[0]]), h_sat_m, fld, f[up])
        ok = np.isfinite(pred)
        if ok.sum() < H_MIN:
            continue
        res = np.abs(pred[ok] - r_o[up][ok])
        matched, bad = int((res <= TOL_M).sum()), int((res > TOL_M).sum())
        if matched >= H_MIN and matched >= RATIO * bad and (best is None or matched - bad > best[0]):
            best = (matched - bad, c, up[ok][res <= TOL_M], pred)
    if best is None:
        return None
    return int(idx[best[1]]), best[2], best[3]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("oracle", "scan"))
    ap.add_argument("dirs", nargs=2, help="the saved scores of the first and of the second sample")
    ap.add_argument("--variant", default="off", help="which saved tracking to start from (off, keep, ...)")
    a = ap.parse_args()
    tot = {k: collections.Counter() for k in ("o", "x", "x_past_peak")}
    lost = handed = found_off = cuts = n_pass = 0
    err: list[float] = []
    for sample, d in zip("ab", a.dirs, strict=True):
        rows, _ = ox_heldout.load(sample=sample)
        for r in rows:
            if not r["scored"]:
                continue
            n_pass += 1
            z0 = np.load(Path(d) / f"{r['name']}.off.npz")
            z = np.load(Path(d) / f"{r['name']}.{a.variant}.npz")
            f, rg = z["freq_hz"], z["range_m"].copy()
            fo, ro = r["rec"].o_trace_mhz_km
            if a.mode == "oracle":
                above = f > fo.max() * 1e6 * 1.02
                hand = above & np.isfinite(rg[:, 0])
            else:
                ion = isis_os2.read_os2(r["os2"])
                got = scan_cut(f, rg[:, 0], float(ion.alt_km) * 1e3, ion.dipole_field)
                above = np.zeros(f.size, dtype=bool)
                hand = above.copy()
                if got is not None:
                    cut, match, _pred = got
                    above[cut + 1:] = True
                    hand[match] = True
                    cuts += 1
                    err.append(float(f[cut]) / 1e6 - float(fo.max()))
            new = rg.copy()
            new[hand, 1] = rg[hand, 0]
            new[above, 0] = np.nan

            class _R:
                pass

            res = _R()
            res.freq_hz, res.range_m = f, new
            sc_ = sc.score_pass(res, r["rec"])
            for k in tot:
                tot[k].update(sc_[k])
            idx = sf.nearest_line(f, fo * 1e6)
            for k in range(fo.size):
                if idx[k] < 0:
                    continue
                was = np.isfinite(z0["range_m"][idx[k], 0]) and abs(z0["range_m"][idx[k], 0] / 1e3 - ro[k]) <= 15
                now = np.isfinite(new[idx[k], 0]) and abs(new[idx[k], 0] / 1e3 - ro[k]) <= 15
                found_off += bool(was)
                if was and not now:
                    lost += 1
                    handed += bool(np.isfinite(new[idx[k], 1]) and abs(new[idx[k], 1] / 1e3 - ro[k]) <= 15)
    print(a.mode, "from", a.variant, f"({n_pass} passes)")
    for k, t in tot.items():
        n = sum(t[c] for c in sc.CLASSES)
        print(f"  {k:12s}", {c: round(t[c] / n, 3) for c in sc.CLASSES})
    print(f"  true O samples found with the pairing off and lost: {lost} of {found_off} ({lost / max(found_off, 1):.3f}); X sits on them: {handed}")
    if a.mode == "scan":
        e = np.asarray(err)
        print(f"  cuts in {cuts} passes; cut minus TOPIST's top O frequency: median {np.median(e):.2f} MHz, within 0.5 MHz {int((abs(e) <= 0.5).sum())},"
              f" below it by more than 0.5 MHz {int((e < -0.5).sum())}, above by more than 0.5 MHz {int((e > 0.5).sum())}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
