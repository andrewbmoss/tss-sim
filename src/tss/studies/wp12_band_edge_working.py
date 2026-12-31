"""The band-edge result at the working sky bracket, with the P1 bracket beside it.

Layer:        study
WP:           WP12
Claims:       C1
Status:       implemented
Requirements: INS-01a, INS-01b, SCI-20

WP12 phase P5.  ``sky_noise_bracket`` (P1) carried the model bracket of 1e7 to 4e7 K at 0.33 MHz through the antenna model
and the link budget.  ``wp12_wind_sky_floor`` (P2) then measured the quiet floor.  This study repeats the band-edge
result at the **working bracket**, 1.1e7 to 3.3e7 K with 1.45e7 K as the most likely value, and keeps every P1 row beside
it.  The working bracket is the coordinator session's choice of 30 December 2026 and is **not Andrew's decision**; the
names and the provenance are in :mod:`tss.l2_instrument.sky_reference`, and the choice is reversible by not using them.

It computes, for the 5, 10, 20 and 40 m dipoles:

1.  the sky-dominance margin, the receive penalty and the reference-geometry SNR at each named level (the same
    functions as ``sky_noise_bracket``, so a level present in both gives the same number);
2.  the lowest frequency at which each dipole clears sky dominance, two ways: with the sky held flat at the level (the P1
    method, conservative above the edge) and along the curve the L2 chain uses
    (``sky_temperature(f, "franklin", edge_k=level)``);
3.  a verdict per length: ``closed`` where the margin is non-negative at the low end of the working bracket,
    ``conditional on the bracket`` where it is negative at the low end and non-negative at the high end, and
    ``open`` where it is negative across the bracket;
4.  the intermittent-emission term of P3 (:mod:`tss.l2_instrument.natural_interference`) as an availability beside the
    level, never added to it.

The reference geometry is the one of ``sky_noise_bracket``; absolute SNR is meaningful only inside it.  Nothing in the
default chain changes.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

LENGTHS_M = (5.0, 10.0, 20.0, 40.0)
BAND_EDGE_MHZ = 0.33
#: Where the clearing frequency is searched, MHz.
SEARCH_MHZ = (0.33, 1.5)
#: Order of the levels in the tables (increasing temperature).
LEVEL_ORDER = ("p1_low", "wp12_working_low", "wp12_working_central", "fm_extrapolation_low", "cane_polar",
               "fm_extrapolation_high", "wp12_working_high", "p1_high", "franklin_continued")


def _levels(cane_k: float, franklin_k: float) -> dict[str, float]:
    """The levels of the tables, K, by name, in increasing order."""
    from tss.l2_instrument import sky_reference as sr

    out = {}
    for name in LEVEL_ORDER:
        if name == "cane_polar":
            out[name] = cane_k
        elif name == "franklin_continued":
            out[name] = franklin_k
        else:
            out[name] = sr.edge_k(name)
    return out


def _eta(length_m: float, f_mhz: Any) -> np.ndarray:
    from tss.l2_instrument import antenna as ant

    return np.asarray(ant.short_dipole_efficiency(np.asarray(f_mhz, dtype=float) * 1.0e6, length_m)[0], dtype=float)


def lowest_clearing_mhz(length_m: float, edge_k: float, *, curve: str) -> float | None:
    """Lowest frequency in :data:`SEARCH_MHZ` with a non-negative sky-dominance margin, MHz, or ``None``.

    ``curve="flat"`` holds the sky at ``edge_k`` at every frequency (the P1 method); ``curve="chain"`` follows
    ``sky_temperature(f, "franklin", edge_k=edge_k)``, the curve of the L2 chain.
    """
    from tss.l2_instrument import antenna as ant
    from tss.l2_instrument import linkbudget as lb

    f = np.linspace(SEARCH_MHZ[0], SEARCH_MHZ[1], 2401)
    if curve == "flat":
        t = np.full_like(f, edge_k)
    elif curve == "chain":
        t = np.asarray(lb.sky_temperature(f, "franklin", edge_k=edge_k), dtype=float)
    else:
        raise ValueError(curve)
    margin = np.asarray(ant.sky_dominance_margin_db(_eta(length_m, f), t), dtype=float)
    ok = margin >= 0.0
    return float(f[int(np.argmax(ok))]) if bool(ok.any()) else None


def verdict(margin_low_db: float, margin_high_db: float) -> str:
    """The C1 verdict at the band edge from the margin at the two ends of a bracket."""
    if margin_low_db >= 0.0:
        return "closed"
    if margin_high_db >= 0.0:
        return "conditional on the bracket"
    return "open"


@register_study(
    "wp12_band_edge_working",
    description="Band-edge sky dominance and C1 verdict at the working sky bracket, with the P1 bracket beside it",
    work_packages=["WP12"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-01a", "INS-01b", "SCI-20"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.l2_instrument import linkbudget as lb
    from tss.l2_instrument import natural_interference as ni
    from tss.l2_instrument import noise
    from tss.l2_instrument import sky_reference as sr
    from tss.studies.sky_noise_bracket import (
        REFERENCE_GEOMETRY,
        _budget_snr_db,
        receive_penalty_db,
        tolerable_sky_k,
    )

    f_edge_mhz = float(config.get("sweep", {}).get("f_start_hz", BAND_EDGE_MHZ * 1.0e6)) / 1.0e6
    if abs(f_edge_mhz - BAND_EDGE_MHZ) > 1e-9:
        raise ValueError(f"the result is defined at {BAND_EDGE_MHZ} MHz; the configuration asks for {f_edge_mhz} MHz")

    cane_k = float(np.asarray(noise.cane_dulk_temperature_k(BAND_EDGE_MHZ)).ravel()[0])
    franklin_k = float(np.asarray(lb.sky_temperature(BAND_EDGE_MHZ, "franklin")).ravel()[0])
    levels = _levels(cane_k, franklin_k)

    # ---- 1. margin, penalty and SNR at each level and length -------------------------------------------------
    rows: list[list[float]] = []
    per_length: dict[str, dict[str, Any]] = {}
    for length in LENGTHS_M:
        eta = float(_eta(length, BAND_EDGE_MHZ).ravel()[0])
        eta_db = 10.0 * float(np.log10(eta))
        snr_central, _ = _budget_snr_db(length, levels["wp12_working_central"])
        entry: dict[str, Any] = {"efficiency_db": eta_db, "levels": {}}
        from tss.l2_instrument import antenna as ant

        for name, t_sky in levels.items():
            margin = float(np.asarray(ant.sky_dominance_margin_db(eta, t_sky)).ravel()[0])
            penalty = receive_penalty_db(eta, t_sky)
            snr, status = _budget_snr_db(length, t_sky)
            rows.append([length, t_sky, eta_db, margin, penalty, snr, snr - snr_central])
            entry["levels"][name] = {"edge_k": t_sky, "margin_db": margin, "receive_penalty_db": penalty,
                                     "snr_db": snr, "snr_change_vs_working_central_db": snr - snr_central,
                                     "budget_status": status}
        lv = entry["levels"]
        entry["verdict_working"] = verdict(lv["wp12_working_low"]["margin_db"], lv["wp12_working_high"]["margin_db"])
        entry["verdict_p1"] = verdict(lv["p1_low"]["margin_db"], lv["p1_high"]["margin_db"])
        entry["tolerable_sky_k_3db"] = tolerable_sky_k(eta, 3.0)
        entry["tolerable_sky_below_working_central_db"] = 10.0 * float(
            np.log10(levels["wp12_working_central"] / tolerable_sky_k(eta, 3.0)))
        per_length[f"{length:g}"] = entry

    margin_path = out_dir / "wp12_band_edge_working.csv"
    _write(margin_path, "length_m,t_sky_k,radiation_efficiency_db,sky_dominance_margin_db,receive_penalty_db,"
                        "snr_db,snr_change_vs_working_central_db", rows)

    # ---- 2. the frequency at which each dipole clears sky dominance -----------------------------------------
    clear_rows: list[list[float]] = []
    clearing: dict[str, dict[str, dict[str, float | None]]] = {}
    nan = float("nan")
    for length in LENGTHS_M:
        clearing[f"{length:g}"] = {}
        for name, t_sky in levels.items():
            flat = lowest_clearing_mhz(length, t_sky, curve="flat")
            chain = lowest_clearing_mhz(length, t_sky, curve="chain")
            clearing[f"{length:g}"][name] = {"flat_mhz": flat, "chain_mhz": chain}
            clear_rows.append([length, t_sky, nan if flat is None else flat, nan if chain is None else chain])
    clear_path = out_dir / "wp12_band_edge_clearing.csv"
    _write(clear_path, "length_m,t_sky_edge_k,lowest_clearing_flat_mhz,lowest_clearing_chain_mhz", clear_rows)

    # ---- 3. the availability term of P3, beside the level --------------------------------------------------
    avail = {}
    for h_km in (900.0, 1400.0):
        a = ni.orbit_availability(80.0, h_km, 0.33, 0.6, 10.0, levels["wp12_working_central"])
        avail[f"O1_{h_km:.0f}km"] = {
            "crossings_per_orbit": a["crossings_per_orbit"],
            "per_crossing_probability": a["per_crossing_probability"],
            "orbit_time_loss_fraction": a["orbit_time_loss"],
        }

    fig_path = _draw(out_dir, per_length, levels)
    outputs = [margin_path, clear_path] + ([fig_path] if fig_path is not None else [])

    lv5 = per_length["5"]["levels"]
    metrics: dict[str, Any] = {
        "band_edge_mhz": BAND_EDGE_MHZ,
        "working_bracket_k": list(sr.WORKING_BRACKET_K),
        "working_bracket_status": "the coordinator session's choice of 30 December 2026; not Andrew's decision",
        "p1_bracket_k": list(sr.OLD_BRACKET_K),
        "cane_polar_k": cane_k,
        "franklin_continued_k": franklin_k,
        "levels_k": levels,
        "per_length": per_length,
        "lowest_clearing_mhz": clearing,
        "verdict_working": {k: v["verdict_working"] for k, v in per_length.items()},
        "verdict_p1": {k: v["verdict_p1"] for k, v in per_length.items()},
        "five_m_margin_db_working": [lv5["wp12_working_low"]["margin_db"], lv5["wp12_working_central"]["margin_db"],
                                     lv5["wp12_working_high"]["margin_db"]],
        "five_m_receive_penalty_db_working": [lv5["wp12_working_low"]["receive_penalty_db"],
                                              lv5["wp12_working_central"]["receive_penalty_db"],
                                              lv5["wp12_working_high"]["receive_penalty_db"]],
        "availability_term_10db_0p33_to_0p6mhz": avail,
        "caveats": list(sr.CAVEATS),
        "reference_geometry": REFERENCE_GEOMETRY,
        "default_chain_changed": False,
        "settled": False,
    }

    def f_s(v: float | None) -> str:
        return "none below 1.5 MHz" if v is None else f"{v:.2f} MHz"

    lines = [
        "WORKING BRACKET: the coordinator session's choice of 30 December 2026, not Andrew's decision.  The P1 bracket "
        "is kept beside it in every row.",
        "",
        f"Band edge {BAND_EDGE_MHZ} MHz.  Working bracket {sr.WORKING_BRACKET_K[0]:.2g} to {sr.WORKING_BRACKET_K[2]:.2g} K, "
        f"most likely {sr.WORKING_BRACKET_K[1]:.3g} K; P1 bracket {sr.OLD_BRACKET_K[0]:.2g} to {sr.OLD_BRACKET_K[1]:.2g} K; "
        f"Cane polar {cane_k:.3g} K; Franklin and MacLean continued {franklin_k:.3g} K.",
        "",
        "Sky-dominance margin at 0.33 MHz (dB), 3 dB noise figure, by level:",
        "",
        "| length (m) | eta (dB) | " + " | ".join(n for n in LEVEL_ORDER) + " |",
        "|---|---|" + "---|" * len(LEVEL_ORDER),
    ]
    for length in LENGTHS_M:
        e = per_length[f"{length:g}"]
        lines.append(f"| {length:g} | {e['efficiency_db']:.1f} | "
                     + " | ".join(f"{e['levels'][n]['margin_db']:+.1f}" for n in LEVEL_ORDER) + " |")
    lines += ["", "Level of each column (K): " + ", ".join(f"{n} {levels[n]:.3g}" for n in LEVEL_ORDER) + ".", "",
              "Verdict at the band edge from the margin at the ends of each bracket:", "",
              "| length (m) | working bracket | P1 bracket | receive penalty at the most likely level (dB) |",
              "|---|---|---|---|"]
    for length in LENGTHS_M:
        e = per_length[f"{length:g}"]
        lines.append(f"| {length:g} | {e['verdict_working']} | {e['verdict_p1']} | "
                     f"{e['levels']['wp12_working_central']['receive_penalty_db']:.1f} |")
    lines += ["", "Lowest frequency at which the dipole clears sky dominance (flat sky, as P1 / along the chain curve), "
              "by level:", "",
              "| length (m) | " + " | ".join(("wp12_working_low", "wp12_working_central", "wp12_working_high",
                                              "p1_low", "p1_high")) + " |", "|---|---|---|---|---|---|"]
    for length in LENGTHS_M:
        c = clearing[f"{length:g}"]
        lines.append(f"| {length:g} | " + " | ".join(
            f"{f_s(c[n]['flat_mhz'])} / {f_s(c[n]['chain_mhz'])}"
            for n in ("wp12_working_low", "wp12_working_central", "wp12_working_high", "p1_low", "p1_high")) + " |")
    a900 = avail["O1_900km"]["orbit_time_loss_fraction"]["log_uniform"]
    lines += ["", f"Availability term of P3 (separate from the level): at 900 km, 80 degrees, an AKR-like event 10 dB above "
              f"the working central floor in 0.33 to 0.6 MHz costs {100 * a900[0]:.2f} to {100 * a900[1]:.2f} % of soundings "
              "(lower bound).", "",
              "Absolute SNR is for the reference geometry of sky_noise_bracket only.  Nothing in the default chain changes."]
    return StudyResult(outputs=outputs, summary="\n".join(lines), metrics=metrics)


def _write(path: Path, header: str, rows: list[list[float]]) -> None:
    np.savetxt(path, np.array(rows, dtype=float), delimiter=",", header=header, comments="")


def _draw(out_dir: Path, per_length: dict[str, dict[str, Any]], levels: dict[str, float]) -> Path | None:
    """Margin against length with both brackets, and the 5 m margin against frequency on the chain curve."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:  # pragma: no cover - the plotting stack is optional
        return None
    from tss.l2_instrument import antenna as ant
    from tss.l2_instrument import linkbudget as lb

    lengths = [float(k) for k in per_length]

    def m(name: str) -> list[float]:
        return [per_length[k]["levels"][name]["margin_db"] for k in per_length]

    fig, (a, b) = plt.subplots(1, 2, figsize=(10.4, 4.2))
    a.fill_between(lengths, m("p1_low"), m("p1_high"), color="#d3dbe6", alpha=0.9, label="P1 bracket, 1.0 to 4.0e7 K")
    a.fill_between(lengths, m("wp12_working_low"), m("wp12_working_high"), color="#2a78d6", alpha=0.35,
                   label="working bracket, 1.1 to 3.3e7 K")
    a.plot(lengths, m("wp12_working_central"), "o-", color="#18509a", label="working, most likely 1.45e7 K")
    a.axhline(0.0, color="#e34948", lw=1.0)
    a.set_xscale("log")
    a.set_xticks(lengths)
    a.set_xticklabels([f"{v:g}" for v in lengths])
    a.minorticks_off()
    a.set_xlabel("dipole length (m)")
    a.set_ylabel("sky-dominance margin at 0.33 MHz (dB)")
    a.set_title("Band edge: working bracket beside P1", fontsize=10, loc="left")
    a.grid(alpha=0.3)
    a.legend(fontsize=7.5, loc="upper left")

    f = np.linspace(0.33, 1.0, 400)
    eta = np.asarray(ant.short_dipole_efficiency(f * 1.0e6, 5.0)[0], dtype=float)
    for name, colour, style in (("p1_low", "#8aa0bd", "--"), ("wp12_working_low", "#2a78d6", "-"),
                                ("wp12_working_central", "#18509a", "-"), ("wp12_working_high", "#2a78d6", "-"),
                                ("p1_high", "#8aa0bd", "--")):
        t = np.asarray(lb.sky_temperature(f, "franklin", edge_k=levels[name]), dtype=float)
        b.plot(f, np.asarray(ant.sky_dominance_margin_db(eta, t), dtype=float), style, color=colour,
               label=f"{name.replace('wp12_working_', 'working ').replace('p1_', 'P1 ')} ({levels[name]:.3g} K)")
    b.axhline(0.0, color="#e34948", lw=1.0)
    b.set_xlabel("frequency (MHz)")
    b.set_ylabel("5 m dipole sky-dominance margin (dB)")
    b.set_title("5 m dipole along the chain's sky curve", fontsize=10, loc="left")
    b.grid(alpha=0.3)
    b.legend(fontsize=7, loc="lower right")
    fig.tight_layout()
    p = out_dir / "wp12_band_edge_working.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
