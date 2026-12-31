"""WP12 P4: the noise-band census of ISIS ionograms (``wp12_isis_noise_bands``) on synthetic ionograms, no network."""

from __future__ import annotations

import numpy as np
import pytest

from tss.data.isis_os2 import Os2Ionogram, encode_os2
from tss.studies import wp12_isis_noise_bands as st


def _ionogram(*, bands=(), stalactite=None, alt_km=1400.0, lat=60.0, gyro=0.9, year=76, satellite=2,
              first_swept=1) -> Os2Ionogram:
    """A flat 40-count ionogram, 300 swept rows from 0.1 to 3 MHz, with markers, bands and a near-range feature."""
    rows, bins = 300, 200
    rng = np.random.default_rng(7)
    amp = (40 + rng.integers(-3, 4, size=(rows, bins))).astype(np.uint8)
    f = np.geomspace(0.1, 3.0, rows)
    for i in range(10, rows, 50):                      # frequency-marker rows
        amp[i] = 255
    for lo, hi, add in bands:
        amp[(f >= lo) & (f <= hi)] += np.uint8(add)
    if stalactite is not None:
        lo, hi = stalactite
        amp[(f >= lo) & (f <= hi), :25] = 220          # sounder-stimulated, near range only
    return Os2Ionogram(year=year, doy=100, hour=3, minute=4, second=5.0, lmt_hour=22, lmt_minute=30, lat_deg=lat,
                       lon_deg=10.0, alt_km=alt_km, gyro_mhz=gyro, dip_deg=60, zenith_deg=120, sunlit=0,
                       first_swept=first_swept, delay_ms=np.arange(bins) * 0.1, range_km=np.arange(bins) * 15.0,
                       scan_time=np.arange(rows, dtype=float), freq_mhz=f, amplitude=amp,
                       markers=np.zeros((22, 2)), satellite=satellite)


def test_wilson_interval_matches_the_known_values():
    lo, hi = st.wilson_interval(0, 10)
    assert lo == 0.0 and hi == pytest.approx(0.2775, abs=1e-3)
    lo, hi = st.wilson_interval(5, 10)
    assert (lo, hi) == pytest.approx((0.2366, 0.7634), abs=1e-3)
    assert np.isnan(st.wilson_interval(0, 0)[0])


def test_invariant_latitude_and_region():
    assert st.invariant_latitude_deg(60.0, 0.0, 0.0) == pytest.approx(60.0)
    assert st.invariant_latitude_deg(0.0, 0.0, 0.0) == pytest.approx(0.0)
    assert st.invariant_latitude_deg(50.0, 0.0, 1400.0, l_value=4.0) == pytest.approx(60.0)
    assert st.region(55.0) == "auroral" and st.region(-70.0) == "auroral"
    assert st.region(54.9) == "mid-latitude" and st.region(40.0) == "mid-latitude"
    assert st.region(39.9) == "equatorial"


def test_class_boundaries():
    assert [st.band_class(x) for x in (10, 15, 29, 30, 59, 60, 200)] == [0, 1, 1, 2, 2, 3, 3]


def test_find_bands_needs_a_run_and_bridges_one_missing_row():
    f = np.linspace(0.1, 1.0, 40)
    level = np.full(40, 40.0)
    level[5:7] += 50            # two rows: too short
    level[10:15] += 35          # five rows, class 2
    level[20:24] += 70          # four rows with a gap at 21 below: bridged, three real rows
    level[21] = 40.0
    bands = st.find_bands(f, level, 40.0)
    assert len(bands) == 2
    assert bands[0].cls == 2 and bands[0].f_min_mhz == pytest.approx(f[10]) and bands[0].f_max_mhz == pytest.approx(f[14])
    assert bands[1].cls == 3


def test_a_band_across_the_range_scale_is_found_and_a_near_range_feature_is_not():
    g = _ionogram(bands=((0.50, 0.60, 60),), stalactite=(0.30, 0.40))
    res = st.analyse_ionogram(g)
    assert res.usable and res.n_rows > 100
    assert len(res.bands) == 1
    b = res.bands[0]
    assert 0.49 < b.f_min_mhz < 0.52 and 0.58 < b.f_max_mhz < 0.62 and b.cls == 3
    seg = list(st.BAND_SEGMENTS_MHZ).index((0.33, 0.60))
    assert 0.25 < res.covered[seg] < 0.4
    assert res.covered[list(st.BAND_SEGMENTS_MHZ).index((0.10, 0.33))] == 0.0
    # marker rows are not bands, and the background is the film level
    assert res.background == pytest.approx(40.0, abs=2.0)


