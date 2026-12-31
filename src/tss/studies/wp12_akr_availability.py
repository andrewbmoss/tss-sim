"""Auroral kilometric radiation like emissions as an availability term, from published DEMETER statistics.

Layer:        study
WP:           WP12
Claims:       C1
Status:       implemented
Requirements: SCI-20, SCI-28

WP12 phase P3 (tier T3 of ``WP12_sky_noise_recommendation.md``).  The quiet sky floor (P2, ``wp12_wind_sky_floor``)
is the noise in most of the orbit.  In a polar orbit, for a few minutes of some auroral-zone crossings, AKR-like
emissions exceed it by tens of decibels.  That is an availability, not a level, and this study gives it by orbit
class and band segment from the statistics of Parrot, Nemec and Santolik (2022) for 6.5 years of DEMETER.

No data are fetched.  DEMETER's archive (CDPP, CNES) asks for a login, and registering is not something this work
does, so the study uses what the paper publishes.  The arithmetic is in
:mod:`tss.l2_instrument.natural_interference`, which carries the page, section and figure of every number and says
which way each uncertainty points: all of them make the availability loss a lower bound for a sounder in a polar
orbit.

Four results.

1.  The event field spectral density against the quiet floor.  The floor is the working sky curve
    (:func:`tss.l2_instrument.linkbudget.sky_temperature` with ``edge_k`` at the centre and ends of the working
    bracket), converted to one axis of electric field.  Events are 42 to 76 dB above it at 0.33 MHz.
2.  Whether CASSIOPE/e-POP's RRI could see the quiet floor.  It could not, by at least 18 dB, if its minimum field is
    the 1 uV/m the e-POP project page gives (the instrument paper could not be read, see the metrics), and it sees
    every event.
3.  The share of soundings lost, by inclination, altitude and band segment, at the thresholds that matter, which
    are 10 dB above the floor and the noise rise that takes the reference-geometry echo to 0 dB SNR for each
    antenna length.
4.  The same arithmetic for the time in the ovals alone, so the number can be read as the share of soundings lost
    where the orbit is in the auroral zone, not only averaged over the orbit.

Nothing here changes the noise model, a default or a pinned result.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path
from typing import Any

import numpy as np

from tss.studies import StudyResult, register_study

#: The working sky bracket at 0.33 MHz, K: the coordinator's choice from the Wind result (WP12 P2), not Andrew's decision.
WORKING_BRACKET_K = (1.1e7, 1.45e7, 3.3e7)

#: Antenna lengths of the four declared apertures, m.
LENGTHS_M = (5.0, 10.0, 20.0, 40.0)

#: Band segments, MHz.  The sweep starts at 0.33 MHz; Parrot 2022's events peak below 1 MHz.
SEGMENTS_MHZ = {"0.33-0.6": (0.33, 0.6), "0.6-1.04": (0.6, 1.04)}

#: Orbits evaluated: (label, inclination in degrees, altitude in km).  O1 and O2 are 80 and 30 degrees
#: (``docs/band-edge.md``); the two in between show where the exposure switches on.
ORBITS = (
    ("O1 900 km", 80.0, 900.0),
    ("O1 1400 km", 80.0, 1400.0),
    ("65 deg 900 km", 65.0, 900.0),
    ("55 deg 900 km", 55.0, 900.0),
    ("O2 900 km", 30.0, 900.0),
    ("O2 1400 km", 30.0, 1400.0),
)

#: The noise rise over the floor evaluated, dB.  10 dB and the noise rise at the echo's 0 dB SNR are added per length.
THRESHOLDS_DB = (10.0, 30.0)

#: Minimum electric field of the e-POP RRI, V/m.  From the e-POP project page ("about 1 uV/m to 1 V/m"), seen
#: as a search-result summary only: the instrument paper (James et al. 2015, Space Sci. Rev. 189, 79) needs a
#: Springer login and the open copy refused the download, so the figure is *not* checked against the source.
RRI_MIN_FIELD_V_M = 1.0e-6
#: RRI receive bandwidths, Hz, as the WP12 memo gives them (5 or 30 kHz); also from a source not read.
RRI_BANDWIDTHS_HZ = (5.0e3, 30.0e3)

#: DEMETER's ICE receive channel resolution used for the events, Hz (Parrot 2022, Sect. 2).
ICE_RESOLUTION_HZ = 3.25e3


def floor_field_psd(f_mhz: float, edge_k: float) -> float:
    """One axis of the quiet-floor field PSD at ``f_mhz``, V^2 m^-2 Hz^-1, from the working sky curve."""
    from tss.l2_instrument import linkbudget as lb
    from tss.l2_instrument import natural_interference as ni

    t = float(np.asarray(lb.sky_temperature(f_mhz, "franklin", edge_k=edge_k)).ravel()[0])
    return float(ni.brightness_to_field_psd(t, f_mhz))


def _sky_k(f_mhz: float, edge_k: float) -> float:
    from tss.l2_instrument import linkbudget as lb

    return float(np.asarray(lb.sky_temperature(f_mhz, "franklin", edge_k=edge_k)).ravel()[0])


def _echo_loss_threshold_db(length_m: float, sky_k: float) -> float:
    """Noise rise over the floor that takes the reference-geometry echo to 0 dB SNR, dB (= its SNR)."""
    from tss.studies.sky_noise_bracket import _budget_snr_db

    snr, _ = _budget_snr_db(length_m, sky_k)
    return float(snr)


@register_study(
    "wp12_akr_availability",
    description="AKR-like emissions as an availability term, from the DEMETER statistics of Parrot et al. (2022)",
    work_packages=["WP12"],
    claims=["C1"],
    status="implemented",
    requirements=["SCI-20", "SCI-28"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    from tss.l2_instrument import natural_interference as ni
    from tss.l2_instrument import noise

    cane_04 = float(np.asarray(noise.cane_dulk_temperature_k(0.4)).ravel()[0])
    working = {"low": WORKING_BRACKET_K[0], "central": WORKING_BRACKET_K[1], "high": WORKING_BRACKET_K[2]}

    # ---- 1. conversion table -------------------------------------------------------------------------------
    freqs = (0.2, 0.28, 0.33, 0.4, 0.5, 0.6)
    conv_rows: list[list[float]] = []
    for f in freqs:
        for edge in working.values():
            t = _sky_k(f, edge)
            psd = float(ni.brightness_to_field_psd(t, f))
            lo_db, hi_db = ni.event_excess_range_db(f, t)
            e5 = math.sqrt(psd * 5.0e3) * 1.0e6
            e30 = math.sqrt(psd * 30.0e3) * 1.0e6
            conv_rows.append([f, edge, t, psd * 1.0e12, e5, e30, lo_db, hi_db])
    conv_path = out_dir / "wp12_akr_conversion.csv"
    _write(conv_path, ("f_mhz,working_edge_k,floor_k,floor_psd_uv2_m2_hz,floor_uv_m_in_5khz,floor_uv_m_in_30khz,"
                       "weakest_event_db_above_floor,strongest_event_db_above_floor"), conv_rows)

    # Against Cane at 0.4 MHz, for the memo's "+37 to +67 dB" (one axis, free-space isotropic).
    psd_lo, psd_hi = (v * 1.0e-12 for v in ni.PARROT_2022["psd_uv2_m2_hz"])
    cane_psd = float(ni.brightness_to_field_psd(cane_04, 0.4))
    vs_cane = (10.0 * math.log10(psd_lo / cane_psd), 10.0 * math.log10(psd_hi / cane_psd))
    t_event = (float(ni.field_psd_to_brightness_k(psd_lo, 0.4)), float(ni.field_psd_to_brightness_k(psd_hi, 0.4)))

    # ---- 2. RRI --------------------------------------------------------------------------------------------
    f_edge = 0.33
    floor_psd_edge = floor_field_psd(f_edge, working["central"])
    rri = {}
    for bw in RRI_BANDWIDTHS_HZ:
        e_floor = math.sqrt(floor_psd_edge * bw)
        rri[f"{bw / 1e3:g}_khz"] = {
            "floor_uv_m": e_floor * 1.0e6,
            "blind_by_db": 20.0 * math.log10(RRI_MIN_FIELD_V_M / e_floor),
            "weakest_event_uv_m": math.sqrt(psd_lo * bw) * 1.0e6,
            "strongest_event_uv_m": math.sqrt(psd_hi * bw) * 1.0e6,
        }

    # ---- 3 and 4. availability -----------------------------------------------------------------------------
    rows: list[list[Any]] = []
    table: dict[str, Any] = {}
    echo_x = {f"{L:g}": _echo_loss_threshold_db(L, working["central"]) for L in LENGTHS_M}
    for label, inc, alt in ORBITS:
        for seg_name, (flo, fhi) in SEGMENTS_MHZ.items():
            floor_k = _sky_k(0.5 * (flo + fhi), working["central"])
            thresholds = [(f"{x:g} dB", x) for x in THRESHOLDS_DB]
            thresholds += [(f"echo lost, {L:g} m ({echo_x[f'{L:g}']:.1f} dB)", echo_x[f"{L:g}"]) for L in LENGTHS_M]
            for tname, x in thresholds:
                r = ni.orbit_availability(inc, alt, flo, fhi, x, floor_k)
                lo = r["orbit_time_loss"]["weakest"]
                strong = r["orbit_time_loss"]["strongest"]
                rows.append([label, inc, alt, seg_name, tname, round(x, 3), r["crossings_per_orbit"],
                             r["per_crossing_probability"]["weakest"], r["per_crossing_probability"]["strongest"],
                             lo[0], lo[1], strong[0], strong[1]])
                table[f"{label}|{seg_name}|{tname}"] = r
    avail_path = out_dir / "wp12_akr_availability.csv"
    _write(avail_path, ("orbit,inclination_deg,altitude_km,segment_mhz,threshold,threshold_db,crossings_per_orbit,"
                        "p_crossing_if_all_events_weakest,p_crossing_if_all_events_strongest,"
                        "orbit_loss_weakest_1min,orbit_loss_weakest_4min,"
                        "orbit_loss_strongest_1min,orbit_loss_strongest_4min"), rows)

    # Orbit time spent in the auroral band, and the loss inside it.
    band = {}
    for label, inc, alt in ORBITS[:1] + ORBITS[1:2]:
        f60 = ni.time_fraction_above_invariant_latitude(inc, alt, 60.0)
        f70 = ni.time_fraction_above_invariant_latitude(inc, alt, 70.0)
        band[label] = {"time_share_ilat_60_70": f60 - f70, "time_share_ilat_ge_60": f60,
                       "orbit_period_min": ni.orbit_period_min(alt)}

    o1 = table["O1 900 km|0.33-0.6|10 dB"]
    o1_all = ni.orbit_availability(80.0, 900.0, 0.2, 1.04, 10.0, _sky_k(0.4, working["central"]))
    o2 = table["O2 900 km|0.33-0.6|10 dB"]
    night = ni.event_rate_per_crossing("both", local_time="night")
    day = ni.event_rate_per_crossing("both", local_time="day")

    fig = _draw(out_dir, working, vs_cane)
    outputs = [conv_path, avail_path] + ([fig] if fig is not None else [])

    metrics: dict[str, Any] = {
        "source": ni.PARROT_2022["reference"],
        "fetched_data": False,
        "reason_no_fetch": ("DEMETER data are served by CDPP/CNES behind a login; this work does not register.  "
                            "The CASSIOPE RRI mirrors could not be reached from this machine (name resolution)."),
        "working_bracket_k": list(WORKING_BRACKET_K),
        "working_bracket_is": "the coordinator's choice from the Wind/WAVES result, not Andrew's decision",
        "event_rate_per_crossing": {h: ni.event_rate_per_crossing(h) for h in ("both", "north", "south")},
        "event_rate_night_crossing": night,
        "event_rate_day_crossing": day,
        "events_total": ni.PARROT_2022["events_total"],
        "crossings_total": ni.PARROT_2022["crossings_total"],
        "invariant_latitude_of_65_geomagnetic_at_660km_deg": ni.invariant_latitude_deg(65.0, 660.0),
        "peak_share_0.33_to_0.6_mhz": ni.peak_frequency_share(0.33, 0.6),
        "peak_share_0.6_to_1.04_mhz": ni.peak_frequency_share(0.6, 1.04),
        "peak_share_below_0.33_mhz": ni.peak_frequency_share(0.0, 0.33),
        "floor_psd_uv2_m2_hz_at_0.33_central": floor_psd_edge * 1.0e12,
        "event_excess_over_floor_db_at_0.33_mhz": {
            k: list(ni.event_excess_range_db(0.33, v)) for k, v in working.items()
        },
        "event_excess_over_cane_db_at_0.4_mhz": list(vs_cane),
        "memo_event_excess_over_cane_db_at_0.4_mhz": [37.0, 67.0],
        "event_brightness_k_at_0.4_mhz": list(t_event),
        "rri": rri,
        "rri_min_field_uv_m_source": "e-POP project page via search summary; James et al. 2015 not read",
        "echo_lost_threshold_db": echo_x,
        "o1_900km_0.33_0.6_mhz_10db": {
            "crossings_per_orbit": o1["crossings_per_orbit"],
            "per_crossing_probability": o1["per_crossing_probability"]["weakest"],
            "orbit_time_loss_1_to_4_min": list(o1["orbit_time_loss"]["weakest"]),
        },
        "o1_900km_any_event_0.2_1.04_mhz_10db_orbit_time_loss": list(o1_all["orbit_time_loss"]["weakest"]),
        "o2_900km_crossings_per_orbit": o2["crossings_per_orbit"],
        "o2_events_below_55deg_bound_per_crossing_95pc": 3.0 / ni.PARROT_2022["half_orbits_used"],
        "auroral_band": band,
        "settled": False,
    }

    lines = _summary(metrics, table, working, ni)
    return StudyResult(outputs=outputs, summary="\n".join(lines), metrics=metrics)


def _summary(m: dict[str, Any], table: dict[str, Any], working: dict[str, float], ni: Any) -> list[str]:
    rate = m["event_rate_per_crossing"]
    ex = m["event_excess_over_floor_db_at_0.33_mhz"]
    o1 = m["o1_900km_0.33_0.6_mhz_10db"]
    rri5 = m["rri"]["5_khz"]
    lines = [
        "AKR-like emissions as an availability term, from the DEMETER statistics of Parrot et al. (2022).  "
        "No data were fetched (DEMETER's archive needs a login).  Every number below is a lower bound for a "
        "sounder in a polar orbit, and the direction of each uncertainty is in the module docstring.",
        "",
        f"* **Event rate.**  {m['events_total']} events in {m['crossings_total']} auroral-zone crossings: "
        f"{100 * rate['both']:.2f} % of crossings ({100 * rate['north']:.2f} % north, {100 * rate['south']:.2f} % south), "
        f"about {100 * m['event_rate_night_crossing']:.1f} % of night crossings and {100 * m['event_rate_day_crossing']:.1f} % "
        "of day crossings (night share read from Fig. 9).  Up to 3.7 % in a month (north, May).",
        f"* **Coverage limit.**  DEMETER recorded to 65 degrees geomagnetic latitude, which is an invariant latitude of "
        f"{m['invariant_latitude_of_65_geomagnetic_at_660km_deg']:.1f} degrees at 660 km, where the histogram peaks "
        "(Fig. 10).  The rate is a lowest value.",
        f"* **Level.**  At 0.33 MHz the weakest and strongest events are {ex['central'][0]:.0f} to {ex['central'][1]:.0f} dB above "
        f"the working floor (central, {working['central']:.2e} K; {ex['low'][0]:.0f} to {ex['low'][1]:.0f} dB at the low end and "
        f"{ex['high'][0]:.0f} to {ex['high'][1]:.0f} dB at the high end), one axis against one axis.  Against Cane at 0.4 MHz "
        f"it is {m['event_excess_over_cane_db_at_0.4_mhz'][0]:+.0f} to {m['event_excess_over_cane_db_at_0.4_mhz'][1]:+.0f} dB, "
        "where the memo's crude figure was +37 to +67 dB.  Order of magnitude: the waves are guided modes in a magnetised "
        "plasma, and a factor of 3 (5 dB) belongs to the axis alone.",
        f"* **Frequency.**  {100 * m['peak_share_0.33_to_0.6_mhz']:.0f} % of events peak at 0.33 to 0.6 MHz, "
        f"{100 * m['peak_share_0.6_to_1.04_mhz']:.0f} % at 0.6 to 1.04 MHz and {100 * m['peak_share_below_0.33_mhz']:.0f} % below "
        "0.33 MHz (Fig. 12, 252 events); the share that reaches a band is at least its peak share.",
        f"* **RRI.**  The quiet floor at 0.33 MHz is {rri5['floor_uv_m']:.3f} uV/m in 5 kHz; against a minimum of 1 uV/m RRI "
        f"is blind to it by {rri5['blind_by_db']:.0f} dB, and sees the events ({rri5['weakest_event_uv_m']:.0f} to "
        f"{rri5['strongest_event_uv_m']:.0f} uV/m in 5 kHz).  So RRI can give event statistics and not the floor.  The "
        "1 uV/m is not checked against the instrument paper.",
        f"* **O1 (80 degrees), 900 km, 0.33 to 0.6 MHz, noise rise of 10 dB.**  {o1['crossings_per_orbit']} crossings per orbit, "
        f"{100 * o1['per_crossing_probability']:.2f} % of crossings, {100 * o1['orbit_time_loss_1_to_4_min'][0]:.2f} to "
        f"{100 * o1['orbit_time_loss_1_to_4_min'][1]:.2f} % of the orbit's soundings (1 to 4 min per event).  "
        f"With every segment counted, {100 * m['o1_900km_any_event_0.2_1.04_mhz_10db_orbit_time_loss'][0]:.2f} to "
        f"{100 * m['o1_900km_any_event_0.2_1.04_mhz_10db_orbit_time_loss'][1]:.2f} %.  These are lowest values.",
        f"* **O2 (30 degrees).**  The orbit reaches an invariant latitude of "
        f"{ni.apex_invariant_latitude_deg(30.0, 900.0):.0f} degrees; Fig. 10 shows no event below about 55, so the exposure "
        f"is zero in these data (at most {m['o2_events_below_55deg_bound_per_crossing_95pc']:.1e} per crossing at 95 % "
        "confidence, rule of three).",
        "",
        "Share of an orbit's soundings with an event above the floor in 0.33 to 0.6 MHz, lower bound, 1 to 4 min per "
        "event.  The 40 m echo is lost only above its threshold, so its share depends on how the events' power is spread "
        "(Parrot 2022 gives the range and not the distribution): the log-uniform value is the middle figure and the "
        "range runs from none (every event at its weakest) to all of them (every event at its strongest).",
        "",
        "| orbit | crossings per orbit | 10 dB, and echo lost for 5 to 20 m | echo lost, 40 m (log-uniform) | 40 m, range |",
        "|---|---|---|---|---|",
    ]
    thr40 = f"echo lost, 40 m ({m['echo_lost_threshold_db']['40']:.1f} dB)"
    for label in dict.fromkeys(k.split("|")[0] for k in table):
        a = table[f"{label}|0.33-0.6|10 dB"]
        b = table[f"{label}|0.33-0.6|{thr40}"]
        la, lb_ = a["orbit_time_loss"]["weakest"]
        lu = b["orbit_time_loss"]["log_uniform"]
        lw = b["orbit_time_loss"]["weakest"]
        ls = b["orbit_time_loss"]["strongest"]
        lines.append(
            f"| {label} | {a['crossings_per_orbit']} | {100 * la:.2f} to {100 * lb_:.2f} % | "
            f"{100 * lu[0]:.2f} to {100 * lu[1]:.2f} % | {100 * lw[0]:.2f} to {100 * ls[1]:.2f} % |"
        )
    lines += [
        "",
        "Noise rise that takes the reference-geometry echo to 0 dB SNR at the working central floor (dB): "
        + ", ".join(f"{k} m {v:.1f}" for k, v in m["echo_lost_threshold_db"].items())
        + f".  Events lie {ex['central'][0]:.0f} to {ex['central'][1]:.0f} dB above the floor at 0.33 MHz, so the echo is "
        "lost in every event for the 5, 10 and 20 m dipoles, and for the 40 m dipole in all events but those at the "
        "weak end of the range.",
    ]
    return lines


def _write(path: Path, header: str, rows: list[list[Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        fh.write(header + "\n")
        w = csv.writer(fh)
        for r in rows:
            w.writerow([f"{v:.6g}" if isinstance(v, float) else v for v in r])


def _draw(out_dir: Path, working: dict[str, float], vs_cane: tuple[float, float]) -> Path | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:  # pragma: no cover
        return None
    from tss.l2_instrument import natural_interference as ni

    f = np.linspace(0.15, 0.8, 80)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.4, 4.2))
    lo, hi = ni.PARROT_2022["psd_uv2_m2_hz"]
    band = (f >= 0.15) & (f <= 0.6)
    a1.fill_between(f[band], lo, hi, color="#e8a07a", alpha=0.45, label="DEMETER events, 0.03 to 25 uV^2/m^2/Hz")
    for name, ls in (("low", ":"), ("central", "-"), ("high", "--")):
        psd = [floor_field_psd(x, working[name]) * 1.0e12 for x in f]
        a1.plot(f, psd, ls, color="#18509a", lw=1.4,
                label=f"quiet floor, {working[name]:.2g} K at 0.33 MHz" + (" (working)" if name == "central" else ""))
    a1.set_yscale("log")
    a1.set_xlabel("frequency (MHz)")
    a1.set_ylabel("electric field PSD, one axis (uV^2 m^-2 Hz^-1)")
    a1.set_title("Events against the quiet floor", fontsize=10, loc="left")
    a1.grid(alpha=0.3, which="both")
    a1.legend(fontsize=7, loc="center right")
    labels = ["O1 900", "O1 1400", "65 deg", "55 deg", "O2 900", "O2 1400"]
    loss_lo, loss_hi = [], []
    for _, inc, alt in ORBITS:
        r = ni.orbit_availability(inc, alt, 0.33, 0.6, 10.0, _sky_k(0.465, working["central"]))
        a, b = r["orbit_time_loss"]["weakest"]
        loss_lo.append(100.0 * a)
        loss_hi.append(100.0 * b)
    x = np.arange(len(labels))
    a2.bar(x, loss_hi, color="#e8a07a", label="4 min per event")
    a2.bar(x, loss_lo, color="#c4501f", label="1 min per event")
    a2.set_xticks(x)
    a2.set_xticklabels(labels, fontsize=8)
    a2.set_ylabel("share of orbit soundings lost, 0.33 to 0.6 MHz (%)")
    a2.set_title("Lower bound, by orbit (10 dB over the floor)", fontsize=10, loc="left")
    a2.grid(alpha=0.3, axis="y")
    a2.legend(fontsize=8)
    fig.tight_layout()
    p = out_dir / "wp12_akr_availability.png"
    fig.savefig(p, dpi=150)
    plt.close(fig)
    return p
