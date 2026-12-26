"""The two vertical ionograms of Chartier et al. (2022), Fig. 2, through the PHaRLAP tier.

Layer:        study
WP:           WP8
Claims:       C1
Status:       implemented
Requirements: INS-01a, INS-01b

The V3 replication of Chartier et al. (2022, Space Weather 20, e2022SW003089), vertical case
only.  The paper's Fig. 2 shows ionograms for two satellites at 890 km (26 N, 80 W and 70 W,
21 September 2019, 0 UT) over an IRI-2016 ionosphere.  It gives no table.  The paper's values
here are readings by eye from the page image of Fig. 2, with the reading uncertainty stated.

The independent reference is the author's own reproduction of that figure in the verification
repository (``nisc-verify``, ``results/fig02_twosat``), made with a 3-D Haselgrove ray tracer and
no PHaRLAP, over a three-layer alpha-Chapman ionosphere matched to the caption.  The study
builds the same ionosphere, with no magnetic field, runs it through the tss PHaRLAP tier
(``raytrace_3d``) at the same 91 frequencies, and compares:

1. each frequency's group path with the nisc result, under the rule of the V2 case
   (Andrew, 24 December 2026): within one range cell or one A1 frequency step;
2. three readings of the paper's figure: the virtual range near 4 MHz and near 6 MHz and the
   frequency at which the vertical trace reaches 1800 km (the nose).

The outcome of an item is ``reproduced`` when it meets its rule.  A reading of the paper that
tss misses is ``differs, cause not isolated`` when tss agrees with the nisc tracer at that point.
That shows the two tracers agree on the same ionosphere, and not why the paper differs: the
paper's own scripts use IRI at R12 = 100, the study uses the Chapman stand-in of nisc-verify,
and no run here has isolated the cause.  It is ``not reproduced`` when tss disagrees with nisc as
well.

Virtual range is the full group path, c times the group delay, as in the paper's axis and in
nisc.  The V2 case uses half of it, and the range cell is compared on half.

RUNNING
-------
The reference ``data/reference/chartier2022/fig02_vertical_nisc.json`` holds the nisc arrays.  The
ray files come from PHaRLAP on the machine that has it::

    tss study chartier_fig2_vertical --set chartier_fig2_vertical.generate=true --out results/chartier_fig2_vertical
"""

from __future__ import annotations

import json
import math
import shutil
from pathlib import Path
from typing import Any

import numpy as np

from tss.constants import C_LIGHT
from tss.studies import StudyInputMissing, StudyResult, register_study

EPOCH = "2019-09-21T00:00:00Z"
LAT_DEG = 26.0
PLATFORM_ALT_M = 890.0e3
#: The two satellites, longitude east in degrees.
SATELLITES = {"sat1": -80.0, "sat2": -70.0}
#: 2 to 20 MHz at 0.2 MHz, as in the paper (91 steps).
FREQ_HZ = np.round(np.arange(2.0, 20.0 + 1e-9, 0.2), 6) * 1e6
ALT_GRID_M = np.arange(60.0e3, 900.0e3 + 1.0, 2.0e3)
REFERENCE_PATH = Path("data") / "reference" / "chartier2022" / "fig02_vertical_nisc.json"

#: The alpha-Chapman layers of nisc-verify ``config/fig02_twosat.yaml`` (quiet_daytime):
#: (peak density m^-3, peak height m, scale height below m, scale height above m).
LAYERS = (
    (1.3e12, 300.0e3, 45.0e3, 90.0e3),    # F2
    (2.2e11, 180.0e3, 30.0e3, 30.0e3),    # F1
    (1.4e11, 110.0e3, 10.0e3, 10.0e3),    # E
)
CHAPMAN_C = 0.5
#: NmF2 is scaled by 1 + 0.008 per degree of longitude about -75 E, as in nisc.
LON_GRADIENT_PER_DEG = 0.008
LON_REF_DEG = -75.0

#: Readings of the paper's Fig. 2 by eye from the page image, with their reading uncertainty:
#: (label, frequency MHz, lower km, upper km), the virtual range band of the vertical traces,
#: widened by READ_KM at each end.
READ_KM = 100.0
PAPER_RANGE_READINGS = (
    ("virtual range near 4 MHz", 4.0, 900.0, 1000.0),
    ("virtual range near 6 MHz", 6.0, 1200.0, 1300.0),
)
#: The vertical trace reaches about 1800 km near 9 MHz, +/- 0.3 MHz.
PAPER_NOSE_RANGE_KM = 1800.0
PAPER_NOSE_MHZ = 9.0
READ_MHZ = 0.3


