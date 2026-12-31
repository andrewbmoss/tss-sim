"""Cross-language transcription check for the link budget and its parts.

Layer:        study
WP:           WP8
Claims:       C1
Status:       implemented
Requirements: INS-10

Verification level V2.  The Python link budget (``tss.l2_instrument.linkbudget``) is the reference, and the MATLAB
functions of ``matlab/tss`` (``tss_sky_temperature``, ``tss_collision_frequency``, ``tss_link_budget`` with the
reflection height and absorption it calls) are its transcription.  This module builds the input cases, evaluates the
reference over them, and compares a MATLAB output file against that evaluation.  The procedure and the tolerance
standard are in ``docs/matlab-python-bridge.md``.

The files, all JSON because MATLAB reads and writes JSON without a toolbox and cannot read ``.npz``:

* ``tests/fixtures/bridge/transcription_cases.json``  the inputs, from :func:`build_cases`
* ``tests/fixtures/bridge/transcription_python.json`` the reference outputs, from :func:`evaluate_reference`
* ``data/bridge/matlab/transcription_matlab.json``    written by ``matlab/tss/tss_verify_transcription.m``

Regenerate the first two with ``python scripts/make_transcription_fixtures.py``.  Changing the reference without
regenerating them and rerunning the MATLAB side is a defect.

Tolerance.  Every field must agree to a relative 1e-12 of the field's scale unless :data:`DECLARED` names it with a
reason.  A difference is not fixed by loosening the tolerance: the side that is wrong is fixed and the finding goes in
the commit body.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

RTOL = 1.0e-12
VERSION = 1

#: Fields that cannot meet RTOL, with the tolerance and the reason.  Empty until a comparison shows one that must be declared.
DECLARED: dict[str, tuple[float, str]] = {}

SKY_MODELS = ("franklin", "itu", "legacy300", "legacy_sni")
SKY_F_MHZ = (0.1, 0.33, 0.6, 1.0, 2.0, 3.0, 5.0, 8.0, 12.0, 20.0, 30.0)
COLLISION_NE = (1.0e8, 1.0e9, 1.0e10, 1.0e11, 5.0e11, 1.0e12)
COLLISION_TE = (500.0, 1000.0, 1500.0, 3000.0)
LINK_F_HZ = (0.2e6, 0.5e6, 1.0e6, 2.0e6, 3.0e6, 5.0e6, 7.0e6, 9.0e6, 10.0e6, 12.0e6, 15.0e6, 20.0e6)

#: The configuration fields of ``matlab/tss/tss_config.m`` and the default value of each.  Every case carries all of them, so the
#: two sides never rely on their own defaults, which differ (nmf2 is 1e12 in MATLAB and 5e11 in Python).
BASE_CFG: dict[str, Any] = {
    "sweep_rate": 5.6e6, "range_resolution": 1000.0, "coherent_sweeps": 1, "h_sat": 600.0e3, "true_range": 300.0e3,
    "tx_power": 1.0, "pol_loss_db": -6.0, "extra_loss_db": 0.0, "rx_noise_fig_db": 3.0, "feed_loss_db": 0.0,
    "directivity_dbi": 1.76, "eff_ref_mhz": [1.0, 20.0], "eff_ref_db": [-11.76, -5.76], "ant_phys_temp": 290.0,
    "sky_model": "franklin", "nmf2": 1.0e12, "hmf2": 300.0e3, "plasma_scale_ht": 100.0e3, "te_peak": 1500.0,
    "te_top": 3000.0, "absorption_legacy": False,
}

#: Link budget cases: a name (a valid MATLAB field name) and the fields that differ from BASE_CFG.
LINK_CASES: tuple[tuple[str, dict[str, Any]], ...] = (
    ("reference", {}),
    ("python_default_ionosphere", {"nmf2": 5.0e11}),
    ("feed_loss_1db", {"feed_loss_db": -1.0}),
    ("feed_loss_3db", {"feed_loss_db": -3.0}),
    ("integrated_16", {"coherent_sweeps": 16, "tx_power": 10.0}),
    ("itu_sky", {"sky_model": "itu"}),
    ("legacy_sky", {"sky_model": "legacy300"}),
    ("legacy_absorption", {"absorption_legacy": True}),
    ("high_orbit", {"h_sat": 1000.0e3, "true_range": 600.0e3, "plasma_scale_ht": 150.0e3}),
    ("hot_topside", {"te_peak": 2500.0, "te_top": 4500.0, "nmf2": 3.0e11}),
    ("coarse_cell", {"range_resolution": 10.0e3, "sweep_rate": 1.0e7}),
    ("efficiency_steep", {"eff_ref_mhz": [0.5, 10.0], "eff_ref_db": [-30.0, -6.0], "directivity_dbi": 1.5}),
)

#: Python field of BudgetResult -> field of the MATLAB result struct.
LINK_FIELDS: dict[str, str] = {
    "f_mhz": "f_mhz", "tx_power_dbw": "tx_power_dbw", "tx_gain_dbi": "tx_gain_dbi", "eirp_dbw": "eirp_dbw",
    "path_loss_db": "path_loss_db", "absorption_db": "absorption_db", "polarization_loss_db": "pol_loss_db",
    "extra_loss_db": "extra_loss_db", "rx_gain_dbi": "rx_gain_dbi", "rx_power_dbw": "rx_power_dbw",
    "sky_temperature_k": "sky_temp_k", "antenna_temperature_k": "ant_temp_k", "system_temperature_k": "sys_temp_k",
    "noise_bandwidth_hz": "noise_bw_hz", "noise_power_dbw": "noise_dbw", "snr_single_db": "snr_single_db",
    "integration_gain_db": "integration_db", "snr_db": "snr_db", "reflection_height_km": "h_refl_km",
    "rx_efficiency_db": "rx_efficiency_db",
}


def repo_paths() -> dict[str, Path]:
    from tss.config import repo_root

    root = repo_root()
    return {
        "cases": root / "tests" / "fixtures" / "bridge" / "transcription_cases.json",
        "python": root / "tests" / "fixtures" / "bridge" / "transcription_python.json",
        "matlab": root / "data" / "bridge" / "matlab" / "transcription_matlab.json",
        "pin": root / "data" / "reference" / "wp8_transcription" / "transcription_matlab.json",
    }


def build_cases() -> dict[str, Any]:
    """The input cases.  Every link case carries the whole configuration."""
    link = []
    for name, over in LINK_CASES:
        cfg = {**BASE_CFG, **over}
        link.append({"name": name, "cfg": cfg, "f_hz": list(LINK_F_HZ)})
    return {
        "version": VERSION,
        "sky": {"models": list(SKY_MODELS), "f_mhz": list(SKY_F_MHZ)},
        "collision": {"ne": list(COLLISION_NE), "te": list(COLLISION_TE)},
        "link": link,
    }


def _sounder_config(cfg: dict[str, Any]) -> Any:
    from tss.l2_instrument.linkbudget import Antenna, IonosphereProfile, SounderConfig

    ant = Antenna(directivity_dbi=cfg["directivity_dbi"], eff_ref_mhz=tuple(cfg["eff_ref_mhz"]),
                  eff_ref_db=tuple(cfg["eff_ref_db"]), physical_temperature=cfg["ant_phys_temp"])
    return SounderConfig(
        sweep_rate=cfg["sweep_rate"], range_resolution=cfg["range_resolution"], coherent_sweeps=int(cfg["coherent_sweeps"]),
        h_sat=cfg["h_sat"], true_range=cfg["true_range"], tx_power=cfg["tx_power"], polarization_loss_db=cfg["pol_loss_db"],
        extra_loss_db=cfg["extra_loss_db"], rx_noise_figure_db=cfg["rx_noise_fig_db"], feed_loss_db=cfg["feed_loss_db"],
        tx_antenna=ant, rx_antenna=ant, sky_model=cfg["sky_model"],
        ionosphere=IonosphereProfile(nmf2=cfg["nmf2"], hmf2=cfg["hmf2"], plasma_scale_height=cfg["plasma_scale_ht"],
                                     te_peak=cfg["te_peak"], te_top=cfg["te_top"]),
        absorption_legacy=bool(cfg["absorption_legacy"]),
    )


def evaluate_reference(cases: dict[str, Any]) -> dict[str, Any]:
    """The Python reference evaluated over ``cases``.  NaN is written as null."""
    from tss.l2_instrument.linkbudget import collision_frequency, link_budget, sky_temperature

    f_mhz = np.array(cases["sky"]["f_mhz"], dtype=float)
    out: dict[str, Any] = {"version": VERSION, "sky": {}, "collision": [], "link": {}}
    for model in cases["sky"]["models"]:
        out["sky"][model] = [_num(v) for v in np.atleast_1d(sky_temperature(f_mhz, model))]
    ne, te = cases["collision"]["ne"], cases["collision"]["te"]
    out["collision"] = [[_num(collision_frequency(n, t)) for t in te] for n in ne]
    for case in cases["link"]:
        cfg = _sounder_config(case["cfg"])
        results = [link_budget(f, cfg) for f in case["f_hz"]]
        block: dict[str, Any] = {"status": [r.status for r in results]}
        for py_field in LINK_FIELDS:
            block[py_field] = [_num(getattr(r, py_field)) for r in results]
        out["link"][case["name"]] = block
    return out


def _num(v: Any) -> float | None:
    """A float, or None for a value that is not finite (strict JSON has no NaN)."""
    if v is None:
        return None
    x = float(v)
    return x if np.isfinite(x) else None


def _arr(values: Any) -> np.ndarray:
    return np.array([np.nan if v is None else v for v in np.asarray(values, dtype=object).ravel()], dtype=float)


def compare(python: dict[str, Any], matlab: dict[str, Any]) -> list[dict[str, Any]]:
    """One row per compared quantity: the largest difference over the cases, the tolerance and the outcome."""
    rows: list[dict[str, Any]] = []

    def row(name: str, py: np.ndarray, ml: np.ndarray) -> None:
        scale = max(1.0, float(np.nanmax(np.abs(py))) if np.isfinite(py).any() else 1.0)
        both_nan = np.isnan(py) & np.isnan(ml)
        one_nan = np.isnan(py) ^ np.isnan(ml)
        diff = np.where(both_nan, 0.0, np.abs(py - ml))
        diff = np.where(one_nan, np.inf, diff)
        worst = float(np.max(diff)) if diff.size else 0.0
        rel = worst / scale
        tol, why = DECLARED.get(name, (RTOL, ""))
        rows.append({"quantity": name, "n": int(py.size), "max_abs_difference": worst, "scale": scale,
                     "max_relative_difference": rel, "tolerance": tol, "declared": why,
                     "nan_mismatch": int(one_nan.sum()), "outcome": "agrees" if rel <= tol else "differs"})

    for model, values in python["sky"].items():
        row(f"sky_temperature[{model}]", _arr(values), _arr(matlab["sky"][model]))
    row("collision_frequency", _arr(python["collision"]), _arr(matlab["collision"]))
    for case, block in python["link"].items():
        got = matlab["link"][case]
        same_status = [str(a) == str(b) for a, b in zip(block["status"], got["status"], strict=True)]
        rows.append({"quantity": f"link[{case}].status", "n": len(same_status), "max_abs_difference": float(len(same_status) - sum(same_status)),
                     "scale": 1.0, "max_relative_difference": float(len(same_status) - sum(same_status)), "tolerance": 0.0,
                     "declared": "", "nan_mismatch": 0, "outcome": "agrees" if all(same_status) else "differs"})
        for py_field, ml_field in LINK_FIELDS.items():
            row(f"link[{case}].{py_field}", _arr(block[py_field]), _arr(got[ml_field]))
    return rows


def as_matlab_output(python: dict[str, Any]) -> dict[str, Any]:
    """The reference in the field names of the MATLAB result struct: what a perfect transcription would write (for the tests)."""
    out = {"version": python["version"], "sky": python["sky"], "collision": python["collision"], "link": {}}
    for case, block in python["link"].items():
        out["link"][case] = {"status": block["status"], **{LINK_FIELDS[k]: block[k] for k in LINK_FIELDS}}
    return out


def load_matlab_output() -> tuple[dict[str, Any], str] | None:
    """The MATLAB output: the pinned one if there is one, otherwise the working file."""
    paths = repo_paths()
    for key in ("pin", "matlab"):
        if paths[key].is_file():
            return json.loads(paths[key].read_text(encoding="utf-8")), str(paths[key])
    return None


def fixture_is_current(fixture: dict[str, Any], python: dict[str, Any]) -> bool:
    """Whether the checked-in Python reference output is the reference as it evaluates now.

    The comparison is the one used against MATLAB, at the same RTOL, so a change of the last bit or two in a float
    that comes from another machine's maths library is not "stale" and a change of the reference is.
    """
    python = json.loads(json.dumps(python))
    rows = compare(python, as_matlab_output(fixture))
    return all(r["outcome"] == "agrees" for r in rows)


def summarise(rows: list[dict[str, Any]]) -> dict[str, Any]:
    differs = [r for r in rows if r["outcome"] == "differs"]
    by_field: dict[str, float] = {}
    for r in differs:
        key = r["quantity"].split("].", 1)[-1] if "]." in r["quantity"] else r["quantity"]
        by_field[key] = max(by_field.get(key, 0.0), r["max_relative_difference"])
    return {"quantities": len(rows), "agree": len(rows) - len(differs), "differ": len(differs), "differing_fields": by_field}


@register_study(
    "transcription",
    description="Check the MATLAB link budget against the Python reference",
    work_packages=["WP8"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-10"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    paths = repo_paths()
    cases = json.loads(paths["cases"].read_text(encoding="utf-8")) if paths["cases"].is_file() else build_cases()
    python = evaluate_reference(cases)
    stale = paths["python"].is_file() and not fixture_is_current(json.loads(paths["python"].read_text(encoding="utf-8")), python)
    loaded = load_matlab_output()
    if loaded is None:
        raise FileNotFoundError(
            f"no MATLAB output at {paths['matlab']}.  Run, from the repository root, "
            "matlab -batch \"addpath('matlab'); startup_tss; tss_verify_transcription\" and then this study again."
        )
    matlab, source = loaded
    rows = compare(python, matlab)
    summ = summarise(rows)
    rows_path = out_dir / "transcription.json"
    rows_path.write_text(json.dumps({"source": source, "fixture_stale": stale, "summary": summ, "rows": rows}, indent=2), encoding="utf-8")
    md = out_dir / "transcription.md"
    lines = ["| quantity | max relative difference | tolerance | outcome |", "|---|---|---|---|"]
    lines += [f"| {r['quantity']} | {r['max_relative_difference']:.2e} | {r['tolerance']:.0e} | {r['outcome']} |" for r in rows]
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    # Keep the MATLAB output that was compared next to the result, so that a pinned run holds what it was compared with.
    kept = out_dir / "transcription_matlab.json"
    if Path(source).resolve() != kept.resolve():
        kept.write_text(json.dumps(matlab, indent=1), encoding="utf-8")
    summary = (f"{summ['agree']} of {summ['quantities']} compared quantities agree to {RTOL:.0e}; {summ['differ']} differ"
               + (f" ({', '.join(f'{k} {v:.1e}' for k, v in sorted(summ['differing_fields'].items()))})" if summ["differ"] else "")
               + f".  MATLAB output: {source}." + ("  The Python fixture is stale." if stale else ""))
    return StudyResult(outputs=[rows_path, md, kept], summary=summary, metrics={**summ, "fixture_stale": stale})


__all__ = ["as_matlab_output", "BASE_CFG", "LINK_CASES", "build_cases", "compare", "evaluate_reference", "fixture_is_current", "load_matlab_output", "repo_paths", "run", "summarise"]
