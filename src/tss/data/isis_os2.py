"""Layer: data
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01

Reader for the ISIS-1 and ISIS-2 standard-resolution ionogram files (``*.os2bin``) of the NASA SPDF.

The files are the GSFC digitisation of the ISIS-2 topside ionograms (R. F. Benson and colleagues; the
archive's ``00readme.txt`` names the format only in outline).  The layout below was established from the
files themselves and is checked against the TOPIST file made from each one (latitude, longitude, height,
gyro-frequency and time agree; the number of scan lines and the frequency of every scan line are the
indices TOPIST's item 10 lists).  It is a reading, not a specification; a file that does not fit it raises.

LAYOUT
------
A sequence of Fortran-style unformatted records, little-endian: a 4-byte length, the body, the same length
again.  In order:

1. the header, 160 bytes: the ten words of a leading block, then two-digit year, day of year, hour and minute
   (int32, words 10 to 13), the seconds (float64 at byte 56), local mean time hour and minute (int32 at
   byte 64), latitude, longitude and height in kilometres (float32 at 72), the gyro-frequency in MHz
   (float32 at 100), the dip, the solar zenith angle in degrees and a sunlit flag (int32 at 108), and the
   number of the first swept scan line (int32 at 156), counted from 1 as TOPIST counts its frequency indices;
2. 22 records of two float64 each (frequency markers: a frequency in MHz and a range in kilometres, which
   are the fixed-frequency calibration lines of the ionogram and are kept as they come);
3. two int32, the number of scan lines ``c`` and of range bins ``r``;
4. ``r`` float64, the delay of each range bin in milliseconds, and ``r`` float64, its apparent range in
   kilometres (15 km cells from 0 for the standard resolution; the range is ``c0 t / 2``);
5. ``c`` records of a float64 scan-line time, a float64 frequency in MHz and ``r`` unsigned bytes of
   amplitude.

ISIS-1 files differ in the header only: it is 152 bytes, the leading block is nine words, so the fields from the year to
the sunlit flag are 4 bytes earlier, and the first swept scan line is at byte 148.  That reading was checked against the
SPDF ASCII header files (time, latitude, longitude and height) and against the frequencies of the scan lines; there is
no TOPIST product for ISIS-1 to check it against.

The swept part of the ionogram starts at the scan line named in the header (number 150 in the files seen,
which is row 149 of the array: the scan lines before it are the fixed-frequency lines); the frequency steps
there are geometric.  TOPIST's frequency index ``k`` is scan line ``k``, row ``k - 1`` of the array.  The amplitude is an 8-bit count
of an unknown (film-digitised) transfer curve; what is done with it is the user's to say.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

__all__ = ["Os2Ionogram", "encode_os2", "read_os2"]

HEADER_BYTES = 160
HEADER_BYTES_ISIS1 = 152
EARTH_RADIUS_KM = 6371.0
N_MARKERS = 22


@dataclass(frozen=True)
class Os2Ionogram:
    """One ionogram: a (scan line, range bin) image of 8-bit amplitudes with its axes and its header."""

    year: int
    doy: int
    hour: int
    minute: int
    second: float
    lmt_hour: int
    lmt_minute: int
    lat_deg: float
    lon_deg: float
    alt_km: float
    gyro_mhz: float
    dip_deg: int
    zenith_deg: int
    sunlit: int
    first_swept: int
    delay_ms: np.ndarray
    range_km: np.ndarray
    scan_time: np.ndarray
    freq_mhz: np.ndarray
    amplitude: np.ndarray
    markers: np.ndarray = field(default_factory=lambda: np.empty((0, 2)))
    satellite: int = 2

    @property
    def swept(self) -> slice:
        """The rows of the swept part (``first_swept`` counts from 1)."""
        return slice(self.first_swept - 1, None)

    def dipole_field(self, alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """The field a satellite can form from its own header: the gyro-frequency at its height scaled by the cubic
        dipole law, and the angle from the vertical constant at 90 degrees less the dip's magnitude."""
        alt = np.asarray(alt_m, dtype=float) / 1e3
        ratio = (EARTH_RADIUS_KM + self.alt_km) / (EARTH_RADIUS_KM + alt)
        return self.gyro_mhz * 1e6 * ratio**3, np.full(alt.shape, np.radians(90.0 - abs(self.dip_deg)))

    def full_year(self) -> int:
        """The four-digit year of the file (ISIS-1 from 1969, ISIS-2 from 1971)."""
        return 1900 + self.year if self.year >= 50 else 2000 + self.year


def _records(data: bytes):
    pos = 0
    n = len(data)
    while pos < n:
        if pos + 4 > n:
            raise ValueError("truncated record header")
        (size,) = struct.unpack_from("<i", data, pos)
        if size < 0 or pos + 8 + size > n:
            raise ValueError(f"record of {size} bytes runs past the end of the file")
        (tail,) = struct.unpack_from("<i", data, pos + 4 + size)
        if tail != size:
            raise ValueError(f"record length {size} is not repeated at its end ({tail})")
        yield data[pos + 4: pos + 4 + size]
        pos += 8 + size


