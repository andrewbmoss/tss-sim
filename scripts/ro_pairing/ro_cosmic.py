"""Read CDAAC ionPrf daily tarballs and keep the profiles near a set of radar sites.

Nothing here looks at a radar profile.  A profile is kept when its retrieved F2 peak
(edmaxlat, edmaxlon) is within ``keep_km`` of any site, a generous margin around the
widest pairing window of the protocol (1000 km).
"""
from __future__ import annotations

import io
import tarfile
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import numpy as np

R_EARTH_KM = 6371.0


def great_circle_km(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dl = np.radians(lon2 - lon1)
    a = np.sin((p2 - p1) / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * R_EARTH_KM * np.arcsin(np.sqrt(a))


@dataclass
class ROProfile:
    mission: str
    file: str
    time: datetime              # time of the F2 peak (edmaxtime), UTC
    edmax_lat: float
    edmax_lon: float            # degrees east, -180..180
    hmf2_km: float              # CDAAC's own value (edmaxalt)
    nmf2_m3: float              # CDAAC's own value (edmax, m^-3)
    azimuth_deg: float          # occultation plane azimuth at the peak
    alt_km: np.ndarray
    ne_m3: np.ndarray
    lat: np.ndarray
    lon: np.ndarray
    attrs: dict = field(default_factory=dict)


def _leap_s(t: datetime) -> int:
    """GPS minus UTC, seconds, at time t (GPS time labels are used for the COSMIC attributes)."""
    for y, m, leap in ((2017, 1, 18), (2015, 7, 17), (2012, 7, 16), (2009, 1, 15)):
        if (t.year, t.month) >= (y, m):
            return leap
    return 14


def _time_from_attrs(a: dict) -> datetime:
    """Time of the F2 peak: the CDAAC year..second attributes equal edmaxtime, in GPS time."""
    t = datetime(int(a["year"]), int(a["month"]), int(a["day"]), int(a["hour"]),
                 int(a["minute"]), tzinfo=timezone.utc) + timedelta(seconds=float(a["second"]))
    return t - timedelta(seconds=_leap_s(t))


def read_profile(fn_or_bytes, name: str, mission: str):
    import netCDF4

    ds = netCDF4.Dataset(name, memory=fn_or_bytes) if isinstance(fn_or_bytes, (bytes, bytearray)) else netCDF4.Dataset(fn_or_bytes)
    try:
        a = {k: ds.getncattr(k) for k in ds.ncattrs()}
        alt = np.array(ds["MSL_alt"][:], dtype=float)
        ne = np.array(ds["ELEC_dens"][:], dtype=float) * 1e6  # CDAAC gives cm^-3
        lat = np.array(ds["GEO_lat"][:], dtype=float)
        lon = np.array(ds["GEO_lon"][:], dtype=float)
        azi = np.array(ds["OCC_azi"][:], dtype=float) if "OCC_azi" in ds.variables else np.full(alt.shape, np.nan)
    finally:
        ds.close()
    return a, alt, ne, lat, lon, azi


def _lon180(x):
    return (x + 180.0) % 360.0 - 180.0


def extract_day(tar_path: Path, mission: str, sites: dict[str, tuple[float, float]],
                keep_km: float = 1500.0) -> list[ROProfile]:
    """Profiles in one daily tarball whose retrieved peak is within keep_km of a site."""
    out: list[ROProfile] = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf:
            if not member.isfile():
                continue
            raw = tf.extractfile(member).read()
            try:
                a, alt, ne, lat, lon, azi = read_profile(raw, member.name, mission)
            except Exception:
                continue
            try:
                elat, elon = float(a["edmaxlat"]), _lon180(float(a["edmaxlon"]))
            except KeyError:
                continue
            if not (np.isfinite(elat) and np.isfinite(elon)) or elat < -900:
                # no retrieved peak: keep the location of the tangent point of the
                # highest valid density instead, so that the no-peak count is honest
                k = int(np.nanargmax(ne)) if np.isfinite(ne).any() else 0
                elat, elon = float(lat[k]), _lon180(float(lon[k]))
            d = min(great_circle_km(elat, elon, s[0], _lon180(s[1])) for s in sites.values())
            if d > keep_km:
                continue
            k = int(np.nanargmin(np.abs(alt - float(a.get("edmaxalt", np.nan))))) if np.isfinite(float(a.get("edmaxalt", np.nan))) else 0
            out.append(ROProfile(
                mission=mission, file=member.name, time=_time_from_attrs(a),
                edmax_lat=elat, edmax_lon=elon,
                hmf2_km=float(a.get("edmaxalt", np.nan)), nmf2_m3=float(a.get("edmax", np.nan)) * 1e6,
                azimuth_deg=float(azi[k]) if np.isfinite(azi[k]) else float("nan"),
                alt_km=alt, ne_m3=ne, lat=lat, lon=lon,
                attrs={x: a[x] for x in ("occulting_sat_id", "botalt", "topalt", "edorb", "edorbalt", "smear", "topfit",
                                           "critfreq", "tec0", "icalib", "inverter") if x in a},
            ))
    return out
