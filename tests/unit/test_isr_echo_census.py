"""The radar census: classes, the echo rule, the on-echo share, the summary and a run on two synthetic files."""

from __future__ import annotations

import csv
import math

import numpy as np

from tss.data.isis_os2 import Os2Ionogram, encode_os2
from tss.provenance import file_digest
from tss.studies import isr_echo_census as census


def test_classify():
    nan = float("nan")
    assert census.classify(False, nan, 8.0, nan, 0.85) == census.NO_FREQUENCIES
    assert census.classify(True, 7.0, 8.0, 10.0, 0.85) == census.REACHES
    assert census.classify(True, 6.0, 8.0, 10.0, 0.85) == census.ENDS_BELOW
    assert census.classify(True, nan, 8.0, 10.0, 0.85) == census.NO_ECHO
    assert census.classify(True, 4.0, 8.0, 4.0, 0.85) == census.SWEEP_SHORT
    assert census.classify(True, nan, 8.0, 4.0, 0.85) == census.SWEEP_SHORT


def test_coherent_echo_keeps_a_trace_and_drops_noise_streaks_and_lines():
    rng_km = np.arange(0.0, 3000.0, 15.0)
    img = np.random.default_rng(1).normal(0.0, 1.0, (200, rng_km.size))
    img[40:100, 80] += 30.0          # a trace across 30 % of the frequencies, at 1200 km
    img[20, :] += 30.0               # interference: a whole column
    img[:, 150] += 30.0              # a calibration line: one range at every frequency
    img[190, 100] += 30.0            # a lone strong cell
    img[40:160, 5] += 30.0           # echo nearer than NEAR_KM
    mask = census.coherent_echo(img, rng_km)
    assert mask[45:95, 80].all()
    assert not mask[20].any()
    assert not mask[:, 150].any()
    assert not mask[190, 100]
    assert not mask[:, 5].any()


def test_on_echo_share_counts_samples_beyond_the_near_range():
    freq = np.arange(1.0, 6.0)
    rng_km = np.arange(0.0, 3000.0, 15.0)
    mask = np.zeros((freq.size, rng_km.size), dtype=bool)
    mask[:, 80] = True               # 1200 km
    n, share = census.on_echo_share(freq, np.array([100.0, 1200.0, 1230.0, 2000.0, np.nan]), mask, freq, rng_km)
    assert n == 3
    assert share == 2 / 3


def _row(**over):
    row = {"satellite": "isis1", "time_utc": "1978-05-14T00:00:00", "radar": "Millstone", "radar_fof2_mhz": 8.0,
           "echo_end_mhz": 7.5, "data_class": census.REACHES, "tracked_end_mhz": 7.4, "share_on_echo": 0.9,
           "tracker_fof2_mhz": 9.0}
    return {**row, **over}


def test_summarise():
    nan = float("nan")
    rows = [_row(),
            _row(echo_end_mhz=nan, data_class=census.NO_ECHO, share_on_echo=0.1, tracker_fof2_mhz=3.0),
            _row(satellite="isis2", echo_end_mhz=nan, data_class=census.NO_FREQUENCIES, tracked_end_mhz=nan,
                 share_on_echo=nan, tracker_fof2_mhz=nan)]
    m = census.summarise(rows, 0.85)
    assert m["classes"][census.REACHES] == 1
    assert m["echo"]["n"] == 1 and m["echo"]["n_end_and_share"] == 1
    assert m["no_echo_with_data"] == {"n": 1, "n_given_a_fof2": 1, "median_share_on_echo": 0.1}
    assert m["fof2_over_tracked_end"] == {"n": 1, "n_more_than_15pct_above": 1}
    assert m["reaching_fof2_vs_radar"] == {"within": 1}


def _os2(path, *, echo: bool):
    """A small ionogram file: 60 swept lines from 1 to 7 MHz and, if asked, a trace."""
    n_r = 228
    freq = np.concatenate([[0.25], np.geomspace(1.0, 7.0, 60)])
    amp = np.random.default_rng(3).integers(20, 40, (freq.size, n_r)).astype(np.uint8)
    if echo:
        for i, f in enumerate(freq[1:], start=1):
            amp[i, int(40 + 20 * (f / 7.0) ** 2)] = 250
    ion = Os2Ionogram(
        year=78, doy=134, hour=0, minute=0, second=0.0, lmt_hour=0, lmt_minute=0, lat_deg=45.0, lon_deg=-75.0,
        alt_km=1400.0, gyro_mhz=0.8, dip_deg=70, zenith_deg=40, sunlit=1, first_swept=2, delay_ms=0.1 * np.arange(n_r),
        range_km=15.0 * np.arange(n_r), scan_time=0.03 * np.arange(freq.size), freq_mhz=freq, amplitude=amp)
    path.write_bytes(encode_os2(ion))


def test_run_on_synthetic_files(tmp_path):
    from tss.provenance import Manifest

    data = tmp_path / "data"
    data.mkdir()
    cases = []
    for name, echo in (("1978134T000000_a_isis2_tops_avg.os2bin", True),
                       ("1978134T000100_a_isis2_tops_avg.os2bin", False)):
        _os2(data / name, echo=echo)
        cases.append({"satellite": "isis2", "file": name, "station_dir": "a", "year": "1978",
                      "sha256": file_digest(data / name), "radar": "Millstone", "distance_km": "100",
                      "time_utc": "1978-05-14T00:00:00", "experiment_url": "",
                      "radar_nmf2_m3": "6.0e11", "echo_end_mhz": "7.0" if echo else ""})
    table = tmp_path / "cases.csv"
    with table.open("w", newline="", encoding="utf-8") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(cases[0]))
        wr.writeheader()
        wr.writerows(cases)
    out = tmp_path / "out"
    out.mkdir()
    config = {"isr_echo_census": {"cases": str(table), "data_dir": str(data), "workers": 1}}
    result = census.run(out, config=config, manifest=Manifest(study="isr_echo_census", config=config, notes="",
                                                              tiers={}, seed=0))
    assert result.metrics["n"] == 2
    assert result.metrics["classes"][census.REACHES] == 1
    assert result.metrics["classes"][census.NO_ECHO] == 1
    with (out / "census.csv").open(newline="", encoding="utf-8") as fh:
        rows = list(csv.DictReader(fh))
    assert float(rows[0]["share_on_echo"]) > 0.8
    assert math.isclose(float(rows[0]["sweep_top_mhz"]), 7.0, abs_tol=0.01)
