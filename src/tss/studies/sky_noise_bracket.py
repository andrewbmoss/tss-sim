"""The 0.33 MHz sky bracket carried through the link budget, for each antenna length.

Layer:        study
WP:           WP12
Claims:       C1
Status:       implemented
Requirements: INS-01a, INS-01b, INS-10

WP12 phase P1 (tier T1 of ``WP12_sky_noise_recommendation.md``).  The reference
noise in use stops at 0.6 MHz and the band edge is 0.33 MHz, so the sky there is
bracketed rather than measured.  The bracket is 1e7 K to 4e7 K.  The upper end is
the Cane and Dulk sky average and sits within 0.4 dB of the Franklin and MacLean
power law continued downward.  The lower end is the Wind result that the sky is
a factor of two below Cane at 0.2 MHz (1.3e7 K at 0.33 MHz), taken a little
lower to 1e7 K to allow for the steeper fall that Manning and Dulk indicate below
0.5 MHz.  The TV carried 1.3e7 K as the lower end until this study.

Two results come out of it for each antenna length (5, 10, 20 and 40 m).

1.  The sky-dominance margin, ``10 log10(eta T_sky / (T_non-sky))``, at each end
    of the bracket and at the Cane polar value.  A positive margin means the
    receive-efficiency cancellation applies.  The sky temperature that gives a
    1 dB and a 3 dB receive penalty is also stated, as a number of decibels below
    the Cane polar value, because that is the figure the WP12 measurement phases
    have to beat.
2.  The signal-to-noise ratio of the whole budget, :func:`link_budget`, at each
    sky temperature, with the same short dipole on transmit and receive.  The
    absolute value belongs to the reference geometry stated in
    :data:`REFERENCE_GEOMETRY` and carries no meaning beyond it.  The change in
    SNR across the bracket does not depend on the geometry, because the
    geometry sets the signal and the sky only sets the noise.

Nothing here replaces a measurement.  It converts the open item into a bounded
one.  The ``sky_noise`` study compares candidate curves, and this study carries
the bracket they define through the budget.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

#: Antenna tip-to-tip lengths, m.  The four declared apertures of the proposal.
LENGTHS_M = (5.0, 10.0, 20.0, 40.0)

#: The frequency the bracket is about, MHz.  It is the lower band edge.
BAND_EDGE_MHZ = 0.33

#: The two ends of the bracket, K.  See the module docstring for where each comes from.
BRACKET_LOW_K = 1.0e7
BRACKET_HIGH_K = 4.0e7

#: Receive penalties the tolerable sky is reported at, dB.
PENALTIES_DB = (1.0, 3.0)

#: A night-time topside chosen so that 0.33 MHz propagates to a reflection below the satellite
#: (the default profile is evanescent there).  The absolute SNR belongs to this geometry only.
REFERENCE_GEOMETRY = {
    "h_sat_m": 900.0e3,
    "nmf2_m3": 1.0e11,
    "hmf2_m": 300.0e3,
    "plasma_scale_height_m": 100.0e3,
    "tx_power_w": 1.0,
}


def sky_temperatures_k(cane_k: float) -> dict[str, float]:
    """The sky temperatures the study evaluates, K, by name, in increasing order."""
    return {
        "bracket_low": BRACKET_LOW_K,
        "half_cane": 0.5 * cane_k,
        "cane_polar": cane_k,
        "bracket_high": BRACKET_HIGH_K,
    }


def receive_penalty_db(eta: float, t_sky_k: float, noise_figure_db: float = 3.0) -> float:
    """SNR lost against an ideal sky-limited receiver, dB.

    ``10 log10(1 + T_non-sky / (eta T_sky))``.  It is 3.01 dB where the sky-dominance
    margin is 0 dB and falls towards zero as the margin grows.
    """
    from tss.l2_instrument import antenna as ant

    non_sky = float(ant.non_sky_temperature_k(eta, noise_figure_db))
    return float(10.0 * np.log10(1.0 + non_sky / (eta * t_sky_k)))


def tolerable_sky_k(eta: float, penalty_db: float, noise_figure_db: float = 3.0) -> float:
    """The lowest sky temperature that keeps the receive penalty at or below ``penalty_db``, K."""
    from tss.l2_instrument import antenna as ant

    non_sky = float(ant.non_sky_temperature_k(eta, noise_figure_db))
    return float(non_sky / (eta * (10.0 ** (penalty_db / 10.0) - 1.0)))


def lowest_clearing_frequency_mhz(
    length_m: float, t_sky_k: float, f_lo_mhz: float, f_hi_mhz: float
) -> float | None:
    """Lowest frequency in a range at which a dipole has a non-negative sky-dominance margin.

    The sky is held at ``t_sky_k`` across the range, so the answer is conservative wherever the
    real sky is higher.  Returns ``None`` when it never clears.
    """
    from tss.l2_instrument import antenna as ant

    f = np.linspace(f_lo_mhz, f_hi_mhz, 2001)
    eta, _ = ant.short_dipole_efficiency(f * 1.0e6, length_m)
    margin = np.asarray(ant.sky_dominance_margin_db(eta, t_sky_k), dtype=float)
    ok = margin >= 0.0
    return float(f[int(np.argmax(ok))]) if bool(ok.any()) else None


def _budget_snr_db(length_m: float, t_sky_k: float) -> tuple[float, str]:
    """Whole-budget SNR at the band edge for one dipole on both ends, dB, and the budget status."""
    from tss.l2_instrument import linkbudget as lb
    from tss.l2_instrument.antenna import ShortDipole

    g = REFERENCE_GEOMETRY
    profile = lb.IonosphereProfile(
        nmf2=g["nmf2_m3"], hmf2=g["hmf2_m"], plasma_scale_height=g["plasma_scale_height_m"]
    )
    f_hz = BAND_EDGE_MHZ * 1.0e6
    h_refl = lb.reflection_height(f_hz, profile, g["h_sat_m"])
    if h_refl is None or h_refl == "evanescent":  # pragma: no cover - the reference geometry reflects
        return float("nan"), str(h_refl)
    dip = ShortDipole(length_m)
    cfg = lb.SounderConfig(
        h_sat=g["h_sat_m"], true_range=g["h_sat_m"] - float(h_refl), tx_power=g["tx_power_w"],
        tx_antenna=dip, rx_antenna=dip, ionosphere=profile, sky_temperature_override_k=t_sky_k,
    )
    r = lb.link_budget(f_hz, cfg)
    return float(r.snr_db), r.status


@register_study(
    "sky_noise_bracket",
    description="Carry the 1e7 to 4e7 K sky bracket at 0.33 MHz through the link budget",
    work_packages=["WP12"],
    claims=["C1"],
    status="implemented",
    requirements=["INS-01a", "INS-01b", "INS-10"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.l2_instrument import antenna as ant
    from tss.l2_instrument import linkbudget as lb
    from tss.l2_instrument import noise

    f_edge_mhz = float(config.get("sweep", {}).get("f_start_hz", BAND_EDGE_MHZ * 1.0e6)) / 1.0e6
    if abs(f_edge_mhz - BAND_EDGE_MHZ) > 1e-9:
        raise ValueError(
            f"the bracket is defined at {BAND_EDGE_MHZ} MHz; the configuration asks for {f_edge_mhz} MHz"
        )

    cane_k = float(np.asarray(noise.cane_dulk_temperature_k(BAND_EDGE_MHZ)).ravel()[0])
    franklin_k = float(np.asarray(lb.sky_temperature(BAND_EDGE_MHZ, "franklin")).ravel()[0])
    skies = sky_temperatures_k(cane_k)

    rows: list[list[float]] = []
    status_seen: set[str] = set()
    per_length: dict[str, dict[str, Any]] = {}
    for length in LENGTHS_M:
        eta = float(np.asarray(ant.short_dipole_efficiency(BAND_EDGE_MHZ * 1.0e6, length)[0]).ravel()[0])
        eta_db = 10.0 * float(np.log10(eta))
        # SNR at the Cane polar sky is the reference for the change across the bracket.
        snr_ref, _ = _budget_snr_db(length, skies["cane_polar"])
        entry: dict[str, Any] = {"efficiency_db": eta_db}
        for name, t_sky in skies.items():
            margin = float(np.asarray(ant.sky_dominance_margin_db(eta, t_sky)).ravel()[0])
            penalty = receive_penalty_db(eta, t_sky)
            snr, status = _budget_snr_db(length, t_sky)
            status_seen.add(status)
            rows.append([length, t_sky, eta_db, margin, penalty, snr, snr - snr_ref])
            entry[name] = {"margin_db": margin, "receive_penalty_db": penalty, "snr_db": snr}
        entry["tolerable_sky_k"] = {f"{p:g}_db": tolerable_sky_k(eta, p) for p in PENALTIES_DB}
        entry["tolerable_sky_below_cane_db"] = {
            f"{p:g}_db": 10.0 * float(np.log10(cane_k / tolerable_sky_k(eta, p))) for p in PENALTIES_DB
        }
        per_length[f"{length:g}"] = entry

    path = out_dir / "sky_noise_bracket.csv"
    np.savetxt(
        path, np.array(rows), delimiter=",",
        header=("length_m,t_sky_k,radiation_efficiency_db,sky_dominance_margin_db,"
                "receive_penalty_db,snr_db,snr_change_vs_cane_db"),
        comments="",
    )
    outputs = [path]

    five_clear_low = lowest_clearing_frequency_mhz(5.0, BRACKET_LOW_K, BAND_EDGE_MHZ, 0.6)
    five_clear_half = lowest_clearing_frequency_mhz(5.0, 0.5 * cane_k, BAND_EDGE_MHZ, 0.6)

    fig_path = _draw(out_dir, per_length, cane_k)
    if fig_path is not None:
        outputs.append(fig_path)

    five = per_length["5"]
    ten = per_length["10"]
    metrics = {
        "band_edge_mhz": BAND_EDGE_MHZ,
        "bracket_low_k": BRACKET_LOW_K,
        "bracket_high_k": BRACKET_HIGH_K,
        "cane_polar_k": cane_k,
        "franklin_extrapolated_k": franklin_k,
        "franklin_extrapolated_above_bracket_high_db": 10.0 * float(np.log10(franklin_k / BRACKET_HIGH_K)),
        "per_length": per_length,
        "margin_db_5m_at_bracket_low": five["bracket_low"]["margin_db"],
        "margin_db_5m_at_bracket_high": five["bracket_high"]["margin_db"],
        "margin_db_10m_at_bracket_low": ten["bracket_low"]["margin_db"],
        "five_m_lowest_clearing_mhz_at_bracket_low": five_clear_low,
        "five_m_lowest_clearing_mhz_at_half_cane": five_clear_half,
        "reference_geometry": REFERENCE_GEOMETRY,
        "budget_status": sorted(status_seen),
        "settled": False,
    }

    def _fmt(v: float | None) -> str:
        return "never in 0.33 to 0.6 MHz" if v is None else f"{v:.2f} MHz"

    lines = [
        f"The sky at {BAND_EDGE_MHZ} MHz was bracketed at {BRACKET_LOW_K:.0e} to {BRACKET_HIGH_K:.0e} K.  "
        f"The Cane and Dulk polar value is {cane_k:.3g} K and the Franklin and MacLean law continued "
        f"downward gives {franklin_k:.3g} K, which is {metrics['franklin_extrapolated_above_bracket_high_db']:+.1f} dB "
        "against the top of the bracket.",
        "",
        "Sky-dominance margin and whole-budget SNR at the bracket ends (1 W, the same dipole on both ends, "
        "reference geometry):",
        "",
        "| length (m) | efficiency (dB) | margin at 1e7 K (dB) | margin at 4e7 K (dB) | SNR at 1e7 K (dB) "
        "| SNR at 4e7 K (dB) | sky may fall below Cane by (dB) before a 3 dB penalty |",
        "|---|---|---|---|---|---|---|",
    ]
    for length in LENGTHS_M:
        e = per_length[f"{length:g}"]
        lines.append(
            f"| {length:g} | {e['efficiency_db']:.1f} | {e['bracket_low']['margin_db']:+.1f} "
            f"| {e['bracket_high']['margin_db']:+.1f} | {e['bracket_low']['snr_db']:.1f} "
            f"| {e['bracket_high']['snr_db']:.1f} | {e['tolerable_sky_below_cane_db']['3_db']:.1f} |"
        )
    lines += [
        "",
        f"The 5 m dipole keeps a non-negative margin from {_fmt(five_clear_low)} upward if the sky "
        f"is {BRACKET_LOW_K:.0e} K across 0.33 to 0.6 MHz, and from {_fmt(five_clear_half)} upward if "
        "it is half of the Cane polar value.",
        "",
        "Absolute SNR is for the reference geometry in the metrics and means nothing beyond it.  "
        "The bracket is not a measurement.  It bounds the answer and leaves WP12 T2 to T4 open.",
    ]
    summary = "\n".join(lines)
    return StudyResult(outputs=outputs, summary=summary, metrics=metrics)


def _draw(out_dir: Path, per_length: dict[str, dict[str, Any]], cane_k: float) -> Path | None:
    """Margin against antenna length with the bracket shaded.  None where matplotlib is missing."""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:  # pragma: no cover - the plotting stack is optional
        return None

    lengths = [float(k) for k in per_length]
    low = [per_length[k]["bracket_low"]["margin_db"] for k in per_length]
    high = [per_length[k]["bracket_high"]["margin_db"] for k in per_length]
    cane = [per_length[k]["cane_polar"]["margin_db"] for k in per_length]

    fig, ax = plt.subplots(figsize=(6.4, 4.0))
    ax.fill_between(lengths, low, high, color="#a9c8ee", alpha=0.6,
                    label="bracket, 1e7 to 4e7 K")
    ax.plot(lengths, cane, "o-", color="#2a78d6", label=f"Cane polar, {cane_k / 1e7:.2f}e7 K")
    ax.plot(lengths, low, "s--", color="#18509a", lw=1.2, label="1e7 K, lower end")
    ax.axhline(0.0, color="#e34948", lw=1.0)
    ax.text(lengths[-1], 0.6, "sky dominates", ha="right", va="bottom", fontsize=8, color="#e34948")
    ax.set_xscale("log")
    ax.set_xticks(lengths)
    ax.set_xticklabels([f"{v:g}" for v in lengths])
    ax.minorticks_off()
    ax.set_xlabel("dipole length (m)")
    ax.set_ylabel("sky-dominance margin at 0.33 MHz (dB)")
    ax.set_title("Receive-efficiency cancellation at the band edge", fontsize=10, loc="left")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="upper left")
    fig.tight_layout()
    p = out_dir / "sky_noise_bracket_margin.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
