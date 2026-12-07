"""Layer: data
WP: WP6
Claims: C2
Status: implemented
Requirements: SCI-01, SCI-05

NASA SPDF ISIS-2 TOPIST electron density profiles, and their ionograms.

TOPIST (B. W. Reinisch and colleagues, University of Massachusetts Lowell) scales
a digitised topside ionogram, inverts the scaled ordinary trace to a profile of
true height against plasma frequency, and writes one ASCII file per ionogram.  The
SPDF holds them under ``topside_sounder/topist_ne_profile_ascii/<STN_lat_lon>/isis2/
<year>/<month>/`` with names such as ``1976081T205850_ott_isis2_topist_avg_bin.asc``,
and the matching standard-resolution ionogram under ``topside_sounder/ionogram_os2bin/``.
This module reads the profile files and builds the URLs; the OS2 ionogram reader is in
:mod:`tss.data.isis_os2`.

What a TOPIST file is, for the scaled-F2 test.  The profile is the function
``R = Rm + sqrt(g) sum_i A_i T_i*(g)`` of the plasma frequency (``g = ln(fN/fm) /
ln(fs/fm)``, ``T_i*(g) = T_i(2g - 1)`` the shifted Chebyshev polynomials), with ``fm`` the
scaled foF2.  (The readme prints the square root over the whole product; the printed
heights follow the form given here, to 2 m.)
At ``fN = fm`` it gives ``R = Rm``, so TOPIST's scaled hmF2 is the satellite height
less ``Rm``: it is the peak of the fitted function, scaled from the cusp as the
trace reaches it, and not a measurement of the peak.  Both TOPIST and an L4 inversion
of the same scaled trace are inversions of a scaled trace, so a difference between
them is a difference of inversion and of peak model, not of truth.

Format and rights.  The columns are fixed-width (F8.3) for the tables, so numbers
run together where a height has four digits; the parser cuts them by width.  The
data are a US Government work in the public domain; SPDF, the TOPIST group and the
GSFC digitisation (R. F. Benson) are to be acknowledged.  Nothing here downloads
anything except :func:`fetch_topist` and :func:`fetch_ionogram`, which go through
:func:`tss.data.cache.download` (serial requests, a minimum interval, no retry on a
4xx, a generic User-Agent).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from tss.data import cache
from tss.data.base import FetchError, register_source

__all__ = [
    "BASE_URL",
    "EARTH_RADIUS_KM",
    "TopistRecord",
    "fetch_ionogram",
    "fetch_topist",
    "os2_name",
    "os2_names",
    "parse_topist",
    "fetch_sample",
    "read_topist",
    "stem",
]

BASE_URL = "https://spdf.gsfc.nasa.gov/pub/data/isis/topside_sounder/"
TOPIST_URL = BASE_URL + "topist_ne_profile_ascii/"
IONOGRAM_URL = BASE_URL + "ionogram_os2bin/"
SOURCE = "spdf_topist"

#: The radius under TOPIST's dipole law, km.  The cubic law is insensitive to it.
EARTH_RADIUS_KM = 6371.0

#: Conclusion codes that are errors (no profile) and warnings TOPIST itself marks as doubtful.
WARNING_CODES = (73, 76)


def stem(name: str) -> str:
    """``1976081T205850_ott`` from a TOPIST file name: the ionogram's time and readout station."""
    m = re.match(r"(\d{7}T\d{6})_([A-Za-z]+)_", name)
    if m is None:
        raise ValueError(f"not a TOPIST file name: {name!r}")
    return f"{m.group(1)}_{m.group(2).lower()}"


def os2_name(topist_name: str) -> str:
    """The standard-resolution ionogram that a TOPIST file was made from."""
    time, stn = stem(topist_name).split("_")
    return f"{time}_{stn.upper()}_isis2_tops_avg.os2bin"


def os2_names(topist_name: str) -> tuple[str, str]:
    """The ionogram's name with the station in capitals (most of the archive) and in lower case (a few files)."""
    up = os2_name(topist_name)
    time, stn = stem(topist_name).split("_")
    return up, f"{time}_{stn.lower()}_isis2_tops_avg.os2bin"


