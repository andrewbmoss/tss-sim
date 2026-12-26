"""Layer: data
WP: WP12
Claims: C1
Status: implemented
Requirements: SCI-20

Wind/WAVES RAD1 low-band receiver: daily CDF files from NASA CDAWeb.

Wind (at L1) carries the WAVES radio and plasma wave investigation (M. L. Kaiser,
J.-L. Bougeret and colleagues; Principal Investigators now K. Issautier and K. Goetz).
Its RAD1 receiver covers 20 to 1040 kHz with a 50 m tip-to-tip X dipole in the spin
plane and short Y and Z dipoles.  Seen from L1 the sky at 0.1 to 1 MHz is the Galactic
non-thermal background plus solar, auroral and quasi-thermal-noise contributions,
which is why it is the best available reference for the low-frequency sky floor that
the 5 m dipole of the sounder has to work against (WP12, P2).

Two products are read here.

``l2``  ``WI_L2_WAV_RAD1`` (``wi_l2_wav_rad1_YYYYMMDD_v01.cdf``): the survey record, one
        sample per frequency every 91.6 s (32 spin periods), power spectral density
        in V^2/Hz before antenna calibration, 32 frequencies, 1995-09-14 to date.
        The spin period is 2.8629 s and the sampling is locked to it, so every
        sample of a frequency is taken at the same spin phase: **spin modulation
        cannot be separated in this product** (it appears as a constant factor,
        up to +/- the L3 modulation rate).
``l3df`` ``WI_WA_RAD1_L3_DF`` (``wi_wa_rad1_l3_df_YYYYMMDD_v02.cdf``; Bonnin, Hoang, Cecconi
        and Issautier 2023, doi 10.25935/hegh-1r24, CC-BY 4.0): direction-finding
        product with one record per spin and frequency, built from the eight
        samples per spin.  Its ``MODULATION_RATE`` is
        tau = (Pmax - Pmin) / (Pmax + Pmin) over a spin.  Its flux calibration
        is anchored to Novaco and Brown, so the flux is **not** an independent
        absolute measurement and is not converted to a temperature here.

What this module does and does not do.  It builds the sample of days (a rule, written
down in :func:`nominal_days`), lists the archive one year at a time, fetches the
days through :func:`tss.data.cache.download` (serial requests, 3 s apart, no retry on a
4xx), and reads a file into arrays (:func:`read_l2`, :func:`read_l3df`).  The
reduction to a sky temperature is in :mod:`tss.studies.wp12_wind_sky_floor`.

Requests carry a generic User-Agent, and no name, address or affiliation: the
project's default agent string names the institution, which is not wanted here.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np

from tss.data import cache
from tss.data.base import FetchError, register_source

__all__ = [
    "BASE_URL",
    "L2Day",
    "L3Day",
    "PRODUCTS",
    "SOURCE",
    "SPIN_PERIOD_S",
    "USER_AGENT",
    "day_url",
    "local_path",
    "nominal_days",
    "parse_listing",
    "pick_days",
    "read_l2",
    "read_l3df",
    "fetch_sample",
]

SOURCE = "wind_waves_rad1"
BASE_URL = "https://cdaweb.gsfc.nasa.gov/sp_phys/data/wind/waves/"

#: A generic agent string; not the project default, which names an institution.
USER_AGENT = "research-data-client/1.0"

#: How far from a wanted day the archive's nearest day may be (the L2 archive is sparse in 1995-1997).
WINDOW_DAYS = 10

#: Seconds between requests to CDAWeb.
MIN_INTERVAL_S = 3.0

#: Wind's spin period measured from the spacing of L3 DF records (median 2.86291 s).
SPIN_PERIOD_S = 2.8629

#: product -> (directory, file prefix)
PRODUCTS: dict[str, tuple[str, str]] = {
    "l2": ("rad1_l2", "wi_l2_wav_rad1_"),
    "l3df": ("rad1_l3_df", "wi_wa_rad1_l3_df_"),
}

#: The X antenna lost about 20 m of effective length on these two dates (Hillan et al. 2010).
BREAK_DATES = (date(2000, 8, 4), date(2002, 9, 25))

_FILE = re.compile(r"(?P<prefix>[a-z0-9_]+?)_(?P<ymd>\d{8})_v(?P<ver>\d+)\.cdf")


# -- the sample ----------------------------------------------------------------------------


def nominal_days() -> list[date]:
    """The days wanted, before the archive's gaps are considered.

    * 1995-09-14 to 4 Aug 2000, before the first break of the X antenna and the only years in
      which the absolute chain through Hillan et al. (2010) is physical: the 15th of every second
      month (Oct and Dec in 1995; January, March, May, July, September and November from 1996 to
      2000), 32 days.  September and November 2000 fall after the first break and belong to the
      second antenna era.
    * 2008 and 2009, the solar minimum and the years of the best preparation: the 15th of every month.
    * every other year to 2025: the 15th of February, June and October, so that the season, which
      moves the spin-phase sampling of the sky through the year, is spread over the sample.
    """
    days: list[date] = []
    for y in range(1995, 2026):
        if y == 1995:
            months = (10, 12)
        elif y <= 2000:
            months = (1, 3, 5, 7, 9, 11)
        elif y in (2008, 2009):
            months = tuple(range(1, 13))
        else:
            months = (2, 6, 10)
        days.extend(date(y, m, 15) for m in months)
    return days


def pick_days(
    wanted: list[date], available: set[date], *, window_days: int = WINDOW_DAYS
) -> list[tuple[date, date | None]]:
    """For each wanted day, the day in the archive that stands in for it (itself, else the nearest within
    ``window_days``, earlier day winning a tie), or ``None`` when the archive has nothing that close."""
    out: list[tuple[date, date | None]] = []
    for d in wanted:
        chosen: date | None = None
        for k in range(0, window_days + 1):
            for cand in (d - timedelta(days=k), d + timedelta(days=k)):
                if cand in available:
                    chosen = cand
                    break
            if chosen is not None:
                break
        out.append((d, chosen))
    return out


# -- archive listing -----------------------------------------------------------------------


def parse_listing(html: str, product: str) -> dict[date, str]:
    """``{day: file name}`` from a CDAWeb year directory, the highest version winning."""
    _, prefix = PRODUCTS[product]
    best: dict[date, tuple[int, str]] = {}
    for m in re.finditer(r'href="([^"]+\.cdf)"', html):
        name = m.group(1)
        f = _FILE.fullmatch(name)
        if f is None or not name.startswith(prefix):
            continue
        ymd = f.group("ymd")
        try:
            day = date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:]))
        except ValueError:
            continue
        ver = int(f.group("ver"))
        if day not in best or ver > best[day][0]:
            best[day] = (ver, name)
    return {d: n for d, (_, n) in best.items()}


def day_url(product: str, year: int, name: str) -> str:
    return f"{BASE_URL}{PRODUCTS[product][0]}/{year}/{name}"


def local_path(product: str, year: int, name: str) -> Path:
    return cache.source_dir(SOURCE) / product / str(year) / name


def _listing(product: str, year: int, *, force: bool = False) -> dict[date, str]:
    """The archive's file list for one year and product, cached as JSON (an empty year is cached too)."""
    store = cache.source_dir(SOURCE) / "listing" / f"{product}_{year}.json"
    if store.exists() and not force:
        return {date.fromisoformat(k): v for k, v in json.loads(store.read_text(encoding="utf-8")).items()}
    url = f"{BASE_URL}{PRODUCTS[product][0]}/{year}/"
    try:
        resp = cache.polite_get(url, headers={"User-Agent": USER_AGENT}, min_interval_s=MIN_INTERVAL_S)
    except FetchError as exc:
        if "returned 404" in str(exc):
            found: dict[date, str] = {}
        else:
            raise
    else:
        found = parse_listing(resp.text, product)
    store.parent.mkdir(parents=True, exist_ok=True)
    store.write_text(json.dumps({d.isoformat(): n for d, n in sorted(found.items())}), encoding="utf-8")
    return found