def chapman_ne(alt_m: np.ndarray, lon_deg: float) -> np.ndarray:
    """Electron density m^-3: the sum of three alpha-Chapman layers, NmF2 scaled with longitude."""
    h = np.asarray(alt_m, dtype=float)
    ne = np.zeros_like(h)
    for i, (nm, hm, h_below, h_above) in enumerate(LAYERS):
        if i == 0:
            nm = nm * (1.0 + LON_GRADIENT_PER_DEG * (lon_deg - LON_REF_DEG))
        scale = np.where(h < hm, h_below, h_above)
        z = (h - hm) / scale
        ne += nm * np.exp(CHAPMAN_C * (1.0 - z - np.exp(-z)))
    return ne


def collision_frequency(alt_m: np.ndarray) -> np.ndarray:
    """The two-scale fit of nisc-verify, s^-1: 1e11 exp(-h/6.5 km) below 90 km, 6e5 exp(-(h - 90 km)/33 km) above."""
    h_km = np.asarray(alt_m, dtype=float) / 1e3
    return np.where(h_km < 90.0, 1.0e11 * np.exp(-h_km / 6.5), 6.0e5 * np.exp(-(h_km - 90.0) / 33.0))


def build_state(lon_deg: float):
    from tss.interfaces import IonosphereState

    return IonosphereState(
        alt_m=ALT_GRID_M, ne=chapman_ne(ALT_GRID_M, lon_deg), nu=collision_frequency(ALT_GRID_M), te=None,
        b_field_t=None, lat_deg=LAT_DEG, lon_deg=lon_deg, epoch=EPOCH,
        source="three alpha-Chapman layers and the two-scale collision fit of nisc-verify fig02_twosat, no field",
    )


