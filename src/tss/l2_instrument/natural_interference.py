"""Layer: L2
WP: WP12
Claims: C1
Status: implemented
Requirements: SCI-20, SCI-28

Auroral kilometric radiation (AKR) like emissions as an availability term, not a noise level.

The quiet sky floor sets the noise the sounder has to beat in a sweep (``noise``, ``linkbudget``).  Intermittent
natural emissions raise the noise by tens of decibels for a few minutes at a time and in one part of the orbit.
That is an *availability*: the share of soundings in which the floor is exceeded by a stated amount.  This module
holds the published statistics and the arithmetic that turns them into one.  It adds nothing to
``sky_temperature`` and changes no default.

THE SOURCE
----------
Parrot, Nemec and Santolik (2022), J. Geophys. Res. Space Physics 127, e2022JA030495 (here "Parrot 2022"), 6.5
years of DEMETER (660 km, polar, near sun-synchronous, 2004 to 2010).  The electric-field instrument ICE gave
2.048 s averaged power spectra of one electric component from 0 to 3.25 MHz at 3.25 kHz resolution.  The authors
looked at a quick-look spectrogram of every available half-orbit by eye (Sect. 2) and found 2,526 AKR-like events
(1,437 north, 1,089 south), each 1 to 4 min long (Sect. 3), with a power spectral density between 0.03 and
25.0 uV^2 m^-2 Hz^-1 (Sect. 3, p. 7), mostly at 150 to 600 kHz (Fig. 12).  There were 57,761 usable half-orbits and
each gives one auroral-zone crossing in the north and one in the south, 115,522 in all.  "More than 2 % of the
DEMETER passes above the auroral zones (2,526 over 115,522)" (Sect. 3, p. 6).

WHICH WAY EACH UNCERTAINTY POINTS
---------------------------------
Every number taken from Parrot 2022 is a *lower bound* on the exposure of a sounder in a polar orbit:

* The 2 % is a lowest value, the authors say (p. 6): recording stopped at 65 degrees geomagnetic latitude.  At 660 km
  that is an invariant latitude of 66.3 degrees (:func:`invariant_latitude_deg`), exactly where the histogram of
  events against invariant latitude peaks (Fig. 10).  The fall-off poleward of the peak is the coverage limit, so
  the data say nothing about the morphology there.  AKR sources are at about 65 to 70 degrees (cited on p. 6).
* The events were found by eye in quick-looks, so emissions weaker than the quick-look threshold are not counted,
  and those are still tens of decibels above the quiet floor.
* The years 2004 to 2010 were the declining phase of an unusually long solar minimum (p. 6).
* DEMETER sees the emission at 660 km.  A sounder at 900 to 1400 km above a different local plasma frequency may see
  more or less of it.  The paper gives no local plasma frequency, so the sign is not known.

One effect points the other way.  The sounder's echoes only exist above the local plasma frequency, which is the
lower band edge, and the paper does not say which events lie above it.  Emission below the local plasma frequency
does not hide an echo.  That would lower the exposure; it is not applied, and the value is not known.

THE CONVERSION
--------------
A free-space sky of brightness temperature ``T`` (Rayleigh-Jeans, both polarisations) carries
``S_f = 4 pi (2 k T / lambda^2)`` W m^-2 Hz^-1.  The mean-square electric field per hertz is ``Z0 S_f`` over the
three axes, and one axis gets a third.  So ``PSD_component = Z0 8 pi k T / (3 lambda^2)``, and
:func:`field_psd_to_brightness_k` inverts it.  It is the field a short dipole of any length would see from that sky,
so the antenna length cancels in a ratio of two fields.  It is an order of magnitude for the AKR-like waves: they
are guided modes in a magnetised plasma, not a free-space isotropic field, and the component DEMETER recorded is
not the component along the sounder's dipole.  The statement of uncertainty in the results is a factor of 3 (5 dB)
for the axis alone, and none is given for the plasma, because the paper does not support one.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np

from tss.constants import C_LIGHT, EPS0, K_BOLTZ, MU0, R_EARTH_M

__all__ = [
    "Z0_OHM",
    "PARROT_2022",
    "field_psd_to_brightness_k",
    "brightness_to_field_psd",
    "invariant_latitude_deg",
    "geomagnetic_latitude_for_invariant_deg",
    "orbit_period_min",
    "time_fraction_above_invariant_latitude",
    "peak_frequency_share",
    "event_rate_per_crossing",
    "event_excess_range_db",
    "event_exceedance_fraction",
    "crossings_per_orbit",
    "orbit_availability",
    "ORBIT_CLASS_INCLINATION_DEG",
    "ILAT_EVENTS_BEGIN_DEG",
    "ILAT_EVENT_PEAK_DEG",
]

#: Impedance of free space, ohm.
Z0_OHM = math.sqrt(MU0 / EPS0)

#: Earth's gravitational parameter, m^3 s^-2.
_MU_EARTH = 3.986_004_418e14

#: Inclination of each orbit class, degrees.  O1 and O2 are stated in ``docs/band-edge.md``; O3 is not set in code.
ORBIT_CLASS_INCLINATION_DEG = {"O1": 80.0, "O2": 30.0}

#: The invariant latitude below which Fig. 10 of Parrot 2022 shows no events, degrees (read from the figure).
ILAT_EVENTS_BEGIN_DEG = 55.0
#: The invariant latitude of the histogram peak, degrees (Fig. 10, "around 65").  It is the coverage limit too.
ILAT_EVENT_PEAK_DEG = 65.0

#: Statistics of Parrot 2022 used here.  ``source`` says where each one is; ``read`` marks a number taken off a
#: figure by eye rather than quoted.
PARROT_2022: dict[str, Any] = {
    "reference": "Parrot, Nemec and Santolik (2022), JGR Space Physics 127, e2022JA030495, doi 10.1029/2022JA030495",
    "events_total": 2526,            # Sect. 2, p. 4
    "events_north": 1437,
    "events_south": 1089,
    "half_orbits_used": 57761,       # Sect. 2: 57,761 quick-looks of 69,142 possible
    "crossings_total": 115522,       # Sect. 2: 115,522 opportunities (north and south)
    "event_minutes": (1.0, 4.0),     # Sect. 3, p. 4 ("between 1 and 4 min"); events cut by the data window
    "psd_uv2_m2_hz": (0.03, 25.0),   # Sect. 3, p. 7, "power spectrum intensity of the events"
    "frequency_resolution_khz": 3.25,
    "geomagnetic_latitude_limit_deg": 65.0,   # Sect. 3, p. 5 (data acquisition between -65 and +65)
    "altitude_km": 660.0,
    # Fig. 11: the monthly share of half-orbits with an event, in per cent.  The 3.7 is in the text (Sect. 4, p. 9);
    # the others are read from the figure, to about +/- 0.2.
    "monthly_percent_north": (1.8, 3.7),
    "monthly_percent_south": (0.7, 2.8),
    # Fig. 9: about four in five events are at 18 to 03 MLT.  Read from the figure, +/- 10 %.
    "night_share_of_events": 0.80,
    # Fig. 12: the 252 isolated events, the frequency of maximum intensity, bin centres (kHz) and counts, read from
    # the figure.  The counts sum to 251 against the 252 stated.
    "peak_hist_khz": (40, 80, 120, 160, 200, 240, 280, 320, 360, 400, 440, 480, 520, 560, 600, 640, 680, 720, 760, 800,
                      840, 880, 920, 960),
    "peak_hist_counts": (10, 8, 10, 13, 21, 15, 23, 16, 25, 13, 19, 20, 20, 12, 10, 11, 2, 1, 0, 1, 0, 0, 0, 1),
    "peak_hist_bin_khz": 40.0,
    "peak_hist_events": 252,
}


# -- conversions -------------------------------------------------------------------------------------------------


def field_psd_to_brightness_k(psd_v2_m2_hz, f_mhz, *, components: int = 1):
    """Brightness temperature of a free-space isotropic sky that gives this field PSD, K.

    ``psd_v2_m2_hz`` is the power spectral density in V^2 m^-2 Hz^-1 of ``components`` Cartesian components
    (1 for one axis, 3 for the total).  See the module docstring for what this does and does not mean.
    """
    lam = C_LIGHT / (np.asarray(f_mhz, dtype=float) * 1.0e6)
    return (3.0 / components) * lam**2 * np.asarray(psd_v2_m2_hz, dtype=float) / (8.0 * math.pi * K_BOLTZ * Z0_OHM)


def brightness_to_field_psd(t_k, f_mhz, *, components: int = 1):
    """Field PSD of one axis (or the total for ``components=3``) of an isotropic sky of temperature ``t_k``, V^2 m^-2 Hz^-1."""
    lam = C_LIGHT / (np.asarray(f_mhz, dtype=float) * 1.0e6)
    return (components / 3.0) * 8.0 * math.pi * K_BOLTZ * Z0_OHM * np.asarray(t_k, dtype=float) / lam**2


# -- geometry ----------------------------------------------------------------------------------------------------


def invariant_latitude_deg(geomagnetic_lat_deg: float, alt_km: float) -> float:
    """Invariant latitude of a point at ``alt_km`` and centred-dipole latitude ``geomagnetic_lat_deg``, degrees.

    ``cos(Lambda) = cos(lambda) sqrt(R / (R + h))`` on a dipole field line ``r = L R cos^2(lambda)``.  Parrot 2022
    used IGRF plus Tsyganenko 89; this is the centred dipole.
    """
    c = math.cos(math.radians(geomagnetic_lat_deg)) * math.sqrt(R_EARTH_M / (R_EARTH_M + alt_km * 1.0e3))
    return math.degrees(math.acos(min(1.0, max(0.0, c))))


def geomagnetic_latitude_for_invariant_deg(ilat_deg: float, alt_km: float) -> float:
    """Inverse of :func:`invariant_latitude_deg`: the dipole latitude at ``alt_km`` that lies on ``ilat_deg``, degrees."""
    c = math.cos(math.radians(ilat_deg)) / math.sqrt(R_EARTH_M / (R_EARTH_M + alt_km * 1.0e3))
    return math.degrees(math.acos(min(1.0, c)))


def orbit_period_min(alt_km: float) -> float:
    """Period of a circular orbit, minutes."""
    a = R_EARTH_M + alt_km * 1.0e3
    return 2.0 * math.pi * math.sqrt(a**3 / _MU_EARTH) / 60.0


def time_fraction_above_invariant_latitude(inclination_deg: float, alt_km: float, ilat_deg: float) -> float:
    """Share of a circular orbit's time spent at |invariant latitude| >= ``ilat_deg`` (centred dipole, no pole offset).

    ``sin(lambda) = sin(i) sin(u)`` for argument of latitude ``u``; the time above ``lambda_0`` is
    ``1 - (2/pi) asin(sin lambda_0 / sin i)``.
    """
    lam0 = math.radians(geomagnetic_latitude_for_invariant_deg(ilat_deg, alt_km))
    sin_i = math.sin(math.radians(min(inclination_deg, 180.0 - inclination_deg)))
    s = math.sin(lam0) / sin_i
    if s >= 1.0:
        return 0.0
    return 1.0 - (2.0 / math.pi) * math.asin(s)


def apex_invariant_latitude_deg(inclination_deg: float, alt_km: float) -> float:
    """Highest invariant latitude a circular orbit reaches, degrees (centred dipole, no pole offset)."""
    return invariant_latitude_deg(min(inclination_deg, 180.0 - inclination_deg), alt_km)


def crossings_per_orbit(inclination_deg: float, alt_km: float) -> int:
    """Auroral-zone crossings per orbit: 4 for an orbit over the peak latitude, 2 if it only reaches the zone, else 0.

    A near-polar orbit crosses each oval twice, once on each side of the pole (Parrot 2022 counts the same: each
    half-orbit gives one north and one south crossing).
    """
    apex = apex_invariant_latitude_deg(inclination_deg, alt_km)
    if apex >= ILAT_EVENT_PEAK_DEG + 2.0:
        return 4
    if apex >= ILAT_EVENTS_BEGIN_DEG:
        return 2
    return 0


# -- the statistics ----------------------------------------------------------------------------------------------


def peak_frequency_share(f_lo_mhz: float, f_hi_mhz: float) -> float:
    """Share of the 252 isolated events whose frequency of maximum intensity lies in ``[f_lo, f_hi]`` MHz.

    From Fig. 12 of Parrot 2022 with the counts uniform within a 40 kHz bin.  This is a *lower bound* on the share
    of events that reach into the band, because an event peaking outside it can still extend into it.
    """
    s = PARROT_2022
    w = float(s["peak_hist_bin_khz"])
    total = float(sum(s["peak_hist_counts"]))
    lo, hi = f_lo_mhz * 1.0e3, f_hi_mhz * 1.0e3
    acc = 0.0
    for c, n in zip(s["peak_hist_khz"], s["peak_hist_counts"], strict=True):
        a, b = c - 0.5 * w, c + 0.5 * w
        overlap = max(0.0, min(b, hi) - max(a, lo))
        acc += n * overlap / w
    return acc / total


def event_rate_per_crossing(hemisphere: str = "both", *, local_time: str = "all") -> float:
    """Share of auroral-zone crossings with an AKR-like event, a lower bound.

    ``hemisphere``: ``"both"`` (2.19 %), ``"north"`` (2.49 %) or ``"south"`` (1.89 %); each is events over half-orbits.
    ``local_time``: ``"all"`` (DEMETER crossed the ovals on both its night and its day half-orbits), ``"night"`` or
    ``"day"``.  Half of the crossings are on each side and ``night_share_of_events`` of the events are at night
    (read from Fig. 9), so a night crossing carries ``2 * share * rate``.
    """
    s = PARROT_2022
    n = float(s["half_orbits_used"])
    base = {"both": s["events_total"] / (2.0 * n), "north": s["events_north"] / n, "south": s["events_south"] / n}
    if hemisphere not in base:
        raise ValueError(f"hemisphere must be one of {sorted(base)}")
    r = base[hemisphere]
    if local_time == "all":
        return r
    share = float(s["night_share_of_events"])
    if local_time == "night":
        return min(1.0, 2.0 * share * r)
    if local_time == "day":
        return min(1.0, 2.0 * (1.0 - share) * r)
    raise ValueError("local_time must be 'all', 'night' or 'day'")


def event_excess_range_db(f_mhz: float, floor_k: float) -> tuple[float, float]:
    """Weakest and strongest AKR-like event against the quiet floor, dB, one axis against one axis.

    The PSD limits are those of Parrot 2022 (0.03 and 25 uV^2 m^-2 Hz^-1), taken to hold at ``f_mhz``.
    """
    lo, hi = PARROT_2022["psd_uv2_m2_hz"]
    floor = float(brightness_to_field_psd(floor_k, f_mhz))
    return 10.0 * math.log10(lo * 1.0e-12 / floor), 10.0 * math.log10(hi * 1.0e-12 / floor)


def event_exceedance_fraction(x_db: float, f_mhz: float, floor_k: float, *, distribution: str = "log_uniform") -> float:
    """Share of AKR-like events whose PSD exceeds the quiet floor by at least ``x_db``.

    Parrot 2022 gives the range of the PSD but not its distribution.  ``"log_uniform"`` spreads it evenly in decibels
    (an assumption); ``"weakest"`` puts every event at the bottom of the range, which is the largest share for a
    given threshold; ``"strongest"`` puts every event at the top.  The two bounds do not rest on an assumption.
    """
    lo_db, hi_db = event_excess_range_db(f_mhz, floor_k)
    if distribution == "weakest":
        return 1.0 if x_db <= lo_db else 0.0
    if distribution == "strongest":
        return 1.0 if x_db <= hi_db else 0.0
    if distribution != "log_uniform":
        raise ValueError("distribution must be 'log_uniform', 'weakest' or 'strongest'")
    if x_db <= lo_db:
        return 1.0
    if x_db >= hi_db:
        return 0.0
    return (hi_db - x_db) / (hi_db - lo_db)


def orbit_availability(
    inclination_deg: float,
    alt_km: float,
    f_lo_mhz: float,
    f_hi_mhz: float,
    x_db: float,
    floor_k: float,
    *,
    hemisphere: str = "both",
) -> dict[str, Any]:
    """Share of an orbit's soundings in which an AKR-like event exceeds the floor by ``x_db`` in the band, lower bound.

    The product, per crossing, of the event rate, the share of events peaking in the band and the share of those
    that exceed ``x_db`` (the bounds of :func:`event_exceedance_fraction`); then times the crossings per orbit and
    the event length, over the orbit period.  Every factor is a lower bound or an assumption stated above; the result
    is a lower bound on the soundings lost and never an upper one.
    """
    p_event = event_rate_per_crossing(hemisphere)
    p_band = peak_frequency_share(f_lo_mhz, f_hi_mhz)
    f_mid = 0.5 * (f_lo_mhz + f_hi_mhz)
    h = {d: event_exceedance_fraction(x_db, f_mid, floor_k, distribution=d)
         for d in ("weakest", "log_uniform", "strongest")}
    n_cross = crossings_per_orbit(inclination_deg, alt_km)
    t_orbit = orbit_period_min(alt_km)
    t_lo, t_hi = PARROT_2022["event_minutes"]
    per_crossing = {d: p_event * p_band * h[d] for d in h}
    out: dict[str, Any] = {
        "inclination_deg": inclination_deg,
        "altitude_km": alt_km,
        "band_mhz": (f_lo_mhz, f_hi_mhz),
        "threshold_db_above_floor": x_db,
        "crossings_per_orbit": n_cross,
        "orbit_period_min": t_orbit,
        "event_rate_per_crossing": p_event,
        "peak_in_band_share": p_band,
        "exceedance_share": h,
        "per_crossing_probability": per_crossing,
        "apex_invariant_latitude_deg": apex_invariant_latitude_deg(inclination_deg, alt_km),
    }
    # Share of orbit time lost: crossings * probability * event minutes / period.
    out["orbit_time_loss"] = {
        d: (n_cross * v * t_lo / t_orbit, n_cross * v * t_hi / t_orbit) for d, v in per_crossing.items()
    }
    return out