@register_source(
    name=SOURCE,
    description="Wind/WAVES RAD1 20-1040 kHz survey (L2) and direction-finding (L3) daily CDFs, NASA CDAWeb",
    url=BASE_URL,
    licence="Public data (NASA CDAWeb); L3 DF is CC-BY 4.0; acknowledge the Wind/Waves investigation",
    citation=(
        "Bougeret, J.-L., et al. (1995), WAVES: the radio and plasma wave investigation on the Wind spacecraft, "
        "Space Sci. Rev. 71, 231-263; Wind/WAVES RAD1 L2 and L3 DF data, Issautier and Goetz (PIs), "
        "LESIA/Observatoire de Paris and NASA GSFC, via CDAWeb; Bonnin, Hoang, Cecconi, Issautier (2023), "
        "WI_WA_RAD1_L3_DF, doi:10.25935/hegh-1r24"
    ),
    cadence="daily files, 1995-09-14 to date",
    work_packages=("WP12",),
    acknowledgement=(
        "Data from the Wind/WAVES investigation (K. Issautier and K. Goetz, Principal Investigators), "
        "obtained through NASA CDAWeb."
    ),
    notes=(
        "About 125 days of each product (L2 about 0.5 MB, L3 DF about 0.8 MB a day).  Requests are 3 s apart with "
        "a generic User-Agent.  The L2 sampling is spin-locked (no spin modulation); the L3 DF flux is anchored to "
        "Novaco and Brown and is not an independent absolute level.  A day that is missing from the archive is "
        "replaced by the nearest day within 10 days that has every product, and listed in ``sample.json`` with the day it stands for."
    ),
)
def fetch_sample(
    *, force: bool = False, limit: int | None = None, products: tuple[str, ...] = ("l2", "l3df")
) -> list[Path]:
    """Fetch the sample of :func:`nominal_days` for each product, and write ``sample.json`` (the
    day-by-day record of what stood for what).  ``limit`` caps the number of days."""
    wanted = nominal_days()[: limit or None]
    listings: dict[tuple[str, int], dict[date, str]] = {}
    avail: set[date] | None = None
    # A year either side of the wanted years is listed too, since a stand-in may cross New Year.
    for prod in products:
        have: set[date] = set()
        for y in sorted({d.year for d in wanted} | {d.year + k for d in wanted for k in (-1, 1)}):
            if y < 1995 or y > 2025:
                continue
            lst = _listing(prod, y, force=force)
            listings[(prod, y)] = lst
            have |= set(lst)
        avail = have if avail is None else avail & have      # the same days for every product
    assert avail is not None
    stand_in = pick_days(wanted, avail)
    plan = {prod: stand_in for prod in products}

    out: list[Path] = []
    record: dict[str, Any] = {"retrieved": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    for prod in products:
        entries = []
        for want, got in plan[prod]:
            if got is None:
                entries.append({"wanted": want.isoformat(), "got": None})
                continue
            name = listings[(prod, got.year)][got]
            dest = local_path(prod, got.year, name)
            cache.download(
                day_url(prod, got.year, name), dest, source=SOURCE, force=force,
                max_age_days=36500.0, headers={"User-Agent": USER_AGENT}, min_interval_s=MIN_INTERVAL_S,
            )
            out.append(dest)
            entries.append({"wanted": want.isoformat(), "got": got.isoformat(), "file": name})
        record[prod] = entries
    (cache.source_dir(SOURCE) / "sample.json").write_text(json.dumps(record, indent=1), encoding="utf-8")
    return out


# -- reading -------------------------------------------------------------------------------


@dataclass(frozen=True)
class L2Day:
    """One day of ``WI_L2_WAV_RAD1`` in survey mode.

    ``psd_*_v2hz`` are (n_records, n_freq) arrays in V^2/Hz before antenna calibration for the S, SP and
    Z channels (S and SP are the sum of X and Z, SP with a 90 degree phase shift).  ``time_s`` is the time of
    each sample, seconds from 00:00 UTC of ``day``.  Duplicated samples (the same ``num``) are dropped.
    """

    day: date
    freq_khz: np.ndarray
    time_s: np.ndarray            # (n_rec, n_freq)
    psd_s_v2hz: np.ndarray
    psd_sp_v2hz: np.ndarray
    psd_z_v2hz: np.ndarray
    num: np.ndarray               # (n_rec, n_freq)
    sensor_config: int


@dataclass(frozen=True)
class L3Day:
    """One day of ``WI_WA_RAD1_L3_DF``: per spin and frequency, the modulation rate and the flux."""

    day: date
    freq_khz: np.ndarray          # (n,)
    time_s: np.ndarray            # (n,) seconds from 00:00 UTC
    modulation_rate: np.ndarray   # (n,)
    stokes_i_wm2hz: np.ndarray    # (n,)
    source_size_deg: np.ndarray   # (n,)
    quality_flag: np.ndarray      # (n,)


def _cdf(path: str | Path) -> Any:
    import cdflib  # a pip dependency (environment.yml); imported here so the package imports without it

    return cdflib.CDF(str(path))


def _day_seconds(epoch_tt2000: np.ndarray, day: date) -> np.ndarray:
    import cdflib

    dt = cdflib.cdfepoch.to_datetime(np.asarray(epoch_tt2000))
    t0 = np.datetime64(datetime(day.year, day.month, day.day), "ns")
    return (np.asarray(dt, dtype="datetime64[ns]") - t0) / np.timedelta64(1, "s")


def read_l2(path: str | Path, day: date) -> L2Day:
    """Read a ``WI_L2_WAV_RAD1`` file.  The 32 survey frequencies are kept, fill values become NaN."""
    c = _cdf(path)
    freq = np.atleast_2d(np.asarray(c.varget("FREQUENCY"), dtype=float))[0]     # Hz
    valid = np.isfinite(freq) & (freq > 0) & (freq < 1.2e6)
    ep = np.asarray(c.varget("Epoch"))
    if ep.size == 0:
        raise FetchError(f"{path}: no records")
    t_rec = _day_seconds(ep, day)

    def grab(name: str) -> np.ndarray:
        a = np.asarray(c.varget(name), dtype=float)
        a = a[:, valid]
        a[~np.isfinite(a) | (a <= -1.0e30) | (a >= 1.0e30)] = np.nan
        return a

    timing = grab("TIMING_S")
    t = t_rec[:, None] + timing
    num = np.asarray(c.varget("NUM"))[:, valid]
    cfg = np.asarray(c.varget("SENSOR_CONFIG")).ravel()
    return L2Day(
        day=day, freq_khz=freq[valid] / 1e3,
        time_s=t, psd_s_v2hz=grab("PSD_V2_S"), psd_sp_v2hz=grab("PSD_V2_SP"),
        psd_z_v2hz=grab("PSD_V2_Z"), num=num, sensor_config=int(np.bincount(cfg.astype(int)).argmax()),
    )


def read_l3df(path: str | Path, day: date) -> L3Day:
    """Read a ``WI_WA_RAD1_L3_DF`` file."""
    c = _cdf(path)
    ep = np.asarray(c.varget("Epoch"))
    f = np.asarray(c.varget("FREQUENCY"), dtype=float)

    def v(name: str) -> np.ndarray:
        a = np.asarray(c.varget(name), dtype=float)
        a[(a <= -1.0e30) | (a >= 1.0e30)] = np.nan
        return a

    return L3Day(
        day=day, freq_khz=f / 1e3, time_s=_day_seconds(ep, day), modulation_rate=v("MODULATION_RATE"),
        stokes_i_wm2hz=v("STOKES_I"), source_size_deg=v("SOURCE_SIZE"),
        quality_flag=np.asarray(c.varget("QUALITY_FLAG")),
    )
