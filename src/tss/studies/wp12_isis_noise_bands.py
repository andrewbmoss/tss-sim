"""Layer: studies
WP: WP12
Claims: C1
Status: implemented
Requirements: SCI-20, SCI-28

WP12 P4: a census of intense noise bands on digitised ISIS topside ionograms.

Why.  The Alouette/ISIS ionograms carry the receiver output on film and the digitisation holds no AGC
channel, so the level of the sky cannot be read from them (``docs/wp12-p4-isis-feasibility.md``).  What
the film does show is where the receiver output is raised over the full range scale in a stated frequency
interval: a *noise band*.  Benson (NASA TM 86091, 1984) scaled the minimum and maximum frequency of every
noise band on nearly 200 Alouette 2 ionograms in that way, as he had for auroral kilometric radiation on
ISIS-1 ionograms near apogee.  This module does the same with a rule instead of a hand, and counts: of the
ionograms taken near the sounder's altitude, how many carry a band, in which frequency segment, of which
class, at which invariant latitude and local time.

What a band is here (the rule, :func:`find_bands`).
* The swept rows between 0.1 and 1.2 MHz, less the frequency-marker rows (almost all 255 counts) and the
  rows next to them, and the rows that are all zero.
* The row level ``N(f)`` is the median of the 8-bit amplitude over a window of the range scale, which
  runs from 45 to 80 % of the range scale above the sounder-stimulated and zero-range structure and
  below the frame marks at the end of the scale.  A natural noise band spans the range scale; a
  sounder-stimulated resonance or an echo does not, so the median over the window follows the first
  and not the others.
* The ionogram's own background ``B`` is the median of ``N`` over every swept row of the ionogram
  (0.1 to 20 MHz), so that the film density of the frame cancels.
* The excess is ``N - B`` in counts.  Rows with an excess of at least ``CLASS_COUNTS[0]`` counts and
  runs of at least ``MIN_ROWS`` such rows (one missing row is bridged) are bands.  The class is 1, 2 or 3
  from the peak excess against ``CLASS_COUNTS``.

What it is not.  The counts are a film transfer curve of unknown shape, so a class is not a level, not a
temperature and not a field strength.  The number of ionograms carrying a band is an occurrence of
*enhanced receiver output over the range scale*, which includes the sounder-generated bands that Benson
found to dominate near perigee: the census lists bands that appear at the same frequency in a large share
of ionograms (:func:`instrumental_intervals`) so that a fixed instrumental feature is not counted as
natural, and says what is left.  AKR and the other natural bands cannot be told apart from
man-made or sounder-stimulated emission by this rule alone.
"""

from __future__ import annotations

import csv
import hashlib
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

from tss.data.isis_os2 import Os2Ionogram, read_os2
from tss.studies import StudyResult, register_study

__all__ = [
    "ALTITUDE_WINDOW_KM",
    "BAND_SEGMENTS_MHZ",
    "CLASS_COUNTS",
    "Band",
    "IonogramBands",
    "analyse_ionogram",
    "band_class",
    "find_bands",
    "instrumental_intervals",
    "invariant_latitude_deg",
    "on_gyro_ladder",
    "region",
    "row_levels",
    "run",
    "wilson_interval",
]