@dataclass(frozen=True)
class TopistRecord:
    """One TOPIST output file, items (01) to (16) of its readme."""

    name: str
    satellite: str
    sat_alt_km: float
    gyro_mhz: float
    dip_deg: float
    year: int
    doy: int
    month: int
    day: int
    hour: int
    minute: int
    second: int
    lmt_hour: int
    lmt_minute: int
    lat_deg: float
    lon_deg: float
    gm_lat_deg: float
    l_shell: float
    sunspot: float
    zenith_deg: float
    tool: str
    status_code: int
    conclusion_code: int
    conclusion: str
    fof2_mhz: float
    hmf2_km: float
    fof2_model_mhz: float
    hmf2_model_km: float
    cutoffs_mhz: tuple[float, ...]
    harmonics_mhz: tuple[float, ...]
    index_first: int
    index_last: int
    freq_mhz: np.ndarray
    th_first: int
    th_last: int
    th_km: np.ndarray
    fs_mhz: float
    fm_mhz: float
    rm_km: float
    coefficients_km: np.ndarray
    quality: int
    quality_range_mhz: tuple[float, float]
    o_first: int
    o_last: int
    o_spread_km: float
    o_range_km: np.ndarray
    x_first: int
    x_last: int
    x_spread_km: float
    x_range_km: np.ndarray
    ground_returns: bool
    extra: dict[str, Any] = field(default_factory=dict)

    # -- derived ----------------------------------------------------------------------

    @property
    def ok(self) -> bool:
        """A successful inversion with no peak warning and a scaled peak."""
        return (self.conclusion_code == 0 and self.fof2_mhz > 0.0 and self.hmf2_km > 0.0)

    @property
    def f_n_mhz(self) -> float:
        """The O-trace cutoff at the satellite, FNS: the plasma frequency where the profile starts."""
        return float(self.cutoffs_mhz[1])

    def _freqs(self, first: int, n: int) -> np.ndarray:
        i0 = first - self.index_first
        return self.freq_mhz[i0:i0 + n]

    @property
    def true_height_mhz_km(self) -> tuple[np.ndarray, np.ndarray]:
        """TOPIST's profile, item (11): plasma frequency (MHz) and true height (km)."""
        n = self.th_km.size
        return self._freqs(self.th_first, n), self.th_km

    @property
    def o_trace_mhz_km(self) -> tuple[np.ndarray, np.ndarray]:
        """The scaled O trace: frequency (MHz) and virtual range (km), the zero entries dropped."""
        f = self._freqs(self.o_first, self.o_range_km.size)
        keep = self.o_range_km > 0.0
        return f[keep], self.o_range_km[keep]

    @property
    def x_trace_mhz_km(self) -> tuple[np.ndarray, np.ndarray]:
        f = self._freqs(self.x_first, self.x_range_km.size)
        keep = self.x_range_km > 0.0
        return f[keep], self.x_range_km[keep]

    def profile_height_km(self, f_mhz: float | np.ndarray) -> np.ndarray:
        """Height (km) of the profile function at plasma frequency ``f_mhz``: the satellite height less R."""
        f = np.asarray(f_mhz, dtype=float)
        g = np.log(f / self.fm_mhz) / np.log(self.fs_mhz / self.fm_mhz)
        x = np.clip(2.0 * g - 1.0, -1.0, 1.0)
        total = np.zeros_like(g)
        for i, a in enumerate(self.coefficients_km):
            total = total + a * np.cos(i * np.arccos(x))
        r = self.rm_km + np.sqrt(np.maximum(g, 0.0)) * total
        return self.sat_alt_km - r

    def dipole_field(self, alt_m: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """TOPIST's field: gyrofrequency (Hz) by the cubic law from the satellite value, and a constant angle.

        The angle is between the field and the vertical, 90 degrees less the dip's magnitude.  This is the
        ``field`` callable of :class:`tss.l4_retrieval.lamination.LaminationRetrieval`, so that an inversion
        of TOPIST's trace uses the field TOPIST used.
        """
        alt = np.asarray(alt_m, dtype=float) / 1e3
        ratio = (EARTH_RADIUS_KM + self.sat_alt_km) / (EARTH_RADIUS_KM + alt)
        f_h = self.gyro_mhz * 1e6 * ratio**3
        theta = np.full(alt.shape, np.radians(90.0 - abs(self.dip_deg)))
        return f_h, theta


# -- parsing -----------------------------------------------------------------------------


def _items(text: str) -> dict[int, list[str]]:
    items: dict[int, list[str]] = {}
    cur: list[str] | None = None
    for line in text.splitlines():
        m = re.match(r"\*\((\d\d)\)(.*)", line)
        if m:
            cur = items.setdefault(int(m.group(1)), [])
            cur.append(m.group(2))
        elif cur is not None:
            cur.append(line)
    return items


def _floats(lines: list[str]) -> list[float]:
    return [float(t) for ln in lines for t in ln.split()]


def _width8(lines: list[str], count: int) -> np.ndarray:
    """Fixed-width F8.3 values, ten to a line, cut by width because four-digit values touch."""
    out: list[float] = []
    for ln in lines:
        ln = ln.rstrip("\r\n")
        for k in range(0, len(ln), 8):
            chunk = ln[k:k + 8]
            if chunk.strip():
                out.append(float(chunk))
    return np.asarray(out[:count], dtype=float)


def parse_topist(text: str) -> TopistRecord:
    """Parse the text of a TOPIST file.  A file with no inversion (an error code) parses with empty tables."""
    it = _items(text)
    name = it[1][0].split(":", 1)[1].strip()
    sat = it[2][1].split()
    t = [int(v) for v in it[3][1].split()]
    loc = _floats(it[4][1:2])
    sol = _floats(it[5][1:2])
    stat = it[6][1].split()
    tool = stat[0]
    status_code = int(stat[1])
    concl = it[7][1].split(None, 1)
    code = int(concl[0])
    sc = _floats(it[8][1:2]) if 8 in it else [0.0] * 4
    cut = tuple(_floats(it[9][1:2])) if 9 in it else (0.0,) * 4
    har = tuple(_floats(it[9][2:3])) if 9 in it else (0.0,) * 10

    freq = np.empty(0)
    i_first = i_last = 0
    if 10 in it:
        i_first, i_last = (int(v) for v in it[10][1].split())
        freq = np.asarray(_floats(it[10][2:]), dtype=float)[: i_last - i_first + 1]

    th_first = th_last = 0
    th = np.empty(0)
    if 11 in it:
        th_first, th_last = (int(v) for v in it[11][1].split())
        th = _width8(it[11][2:], th_last - th_first + 1)

    fs = fm = rm = 0.0
    coef = np.empty(0)
    if 12 in it:
        fs, fm, rm = _floats(it[12][1:2])
        coef = np.asarray(_floats(it[12][2:3]), dtype=float)
    qual, qrange = 0, (0.0, 0.0)
    if 13 in it:
        q = it[13][1].split()
        qual, qrange = int(q[0]), (float(q[1]), float(q[2]))

    def trace(n: int) -> tuple[int, int, float, np.ndarray]:
        if n not in it:
            return 0, -1, 0.0, np.empty(0)
        a, b, spread = it[n][1].split()
        a, b = int(a), int(b)
        return a, b, float(spread), _width8(it[n][2:], b - a + 1)

    of, ol, osp, orng = trace(14)
    xf, xl, xsp, xrng = trace(15)
    ground = 16 in it and "NOT" not in it[16][0].upper()
    return TopistRecord(
        name=name, satellite=sat[0], sat_alt_km=float(sat[1]), gyro_mhz=float(sat[2]), dip_deg=float(sat[3]),
        year=t[0], doy=t[1], month=t[2], day=t[3], hour=t[4], minute=t[5], second=t[6],
        lmt_hour=t[7], lmt_minute=t[8], lat_deg=loc[0], lon_deg=loc[1], gm_lat_deg=loc[2], l_shell=loc[4],
        sunspot=sol[0], zenith_deg=sol[1], tool=tool, status_code=status_code, conclusion_code=code,
        conclusion=concl[1].strip() if len(concl) > 1 else "",
        fof2_mhz=sc[0], hmf2_km=sc[1], fof2_model_mhz=sc[2], hmf2_model_km=sc[3],
        cutoffs_mhz=cut, harmonics_mhz=har, index_first=i_first, index_last=i_last, freq_mhz=freq,
        th_first=th_first, th_last=th_last, th_km=th, fs_mhz=fs, fm_mhz=fm, rm_km=rm, coefficients_km=coef,
        quality=qual, quality_range_mhz=qrange, o_first=of, o_last=ol, o_spread_km=osp, o_range_km=orng,
        x_first=xf, x_last=xl, x_spread_km=xsp, x_range_km=xrng, ground_returns=ground,
    )


def read_topist(path: str | Path) -> TopistRecord:
    return parse_topist(Path(path).read_text(encoding="ascii", errors="replace"))


# -- fetching ------------------------------------------------------------------------------


def fetch_topist(station_dir: str, year: int, month: str, name: str, *, force: bool = False) -> Path:
    """One TOPIST file into ``data/external/spdf_topist/files/``, with a sidecar (URL, retrieval date, SHA-256)."""
    url = f"{TOPIST_URL}{station_dir}/isis2/{year}/{month}/{name}"
    dest = cache.source_dir(SOURCE) / "files" / name
    return cache.download(url, dest, source=SOURCE, force=force, min_interval_s=2.0)


def fetch_ionogram(station_dir: str, year: int, name: str, *, force: bool = False, subdir: str = "") -> Path:
    """One ISIS-2 standard-resolution ionogram into ``data/external/spdf_topist/os2/``."""
    url = f"{IONOGRAM_URL}{station_dir}/isis2/{year}/{subdir}{name}"
    dest = cache.source_dir(SOURCE) / "os2" / name
    return cache.download(url, dest, source=SOURCE, force=force, min_interval_s=2.0)


@register_source(
    name="spdf_topist",
    description="ISIS-2 TOPIST scaled electron density profiles and their OS2 ionograms (UMass Lowell, via NASA SPDF)",
    url=TOPIST_URL,
    licence="Public domain (US Government work); acknowledgement requested",
    citation=(
        "ISIS-2 topside ionograms scaled and inverted by TOPIST (B. W. Reinisch and colleagues, University of "
        "Massachusetts Lowell), from the GSFC digitisation of the ionograms (R. F. Benson); distributed by NASA "
        "Space Physics Data Facility, https://spdf.gsfc.nasa.gov/pub/data/isis/topside_sounder/topist_ne_profile_ascii/"
    ),
    cadence="static archive, closed mission",
    work_packages=("WP6",),
    acknowledgement=(
        "Data provided by the NASA Space Physics Data Facility (SPDF).  The ISIS-2 ionograms were digitised at the "
        "NASA Goddard Space Flight Center and scaled and inverted with TOPIST at the University of Massachusetts Lowell."
    ),
    notes=(
        "ISIS-2 only.  The scaled-F2 test uses about 160 candidate files of about 17 kB (four station-years) and the "
        "OS2 ionograms (about 0.25 MB each) of the chosen passes.  This fetcher completes the candidates listed in "
        "``candidates.json``; the listings and the choice of candidates are made by ``scripts/fetch_topist_sample.py``."
    ),
)
def fetch_sample(*, force: bool = False, limit: int | None = None) -> list[Path]:
    """The TOPIST candidates of the scaled-F2 test, fetched if missing; ``limit`` caps how many are returned.

    ``candidates.json`` is written by ``scripts/fetch_topist_sample.py candidates``, which also does the first
    fetch; this repeats the downloads that the cache has lost (a downloaded file is not fetched again).
    """
    index = cache.source_dir(SOURCE) / "candidates.json"
    if not index.exists():
        raise FetchError("no candidates.json; run scripts/fetch_topist_sample.py listings, then candidates")
    import json

    out: list[Path] = []
    for station, year, month, name in json.loads(index.read_text(encoding="utf-8"))[: limit or None]:
        out.append(fetch_topist(station, int(year), month, name, force=force))
    return out
