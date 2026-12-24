"""Figure of second-sample passes for a look at what ``ox_pair`` does: plain ionogram, pairing off, replace, swap.

    python scripts/ox_heldout_figure.py --scores runs/ox_swap_b/passes.json --out docs/figures/ox_pair_second_sample.png

The passes are chosen by a rule that does not look at the pictures, from the scores of ``scripts/ox_heldout.py --sample b``, at most
one per run (consecutive ionograms are near copies): the two with the largest gain of the found share when ``ox_pair`` (replace)
is on, the two with the largest loss, and two unchanged ones (found share changed by 0.02 or less under replace and swap) whose
share with pairing off is nearest the median of all scored passes.  The first column is the ionogram with nothing drawn on it;
the others show TOPIST's O (blue rings) and X (green rings) and the tracked O (red dots) and X (orange dots), with the found share of
TOPIST's O in the title.  The tracker settings are those of the census (``isr_echo_census.TRACKER``).
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from tss.data import cache, isis_os2
from tss.data import spdf_topist as tp
from tss.l3_signal.isis_tracking import columns_from_ionogram, track_ionogram
from tss.studies.isr_echo_census import TRACKER
from tss.studies.ox_jump_sort import topist_shares


def choose(rows: list[dict]) -> list[tuple[str, dict]]:
    out: list[tuple[str, dict]] = []
    used: set[int] = set()

    def take(label: str, cands: list[dict], n: int) -> None:
        got = 0
        for r in cands:
            if r["run"] in used or got >= n:
                continue
            used.add(r["run"])
            out.append((label, r))
            got += 1

    d = sorted(rows, key=lambda r: r["pair_found"] - r["base_found"])
    take("pairing helped most", d[::-1], 2)
    take("pairing lost most", d, 2)
    med = float(np.median([r["base_found"] for r in rows]))
    same = [r for r in rows if abs(r["pair_found"] - r["base_found"]) <= 0.02 and abs(r["swap_found"] - r["base_found"]) <= 0.02]
    take("unchanged", sorted(same, key=lambda r: abs(r["base_found"] - med)), 2)
    return out


def main(argv: list[str] | None = None) -> int:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scores", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    rows = json.loads(Path(a.scores).read_text())
    d = cache.source_dir(tp.SOURCE)
    picks = choose(rows)
    variants = (("pairing off", {}), ("pairing on (replace)", {"ox_pair": True}),
                ("pairing on (swap)", {"ox_pair": True, "ox_pair_swap": True}))
    fig, axs = plt.subplots(len(picks), 4, figsize=(17, 3.5 * len(picks)))
    for i, (label, r) in enumerate(picks):
        rec = tp.read_topist(d / "files_b" / r["name"])
        os2 = next(d / "os2_b" / n for n in tp.os2_names(r["name"]) if (d / "os2_b" / n).exists())
        ion = isis_os2.read_os2(os2)
        sp = columns_from_ionogram(ion)[0]
        f = np.array([s.centre_frequency_hz for s in sp]) / 1e6
        rng = sp[0].range_m / 1e3
        img = np.array([s.power_db[0] for s in sp])
        fo, ro = rec.o_trace_mhz_km
        fx, rx = rec.x_trace_mhz_km
        top = max(fo.max(), fx.max() if fx.size else 0.0) * 1.3
        rmax = max(ro.max(), rx.max() if rx.size else 0.0) * 1.4
        show = np.clip(img - np.median(img, axis=1, keepdims=True), 0, 30).T
        for j in range(4):
            ax = axs[i, j]
            ax.pcolormesh(f, rng, show, cmap="Greys", shading="auto")
            ax.set_xlim(0.5, top)
            ax.set_ylim(0, rmax)
            if j == 0:
                ax.set_title(f"{label}: {r['name'][:14]}\nplain ionogram, nothing drawn on it", fontsize=9)
                ax.set_ylabel("virtual range (km)")
                continue
            name, extra = variants[j - 1]
            res = track_ionogram(ion, ion.dipole_field, **{**TRACKER, **extra})
            sh = topist_shares(res.freq_hz, res.range_m, fo, ro, fx, rx)
            ax.plot(fo, ro, "o", mfc="none", mec="tab:blue", ms=5, mew=0.8)
            ax.plot(fx, rx, "o", mfc="none", mec="tab:green", ms=5, mew=0.8)
            ax.plot(res.freq_hz / 1e6, res.range_m[:, 0] / 1e3, ".", color="red", ms=2.5, alpha=0.8)
            ax.plot(res.freq_hz / 1e6, res.range_m[:, 1] / 1e3, ".", color="darkorange", ms=2.5, alpha=0.8)
            ax.set_title(f"{name}: found {sh['found']:.2f}, on X {sh['on_x']:.2f}", fontsize=9)
        if i == len(picks) - 1:
            for ax in axs[i]:
                ax.set_xlabel("frequency (MHz)")
    axs[0, 1].plot([], [], "o", mfc="none", mec="tab:blue", label="TOPIST O")
    axs[0, 1].plot([], [], "o", mfc="none", mec="tab:green", label="TOPIST X")
    axs[0, 1].plot([], [], "r.", label="tracked O")
    axs[0, 1].plot([], [], ".", color="darkorange", label="tracked X")
    axs[0, 1].legend(fontsize=7, loc="upper left")
    fig.tight_layout()
    fig.savefig(a.out, dpi=100)
    print("\n".join(f"{lab}: {r['name']} base {r['base_found']:.2f} pair {r['pair_found']:.2f} swap {r['swap_found']:.2f}" for lab, r in picks))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