#: Excess counts over the ionogram's background for classes 1, 2 and 3 (weak, moderate, strong).
#: The film background scatters by about +/- 10 counts between ionograms (``wp12-p4-isis-feasibility.md``).
CLASS_COUNTS = (15.0, 30.0, 60.0)
#: A band is at least this many consecutive swept rows (one missing row inside a band is bridged).
MIN_ROWS = 3
#: The frequency range searched, MHz.
F_LOW_MHZ, F_HIGH_MHZ = 0.1, 1.2
#: The SCI-28 band segments (MHz), plus the 0.1 to 0.33 MHz segment below the band edge.
BAND_SEGMENTS_MHZ = ((0.10, 0.33), (0.33, 0.60), (0.60, 1.04), (1.04, 1.20))
#: The window of the range scale, as fractions of the usable scale.
RANGE_WINDOW = (0.45, 0.80)
#: Satellite altitudes kept, km.  900 to 1400 km is the sounder's range of altitudes; ISIS-2 flies at
#: 1362 to 1432 km, so the upper end is 1432 km for it (the study says what that does and does not support).
ALTITUDE_WINDOW_KM = (900.0, 1432.0)
#: A band lies on the gyro ladder when its centre is within this share of n times the gyro-frequency, n = 1 to 5.
LADDER_TOLERANCE = 0.15
LADDER_ORDERS = 5
#: Two ionograms of one pass are at most this far apart (s); the census counts passes as well as ionograms.
PASS_GAP_S = 900.0
#: The census is stratified by year group because the ionograms behave differently from one group to the next
#: (ISIS-1 of 1969 and ISIS-2 of 1975 to 1978 and of 1979: see the study's summary).
YEAR_GROUPS = (("1969 to 1970 (ISIS-1)", 1969, 1970), ("1975 to 1978", 1975, 1978), ("1979", 1979, 1979))


@dataclass(frozen=True)
class Band:
    f_min_mhz: float
    f_max_mhz: float
    peak_excess: float
    cls: int

    def overlaps(self, lo: float, hi: float) -> bool:
        return self.f_min_mhz < hi and self.f_max_mhz > lo


@dataclass(frozen=True)
class IonogramBands:
    """The result for one ionogram."""

    alt_km: float
    lat_deg: float
    lon_deg: float
    lmt_hour: float
    satellite: int
    n_rows: int                 # usable rows between F_LOW_MHZ and F_HIGH_MHZ
    background: float           # counts
    bands: tuple[Band, ...]
    covered: tuple[float, ...]  # for each BAND_SEGMENTS_MHZ: share of its rows inside a band
    usable: bool                # False when the frequency vector or the rows could not be read


def invariant_latitude_deg(lat_deg: float, lon_deg: float, alt_km: float, *, l_value: float | None = None) -> float:
    """The invariant latitude from a dipole L value: ``arccos(sqrt(1/L))``.

    ``l_value`` is the McIlwain L of the header if known; otherwise a centred dipole is used
    (``L = (1 + alt/R_E) / cos^2(lat)``), which is not the field of the epoch but is what the
    catalogue's own latitude cut (55 degrees invariant) is stated in terms of.
    """
    re_km = 6371.0
    if l_value is None:
        c = np.cos(np.radians(lat_deg))
        l_value = (1.0 + alt_km / re_km) / max(c * c, 1e-6)
    l_value = max(float(l_value), 1.0)
    return float(np.degrees(np.arccos(np.sqrt(1.0 / l_value))))


def region(inv_lat_deg: float, *, mid_limit_deg: float = 40.0, auroral_limit_deg: float = 55.0) -> str:
    """The SCI-28 region: auroral zone at or above 55 degrees invariant latitude, mid-latitude, equatorial.

    The limit between mid-latitude and equatorial is not fixed in Rev H; 40 degrees is used here and is a
    parameter.  Absolute values are used, so the hemisphere is ignored.
    """
    v = abs(inv_lat_deg)
    if v >= auroral_limit_deg:
        return "auroral"
    if v >= mid_limit_deg:
        return "mid-latitude"
    return "equatorial"


def band_class(excess: float) -> int:
    """0 below the weakest class, else 1, 2 or 3."""
    return int(sum(excess >= c for c in CLASS_COUNTS))


