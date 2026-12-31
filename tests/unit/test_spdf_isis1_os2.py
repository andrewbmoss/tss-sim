"""WP12 P4: the ISIS-1 ionogram listing reader and fetchers (``spdf_isis1_os2``), with no network."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path

import pytest

from tss.data import spdf_isis1_os2 as m
from tss.data.base import SOURCES, FetchError

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "spdf_isis1_os2" / "listing_sample.html"


def test_the_time_in_a_file_name_is_day_of_year_and_clock():
    t = m.file_time("1970003T013708_ott_isis1_tops_avg.os2bin")
    assert t == datetime(1970, 1, 3, 1, 37, 8, tzinfo=timezone.utc)
    with pytest.raises(ValueError):
        m.file_time("not_an_ionogram.txt")


def test_the_listing_keeps_only_ionograms_with_their_sizes():
    lst = m.parse_listing(FIXTURE.read_text(encoding="utf-8"), "OTT_45N_284E", 1970)
    assert [e.name[:14] for e in lst.entries] == ["1970003T013708", "1970003T013739", "1970185T021042"]
    assert [e.size_bytes for e in lst.entries] == [328 * 1024, 224 * 1024, round(1.2 * 1024**2)]
    assert lst.entries[0].station_code == "ott"
    start = datetime(1970, 1, 3, tzinfo=timezone.utc)
    stop = datetime(1970, 1, 4, tzinfo=timezone.utc)
    assert len(lst.between(start, stop)) == 2


def test_the_years_of_a_station_listing():
    html = '<a href="1969/">1969/</a> <a href="1970/">1970/</a> <a href="?C=N;O=D">x</a>'
    assert m.parse_years(html) == [1969, 1970]


def test_urls_follow_the_archive_layout():
    assert m.listing_url("OTT_45N_284E", 1970) == (
        "https://spdf.gsfc.nasa.gov/pub/data/isis/topside_sounder/ionogram_os2bin/OTT_45N_284E/isis1/1970/")
    assert m.ionogram_url("OTT_45N_284E", 1970, "x.os2bin").endswith("/isis1/1970/x.os2bin")


def test_fetching_goes_through_the_cache_with_a_generic_agent(tmp_path, monkeypatch):
    calls = []

    def fake_download(url, dest, **kw):
        calls.append((url, Path(dest), kw))
        Path(dest).parent.mkdir(parents=True, exist_ok=True)
        Path(dest).write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
        return Path(dest)

    monkeypatch.setenv("TSS_DATA_CACHE", str(tmp_path))
    monkeypatch.setattr(m.cache, "download", fake_download)
    lst = m.fetch_listing("OTT_45N_284E", 1970)
    assert len(lst.entries) == 3
    url, dest, kw = calls[0]
    assert url.endswith("/OTT_45N_284E/isis1/1970/")
    assert dest.parent.name == "listings"
    assert kw["headers"] == {"User-Agent": "research-data-client/1.0"}
    assert kw["min_interval_s"] >= 3.0
    m.fetch_ionogram("OTT_45N_284E", 1970, "1970003T013708_ott_isis1_tops_avg.os2bin")
    assert calls[1][1].parent.name == "os2"
    with pytest.raises(FetchError):
        m.fetch_ionogram("OTT_45N_284E", 1970, "../etc/passwd")


def test_the_user_agent_carries_no_identity():
    ua = m.USER_AGENT.lower()
    assert "utah" not in ua and "@" not in ua and "moss" not in ua


def test_the_source_is_registered_for_wp12_with_its_rights():
    s = SOURCES[m.SOURCE]
    assert s.work_packages == ("WP12",)
    assert "Public domain" in s.licence
    assert "Benson" in s.citation
