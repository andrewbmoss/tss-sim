"""Layer: scripts
WP: WP6
Claims: C2
Status: exploratory
Requirements: SCI-01

Ionograms with the tracked paths and the radar peak drawn on them, to see where the paths leave the echo.

Reads the ``rows.json`` and the paths of ``scripts/path_cleanup_score.py``.  Each panel is one ionogram: the image (amplitude), the O path (white
dots), the X path (red), the radar foF2 (vertical dashed line) and the range of the radar peak, satellite height minus hmF2 (horizontal dashed line).
Panels are picked at random with a fixed seed from the ionograms with a tracked O path, or by ``--files``.

``python scripts/path_cleanup_figure.py ../runs/pc_a --variant pair --n 12 --out docs/figures/path_cleanup_examples.png``
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))


def main() -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from path_cleanup_score import cases
    from tss.data import isis_os2

    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("run", type=Path)
    ap.add_argument("--storage", type=Path, default=Path("C:/Users/Andrew/mcp_code_executor/storage"))
    ap.add_argument("--variant", nargs="+", default=["pair"], help="one column per variant")
    ap.add_argument("--n", type=int, default=12)
    ap.add_argument("--files", nargs="*", default=[])
    ap.add_argument("--seed", type=int, default=3)
    ap.add_argument("--out", type=Path, required=True)
    a = ap.parse_args()
    rows = json.load(open(a.run / "rows.json"))
    by = {(r["file"], r["variant"]): r for r in rows}
    cs = {c["os2"]: c for c in cases(a.storage)}
    base = a.variant[0]
    ok = sorted(f for (f, v), r in by.items() if v == base and r.get("n_o", 0) > 0 and r.get("radar_hm_km") is not None)
    if a.files:
        pick = a.files
    else:
        pick = list(np.random.default_rng(a.seed).choice(ok, size=min(a.n, len(ok)), replace=False))
    nc = len(a.variant)
    fig, axes = plt.subplots(len(pick), nc, figsize=(4.6 * nc, 3.0 * len(pick)), squeeze=False)
    for i, f in enumerate(pick):
        c = cs[f]
        ion = isis_os2.read_os2(c["path"])
        from tss.l3_signal.isis_tracking import columns_from_ionogram

        spectra = columns_from_ionogram(ion)[0]
        order = np.argsort([q.centre_frequency_hz for q in spectra])
        fr = np.array([spectra[k].centre_frequency_hz for k in order]) / 1e6
        rng_km = np.asarray(spectra[0].range_m, float) / 1e3
        img = np.array([np.asarray(spectra[k].power_db)[0][: rng_km.size] for k in order], float)
        img = np.clip(img - np.median(img, axis=1, keepdims=True), 0, 40).T
        for j, v in enumerate(a.variant):
            ax = axes[i, j]
            ax.pcolormesh(fr, rng_km, img, cmap="gray_r", shading="auto", rasterized=True, vmin=0, vmax=30)
            r = by.get((f, v), {})
            z = a.run / f"{f}.{v}.npz"
            if z.exists():
                d = np.load(z)
                fz = d["freq_hz"] / 1e6
                for k, col in ((0, "tab:cyan"), (1, "tab:red")):
                    m = np.isfinite(d["range_m"][:, k])
                    ax.plot(fz[m], d["range_m"][m, k] / 1e3, ".", ms=2.5, color=col)
            fo = 8.98 * np.sqrt(c["rp"]["nmf2"]) / 1e6 if c["rp"] else 8.0
            if c.get("topist"):
                from tss.data import spdf_topist as tp

                rec = tp.read_topist(c["topist"])
                ax.plot(*rec.o_trace_mhz_km, "o", mfc="none", mec="tab:orange", ms=4, mew=0.7)
                ax.plot(*rec.x_trace_mhz_km, "s", mfc="none", mec="tab:purple", ms=4, mew=0.7)
            if c["rp"] is not None:
                ax.axvline(fo, color="tab:green", ls="--", lw=1)
                ax.axhline(ion.alt_km - c["rp"]["hmf2_km"], color="tab:green", ls="--", lw=1)
            ax.set_xlim(fr[0], min(fr[-1], 1.25 * (fo if c["rp"] else 8)))
            ax.set_ylim(0, float(rng_km[-1]))
            hm = r.get("layered_hm_km")
            ax.set_title(f"{f[:14]} {v}  hmF2 {hm - c['rp']['hmf2_km']:+.0f} km" if hm is not None and np.isfinite(hm) and c["rp"] else f"{f[:14]} {v}", fontsize=8)
            ax.tick_params(labelsize=7)
    fig.supxlabel("frequency (MHz); green dashed: radar foF2 and radar peak range", fontsize=9)
    fig.supylabel("range (km); cyan: tracked O, red: tracked X; orange o / purple s: TOPIST O / X", fontsize=9)
    fig.tight_layout()
    a.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(a.out, dpi=110)
    print("saved", a.out, len(pick), "ionograms")


if __name__ == "__main__":
    sys.exit(main())
