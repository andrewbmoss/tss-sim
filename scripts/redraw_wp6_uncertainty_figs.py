"""Layer: scripts
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07, SCI-18

Redraw the propagated-uncertainty figures of the Technical Volume from the ``wp6_startdefaults_*`` pins.

The figures ``wp6_sigma``, ``wp6_linear``, ``wp6_calib``, ``wp6_f0err``, ``wp6_f0fix``, ``wp6_cover``, ``wp6_route``, ``wp6_steady`` and ``wp6_resid``
are drawn by ``TechnicalVolume/figures/src/wp6_uncertainty_figs.py`` of the Dissertation repository, which reads copies of pinned study outputs.  This
script stages a scratch copy of the figure folder (the script and its ``data`` folder, unmodified), overwrites the files that the ``wp6_startdefaults_*``
pins replace (list in ``COPIES``), runs the script there and writes the PDF and PNG of the figures that read them into an output folder.  Nothing in
the Dissertation repository or in ``data/reference`` is written.

Usage: python scripts/redraw_wp6_uncertainty_figs.py DISSERTATION_FIGURES_DIR [OUT_DIR]
(``DISSERTATION_FIGURES_DIR`` is ``Dissertation/TechnicalVolume/figures``; ``OUT_DIR`` defaults to ``figures_out``.)
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "data" / "reference"

COPIES = (
    ("wp6_startdefaults_f0", ("wp6_f0.json", "wp6_f0_drift_error.csv", "wp6_f0_errors.csv", "wp6_f0_pairs.csv", "wp6_f0_sigma_z.csv")),
    ("wp6_startdefaults_sigma_calibration", ("wp6_sigma_calibration_classes.csv", "wp6_sigma_calibration_hist.csv")),
    ("wp6_startdefaults_bias", ("wp6_bias_pairs.csv", "wp6_bias_steady.csv")),
    ("wp6_startdefaults_coverage", ("wp6_coverage_zscores.csv",)),
    ("wp6_startdefaults_mc", ("wp6_mc_route_two.csv",)),
    ("wp6_startdefaults_campaign", ("wp6_campaign_samples.csv.gz",)),
)
FIGURES = ("wp6_sigma", "wp6_linear", "wp6_calib", "wp6_f0err", "wp6_f0fix", "wp6_cover", "wp6_route", "wp6_steady", "wp6_resid")


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    figures_dir = Path(argv[0]).resolve()
    out = Path(argv[1] if len(argv) > 1 else "figures_out").resolve()
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp) / "figures"
        (stage / "src").mkdir(parents=True)
        shutil.copy(figures_dir / "src" / "wp6_uncertainty_figs.py", stage / "src")
        shutil.copytree(figures_dir / "data", stage / "data")
        for folder, names in COPIES:
            for name in names:
                shutil.copy(REF / folder / name, stage / "data" / name)
        env = {**os.environ, "TSS_SIM_SRC": str(REF.parents[1] / "src"), "PYTHONIOENCODING": "utf-8"}
        subprocess.run([sys.executable, "wp6_uncertainty_figs.py"], cwd=stage / "src", env=env, check=True)
        for name in FIGURES:
            for ext in (".pdf", ".png"):
                shutil.copy(stage / f"{name}{ext}", out / f"{name}{ext}")
    print("wrote", ", ".join(FIGURES), "to", out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
