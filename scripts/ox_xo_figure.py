"""Figure of ``scripts/ox_xo_score.py``: where TOPIST's O and X samples go, and what the tracked X samples lie on (not held out).

    python scripts/ox_xo_figure.py runs/ox_xo2_a runs/ox_xo2_b docs/figures/ox_xo_score.png
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ox_xo_score as sc  # noqa: E402

COLORS = {"found": "#2a9d4b", "on_trace": "#2a9d4b", "other": "#d1495b", "on_other": "#d1495b", "near": "#e9c46a", "stray": "#7a5195",
          "none": "#bbbbbb", "no_truth": "#bbbbbb"}
LABELS = {"found": "on TOPIST's trace (within 1 cell)", "on_trace": "on TOPIST's trace (within 1 cell)", "other": "on TOPIST's other trace",
          "on_other": "on TOPIST's other trace", "near": "within 3 cells", "stray": "stray", "none": "no tracked sample",
          "no_truth": "TOPIST has no sample there"}


def main() -> int:
    *dirs, out = sys.argv[1:]
    passes: list[dict] = []
    for d in dirs:
        passes += json.loads((Path(d) / "passes.json").read_text())["passes"]
    s = sc.summarise(passes)
    tags = ["off", "replace", "keep", "swap", "repair"]
    names = {"off": "pairing off", "replace": "replace", "keep": "replace, nothing blanked", "swap": "swap", "repair": "tracked echoes only"}
    fig, axs = plt.subplots(2, 2, figsize=(13, 7.2), sharex=True)
    panels = [("o", sc.CLASSES, "TOPIST's O samples"), ("x", sc.CLASSES, "TOPIST's X samples, up to the O peak"),
              ("x_past_peak", sc.CLASSES, "TOPIST's X samples above the O peak"), ("p_x", sc.PCLASSES, "tracked X samples up to the O peak, by what they lie on")]
    for ax, (key, classes, title) in zip(axs.ravel(), panels, strict=True):
        for y, tag in enumerate(tags):
            left = 0.0
            for c in classes:
                v = s[key][tag]["pooled"][c]
                ax.barh(y, v, left=left, color=COLORS[c], edgecolor="white", label=LABELS[c] if y == 0 else None)
                if v >= 0.06:
                    ax.text(left + v / 2, y, f"{v:.2f}", ha="center", va="center", fontsize=8, color="white" if c in ("found", "on_trace", "stray", "other", "on_other") else "black")
                left += v
        ax.set_yticks(range(len(tags)), [names[t] for t in tags])
        ax.invert_yaxis()
        ax.set_xlim(0, 1)
        ax.set_title(f"{title}  (n = {s[key]['off']['n_samples']} for pairing off)", fontsize=10)
        ax.legend(fontsize=7, loc="lower center", bbox_to_anchor=(0.5, -0.42), ncol=3, frameon=False)
    for ax in axs[1]:
        ax.set_xlabel("share of samples (95 TOPIST passes pooled)")
    fig.suptitle("O and X paths against TOPIST's traces, with the pairing off and in its forms (both samples looked at: not held out)", fontsize=11)
    fig.tight_layout()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=150)
    return 0


if __name__ == "__main__":
    sys.exit(main())
