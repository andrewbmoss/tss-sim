"""The sky-noise model against what Franklin and MacLean (1969) state.

Layer:        study
WP:           WP8
Claims:       C1
Status:       implemented
Requirements: INS-01a, INS-10, INS-14

The V3 replication of the external noise reference.  Franklin and MacLean, Proc. IEEE 57(6),
printed pp. 896-933, give no noise against frequency table and no curve.  They state two end
points of the Alouette measurements (2e7 K at 0.6 MHz and 4e5 K at 12 MHz, to +/- 2 dB, p. 900),
an extrapolated range below 0.6 MHz (2e7 to 3e7 K, p. 900, "probably"; about 2e7 K at most, p. 926)
and one design figure (Table I, p. 904: galactic noise 45 dB above kTB at 2 MHz, with kTB at
290 K).  :func:`tss.l2_instrument.linkbudget.sky_temperature` is a power law through the two end
points, so it reproduces them by construction and that agreement is not a check.  The other
three items are independent of how the model was built.

Each item is one row.  The model value comes from the function, the paper value from the page
named, and the outcome is ``reproduced`` when the model lies within the tolerance and ``differs``
when it does not.  The tolerance is the paper's own +/- 2 dB for the measured points, widened by
0.5 dB for the integer rounding of Table I.  Below 0.6 MHz the paper gives a range of a guess, so
the row is within tolerance when the model is no more than 2 dB outside that range.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

from tss.studies import StudyResult, register_study

KTB_DBW_PER_HZ_290K = -204.0       # Table I, p. 904
BOLTZMANN = 1.380649e-23


@register_study(
    "franklin_maclean_check",
    description="the sky-noise model against the values Franklin and MacLean (1969) state",
    work_packages=["WP8"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-01a", "INS-10", "INS-14"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.l2_instrument.linkbudget import sky_temperature

    t290 = 290.0
    table1_k = t290 * 10.0 ** (45.0 / 10.0)      # 45 dB over kTB at 290 K
    items = [
        # item, f_mhz, paper_low_k, paper_high_k, source, kind, tolerance_db, note
        ("end point, 0.6 MHz", 0.6, 2.0e7, 2.0e7, "p. 900, Sec. II-G", "measured end point", 2.0,
         "Stated accuracy +/- 2 dB.  The model passes through this point by construction."),
        ("end point, 12 MHz", 12.0, 4.0e5, 4.0e5, "p. 900, Sec. II-G", "measured end point", 2.0,
         "Stated accuracy +/- 2 dB.  The model passes through this point by construction."),
        ("Table I, 2 MHz", 2.0, table1_k, table1_k, "p. 904, Table I", "design figure", 2.5,
         "Galactic noise 45 dB over kTB for the Alouette II design example, integer dB, at 290 K.  "
         "Not a measurement; tolerance is the +/- 2 dB of the measurements and 0.5 dB of rounding."),
        ("extrapolation, 0.33 MHz", 0.33, 2.0e7, 3.0e7, "p. 900, Sec. II-G", "extrapolated range", 2.0,
         "Not measured below 0.6 MHz.  The paper says the temperature is probably 2e7 to 3e7 K "
         "from 0.1 to 0.6 MHz."),
        ("extrapolation, 0.1 MHz", 0.1, 2.0e7, 3.0e7, "p. 900, Sec. II-G", "extrapolated range", 2.0,
         "Not measured below 0.6 MHz.  p. 926 says a maximum of about 2e7 K, decreasing below 0.1 MHz."),
    ]
    rows: list[dict[str, Any]] = []
    for item, f_mhz, lo, hi, source, kind, tol_db, note in items:
        model_k = float(sky_temperature(f_mhz, "franklin"))
        if model_k > hi:
            diff_db = 10.0 * math.log10(model_k / hi)
        elif model_k < lo:
            diff_db = 10.0 * math.log10(model_k / lo)
        else:
            diff_db = 0.0
        rows.append({
            "item": item, "f_mhz": f_mhz, "paper_k_low": lo, "paper_k_high": hi, "source": source,
            "kind": kind, "model_k": model_k,
            "model_noise_dbw_per_hz": 10.0 * math.log10(BOLTZMANN * model_k),
            "difference_db": diff_db, "tolerance_db": tol_db,
            "outcome": "reproduced" if abs(diff_db) <= tol_db else "differs", "note": note,
        })

    n_ok = sum(r["outcome"] == "reproduced" for r in rows)
    independent = [r for r in rows if r["kind"] != "measured end point"]
    n_ind_ok = sum(r["outcome"] == "reproduced" for r in independent)
    path = out_dir / "franklin_maclean_check.json"
    path.write_text(json.dumps({"rows": rows}, indent=2), encoding="utf-8")
    lines = ["| item | f (MHz) | paper (K) | model (K) | difference (dB) | tolerance (dB) | outcome |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        paper = (f"{r['paper_k_low']:.3g}" if r["paper_k_low"] == r["paper_k_high"]
                 else f"{r['paper_k_low']:.3g} to {r['paper_k_high']:.3g}")
        lines.append(f"| {r['item']} | {r['f_mhz']:g} | {paper} | {r['model_k']:.3g} | "
                     f"{r['difference_db']:+.1f} | {r['tolerance_db']:.1f} | {r['outcome']} |")
    table = "\n".join(lines)
    md = out_dir / "franklin_maclean_check.md"
    md.write_text(table + "\n", encoding="utf-8")
    summary = (
        f"{n_ok} of {len(rows)} items reproduced; {n_ind_ok} of {len(independent)} that do not "
        "depend on how the model was built.  The two measured end points agree by construction.  "
        "The paper has no noise against frequency table or curve, so there is nothing else to "
        "compare above 0.6 MHz.\n\n" + table
    )
    metrics = {
        "items": len(rows), "reproduced": n_ok, "independent_items": len(independent),
        "independent_reproduced": n_ind_ok,
        "difference_db": {r["item"]: r["difference_db"] for r in rows},
    }
    return StudyResult(outputs=[path, md], summary=summary, metrics=metrics)
