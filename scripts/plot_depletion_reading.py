"""Draw one synthetic depletion case: the true O ranges, the tracker's trace and the second reading.

The figure of ``docs/depletion.md``.  Run from the repository root:
``python scripts/plot_depletion_reading.py --seed 101 --profile mid_night_min --index 3``.
Neither reading is checked against the truth here: points where the true curve has ended are not O echoes.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--seed", type=int, default=101)
    ap.add_argument("--profile", default="mid_night_min")
    ap.add_argument("--index", type=int, required=True)
    ap.add_argument("--per-profile", type=int, default=15, help="the set's size: the draw depends on it")
    ap.add_argument("--out", type=Path, default=Path("docs/figures/wp6_depletion_reading.png"))
    args = ap.parse_args()

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    from tss.config import load_yaml, resolve_path
    from tss.l3_signal import second_reading as s
    from tss.l4_retrieval.depletion import trace_signatures
    from tss.studies import wp6_depletion as study

    case = next(c for c in study.draw_cases(args.per_profile, seed=args.seed, depleted=True)
                if c["profile"] == args.profile and c["index"] == args.index)
    got = study.run_case(case, load_yaml(resolve_path("default")))
    ionogram, profile, echoes = got["ionogram"], got["profile_l4"], got["echoes_truth"]
    f0 = profile.flags["start_plasma_hz"]
    freq = np.asarray(ionogram.freq_hz, dtype=float)
    trace = np.asarray(ionogram.virtual_range_m, dtype=float)[:, 0]
    second = s.second_reading(got["l3"], got["signal"], got["platform"], ionogram, f0_hz=f0)
    ef, mode = np.asarray(echoes.freq_hz, dtype=float), np.asarray(echoes.mode).astype(str)
    er = 299_792_458.0 * np.asarray(echoes.group_delay_s, dtype=float) / 2.0
    truth = np.full(freq.shape, np.nan)
    for i, f in enumerate(freq):
        sel = (np.abs(ef - f) < 2.0e3) & (mode == "O")
        if sel.any():
            truth[i] = er[sel].min()

    old = trace_signatures(freq, trace, f0_hz=f0)
    new = trace_signatures(freq, second, f0_hz=f0, **s.load_model()["signatures"])
    words = {True: "crossing detected", False: "nothing detected"}
    shown = np.flatnonzero(np.isfinite(truth) | np.isfinite(trace) | np.isfinite(second))

    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    ax.plot(freq / 1e6, truth / 1e3, color="0.55", lw=1.2, marker=".", ms=4, label="true O echo")
    ax.plot(freq / 1e6, trace / 1e3, "o", ms=8, mfc="none", color="#2a78d6", mew=1.6,
            label=f"tracker's trace: {words[old['detected']]}")
    ax.plot(freq / 1e6, second / 1e3, "x", ms=7, color="#c2500f", mew=1.8,
            label=f"second reading: {words[new['detected']]}")
    ax.axvline(f0 / 1e6, color="0.3", lw=0.8, ls=":")
    ax.text(f0 / 1e6, 0.98, " $f_N$ at spacecraft", transform=ax.get_xaxis_transform(), va="top", fontsize=8)
    values = np.concatenate((truth, trace, second)) / 1e3
    values = values[np.isfinite(values) & (values < 900.0)]
    ax.set_ylim(0.0, 1.15 * values.max())
    ax.set_xlim(f0 / 1e6 - 0.15, freq[shown[-1]] / 1e6 + 0.15)
    ax.set_xlabel("sounding frequency (MHz)")
    ax.set_ylabel("virtual range below the spacecraft (km)")
    ax.set_title(f"A night depletion, synthetic ({args.profile}, seed {args.seed}, case {args.index})", fontsize=10)
    ax.grid(color="0.9", lw=0.6)
    ax.legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0.0, 0.93))
    fig.tight_layout()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.out, dpi=160)
    print(args.out, old["detected"], new["detected"])


if __name__ == "__main__":
    main()
