"""The ISIS-2 OS2 ionogram reader (WP6, scaled-F2 test).

The layout is an empirical reading of the files, so it is held to a synthetic round trip (a writer that frames
records as the archive does) and, where the cached files are present on this machine, to the TOPIST file made from
each ionogram (latitude, height, gyro-frequency, time and the frequency of every scan line agree).  No test touches
the network; the cache check is skipped on a machine without the downloads.
"""

from __future__ import annotations

import dataclasses
from pathlib import Path

import numpy as np
import pytest

from tss.data import cache
from tss.data import isis_os2 as os2
from tss.data import spdf_topist as tp


def _synthetic(c: int = 12, r: int = 20) -> os2.Os2Ionogram:
    rng = np.random.default_rng(3)
    f = np.concatenate([np.full(4, 1.0), 0.5 * 1.05 ** np.arange(c - 4)])
    return os2.Os2Ionogram(
        year=76, doy=81, hour=20, minute=58, second=50.5, lmt_hour=12, lmt_minute=12, lat_deg=-36.5, lon_deg=-131.25, alt_km=1374.5,
        gyro_mhz=0.75, dip_deg=-51, zenith_deg=37, sunlit=1, first_swept=5, delay_ms=0.1 * np.arange(r), range_km=15.0 * np.arange(r),
        scan_time=np.arange(c) * 0.1, freq_mhz=f, amplitude=rng.integers(0, 256, size=(c, r), dtype=np.uint8),
        markers=np.arange(44.0).reshape(22, 2))


def test_a_file_written_as_the_archive_frames_records_reads_back_exactly():
    a = _synthetic()
    b = os2.parse_os2(os2.encode_os2(a))
    assert (b.year, b.doy, b.hour, b.minute, b.first_swept) == (76, 81, 20, 58, 5) and b.full_year() == 1976
    assert b.second == pytest.approx(50.5) and (b.lmt_hour, b.lmt_minute) == (12, 12)
    assert b.lat_deg == pytest.approx(-36.5) and b.lon_deg == pytest.approx(-131.25) and b.alt_km == pytest.approx(1374.5)
    assert b.gyro_mhz == pytest.approx(0.75) and (b.dip_deg, b.zenith_deg, b.sunlit) == (-51, 37, 1)
    assert np.array_equal(b.amplitude, a.amplitude) and b.amplitude.dtype == np.uint8
    assert np.allclose(b.freq_mhz, a.freq_mhz) and np.allclose(b.range_km, a.range_km) and np.allclose(b.markers, a.markers)


def test_an_isis1_file_with_its_shorter_header_reads_back():
    a = dataclasses.replace(_synthetic(), satellite=1, year=69)
    raw = os2.encode_os2(a)
    assert int.from_bytes(raw[:4], "little") == os2.HEADER_BYTES_ISIS1
    b = os2.parse_os2(raw)
    assert b.satellite == 1 and b.full_year() == 1969 and b.first_swept == a.first_swept
    assert b.lat_deg == pytest.approx(a.lat_deg) and b.alt_km == pytest.approx(a.alt_km) and b.gyro_mhz == pytest.approx(a.gyro_mhz)
    assert (b.dip_deg, b.zenith_deg, b.sunlit) == (a.dip_deg, a.zenith_deg, a.sunlit)
    assert np.array_equal(b.amplitude, a.amplitude)


def test_the_swept_part_starts_at_the_named_scan_line():
    b = os2.parse_os2(os2.encode_os2(_synthetic()))
    assert b.freq_mhz[b.swept].size == 8 and np.all(np.diff(b.freq_mhz[b.swept]) > 0)


def test_a_damaged_file_is_refused_not_misread():
    raw = os2.encode_os2(_synthetic())
    with pytest.raises(ValueError, match="repeated|past the end|ends before"):
        os2.parse_os2(raw[:-9])
    bad = bytearray(raw)
    bad[0:4] = (99).to_bytes(4, "little")
    with pytest.raises(ValueError):
        os2.parse_os2(bytes(bad))
    with pytest.raises(ValueError, match="records after"):
        os2.parse_os2(raw + os2._frame(b"12345678"))


def _cached_pairs():
    d = cache.source_dir("spdf_topist", create=False)
    out = []
    for a in sorted((d / "files").glob("*.asc")) if (d / "files").exists() else []:
        have = [d / "os2" / n for n in tp.os2_names(a.name) if (d / "os2" / n).exists()]
        if have:       # the file system may not tell the two spellings of the station apart
            out.append((a, have[0]))
    return out


@pytest.mark.skipif(not _cached_pairs(), reason="no cached ISIS-2 ionograms on this machine")
@pytest.mark.parametrize(("topist", "ionogram"), _cached_pairs())
def test_each_cached_ionogram_agrees_with_its_topist_file(topist: Path, ionogram: Path):
    t = tp.read_topist(topist)
    o = os2.read_os2(ionogram)
    assert o.full_year() == t.year and o.doy == t.doy and (o.hour, o.minute) == (t.hour, t.minute)
    assert o.lat_deg == pytest.approx(t.lat_deg, abs=0.1) and o.alt_km == pytest.approx(t.sat_alt_km, abs=0.5)
    assert o.gyro_mhz == pytest.approx(t.gyro_mhz, abs=2e-3)
    # TOPIST's frequency indices are the scan-line numbers: its item 10 is the frequency of those lines
    sel = slice(t.index_first - 1, t.index_last)
    assert np.allclose(o.freq_mhz[sel], t.freq_mhz, atol=2e-3 * np.maximum(t.freq_mhz, 1.0))
    assert o.first_swept == t.index_first
    assert o.amplitude.dtype == np.uint8 and np.diff(o.range_km)[0] == pytest.approx(15.0, rel=1e-3)
