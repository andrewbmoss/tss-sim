"""The tracker's ``no_echo_reject`` switch: no trace is reported where the O path does not run along an echo."""

from __future__ import annotations

import numpy as np

from tss.data.isis_os2 import Os2Ionogram
from tss.l3_signal import isis_tracking as it
from tss.l3_signal.tracker import (
    Q_REJECTED,
    TrackerSettings,
    longest_echo_run,
    settings_from,
    settings_record,
)
from tss.studies import isr_no_echo

ON = TrackerSettings(no_echo_reject=True)
KEYS = {"no_echo_reject", "no_echo_run", "no_echo_snr_db", "no_echo_near_m"}


def _trace(snr_db, n=20):
    return (np.linspace(1.0e6, 6.0e6, n), np.full(n, 900.0e3), np.full(n, float(snr_db)), np.zeros(n, dtype=int))


def test_off_by_default_and_left_out_of_the_record():
    s = TrackerSettings()
    assert s.no_echo_reject is False
    assert not KEYS & set(settings_record(s))
    assert not KEYS & set(settings_record(settings_from(**it.ISIS_SETTINGS)))
    assert KEYS <= set(settings_record(ON))


def test_counts_the_longest_run_of_strong_samples():
    freq, rng, snr, qual = _trace(3.0)
    snr[2:6] = 40.0
    snr[9:16] = 40.0
    assert longest_echo_run(freq, rng, snr, qual, ON) == 7


def test_lone_strong_samples_in_noise_do_not_add_up():
    freq, rng, snr, qual = _trace(3.0)
    snr[::2] = 40.0
    assert longest_echo_run(freq, rng, snr, qual, ON) == 1


def test_a_column_with_no_sample_is_passed_over():
    freq, rng, snr, qual = _trace(40.0)
    rng[10] = np.nan
    qual[5] = Q_REJECTED
    assert longest_echo_run(freq, rng, snr, qual, ON) == 18


def test_strong_resonances_at_near_range_do_not_count():
    freq, rng, snr, qual = _trace(40.0)
    rng[:] = 45.0e3
    assert longest_echo_run(freq, rng, snr, qual, ON) == 0


def _ionogram(*, echo: bool):
    """60 swept lines from 1 to 7 MHz over noise and, if asked, a trace."""
    freq = np.concatenate([[0.25], np.geomspace(1.0, 7.0, 60)])
    amp = np.random.default_rng(3).integers(20, 40, (freq.size, 228)).astype(np.uint8)
    if echo:
        for i, f in enumerate(freq[1:], start=1):
            amp[i, int(40 + 20 * (f / 7.0) ** 2)] = 250
    return Os2Ionogram(
        year=78, doy=134, hour=0, minute=0, second=0.0, lmt_hour=0, lmt_minute=0, lat_deg=45.0, lon_deg=-75.0,
        alt_km=1400.0, gyro_mhz=0.8, dip_deg=70, zenith_deg=40, sunlit=1, first_swept=2, delay_ms=0.1 * np.arange(228),
        range_km=15.0 * np.arange(228), scan_time=0.03 * np.arange(freq.size), freq_mhz=freq, amplitude=amp)


def test_an_ionogram_of_noise_gives_no_trace_and_no_fit():
    ion = _ionogram(echo=False)
    res = it.track_ionogram(ion, ion.dipole_field, no_echo_reject=True)
    assert res.info["no_echo"] is True
    assert res.info["echo_run"] < 5
    assert res.info["cusp"] is None
    assert not np.isfinite(res.range_m).any()
    assert res.info["n_o"] == 0 and res.info["n_x"] == 0


def test_an_echo_is_kept_as_it_was():
    ion = _ionogram(echo=True)
    off = it.track_ionogram(ion, ion.dipole_field)
    on = it.track_ionogram(ion, ion.dipole_field, no_echo_reject=True)
    assert on.info["no_echo"] is False
    assert "no_echo" not in off.info and "echo_run" not in off.info
    np.testing.assert_array_equal(on.range_m, off.range_m)


def test_study_halves_are_whole_passes():
    rows = [{"satellite": "isis1", "day": d, "radar": "Millstone"} for d in ("a", "a", "b", "c")]
    isr_no_echo.mark_halves(rows)
    assert [r["half"] for r in rows] == ["design", "design", "test", "design"]


def test_study_counts():
    def row(has, rejected, fof2=3.0, half="test"):
        return {"tracker": "f4", "half": half, "has_echo": has, "rejected": rejected, "share_on_echo": 0.9,
                "tracked_samples": 10, "fof2_off_mhz": fof2}

    m = isr_no_echo.summarise([row(1, 0), row(1, 1), row(0, 1), row(0, 0, half="design"),
                               row(0, 0, fof2=float("nan"))])["f4"]
    assert m["all"] == {"with_echo": 2, "with_echo_rejected": 1, "without_echo": 3, "without_echo_rejected": 1,
                        "without_echo_given_a_fof2_off": 2, "without_echo_given_a_fof2_on": 1}
    assert m["design"]["without_echo"] == 1 and m["test"]["with_echo"] == 2
    assert m["rejected_with_echo"]["n"] == 1
