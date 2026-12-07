"""The tracker on a digitised ISIS-2 ionogram (WP6, scaled-F2 test): the adapter and what it does on an image of known truth.

The synthetic ionogram has 8-bit log-exponential noise and one O trace of known range.  What the tracker calls O has to lie
on the truth, and the two modes together have to cover it.  The test does *not* require that all of it is called O: with
one trace in the image, the tracker's self-consistency labelling gives the later part to X, which the scaled-F2 test reports
as a limit of the tracker on a real ionogram (it assumes both modes are seen).
"""

from __future__ import annotations

import numpy as np
import pytest

from tss.data import isis_os2 as os2
from tss.l3_signal import isis_tracking as it


def _ionogram(seed: int = 5, nf: int = 220, nr: int = 223):
    rng = np.random.default_rng(seed)
    f = 0.5 * (20.0 / 0.5) ** (np.arange(nf) / (nf - 1))
    sigma_counts = 14.8
    noise_db = 10.0 * np.log10(rng.exponential(size=(nf, nr)))
    counts = 60.0 + sigma_counts * (noise_db - np.median(noise_db)) / it.NOISE_SIGMA_DB
    fo = 6.0
    ro = np.where(f < 3.0, 600.0 + 600.0 * (1.0 - np.exp(-(f - 1.0) / 0.8)), 1200.0 + 60.0 * (f - 3.0) / 3.0)
    truth = np.full(nf, -1)
    for i in range(nf):
        if f[i] > 1.02 and f[i] <= fo:
            j = int(round(ro[i] / 15.0))
            counts[i, j] += 30.0 / 0.376
            counts[i, j - 1] += 15.0 / 0.376
            truth[i] = j
    ion = os2.Os2Ionogram(
        year=76, doy=81, hour=0, minute=0, second=0.0, lmt_hour=0, lmt_minute=0, lat_deg=40.0, lon_deg=0.0, alt_km=1400.0, gyro_mhz=0.7,
        dip_deg=-60, zenith_deg=40, sunlit=1, first_swept=1, delay_ms=0.1 * np.arange(nr), range_km=15.0 * np.arange(nr),
        scan_time=np.arange(nf) * 0.1, freq_mhz=f, amplitude=np.clip(np.round(counts), 0, 255).astype(np.uint8))
    return ion, truth


def test_each_column_is_scaled_so_that_its_noise_spread_is_the_tracker_assumes():
    ion, _ = _ionogram()
    spectra, cfars, scale = it.columns_from_ionogram(ion, f_min_mhz=0.5)
    assert len(spectra) == len(cfars) == ion.freq_mhz.size
    snr = np.array([s.power_db[0] - c.noise_floor_db for s, c in zip(spectra, cfars, strict=True)])
    lower = snr[:, :60][snr[:, :60] < np.median(snr[:, :60])]
    assert np.median(snr) == pytest.approx(-it.MEDIAN_TO_MEAN_DB, abs=0.4)       # the floor is 1.6 dB over the median
    assert scale["noise_sigma_counts_median"] == pytest.approx(14.8, rel=0.15) and lower.size > 1000


def test_scan_lines_under_the_lowest_frequency_are_left_out():
    ion, _ = _ionogram()
    spectra, _, _ = it.columns_from_ionogram(ion, f_min_mhz=2.0)
    assert min(s.centre_frequency_hz for s in spectra) >= 2.0e6 and len(spectra) < ion.freq_mhz.size


def test_the_detector_report_is_the_cells_over_the_design_snr():
    ion, truth = _ionogram()
    spectra, cfars, _ = it.columns_from_ionogram(ion)
    i = int(np.flatnonzero(truth >= 0)[40])
    assert cfars[i].mask[truth[i]] and cfars[i].mask.sum() < 12


def test_what_the_tracker_calls_o_lies_on_the_truth_and_the_modes_together_cover_it():
    ion, truth = _ionogram()
    res = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    cells = res.range_m / 15.0e3
    on = truth >= 0
    o_ok = np.isfinite(cells[:, 0]) & on
    assert o_ok.sum() >= 20 and np.mean(np.abs(cells[o_ok, 0] - truth[o_ok]) <= 1.5) >= 0.95
    either = (np.abs(cells[:, 0] - truth) <= 1.5) | (np.abs(cells[:, 1] - truth) <= 1.5)
    assert either[on].mean() >= 0.9
    assert res.info["adapter"]["changed_settings"]["grid_m"] == 15.0e3 and res.info["settings"]["dispersion_correction"] is False


def test_the_plasma_frequency_at_the_satellite_is_found_from_the_trace_start():
    ion, _ = _ionogram()
    res = it.track_ionogram(ion, ion.dipole_field, ground_min_frac_hsat=9.0)
    assert res.info["priors"]["f_n_hz"] == pytest.approx(1.02e6, rel=0.05)
