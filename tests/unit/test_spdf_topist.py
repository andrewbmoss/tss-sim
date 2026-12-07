"""The TOPIST output parser (WP6 scaled-F2 test), against one real file.

``tests/fixtures/topist/`` holds one unmodified TOPIST file of ISIS-2 (21 March
1976, 20:58:50 UT).  The checks are the format's own identities, so a parser that
mis-reads a fixed-width field fails them: the true-height table starts at the
satellite height and ends at TOPIST's hmF2, the profile function at fm gives the
same height, and the frequency table is monotonic.  Nothing here touches the
network.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest

from tss.data import spdf_topist as tp

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "topist" / "1976081T205850_ott_isis2_topist_avg_bin.asc"


@pytest.fixture(scope="module")
def rec() -> tp.TopistRecord:
    return tp.read_topist(FIXTURE)


def test_the_header_items(rec):
    assert rec.satellite == "ISIS-2"
    assert rec.sat_alt_km == pytest.approx(1374.152)
    assert rec.gyro_mhz == pytest.approx(0.668)
    assert rec.dip_deg == pytest.approx(-51.0)
    assert (rec.year, rec.doy, rec.hour, rec.minute, rec.second) == (1976, 81, 20, 58, 50)
    assert rec.lat_deg == pytest.approx(-36.423) and rec.lon_deg == pytest.approx(-131.782)
    assert rec.lmt_hour == 12 and rec.sunspot == pytest.approx(12.2) and rec.zenith_deg == pytest.approx(37.0)
    assert rec.status_code == 1 and rec.conclusion_code == 0
    assert rec.name.startswith("1976081T205850")


def test_the_scaled_and_modelled_peak(rec):
    assert (rec.fof2_mhz, rec.hmf2_km) == (pytest.approx(4.931), pytest.approx(265.879))
    assert (rec.fof2_model_mhz, rec.hmf2_model_km) == (pytest.approx(6.848), pytest.approx(270.024))
    assert rec.quality == 3 and rec.quality_range_mhz == (pytest.approx(0.782), pytest.approx(4.931))


def test_the_resonances_and_cutoffs(rec):
    assert rec.cutoffs_mhz == pytest.approx((0.510, 0.782, 1.043, 1.200))
    assert rec.f_n_mhz == pytest.approx(0.782)
    assert rec.harmonics_mhz[:3] == pytest.approx((0.690, 1.380, 2.070))


def test_the_frequency_table(rec):
    assert (rec.index_first, rec.index_last) == (150, 1009)
    assert rec.freq_mhz.size == 1009 - 150 + 1
    assert rec.freq_mhz[0] == pytest.approx(0.100) and rec.freq_mhz[-1] > 20.0
    assert np.all(np.diff(rec.freq_mhz) > 0.0)


def test_the_true_height_table_runs_from_the_satellite_to_hmf2(rec):
    f, h = rec.true_height_mhz_km
    assert f.size == h.size == 517 - 236 + 1
    assert h[0] == pytest.approx(rec.sat_alt_km) and h[-1] == pytest.approx(rec.hmf2_km)
    assert f[0] == pytest.approx(rec.f_n_mhz, abs=0.01) and f[-1] == pytest.approx(rec.fof2_mhz, abs=0.01)
    assert np.all(np.diff(h) < 0.0), "true height falls with plasma frequency"


def test_the_profile_function_gives_hmf2_at_fm(rec):
    """R = Rm + sqrt(g) sum A_i T_i*(g), g = ln(fN / fm) / ln(fs / fm): at fN = fm, R = Rm and h = sat - Rm."""
    assert rec.fs_mhz == pytest.approx(0.782) and rec.fm_mhz == pytest.approx(4.931) and rec.rm_km == pytest.approx(1108.273)
    assert rec.coefficients_km.size == 8
    assert rec.sat_alt_km - rec.rm_km == pytest.approx(rec.hmf2_km, abs=1e-3)
    f, h = rec.true_height_mhz_km
    assert np.max(np.abs(rec.profile_height_km(f) - h)) < 0.01, "the function reproduces the printed table"
    assert rec.profile_height_km(rec.fs_mhz) == pytest.approx(rec.sat_alt_km, abs=0.01)


def test_the_o_trace_drops_the_zero_entries(rec):
    assert (rec.o_first, rec.o_last) == (296, 513)
    assert rec.o_spread_km == pytest.approx(11.25)
    f, r = rec.o_trace_mhz_km
    assert f.size == r.size and 10 < f.size < 513 - 296 + 1
    assert np.all(r > 0.0) and np.all(np.diff(f) > 0.0)
    assert f[0] == pytest.approx(rec.freq_mhz[296 - 150]) and r[0] == pytest.approx(982.5)
    assert rec.x_trace_mhz_km[0].size > 0 and rec.ground_returns in (True, False)


def test_a_failed_conclusion_is_flagged_not_raised():
    text = FIXTURE.read_text().replace("   0  SUCCESSFUL INVERSION", "  73  WARNING: THE F2 PEAK FOUND NOT REASONABLE")
    bad = tp.parse_topist(text)
    assert bad.conclusion_code == 73 and not bad.ok
    assert tp.parse_topist(FIXTURE.read_text()).ok


def test_the_ionogram_name_follows_from_the_profile_name():
    assert tp.os2_name("1976081T205850_ott_isis2_topist_avg_bin.asc") == "1976081T205850_OTT_isis2_tops_avg.os2bin"
    assert tp.stem("1976081T205850_ott_isis2_topist_avg_bin.asc") == "1976081T205850_ott"


def test_the_gyro_frequency_follows_the_dipole_cubic_law(rec):
    f_h, theta = rec.dipole_field(np.array([rec.sat_alt_km * 1e3, 600.0e3]))
    assert f_h[0] == pytest.approx(0.668e6)
    ratio = (tp.EARTH_RADIUS_KM + rec.sat_alt_km) / (tp.EARTH_RADIUS_KM + 600.0)
    assert f_h[1] == pytest.approx(0.668e6 * ratio**3, rel=1e-9)
    assert theta[0] == pytest.approx(np.radians(90.0 - 51.0)) and theta[1] == theta[0]


def test_the_source_is_registered_for_wp6_with_its_rights():
    from tss.data import SOURCES

    s = SOURCES["spdf_topist"]
    assert s.work_packages == ("WP6",) and "Reinisch" in s.citation and "public domain" in s.licence.lower()


def test_the_sample_fetcher_needs_the_candidates_list_and_does_not_reach_for_the_network(tmp_path, monkeypatch):
    import pytest

    from tss.data.base import FetchError

    monkeypatch.setenv("TSS_DATA_CACHE", str(tmp_path))
    with pytest.raises(FetchError, match="candidates.json"):
        tp.fetch_sample()