def read_reference(path: Path) -> dict[str, Any]:
    if not path.is_file():
        raise StudyInputMissing(
            f"the nisc reference is not at {path}.  It is the export of nisc-verify results/fig02_twosat/ionograms.npz "
            "(links 0 and 2, the vertical ones) written by the commit that added this study."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _nan(values: list[Any]) -> np.ndarray:
    return np.array([math.nan if v is None else float(v) for v in values], dtype=float)


def compare_link(freq_hz: np.ndarray, tss_path_m: np.ndarray, nisc_path_m: np.ndarray) -> list[dict[str, Any]]:
    """Row per frequency: the tss and nisc full group paths and whether they agree under the V2 rule."""
    from tss.studies.wp2_raytrace_v2 import cell_km, step_khz

    half_nisc = 0.5 * nisc_path_m / 1e3
    slope = np.full(freq_hz.size, math.nan)
    ok = np.isfinite(half_nisc)
    if ok.sum() >= 3:
        g = np.full(freq_hz.size, math.nan)
        g[ok] = np.gradient(half_nisc[ok], freq_hz[ok])
        slope = g
    rows = []
    for k, f in enumerate(freq_hz):
        t, n = float(tss_path_m[k]), float(nisc_path_m[k])
        both = math.isfinite(t) and math.isfinite(n)
        diff_km = 0.5 * (t - n) / 1e3 if both else math.nan
        eq_khz = abs(diff_km / slope[k]) / 1e3 if both and math.isfinite(slope[k]) and slope[k] != 0 else math.nan
        f_mhz = float(f) / 1e6
        within_cell = bool(both and abs(diff_km) <= cell_km(f_mhz))
        agrees = bool(both and (within_cell or eq_khz <= step_khz(f_mhz)))
        rows.append({
            "freq_mhz": f_mhz, "tss_path_km": t / 1e3 if math.isfinite(t) else math.nan,
            "nisc_path_km": n / 1e3 if math.isfinite(n) else math.nan,
            "half_range_diff_km": diff_km, "cell_km": cell_km(f_mhz), "within_cell": within_cell,
            "equivalent_freq_shift_khz": eq_khz, "step_khz": step_khz(f_mhz),
            "echo_disagreement": math.isfinite(t) != math.isfinite(n), "agrees": agrees,
        })
    return rows


def nose_mhz(freq_mhz: np.ndarray, path_km: np.ndarray, level_km: float) -> float:
    """Lowest frequency at which the trace reaches ``level_km``, by linear interpolation on the rising trace."""
    ok = np.isfinite(path_km)
    f, p = freq_mhz[ok], path_km[ok]
    above = np.nonzero(p >= level_km)[0]
    if above.size == 0 or above[0] == 0:
        return math.nan
    i = int(above[0])
    return float(f[i - 1] + (level_km - p[i - 1]) * (f[i] - f[i - 1]) / (p[i] - p[i - 1]))


def interp_path_km(freq_mhz: np.ndarray, path_km: np.ndarray, at_mhz: float) -> float:
    ok = np.isfinite(path_km)
    return float(np.interp(at_mhz, freq_mhz[ok], path_km[ok]))


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    import csv

    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with path.open("w", encoding="utf-8", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=keys)
        wr.writeheader()
        wr.writerows(rows)


@register_study(
    "chartier_fig2_vertical",
    description="the two vertical ionograms of Chartier et al. (2022) Fig. 2 through the PHaRLAP tier, against nisc-verify",
    work_packages=["WP8"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-01a", "INS-01b"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.config import repo_root
    from tss.interfaces import PlatformState
    from tss.l1_propagation.raytrace import RaytracePropagation

    opts = dict(config.get("chartier_fig2_vertical", {}) or {})
    generate = str(opts.get("generate", "false")).lower() in ("1", "true", "yes")
    bridge = Path(opts.get("bridge_dir") or repo_root() / "data" / "bridge")
    ref = read_reference(repo_root() / REFERENCE_PATH)
    tier = RaytracePropagation(bridge_dir=bridge, modes=("O",))

    inputs = {}
    for name, lon in SATELLITES.items():
        state = build_state(lon)
        platform = PlatformState(alt_m=PLATFORM_ALT_M, lat_deg=LAT_DEG, lon_deg=lon, epoch=EPOCH)
        inputs[name] = (state, platform, tier.build_request(state, platform, FREQ_HZ))
    missing = [n for n, (_, _, req) in inputs.items() if not tier.rays_path(req).is_file()]
    if missing and generate:
        for n in missing:
            tier.write_request(inputs[n][2])
        tier.run_matlab([inputs[n][2] for n in missing])
        missing = [n for n, (_, _, req) in inputs.items() if not tier.rays_path(req).is_file()]
    if missing:
        for n in missing:
            tier.write_request(inputs[n][2])
        first = inputs[missing[0]][2]
        raise StudyInputMissing(
            f"{len(missing)} of {len(inputs)} PHaRLAP ray files are not in {bridge / 'matlab'}.  The requests were written to "
            f"{bridge / 'python'}.  Trace them on the machine with MATLAB and PHaRLAP, for example:\n"
            f"    matlab -batch \"{tier.matlab_command(first)}\"\n"
            "or run this study again with --set chartier_fig2_vertical.generate=true."
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    outputs: list[Path] = []
    link_rows: list[dict[str, Any]] = []
    curves: dict[str, tuple[np.ndarray, np.ndarray]] = {}
    items: list[dict[str, Any]] = []
    for name, (state, platform, req) in inputs.items():
        echoes = tier.echoes(state, platform, FREQ_HZ, None)  # the tier is deterministic and ignores the generator
        delay = np.asarray(echoes.group_delay_s, dtype=float)
        tss_path = C_LIGHT * delay
        link = ref["links"][name]
        if not np.allclose(_nan(link["frequency_hz"]), FREQ_HZ, rtol=0, atol=1.0):
            raise ValueError(f"the reference frequencies of {name} are not the 91 of the study")
        nisc_path = _nan(link["virtual_range_m"])
        rows = compare_link(FREQ_HZ, tss_path, nisc_path)
        for r, ab, refl in zip(rows, np.asarray(echoes.absorption_db, dtype=float),
                               np.asarray(echoes.reflection_alt_m, dtype=float), strict=True):
            r.update({"satellite": name, "tss_absorption_db": float(ab), "tss_reflection_km": float(refl) / 1e3})
        link_rows += rows
        curves[name] = (FREQ_HZ / 1e6, np.array([r["tss_path_km"] for r in rows]))
        both = [r for r in rows if math.isfinite(r["tss_path_km"]) and math.isfinite(r["nisc_path_km"])]
        n_agree = sum(r["agrees"] for r in rows)
        n_flag = sum(r["echo_disagreement"] for r in rows)
        n_rows = sum(math.isfinite(r["tss_path_km"]) or math.isfinite(r["nisc_path_km"]) for r in rows)
        worst = max((abs(r["half_range_diff_km"]) for r in both), default=math.nan)
        items.append({
            "item": f"{name} vertical trace against the nisc tracer",
            "source": "nisc-verify results/fig02_twosat (independent 3-D Haselgrove tracer, same ionosphere)",
            "outcome": "reproduced" if n_agree == n_rows and n_flag == 0 else "not reproduced",
            "rows_with_an_echo": n_rows, "rows_agree": n_agree, "rows_disagree_on_echo": n_flag,
            "largest_half_range_difference_km": worst,
            "rule": "within one range cell or one A1 frequency step (Andrew, 24 December 2026)",
        })
        agree_at = {round(r["freq_mhz"], 3): r["agrees"] for r in rows}
        f_mhz, p_km = curves[name]
        for label, f0, lo, hi in PAPER_RANGE_READINGS:
            val = interp_path_km(f_mhz, p_km, f0)
            inside = lo - READ_KM <= val <= hi + READ_KM
            items.append({
                "item": f"{name}: {label}", "source": "Chartier et al. 2022 Fig. 2, read by eye (+/- 100 km)",
                "outcome": "reproduced" if inside else ("differs, cause not isolated" if agree_at.get(round(f0, 3)) else "not reproduced"),
                "paper_km": [lo, hi], "tss_km": val, "tolerance_km": READ_KM,
            })
        n_t = nose_mhz(f_mhz, p_km, PAPER_NOSE_RANGE_KM)
        n_n = nose_mhz(f_mhz, np.array([r["nisc_path_km"] for r in rows]), PAPER_NOSE_RANGE_KM)
        inside = math.isfinite(n_t) and abs(n_t - PAPER_NOSE_MHZ) <= READ_MHZ
        same_as_nisc = math.isfinite(n_t) and math.isfinite(n_n) and abs(n_t - n_n) <= 0.2
        items.append({
            "item": f"{name}: frequency at which the trace reaches {PAPER_NOSE_RANGE_KM:.0f} km",
            "source": "Chartier et al. 2022 Fig. 2, read by eye (+/- 0.3 MHz)",
            "outcome": "reproduced" if inside else ("differs, cause not isolated" if same_as_nisc else "not reproduced"),
            "paper_mhz": PAPER_NOSE_MHZ, "tss_mhz": n_t, "nisc_mhz": n_n, "tolerance_mhz": READ_MHZ,
        })
        for p in (tier.rays_path(req), tier.rays_path(req).with_suffix(".json"),
                  tier.bridge_dir / "python" / req.request_name, tier.bridge_dir / "python" / req.profile_name):
            if p.is_file():
                manifest.add_input(p, role=f"PHaRLAP ray file, Chartier Fig. 2 {name}")
                if not (out_dir / p.name).is_file():
                    shutil.copy2(p, out_dir / p.name)
                    outputs.append(out_dir / p.name)
    _write_csv(out_dir / "chartier_fig2_vertical_rows.csv", link_rows)
    result = {"epoch": EPOCH, "lat_deg": LAT_DEG, "platform_alt_km": PLATFORM_ALT_M / 1e3, "rows": items,
              "reference": str(REFERENCE_PATH), "reference_provenance": ref.get("provenance")}
    (out_dir / "chartier_fig2_vertical.json").write_text(json.dumps(result, indent=1, default=float) + "\n", encoding="utf-8")
    outputs += [out_dir / "chartier_fig2_vertical_rows.csv", out_dir / "chartier_fig2_vertical.json"]

    lines = ["| item | outcome | detail |", "|---|---|---|"]
    for it in items:
        if "rows_agree" in it:
            detail = (f"{it['rows_agree']} of {it['rows_with_an_echo']} rows agree; {it['rows_disagree_on_echo']} disagree on "
                      f"whether there is an echo; largest half-range difference {it['largest_half_range_difference_km']:.2f} km")
        elif "paper_km" in it:
            detail = f"paper {it['paper_km'][0]:.0f} to {it['paper_km'][1]:.0f} km, tss {it['tss_km']:.0f} km"
        else:
            detail = f"paper {it['paper_mhz']:.1f} MHz, tss {it['tss_mhz']:.2f} MHz, nisc {it['nisc_mhz']:.2f} MHz"
        lines.append(f"| {it['item']} | {it['outcome']} | {detail} |")
    n_ok = sum(it["outcome"] == "reproduced" for it in items)
    summary = (f"{n_ok} of {len(items)} items reproduced.  Vertical case only; the oblique and constellation parts of the "
               "paper are not simulated.  The paper's values are readings by eye of Fig. 2.\n\n" + "\n".join(lines))
    metrics = {"items": len(items), "reproduced": n_ok,
               "differs_cause_not_isolated": sum(it["outcome"] == "differs, cause not isolated" for it in items),
               "not_reproduced": sum(it["outcome"] == "not reproduced" for it in items)}
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics)