def read_os2(path: str | Path) -> Os2Ionogram:
    """Read one ``.os2bin`` file."""
    return parse_os2(Path(path).read_bytes())


def parse_os2(data: bytes) -> Os2Ionogram:
    rec = _records(data)
    try:
        head = next(rec)
        if len(head) not in (HEADER_BYTES, HEADER_BYTES_ISIS1):
            raise ValueError(f"header of {len(head)} bytes, expected {HEADER_BYTES} (ISIS-2) or {HEADER_BYTES_ISIS1} (ISIS-1)")
        markers = np.array([struct.unpack("<2d", _expect(next(rec), 16)) for _ in range(N_MARKERS)])
        c, r = struct.unpack("<2i", _expect(next(rec), 8))
        delay = np.frombuffer(_expect(next(rec), 8 * r), "<f8").copy()
        rng = np.frombuffer(_expect(next(rec), 8 * r), "<f8").copy()
        t = np.empty(c)
        f = np.empty(c)
        amp = np.empty((c, r), dtype=np.uint8)
        for i in range(c):
            body = _expect(next(rec), 16 + r)
            t[i], f[i] = struct.unpack_from("<2d", body, 0)
            amp[i] = np.frombuffer(body, "u1", count=r, offset=16)
        if next(rec, None) is not None:
            raise ValueError("records after the last scan line")
    except StopIteration as exc:
        raise ValueError("file ends before the last scan line") from exc
    satellite, shift, first_at = (2, 0, 156) if len(head) == HEADER_BYTES else (1, -4, 148)
    yr, doy, hh, mm = struct.unpack_from("<4i", head, 40 + shift)
    (sec,) = struct.unpack_from("<d", head, 56 + shift)
    lh, lm = struct.unpack_from("<2i", head, 64 + shift)
    lat, lon, alt = struct.unpack_from("<3f", head, 72 + shift)
    (gyro,) = struct.unpack_from("<f", head, 100 + shift)
    dip, sza, sun = struct.unpack_from("<3i", head, 108 + shift)
    (first,) = struct.unpack_from("<i", head, first_at)
    return Os2Ionogram(year=yr, doy=doy, hour=hh, minute=mm, second=sec, lmt_hour=lh, lmt_minute=lm, lat_deg=lat,
                       lon_deg=lon, alt_km=alt, gyro_mhz=gyro, dip_deg=dip, zenith_deg=sza, sunlit=sun,
                       first_swept=first, delay_ms=delay, range_km=rng, scan_time=t, freq_mhz=f, amplitude=amp,
                       markers=markers, satellite=satellite)


def _expect(body: bytes, size: int) -> bytes:
    if len(body) != size:
        raise ValueError(f"record of {len(body)} bytes, expected {size}")
    return body


def _frame(body: bytes) -> bytes:
    n = struct.pack("<i", len(body))
    return n + body + n


def encode_os2(ion: Os2Ionogram) -> bytes:
    """The bytes of a file for ``ion``: the inverse of :func:`parse_os2` (for tests and for synthetic ionograms)."""
    shift, first_at = (0, 156) if ion.satellite == 2 else (-4, 148)
    head = bytearray(HEADER_BYTES if ion.satellite == 2 else HEADER_BYTES_ISIS1)
    struct.pack_into("<4i", head, 40 + shift, ion.year, ion.doy, ion.hour, ion.minute)
    struct.pack_into("<d", head, 56 + shift, ion.second)
    struct.pack_into("<2i", head, 64 + shift, ion.lmt_hour, ion.lmt_minute)
    struct.pack_into("<3f", head, 72 + shift, ion.lat_deg, ion.lon_deg, ion.alt_km)
    struct.pack_into("<f", head, 100 + shift, ion.gyro_mhz)
    struct.pack_into("<3i", head, 108 + shift, ion.dip_deg, ion.zenith_deg, ion.sunlit)
    struct.pack_into("<i", head, first_at, ion.first_swept)
    c, r = ion.amplitude.shape
    out = [_frame(bytes(head))]
    mk = ion.markers if ion.markers.shape == (N_MARKERS, 2) else np.zeros((N_MARKERS, 2))
    out += [_frame(struct.pack("<2d", *row)) for row in mk]
    out.append(_frame(struct.pack("<2i", c, r)))
    out.append(_frame(np.asarray(ion.delay_ms, "<f8").tobytes()))
    out.append(_frame(np.asarray(ion.range_km, "<f8").tobytes()))
    for i in range(c):
        out.append(_frame(struct.pack("<2d", ion.scan_time[i], ion.freq_mhz[i]) + np.asarray(ion.amplitude[i], "u1").tobytes()))
    return b"".join(out)
