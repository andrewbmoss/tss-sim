"""The Wind/WAVES RAD1 data layer: the sample rule, the archive listing and the stand-in days (no network)."""

from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest

from tss.data import SOURCES
from tss.data import wind_waves as ww

FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "wind_waves" / "rad1_l2_1996_listing_excerpt.html"


def test_source_is_registered_with_provenance():
    src = SOURCES[ww.SOURCE]
    assert "WP12" in src.work_packages
    assert src.licence and src.citation and "Issautier" in src.acknowledgement


def test_user_agent_is_generic():
    ua = ww.USER_AGENT.lower()
    for word in ("utah", "state", "moss", "andrew", "@"):
        assert word not in ua


def test_parse_listing_takes_highest_version_and_only_this_product():
    html = FIXTURE.read_text(encoding="utf-8")
    l2 = ww.parse_listing(html, "l2")
    assert l2[date(1996, 1, 15)] == "wi_l2_wav_rad1_19960115_v01.cdf"
    assert l2[date(1996, 1, 16)] == "wi_l2_wav_rad1_19960116_v02.cdf"      # v02 beats v01
    assert date(1996, 1, 17) not in l2                                   # an L3 file is not an L2 day
    assert len(l2) == 2                                                  # 30 February and the readme are dropped
    l3 = ww.parse_listing(html, "l3df")
    assert list(l3) == [date(1996, 1, 17)]


def test_nominal_days_rule():
    days = ww.nominal_days()
    assert len(days) == len(set(days)) == 125
    assert days == sorted(days)
    assert days[0] == date(1995, 10, 15) and days[-1] == date(2025, 10, 15)
    # 2008 and 2009 monthly, 1996 to 2000 every second month, elsewhere three a year
    assert sum(d.year == 2009 for d in days) == 12
    assert sum(d.year == 1998 for d in days) == 6
    assert sum(d.year == 2015 for d in days) == 3
    # before the first break of the X antenna there are enough days for the absolute chain
    assert sum(d < date(2000, 8, 4) for d in days) >= 30


def test_pick_days_uses_nearest_and_reports_missing():
    avail = {date(1996, 3, 25), date(1996, 1, 15), date(1996, 5, 13)}
    wanted = [date(1996, 1, 15), date(1996, 3, 15), date(1996, 5, 15), date(1996, 7, 15)]
    picked = dict(ww.pick_days(wanted, avail))
    assert picked[date(1996, 1, 15)] == date(1996, 1, 15)
    assert picked[date(1996, 3, 15)] == date(1996, 3, 25)       # ten days later is inside the window
    assert picked[date(1996, 5, 15)] == date(1996, 5, 13)
    assert picked[date(1996, 7, 15)] is None


def test_pick_days_earlier_day_wins_a_tie():
    picked = dict(ww.pick_days([date(2009, 6, 15)], {date(2009, 6, 14), date(2009, 6, 16)}))
    assert picked[date(2009, 6, 15)] == date(2009, 6, 14)


def test_paths_and_urls():
    url = ww.day_url("l2", 2009, "wi_l2_wav_rad1_20090615_v01.cdf")
    assert url == "https://cdaweb.gsfc.nasa.gov/sp_phys/data/wind/waves/rad1_l2/2009/wi_l2_wav_rad1_20090615_v01.cdf"
    assert ww.SPIN_PERIOD_S == pytest.approx(2.8629)