def _usable_range_bins(amplitude: np.ndarray, first_row: int) -> int:
    """The number of range bins before the frame marks at the end of the scale.

    The end of the scale carries a white calibration curve and a black bar; the column median over the
    swept rows jumps there.  Without a jump the whole scale is used.
    """
    col = np.median(amplitude[first_row:], axis=0)
    n = amplitude.shape[1]
    half = n // 2
    ref = np.median(col[half // 2: half])
    hit = np.where(col[half:] > 2.0 * max(ref, 1.0))[0]
    return int(half + hit[0]) if hit.size else n


def row_levels(g: Os2Ionogram) -> tuple[np.ndarray, np.ndarray, float]:
    """``(f_mhz, level, background)`` for the usable swept rows between F_LOW_MHZ and F_HIGH_MHZ.

    ``level`` is the median over the range window; ``background`` is the median of the level over all
    swept rows.  Frequency-marker rows and the rows beside them, and all-zero rows, are dropped.
    """
    first = max(g.first_swept - 1, 0)
    f_all = np.asarray(g.freq_mhz, dtype=float)
    amp = g.amplitude
    n_rows = amp.shape[0]
    idx = np.arange(n_rows)
    valid = (idx >= first) & np.isfinite(f_all) & (f_all > 0.0) & (f_all < 1.0e3)
    marker = (amp >= 250).mean(axis=1) > 0.3
    near_marker = marker.copy()
    near_marker[1:] |= marker[:-1]
    near_marker[:-1] |= marker[1:]
    zero = np.median(amp, axis=1) == 0
    ok = valid & ~near_marker & ~zero
    if ok.sum() < 20:
        return np.empty(0), np.empty(0), float("nan")
    nb = _usable_range_bins(amp, first)
    lo, hi = int(RANGE_WINDOW[0] * nb), max(int(RANGE_WINDOW[1] * nb), int(RANGE_WINDOW[0] * nb) + 4)
    level = np.median(amp[:, lo:hi].astype(float), axis=1)
    background = float(np.median(level[ok]))
    sel = ok & (f_all >= F_LOW_MHZ) & (f_all <= F_HIGH_MHZ)
    return f_all[sel], level[sel], background


def find_bands(f_mhz: np.ndarray, level: np.ndarray, background: float) -> tuple[Band, ...]:
    """Runs of at least MIN_ROWS rows whose level is CLASS_COUNTS[0] or more above the background."""
    if f_mhz.size == 0:
        return ()
    order = np.argsort(f_mhz)
    f = f_mhz[order]
    exc = level[order] - background
    on = exc >= CLASS_COUNTS[0]
    # Bridge a single missing row.
    bridged = on.copy()
    bridged[1:-1] |= on[:-2] & on[2:]
    out: list[Band] = []
    i = 0
    n = len(f)
    while i < n:
        if not bridged[i]:
            i += 1
            continue
        j = i
        while j + 1 < n and bridged[j + 1]:
            j += 1
        if (j - i + 1) >= MIN_ROWS and on[i: j + 1].sum() >= MIN_ROWS:
            peak = float(exc[i: j + 1].max())
            out.append(Band(float(f[i]), float(f[j]), peak, band_class(peak)))
        i = j + 1
    return tuple(out)


def analyse_ionogram(g: Os2Ionogram, *, l_value: float | None = None) -> IonogramBands:
    """Find the bands of one ionogram and the share of each band segment they cover."""
    f, level, background = row_levels(g)
    lmt = float(g.lmt_hour) + float(g.lmt_minute) / 60.0
    if f.size < 10:
        return IonogramBands(float(g.alt_km), float(g.lat_deg), float(g.lon_deg), lmt, int(g.satellite), int(f.size),
                             background, (), tuple(float("nan") for _ in BAND_SEGMENTS_MHZ), False)
    bands = find_bands(f, level, background)
    covered = []
    for lo, hi in BAND_SEGMENTS_MHZ:
        in_seg = (f >= lo) & (f < hi)
        if in_seg.sum() == 0:
            covered.append(float("nan"))
            continue
        inside = np.zeros(f.shape, dtype=bool)
        for b in bands:
            inside |= (f >= b.f_min_mhz) & (f <= b.f_max_mhz)
        covered.append(float(inside[in_seg].mean()))
    return IonogramBands(float(g.alt_km), float(g.lat_deg), float(g.lon_deg), lmt, int(g.satellite), int(f.size),
                         background, bands, tuple(covered), True)


def instrumental_intervals(results: list[IonogramBands], *, bin_mhz: float = 0.02, share: float = 0.6) -> list[tuple[float, float, float]]:
    """Frequency intervals covered by a band in at least ``share`` of the usable ionograms.

    A natural band comes and goes with latitude and local time.  An interval that is covered in most
    ionograms whatever the place is more likely a feature of the instrument and is listed so that it can
    be excluded from the occurrence.  Returns ``(f_lo, f_hi, share_covered)``.
    """
    use = [r for r in results if r.usable]
    if not use:
        return []
    edges = np.arange(F_LOW_MHZ, F_HIGH_MHZ + bin_mhz, bin_mhz)
    centres = 0.5 * (edges[:-1] + edges[1:])
    count = np.zeros(len(centres))
    for r in use:
        for b in r.bands:
            count += (centres >= b.f_min_mhz) & (centres <= b.f_max_mhz)
    frac = count / len(use)
    hot = frac >= share
    out: list[tuple[float, float, float]] = []
    i = 0
    while i < len(centres):
        if hot[i]:
            j = i
            while j + 1 < len(centres) and hot[j + 1]:
                j += 1
            out.append((float(edges[i]), float(edges[j + 1]), float(frac[i: j + 1].mean())))
            i = j + 1
        else:
            i += 1
    return out


def on_gyro_ladder(band: Band, gyro_mhz: float) -> bool:
    """True when the centre of the band is within LADDER_TOLERANCE of n times the gyro-frequency (n = 1 to 5)."""
    c = 0.5 * (band.f_min_mhz + band.f_max_mhz)
    return any(abs(c - n * gyro_mhz) <= LADDER_TOLERANCE * n * gyro_mhz for n in range(1, LADDER_ORDERS + 1))


def wilson_interval(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The Wilson score interval of a binomial share (95 % for z = 1.96); (nan, nan) for n = 0."""
    if n <= 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1.0 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


# ---------------------------------------------------------------------------------------------------------
# The census
# ---------------------------------------------------------------------------------------------------------

#: The cache folders holding ionograms: (source, sub-folder).  The ISIS-2 files are those of the WP6 scaled-F2
#: samples (``spdf_topist``); the ISIS-1 files are those fetched for this census.
SOURCES = (("spdf_topist", "os2"), ("spdf_topist", "os2_b"), ("spdf_isis1_os2", "os2"))


@dataclass(frozen=True)
class Record:
    name: str
    year: int
    doy: int
    t_s: float                 # seconds since the start of the year, for the pass grouping
    group: str                 # the year group
    result: IonogramBands
    inv_lat_deg: float
    region: str
    gyro_mhz: float
    sha256: str
    nbytes: int

    @property
    def night(self) -> bool:
        h = self.result.lmt_hour
        return h >= 18.0 or h < 6.0


def _group_of(year: int) -> str:
    for name, lo, hi in YEAR_GROUPS:
        if lo <= year <= hi:
            return name
    return "other"


def collect(folders: list[Path], altitude_window_km: tuple[float, float]) -> tuple[list[Record], dict[str, int]]:
    """Read every ionogram of ``folders``; keep those in the altitude window with a usable frequency axis."""
    records: list[Record] = []
    skipped = {"unreadable": 0, "outside_altitude": 0, "no_frequency_axis": 0}
    for folder in folders:
        for path in sorted(Path(folder).glob("*.os2bin")):
            try:
                data = path.read_bytes()
                g = read_os2(path)
            except (ValueError, OSError):
                skipped["unreadable"] += 1
                continue
            if not altitude_window_km[0] <= g.alt_km <= altitude_window_km[1]:
                skipped["outside_altitude"] += 1
                continue
            res = analyse_ionogram(g)
            if not res.usable:
                skipped["no_frequency_axis"] += 1
                continue
            year = g.full_year()
            inv = invariant_latitude_deg(g.lat_deg, g.lon_deg, g.alt_km)
            t_s = (g.doy - 1) * 86400.0 + g.hour * 3600.0 + g.minute * 60.0 + float(g.second)
            records.append(Record(path.name, year, int(g.doy), t_s, _group_of(year), res, inv, region(inv),
                                  float(g.gyro_mhz), hashlib.sha256(data).hexdigest(), len(data)))
    return records, skipped


def passes_of(records: list[Record]) -> list[list[Record]]:
    """Group ionograms into passes: same year, consecutive in time, each within PASS_GAP_S of the last."""
    out: list[list[Record]] = []
    for r in sorted(records, key=lambda r: (r.year, r.t_s)):
        if out and out[-1][-1].year == r.year and r.t_s - out[-1][-1].t_s <= PASS_GAP_S:
            out[-1].append(r)
        else:
            out.append([r])
    return out


def _in_fixed(b: Band, fixed: list[tuple[float, float, float]]) -> bool:
    c = 0.5 * (b.f_min_mhz + b.f_max_mhz)
    return any(lo <= c <= hi for lo, hi, _ in fixed)


def _has_band(r: Record, lo: float, hi: float, *, off_ladder: bool, min_class: int = 1,
              fixed: list[tuple[float, float, float]] | None = None) -> bool:
    for b in r.result.bands:
        if b.cls < min_class or not b.overlaps(lo, hi):
            continue
        if off_ladder and on_gyro_ladder(b, r.gyro_mhz):
            continue
        if fixed and _in_fixed(b, fixed):
            continue
        return True
    return False


KINDS = ("any band", "off the gyro ladder", "off the ladder and fixed intervals", "off the ladder and fixed intervals, class 3")


def occurrence_table(records: list[Record], fixed: dict[str, list[tuple[float, float, float]]] | None = None) -> list[dict[str, Any]]:
    """Shares of ionograms, and of passes, with a band in each segment, by year group and region.

    ``fixed`` holds, for each year group, the frequency intervals that carry a band in at least half of the
    ionograms (:func:`instrumental_intervals`); the last two kinds leave out bands centred in them.
    """
    fixed = fixed or {}
    rows: list[dict[str, Any]] = []
    for group, _, _ in YEAR_GROUPS:
        for reg in ("auroral", "mid-latitude", "equatorial", "all"):
            sel = [r for r in records if r.group == group and (reg == "all" or r.region == reg)]
            prs = passes_of(sel)
            for lo, hi in BAND_SEGMENTS_MHZ:
                for kind in KINDS:
                    off = kind != "any band"
                    mc = 3 if kind.endswith("class 3") else 1
                    fx = fixed.get(group) if "fixed" in kind else None
                    k = sum(_has_band(r, lo, hi, off_ladder=off, min_class=mc, fixed=fx) for r in sel)
                    kp = sum(any(_has_band(r, lo, hi, off_ladder=off, min_class=mc, fixed=fx) for r in p) for p in prs)
                    ci = wilson_interval(k, len(sel))
                    cip = wilson_interval(kp, len(prs))
                    rows.append({
                        "year_group": group, "region": reg, "segment_mhz": f"{lo:g}-{hi:g}", "kind": kind,
                        "ionograms": len(sel), "with_band": k,
                        "share": (k / len(sel)) if sel else float("nan"), "ci_lo": ci[0], "ci_hi": ci[1],
                        "passes": len(prs), "passes_with_band": kp,
                        "pass_share": (kp / len(prs)) if prs else float("nan"), "pass_ci_lo": cip[0], "pass_ci_hi": cip[1],
                    })
    return rows


def _cache_folders(config: dict[str, Any]) -> list[Path]:
    if config.get("folders"):
        return [Path(p) for p in config["folders"]]
    from tss.data import cache

    return [cache.source_dir(src, create=False) / sub for src, sub in SOURCES]


@register_study(
    "wp12_isis_noise_bands",
    description="Census of intense noise bands on ISIS ionograms near 1400 km, by region, band segment and year",
    work_packages=["WP12"],
    claims=["C1"],
    status="implemented",
    requirements=["SCI-20", "SCI-28"],
)
def run(out_dir: Path, *, config: dict[str, Any], manifest: Any) -> StudyResult:
    window = tuple(config.get("altitude_window_km", ALTITUDE_WINDOW_KM))
    folders = _cache_folders(config)
    records, skipped = collect(folders, window)  # type: ignore[arg-type]
    if not records:
        raise RuntimeError("no ISIS ionograms in the altitude window were found in " + ", ".join(str(f) for f in folders)
                           + "; fetch them first (docs/wp12-isis1-census.md)")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    inputs = out_dir / "wp12_isis_census_inputs.csv"
    _write(inputs, "name,satellite,bytes,sha256", [[r.name, r.result.satellite, r.nbytes, r.sha256] for r in records])

    segs = [f"covered_{lo:g}_{hi:g}" for lo, hi in BAND_SEGMENTS_MHZ]
    iono_rows = []
    for r in sorted(records, key=lambda r: r.name):
        res = r.result
        off = [b for b in res.bands if not on_gyro_ladder(b, r.gyro_mhz)]
        iono_rows.append([r.name, res.satellite, r.year, r.group, round(res.alt_km, 1), round(res.lat_deg, 2),
                          round(res.lon_deg, 2), round(res.lmt_hour, 2), round(r.inv_lat_deg, 1), r.region,
                          round(r.gyro_mhz, 4), round(res.background, 1), len(res.bands), len(off),
                          max([b.cls for b in res.bands], default=0), max([b.cls for b in off], default=0)]
                         + [round(c, 3) for c in res.covered])
    iono_path = out_dir / "wp12_isis_census_ionograms.csv"
    _write(iono_path, "name,satellite,year,year_group,alt_km,lat_deg,lon_deg,lmt_hour,inv_lat_deg,region,gyro_mhz,"
                      "background_counts,n_bands,n_off_ladder,max_class,max_class_off_ladder," + ",".join(segs), iono_rows)

    band_rows = []
    for r in sorted(records, key=lambda r: r.name):
        for b in r.result.bands:
            c = 0.5 * (b.f_min_mhz + b.f_max_mhz)
            band_rows.append([r.name, r.group, r.region, round(b.f_min_mhz, 4), round(b.f_max_mhz, 4), b.cls,
                              round(b.peak_excess, 1), round(c / r.gyro_mhz, 3), int(on_gyro_ladder(b, r.gyro_mhz))])
    bands_path = out_dir / "wp12_isis_census_bands.csv"
    _write(bands_path, "name,year_group,region,f_min_mhz,f_max_mhz,class,peak_excess_counts,centre_over_gyro,on_gyro_ladder",
           band_rows)

    fixed = {g: instrumental_intervals([r.result for r in records if r.group == g], share=0.5) for g, _, _ in YEAR_GROUPS}
    table = occurrence_table(records, fixed)
    occ_path = out_dir / "wp12_isis_census_occurrence.csv"
    cols = ["year_group", "region", "segment_mhz", "kind", "ionograms", "with_band", "share", "ci_lo", "ci_hi", "passes",
            "passes_with_band", "pass_share", "pass_ci_lo", "pass_ci_hi"]
    _write(occ_path, ",".join(cols), [[row[c] for c in cols] for row in table])

    fig = _draw(out_dir, records, table)
    outputs = [inputs, iono_path, bands_path, occ_path] + ([fig] if fig is not None else [])

    def pick(group: str, reg: str, seg: str, kind: str) -> dict[str, Any]:
        for row in table:
            if (row["year_group"], row["region"], row["segment_mhz"], row["kind"]) == (group, reg, seg, kind):
                return row
        raise KeyError((group, reg, seg, kind))

    n_by_group = {g: sum(r.group == g for r in records) for g, _, _ in YEAR_GROUPS}
    n_sat = {s: sum(r.result.satellite == s for r in records) for s in (1, 2)}
    ladder_share = (sum(on_gyro_ladder(b, r.gyro_mhz) for r in records for b in r.result.bands)
                    / max(sum(len(r.result.bands) for r in records), 1))
    metrics: dict[str, Any] = {
        "altitude_window_km": list(window),
        "ionograms": len(records),
        "passes": len(passes_of(records)),
        "by_satellite": {f"isis{s}": n for s, n in n_sat.items()},
        "by_year_group": n_by_group,
        "by_region": {reg: sum(r.region == reg for r in records) for reg in ("auroral", "mid-latitude", "equatorial")},
        "skipped": skipped,
        "bands": sum(len(r.result.bands) for r in records),
        "share_of_bands_on_gyro_ladder": ladder_share,
        "class_counts": list(CLASS_COUNTS),
        "min_rows": MIN_ROWS,
        "ladder_tolerance": LADDER_TOLERANCE,
        "fixed_frequency_intervals": {g: [list(x) for x in v] for g, v in fixed.items()},
        "residual_share_all_regions": {
            g: {f"{lo:g}-{hi:g}": {k: pick(g, "all", f"{lo:g}-{hi:g}", KINDS[2])[k]
                                   for k in ("share", "ci_lo", "ci_hi", "ionograms", "pass_share", "passes")}
                for lo, hi in BAND_SEGMENTS_MHZ}
            for g, _, _ in YEAR_GROUPS},
        "means": ("occurrence is the share of ionograms with enhanced receiver output over the full range scale in a "
                  "frequency segment; counts are film density of unknown transfer curve; an upper bound on natural "
                  "bands, not a level"),
        "settled": False,
    }
    return StudyResult(outputs=outputs, summary="\n".join(_summary(metrics, table)), metrics=metrics)


def _summary(m: dict[str, Any], table: list[dict[str, Any]]) -> list[str]:
    lines = [
        "WP12 P4: CENSUS OF INTENSE NOISE BANDS ON ISIS IONOGRAMS NEAR THE SOUNDER'S ALTITUDE",
        f"{m['ionograms']} ionograms in {m['passes']} passes between {m['altitude_window_km'][0]:g} and "
        f"{m['altitude_window_km'][1]:g} km (ISIS-1 {m['by_satellite'].get('isis1', 0)}, ISIS-2 "
        f"{m['by_satellite'].get('isis2', 0)}); by year group {m['by_year_group']}; by region {m['by_region']}.  "
        f"Left out: {m['skipped']}.",
        "Andrew's request named ISIS-1.  ISIS-1 is at 900 to 1400 km on the legs of its orbit, which in the station "
        "listings read for this census (Ottawa and Quito) fall in 1969; the listings of 1969 are large (the Ottawa one is "
        "5.4 MB for 29,696 ionograms) and, with the 20 MB the work was allowed to fetch, only "
        f"{m['by_satellite'].get('isis1', 0)} ISIS-1 ionograms in the window could be taken, chosen from the listing and the "
        f"ISIS-1 profile file by position.  The rest of the census, {m['by_satellite'].get('isis2', 0)} ionograms, is "
        "ISIS-2 (1362 to 1432 km), which was already held for WP6.  An altitude of 1360 to 1430 km is inside the 1400 km "
        "class of the sounder and above its 900 km class: the census supports the occurrence of bands at about 1400 km "
        "and says nothing at 900 km.",
        f"{m['bands']} bands; {100 * m['share_of_bands_on_gyro_ladder']:.0f} % of them centred within "
        f"{100 * m['ladder_tolerance']:.0f} % of n times the gyro-frequency (n = 1 to 5): sounder-stimulated resonances.",
        "OCCURRENCE MEANS enhanced receiver output over the full range scale in a frequency segment, on film of "
        "unknown transfer curve.  It is an upper bound on natural bands and not a level; nothing here is a field "
        "strength or a brightness temperature.",
        "Share of ionograms with a band off the gyro ladder and the fixed intervals (class 1 or more), all regions, "
        "Wilson 95 % interval (the share with a band off the ladder alone is in the occurrence table):",
    ]
    for g, _, _ in YEAR_GROUPS:
        parts = []
        for lo, hi in BAND_SEGMENTS_MHZ:
            for row in table:
                if (row["year_group"], row["region"], row["segment_mhz"], row["kind"]) == (g, "all", f"{lo:g}-{hi:g}", KINDS[2]):
                    parts.append(f"{lo:g}-{hi:g} MHz {100 * row['share']:.0f} % [{100 * row['ci_lo']:.0f}, {100 * row['ci_hi']:.0f}] (n={row['ionograms']})")
        lines.append(f"  {g}: " + "; ".join(parts))
    fixed = m["fixed_frequency_intervals"]
    lines.append("Frequency intervals covered by a band in at least half of the ionograms (a fixed feature, not natural): "
                 + "; ".join(f"{g}: " + (", ".join(f"{a:.2f}-{b:.2f} MHz ({100 * s:.0f} %)" for a, b, s in v) or "none")
                             for g, v in fixed.items()))
    lines.append("The next step, not done here: a plasma-frequency mask for every ionogram (TOPIST or a profile), hand "
                 "checks of the bands that remain, and about 100 to 150 MB of ionograms.")
    return lines


def _write(path: Path, header: str, rows: list[list[Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as fh:
        fh.write(header + "\n")
        w = csv.writer(fh)
        for r in rows:
            w.writerow([f"{v:.6g}" if isinstance(v, float) else v for v in r])


def _draw(out_dir: Path, records: list[Record], table: list[dict[str, Any]]) -> Path | None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:  # pragma: no cover
        return None
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(11.0, 5.6))
    ratios = [0.5 * (b.f_min_mhz + b.f_max_mhz) / r.gyro_mhz for r in records for b in r.result.bands]
    a1.hist(ratios, bins=np.linspace(0, 3.5, 36), color="#4c78a8")
    for n in range(1, 4):
        a1.axvline(n, color="#e45756", lw=0.8, ls=":")
    a1.set_xlabel("band centre over local gyro-frequency")
    a1.set_ylabel("bands")
    a1.set_title("Bands sit on the gyro-harmonic ladder")
    labels = [f"{lo:g}-{hi:g}" for lo, hi in BAND_SEGMENTS_MHZ]
    width = 0.095
    k = 0
    palette = (("#00441b", "#2ca25f", "#99d8c9"), ("#08306b", "#2171b5", "#9ecae1"), ("#7f2704", "#d94801", "#fdae6b"))
    n_bars = 3 * len(YEAR_GROUPS)
    for (grp, _, _), colours in zip(YEAR_GROUPS, palette, strict=True):
        for reg, colour in zip(("auroral", "mid-latitude", "equatorial"), colours, strict=True):
            vals, los, his, ns = [], [], [], []
            for lo, hi in BAND_SEGMENTS_MHZ:
                for row in table:
                    if (row["year_group"], row["region"], row["segment_mhz"], row["kind"]) == (grp, reg, f"{lo:g}-{hi:g}", KINDS[2]):
                        vals.append(row["share"])
                        los.append(row["share"] - row["ci_lo"])
                        his.append(row["ci_hi"] - row["share"])
                        ns.append(row["ionograms"])
            xs = np.arange(len(BAND_SEGMENTS_MHZ)) + (k - (n_bars - 1) / 2) * width
            a2.bar(xs, np.nan_to_num(np.array(vals)), width * 0.9, yerr=[np.nan_to_num(los), np.nan_to_num(his)],
                   color=colour, error_kw={"lw": 0.7}, label=f"{grp.split(' (')[0]}, {reg} (n={ns[0] if ns else 0})")
            k += 1
    a2.set_xticks(range(len(BAND_SEGMENTS_MHZ)))
    a2.set_xticklabels(labels)
    a2.set_xlabel("band segment, MHz")
    a2.set_ylabel("share with a band off ladder and fixed intervals")
    a2.set_title("Occurrence: an upper bound on natural bands (95 % Wilson)", fontsize=9)
    a2.legend(fontsize=6.5, loc="upper center", bbox_to_anchor=(0.5, -0.14), ncol=3, frameon=False)
    a2.set_ylim(0, 1)
    a1.set_xlim(0, 3.5)
    fig.tight_layout()
    path = out_dir / "wp12_isis_noise_bands.png"
    fig.savefig(path, dpi=140)
    plt.close(fig)
    return path
