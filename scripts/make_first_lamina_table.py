"""Write ``config/uncertainty/first_lamina.yaml`` from the pinned synthetic sweep of ``wp6_first_lamina``.

WP6 first-lamina plan, step 2 (Option B).  The table is read from the pinned reference, not from a new run, so that
the term is the step-1 measurement itself:

    python scripts/make_first_lamina_table.py
    python scripts/make_first_lamina_table.py --shape h150 --level-rule profile_median --out <path>
    python scripts/make_first_lamina_table.py --law jackson --reference results/<sweep run with lamina_law jackson>

With ``--law`` other than ``linear_f`` the table is that law's: it is read from a sweep run with
``--set wp6_first_lamina.lamina_law=<law> --set tiers.l4...`` (a NEW folder, not the pinned reference) and written to
``config/uncertainty/first_lamina_laws.yaml`` under the law's name; ``first_lamina.yaml`` is never touched.

``--reference`` names another folder holding ``wp6_first_lamina_synthetic.csv`` and its ``manifest.json``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tss.l4_retrieval.first_lamina import (
    LEVEL_RULES,
    SYNTHETIC_SHAPES,
    default_first_lamina_laws_path,
    default_first_lamina_table_path,
    read_synthetic_csv,
    table_from_synthetic_rows,
    write_first_lamina_law,
    write_first_lamina_table,
)

REPO = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", type=Path, default=REPO / "data" / "reference" / "wp6_first_lamina")
    ap.add_argument("--shape", choices=tuple(SYNTHETIC_SHAPES), default="h500")
    ap.add_argument("--level-rule", choices=LEVEL_RULES, default="first_level")
    ap.add_argument("--grid", default="topist")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--law", default="linear_f", help="the lamina law of the sweep; another than linear_f writes the laws file")
    a = ap.parse_args(argv)
    if a.law == "linear_f" and a.reference.name != "wp6_first_lamina":
        print("warning: the default law's table is read from the pinned reference; a new folder is for an optional law")
    rows = read_synthetic_csv(a.reference / "wp6_first_lamina_synthetic.csv")
    man = json.loads((a.reference / "manifest.json").read_text(encoding="utf-8"))
    if a.law != "linear_f":
        swept = json.loads((a.reference / "wp6_first_lamina.json").read_text(encoding="utf-8")).get("options", {}).get("lamina_law")
        if swept != a.law:
            raise SystemExit(f"the sweep in {a.reference} was run with lamina_law {swept!r}, not {a.law!r}")
    prov = {
        "study": "wp6_first_lamina",
        "lamina_law": a.law,
        "reference": a.reference.relative_to(REPO).as_posix() if a.reference.is_relative_to(REPO) else str(a.reference),
        "git_commit": (man.get("git") or {}).get("commit"),
        "git_dirty": (man.get("git") or {}).get("dirty"),
        "grid": f"{a.grid} (0.6 % steps)" if a.grid == "topist" else a.grid,
        "cases": "exact exponential topsides, L1 analytic tier with the magnetoionic group index, no noise, true f0, "
                 "lowest echoes removed; the ratio-1 row taken off every value",
        "shapes": {s: f"{name}, scale height {h / 1e3:.0f} km" for s, (name, h) in SYNTHETIC_SHAPES.items()},
        "written_by": "scripts/make_first_lamina_table.py",
    }
    table = table_from_synthetic_rows(rows, grid=a.grid, shape=a.shape, level_rule=a.level_rule, provenance=prov)
    if a.law != "linear_f":
        out = a.out or default_first_lamina_laws_path()
        write_first_lamina_law(table, a.law, out)
        print(f"wrote the {a.law} table into {out}")
        return 0
    out = a.out or default_first_lamina_table_path()
    write_first_lamina_table(table, out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
