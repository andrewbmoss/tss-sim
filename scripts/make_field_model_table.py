"""Write ``config/uncertainty/field_model.yaml`` from the pinned run of ``wp6_field_error``.

WP6 Phase 3.  The table is read from the pinned reference, not from a new run, so that the term is the study's
measurement itself:

    python scripts/make_field_model_table.py
    python scripts/make_field_model_table.py --level ci954 --out <path>
    python scripts/make_field_model_table.py --law jackson --reference results/<field-error run with lamina_law jackson>

With ``--law`` other than ``linear_f`` the table is that law's, read from a run of ``wp6_field_error`` with
``--set wp6_field_error.lamina_law=<law>`` in a NEW folder and written to ``config/uncertainty/field_model_laws.yaml``
under the law's name; ``field_model.yaml`` is never touched.

``--reference`` names another folder holding ``wp6_field_error_cases.csv`` and its ``manifest.json``.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from tss.l4_retrieval.field_model_error import (
    default_field_model_laws_path,
    default_field_model_table_path,
    read_cases_csv,
    table_from_study_rows,
    write_field_model_law,
    write_field_model_table,
)

REPO = Path(__file__).resolve().parents[1]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reference", type=Path, default=REPO / "data" / "reference" / "wp6_field_error")
    ap.add_argument("--level", choices=("sd", "ci954"), default="sd")
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--law", default="linear_f", help="the lamina law of the run; another than linear_f writes the laws file")
    a = ap.parse_args(argv)
    rows = read_cases_csv(a.reference / "wp6_field_error_cases.csv")
    man = json.loads((a.reference / "manifest.json").read_text(encoding="utf-8"))
    res = json.loads((a.reference / "wp6_field_error.json").read_text(encoding="utf-8"))
    if a.law != "linear_f" and res.get("lamina_law") != a.law:
        raise SystemExit(f"the run in {a.reference} used lamina_law {res.get('lamina_law')!r}, not {a.law!r}")
    prov = {
        "study": "wp6_field_error",
        "lamina_law": a.law,
        "reference": a.reference.relative_to(REPO).as_posix() if a.reference.is_relative_to(REPO) else str(a.reference),
        "git_commit": (man.get("git") or {}).get("commit"),
        "git_dirty": (man.get("git") or {}).get("dirty"),
        "source": res.get("source"),
        "errors": {"f_nt": (res.get("f_err_nt") or {}).get(a.level), "i_deg": (res.get("i_err_deg") or {}).get(a.level)},
        "cases": "six Chapman classes at latitudes 0 to 80 deg on the prime meridian, spacecraft 500 km, exact ranges, "
                 "true start; magnitude and inclination each the larger of plus and minus, in quadrature; the median "
                 "over the levels; the largest over the profiles at each angle",
        "written_by": "scripts/make_field_model_table.py",
    }
    table = table_from_study_rows(rows, level=a.level, provenance=prov)
    if a.law != "linear_f":
        out = a.out or default_field_model_laws_path()
        write_field_model_law(table, a.law, out)
        print(f"wrote the {a.law} table into {out}")
        return 0
    out = a.out or default_field_model_table_path()
    write_field_model_table(table, out)
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
