"""Layer: data
WP: WP12
Claims: C1
Status: implemented
Requirements: SCI-20, SCI-28

NASA SPDF ISIS-1 standard-resolution ionograms (``*.os2bin``): listings and fetching, for the noise-band census.

The SPDF holds the GSFC digitisation of the ISIS-1 and ISIS-2 topside ionograms (R. F. Benson and
colleagues) under ``topside_sounder/ionogram_os2bin/<station>/isis1/<year>/``, one file of about 0.2
to 0.33 MB per ionogram with a name such as ``1970003T013708_ott_isis1_tops_avg.os2bin``.  The station
is where the tape was recorded, not where the satellite was.  The reader of the file is
:func:`tss.data.isis_os2.read_os2` (ISIS-1 headers are read there).

This module builds the URLs, reads a directory listing (the name, the time in the name and the size
of every file) and fetches a listing or an ionogram through :func:`tss.data.cache.download`: serial
requests, 3 s apart, no retry on a 4xx, a generic User-Agent that carries no name, address or
affiliation.  A listing of one station-year is 0.1 to 0.7 MB, so a census takes the listings it needs
and no more.  Nothing else downloads anything.

Rights.  The data are a US Government work in the public domain; SPDF and the GSFC digitisation
(R. F. Benson) are to be acknowledged.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from tss.data import cache
from tss.data.base import FetchError, register_source

__all__ = [
    "BASE_URL",
    "MIN_INTERVAL_S",
    "SOURCE",
    "STATIONS",
    "USER_AGENT",
    "Listing",
    "ListingEntry",
    "fetch_ionogram",
    "fetch_listing",
    "fetch_years",
    "file_time",
    "ionogram_url",
    "listing_url",
    "parse_listing",
    "parse_years",
]

SOURCE = "spdf_isis1_os2"
BASE_URL = "https://spdf.gsfc.nasa.gov/pub/data/isis/topside_sounder/ionogram_os2bin/"

#: A generic agent: the project's default string names the institution, which is not wanted here.
USER_AGENT = "research-data-client/1.0"
MIN_INTERVAL_S = 3.0

#: Readout stations of the archive (directory names): name, latitude and east longitude from the directory.
STATIONS = (
    "ACN_08S_346E", "ADL_67S_140E", "AME_23N_073E", "BRZ_04S_015E", "BUR_26S_028E", "CNA_28N_345E",
    "KER_49S_070E", "KRU_05N_307E", "KSH_36N_141E", "KWA_09N_168E", "LAU_45S_170E", "LIM_12S_283E",
    "ODG_14N_359E", "ORR_36S_149E", "OTT_45N_284E", "QUI_01S_281E", "RES_75N_265E", "SNT_33S_298E",
    "SOD_67N_027E", "SOL_52S_302E", "SYO_69S_040E", "TRO_70N_019E", "ULA_65N_212E", "WNK_51N_359E",
)

_NAME = re.compile(r"^(\d{4})(\d{3})T(\d{2})(\d{2})(\d{2})_([A-Za-z]+)_isis(\d)_tops_avg\.os2bin$")
_ROW = re.compile(
    r'<a href="(?P<href>[^"?/][^"]*)">[^<]*</a></td><td[^>]*>(?P<mtime>[^<]*)</td><td[^>]*>(?P<size>[^<]*)</td>'
)
_YEAR = re.compile(r'<a href="(?P<year>\d{4})/">')


@dataclass(frozen=True)
class ListingEntry:
    name: str
    time: datetime
    station_code: str
    size_bytes: int


@dataclass(frozen=True)
class Listing:
    station: str
    year: int
    entries: tuple[ListingEntry, ...]

    def between(self, start: datetime, stop: datetime) -> list[ListingEntry]:
        return [e for e in self.entries if start <= e.time <= stop]


def listing_url(station: str, year: int, spacecraft: int = 1) -> str:
    return f"{BASE_URL}{station}/isis{spacecraft}/{year}/"


def ionogram_url(station: str, year: int, name: str, spacecraft: int = 1) -> str:
    return listing_url(station, year, spacecraft) + name


def file_time(name: str) -> datetime:
    """The UTC time in an ionogram file name (day of year and hour, minute, second)."""
    m = _NAME.match(name)
    if m is None:
        raise ValueError(f"not an ISIS os2bin file name: {name!r}")
    year, doy, hh, mm, ss = (int(m.group(i)) for i in range(1, 6))
    return datetime(year, 1, 1, tzinfo=timezone.utc) + timedelta(days=doy - 1, hours=hh, minutes=mm, seconds=ss)


def _size_bytes(text: str) -> int:
    t = text.strip()
    if not t or t == "-":
        return 0
    unit = {"K": 1024, "M": 1024**2, "G": 1024**3}.get(t[-1])
    return int(round(float(t[:-1]) * unit)) if unit else int(float(t))


def parse_listing(html: str, station: str, year: int) -> Listing:
    """The ionograms of an Apache-style directory listing, in name order."""
    entries = []
    for m in _ROW.finditer(html):
        name = m.group("href")
        nm = _NAME.match(name)
        if nm is None:
            continue
        entries.append(ListingEntry(name, file_time(name), nm.group(6).lower(), _size_bytes(m.group("size"))))
    return Listing(station=station, year=year, entries=tuple(sorted(entries, key=lambda e: e.name)))


def parse_years(html: str) -> list[int]:
    """The years of a ``<station>/isis1/`` listing."""
    return [int(m.group("year")) for m in _YEAR.finditer(html)]


def _get_text(url: str, dest: Path, *, force: bool, timeout: float = 60.0) -> str:
    path = cache.download(url, dest, source=SOURCE, force=force, max_age_days=36500.0,
                          headers={"User-Agent": USER_AGENT}, min_interval_s=MIN_INTERVAL_S, timeout=timeout,
                          max_retries=2)
    return path.read_text(encoding="utf-8", errors="replace")


def fetch_years(station: str, *, force: bool = False) -> list[int]:
    """The years that a station has ISIS-1 ionograms for (a listing of about 2 kB)."""
    dest = cache.source_dir(SOURCE) / "listings" / f"{station}_isis1_years.html"
    return parse_years(_get_text(f"{BASE_URL}{station}/isis1/", dest, force=force))


def fetch_listing(station: str, year: int, *, force: bool = False, timeout: float = 240.0) -> Listing:
    """The listing of one station-year (0.1 to 2 MB; the server is slow on the large ones), cached with a sidecar."""
    dest = cache.source_dir(SOURCE) / "listings" / f"{station}_isis1_{year}.html"
    return parse_listing(_get_text(listing_url(station, year), dest, force=force, timeout=timeout), station, year)


def fetch_ionogram(station: str, year: int, name: str, *, force: bool = False) -> Path:
    """One ionogram into ``data/external/spdf_isis1_os2/os2/``, with a sidecar (URL, date, SHA-256)."""
    if _NAME.match(name) is None:
        raise FetchError(f"not an ISIS os2bin file name: {name!r}")
    dest = cache.source_dir(SOURCE) / "os2" / name
    return cache.download(ionogram_url(station, year, name), dest, source=SOURCE, force=force,
                          max_age_days=36500.0, headers={"User-Agent": USER_AGENT}, min_interval_s=MIN_INTERVAL_S)


@register_source(
    name=SOURCE,
    description="ISIS-1 standard-resolution topside ionograms (GSFC digitisation, via NASA SPDF), for the noise-band census",
    url=BASE_URL,
    licence="Public domain (US Government work); acknowledgement requested",
    citation=(
        "ISIS-1 topside ionograms, GSFC digitisation (R. F. Benson and colleagues); distributed by NASA Space Physics "
        "Data Facility, https://spdf.gsfc.nasa.gov/pub/data/isis/topside_sounder/ionogram_os2bin/"
    ),
    cadence="static archive, closed mission",
    work_packages=("WP12",),
    acknowledgement=(
        "Data provided by the NASA Space Physics Data Facility (SPDF).  The ISIS-1 ionograms were digitised at the "
        "NASA Goddard Space Flight Center (R. F. Benson)."
    ),
    notes=(
        "ISIS-1 only.  A listing of one station-year is 0.1 to 0.7 MB and an ionogram 0.2 to 0.33 MB; the census "
        "takes the listings it needs and a stated number of ionograms (about 20 MB in all).  The amplitude is an "
        "8-bit count of an unknown film transfer curve, and the archive holds no AGC channel."
    ),
)
def fetch_sample(*, force: bool = False, limit: int | None = None, **_: Any) -> list[Path]:
    """The ionograms named in ``census_sample.json`` of the cache, fetched if missing."""
    import json

    index = cache.source_dir(SOURCE) / "census_sample.json"
    if not index.exists():
        raise FetchError("no census_sample.json; run the census study's `select` step first")
    out: list[Path] = []
    for station, year, name in json.loads(index.read_text(encoding="utf-8"))[: limit or None]:
        out.append(fetch_ionogram(station, int(year), name, force=force))
    return out