def test_a_flat_ionogram_has_no_band():
    assert st.analyse_ionogram(_ionogram()).bands == ()


def test_an_ionogram_without_a_frequency_axis_is_unusable():
    g = _ionogram()
    bad = Os2Ionogram(**{**g.__dict__, "freq_mhz": np.full(300, -1.0e31)})
    assert not st.analyse_ionogram(bad).usable


def test_gyro_ladder_membership():
    b = st.Band(0.85, 0.95, 80.0, 3)               # centre 0.90
    assert st.on_gyro_ladder(b, 0.45)              # n = 2
    assert st.on_gyro_ladder(b, 0.90)              # n = 1
    assert not st.on_gyro_ladder(b, 0.62)          # 0.62, 1.24: neither within 15 %
    assert not st.on_gyro_ladder(st.Band(0.28, 0.32, 40.0, 2), 0.90)


def test_fixed_intervals_are_the_frequencies_banded_in_most_ionograms():
    results = [st.analyse_ionogram(_ionogram(bands=((0.90, 0.98, 60),))) for _ in range(4)]
    results.append(st.analyse_ionogram(_ionogram()))
    fixed = st.instrumental_intervals(results, share=0.6)
    assert len(fixed) == 1 and 0.88 <= fixed[0][0] <= 0.92 and 0.96 <= fixed[0][1] <= 1.0
    assert st.instrumental_intervals(results, share=0.9) == []


def test_the_study_counts_ionograms_in_the_altitude_window(tmp_path):
    data = tmp_path / "os2"
    data.mkdir()
    spec = [("a.os2bin", dict(bands=((0.50, 0.60, 60),), gyro=0.9, lat=60.0, year=76)),
            ("b.os2bin", dict(gyro=0.9, lat=60.0, year=76)),
            ("c.os2bin", dict(bands=((0.50, 0.60, 60),), gyro=0.7, lat=10.0, year=79)),
            ("e.os2bin", dict(gyro=0.9, lat=60.0, year=76)),
            ("d.os2bin", dict(alt_km=2500.0, year=76))]
    for name, kw in spec:
        (data / name).write_bytes(encode_os2(_ionogram(**kw)))
    (data / "broken.os2bin").write_bytes(b"not an ionogram")
    out = tmp_path / "out"
    res = st.run(out, config={"folders": [str(data)]}, manifest=None)
    m = res.metrics
    assert m["ionograms"] == 4
    assert m["skipped"] == {"unreadable": 1, "outside_altitude": 1, "no_frequency_axis": 0}
    assert m["by_year_group"] == {"1969 to 1970 (ISIS-1)": 0, "1975 to 1978": 3, "1979": 1}
    assert m["bands"] == 2 and m["share_of_bands_on_gyro_ladder"] == 0.0
    names = {p.name for p in res.outputs}
    assert {"wp12_isis_census_inputs.csv", "wp12_isis_census_ionograms.csv", "wp12_isis_census_bands.csv",
            "wp12_isis_census_occurrence.csv"} <= names
    row = m["residual_share_all_regions"]["1975 to 1978"]["0.33-0.6"]
    assert row["ionograms"] == 3 and row["share"] == pytest.approx(1 / 3)
    assert "OCCURRENCE MEANS" in res.summary and "upper bound" in res.summary


def test_the_study_says_what_it_needs_when_the_cache_is_empty(tmp_path):
    with pytest.raises(RuntimeError, match="fetch them first"):
        st.run(tmp_path / "out", config={"folders": [str(tmp_path / "nothing")]}, manifest=None)


def test_passes_group_consecutive_ionograms():
    def rec(t):
        return st.Record("x", 1976, 100, t, "1975 to 1978", st.analyse_ionogram(_ionogram()), 50.0, "mid-latitude", 0.9, "", 0)
    passes = st.passes_of([rec(0), rec(22), rec(44), rec(5000), rec(5030)])
    assert [len(p) for p in passes] == [3, 2]
