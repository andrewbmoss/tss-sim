"""Layer: scripts
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-05, SCI-07, SCI-18

Old against new for the pinned numbers: ``wp5_rebaseline_<step>`` against ``wp6_p6b_<step>``.

For each step whose new folder exists, the numeric entries of the study's JSON files (every ``*.json`` in the folder but the manifest and
``latest.json``) are matched by their path and the entries that moved are listed with the old value, the new value and the relative change,
largest first.  A step with no old folder (``budget``, ``law_*``) or no new one is named and left out.  The Technical Volume labels that read
each step are those of ``data/reference/README.md``; ``TV`` below maps the step to them so the report says which tables and text to update.

    python scripts/compare_pins.py --out results/p6b/old_against_new.md
    python scripts/compare_pins.py --only m2_isis1,peak_chapman --top 60
"""

from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

REF = Path(__file__).resolve().parents[1] / "data" / "reference"
OLD = os.environ.get("TSS_CMP_OLD", "wp5_rebaseline_")
NEW = os.environ.get("TSS_CMP_NEW", "wp6_p6b_")
"""``TSS_CMP_OLD=wp6_p6b_ TSS_CMP_NEW=wp6_p6c_`` compares the starting-value cut-off rerun of 26 December 2026 with the Jackson-law pins."""

TV = {
    "m2_chapman_on": "tab:m2 (Chapman rows)", "m2_chapman_off": "tab:m2 (Chapman rows)",
    "m2_isis1": "tab:m2 (ISIS-1 rows), SCI-05 and SCI-07 verdicts, tab:trackerchoice text",
    "campaign": "tab:wp6calib, tab:wp6budget text", "sigma_calibration": "tab:wp6calib, fig:wp6calib, fig:wp6sigma",
    "bias": "bias table text (the 964 m lamina_law row), fig:wp6steady", "coverage": "tab:wp6cover, fig:wp6cover (SCI-18)",
    "coverage_terms_off": "tab:wp6cover (terms off)", "mc": "tab:wp6mc, tab:wp6routetwo", "f0": "fig:wp6f0fix, fig:wp6f0err, fig:wp6linear",
    "peak_chapman": "tab:wp6peak, fig:wp6peak, sec:wp6peak (SCI-01)", "peak_isis1": "sec:wp6peak (ISIS-1 paragraph)",
    "first_lamina": "sec:wp6firstlamina", "first_lamina_budget": "sec:wp6firstlamina", "field_model_budget": "sec:wp6field",
    "ins09": "tab:c3ins09, fig:c3ins09", "depletion_trace": "tab:depletion, fig:depletionrates",
    "depletion_reader": "tab:depletion, fig:depletionexample", "field_inversion": "tab:fieldinversion, fig:wp6steady",
    "scaled_f2": "tab:wp6scaledf2, sec:wp6scaledf2", "budget": "(no old pin; P6a table for WP7)",
    "route_two": "tab:wp6routetwo, fig:wp6route, tab:c3second", "walls": "tab:p6walls, fig:p6walls, sec:c3twochain",
    "walls_exit": "tab:p6edge, tab:p6sci23", "law_first_lamina": "(no old pin)", "law_field_model": "(no old pin)",
}


def leaves(obj: object, path: str = "") -> dict[str, float]:
    out: dict[str, float] = {}
    if isinstance(obj, bool):
        return out
    if isinstance(obj, (int, float)):
        if math.isfinite(float(obj)):
            out[path] = float(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            out.update(leaves(v, f"{path}/{k}"))
    elif isinstance(obj, list) and len(obj) <= 64:
        for i, v in enumerate(obj):
            out.update(leaves(v, f"{path}[{i}]"))
    return out


def load(folder: Path) -> dict[str, float]:
    out: dict[str, float] = {}
    for p in sorted(folder.glob("*.json")):
        if p.name in ("manifest.json", "latest.json"):
            continue
        try:
            out.update(leaves(json.loads(p.read_text(encoding="utf-8")), p.stem))
        except (OSError, ValueError):
            continue
    return out


def compare(step: str, top: int) -> list[str]:
    old_dir, new_dir = REF / f"{OLD}{step}", REF / f"{NEW}{step}"
    head = [f"## {step}", "", f"TV: {TV.get(step, '?')}", ""]
    if not new_dir.exists():
        return head + ["Not run (no new folder).", ""]
    if not old_dir.exists():
        return head + [f"No old folder `{OLD}{step}`; new folder `{NEW}{step}` only.", ""]
    a, b = load(old_dir), load(new_dir)
    common = sorted(set(a) & set(b))
    moved = []
    for k in common:
        x, y = a[k], b[k]
        if x == y:
            continue
        scale = max(abs(x), abs(y))
        rel = abs(y - x) / scale if scale > 0 else 0.0
        if rel > 1e-9:
            moved.append((rel, k, x, y))
    moved.sort(reverse=True)
    rows = [f"{len(common)} numbers in common, {len(moved)} differ, {len(set(a) ^ set(b))} present in only one.", ""]
    if moved:
        rows += ["| path | old | new | change |", "|---|---|---|---|"]
        for _rel, k, x, y in moved[:top]:
            rows.append(f"| `{k}` | {x:.6g} | {y:.6g} | {100 * (y - x) / x:+.1f} % |" if x else f"| `{k}` | {x:.6g} | {y:.6g} | |")
        if len(moved) > top:
            rows.append(f"| ... | {len(moved) - top} more | | |")
        rows.append("")
    return head + rows


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--only", default="")
    ap.add_argument("--top", type=int, default=40)
    a = ap.parse_args()
    steps = [s for s in a.only.split(",") if s] or sorted(p.name[len(NEW):] for p in REF.glob(f"{NEW}*"))
    text = [f"# Old against new: `{OLD}*` against `{NEW}*`", ""]
    for s in steps:
        text += compare(s, a.top)
    body = "\n".join(text) + "\n"
    if a.out:
        a.out.parent.mkdir(parents=True, exist_ok=True)
        a.out.write_text(body, encoding="utf-8")
    else:
        print(body)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
