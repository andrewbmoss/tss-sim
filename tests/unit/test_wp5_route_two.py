"""WP5 P6a, route two through the full chain (``tss.studies.wp5_route_two``)."""

from __future__ import annotations

import numpy as np
import pytest

from tss.studies import wp5_route_two as s

ALT_M = np.arange(9.0e4, 5.0e5 + 1.0, 500.0)
LAT, LON = 40.0, 0.0
HEADING = 0.3   # rad, clockwise from north


def _state(case: dict, dt_s: float):
    from tss.studies import wp4_campaign as w

    l0 = s.moved_truth("mid_day_max", case, dt_s, w_mps=25.0, lat_deg=LAT, lon_deg=LON, heading_rad=HEADING)
    return l0.state_at(LAT, LON, w.EPOCH, ALT_M)


def _case(name: str) -> dict:
    return next(c for c in s.cases() if c["name"] == name)


def test_the_default_set_is_the_size_the_plan_priced():
    jobs = s.pass_jobs(s.cases(), [120.0 / 2, 120.0, 264.0, 522.0])
    assert len(jobs) == len(set(jobs))
    assert len(jobs) == 23                       # per profile and seed; x 6 x 30 = 4,140 ionograms
    assert sum(1 for j in jobs if j[0] == "p1") == 3


def test_a_shifted_second_pass_sits_w_dt_higher():
    from tss.studies import wp4_campaign as w

    level = w._l0_for("mid_day_max").state_at(LAT, LON, w.EPOCH, ALT_M + 25.0 * 120.0)
    moved = _state(_case("shift"), 120.0)
    np.testing.assert_allclose(moved.extra["displacement_m"], 3000.0)
    above = ALT_M > 2.5e5
    np.testing.assert_allclose(moved.ne[above], w._l0_for("mid_day_max").state_at(
        LAT, LON, w.EPOCH, ALT_M - 3000.0).ne[above], rtol=1e-12)
    assert level.ne.shape == moved.ne.shape


@pytest.mark.parametrize("name, dx_m, tilt_deg", [("ramp1_16km", 16e3, 1.0), ("ramp3_32km", 32e3, 3.0),
                                                  ("ramp3_0km", 0.0, 3.0)])
def test_a_ramp_adds_the_pairing_offset_times_its_slope(name, dx_m, tilt_deg):
    moved = _state(_case(name), 60.0)
    expected = 25.0 * 60.0 + dx_m * np.tan(np.radians(tilt_deg))
    assert moved.extra.get("displacement_m", 0.0) == pytest.approx(expected, rel=2e-3)


def test_the_thick_case_stretches_the_layer():
    assert _state(_case("thick"), 60.0).extra["thickness_factor"] == pytest.approx(1.1)


def _record(z: np.ndarray, t: np.ndarray, *, sigma: float, rng_m: np.ndarray, start=("truth", "tracker")) -> dict:
    return {"t_m": t, "z_m": {k: z for k in start}, "sigma_m": {k: np.full(t.shape, sigma) for k in start},
            "range_m": rng_m, "freq_hz": np.linspace(3.0e6, 7.0e6, rng_m.size), "f0_hz": 0.0, "error": ""}


def _synthetic(noise_m: float, bias_m: float, n_seed: int, case: dict, dt: float) -> dict:
    """Passes whose retrieved heights are the truth, a common bias and independent noise."""
    rng = np.random.default_rng(5)
    t1 = np.linspace(3.0e5, 4.0e5, 25)
    dz = 25.0 * dt + case["offset_m"] * np.tan(np.radians(case["tilt_deg"]))
    out = {}
    for seed in range(1, n_seed + 1):
        for key, shift in ((("p1", case["tilt_deg"]), 0.0), (("p2", case["name"], dt), dz)):
            z = t1 + shift + bias_m + noise_m * rng.standard_normal(25)
            out[("mid_day_max", seed, key)] = _record(z, t1 + shift, sigma=noise_m, rng_m=np.full(5, 1.5e5 - shift))
    return out


def test_independent_noise_follows_the_formula_and_a_common_bias_cancels():
    case = _case("shift")
    rows = s.summarise(_synthetic(100.0, 4000.0, 200, case, 120.0), {}, [case], [120.0], w_mps=25.0,
                       rate_noise_mps=10.0, v_h_mps=7600.0)["pairs"]
    row = next(r for r in rows if r["start"] == "tracker")
    assert row["ratio_formula_mc"] == pytest.approx(1.0, abs=0.08)
    assert row["ratio_formula_linear"] == pytest.approx(1.0, abs=0.08)
    assert row["sigma_w_mps"] == pytest.approx(np.sqrt(2.0) * 100.0 / 120.0, rel=0.08)
    assert abs(row["mean_error_mps"]) < 0.05
    assert row["median_abs_mps"] < row["p90_abs_mps"] < row["p99_abs_mps"]
    assert abs(row["median_error_mps"]) < 0.05


def test_the_pairing_offset_is_an_error_of_the_drift():
    case = _case("ramp3_16km")
    row = s.summarise(_synthetic(1.0, 0.0, 3, case, 120.0), {}, [case], [120.0], w_mps=25.0,
                      rate_noise_mps=10.0, v_h_mps=7600.0)["pairs"][0]
    term = 16e3 * np.tan(np.radians(3.0)) / 120.0
    assert row["pairing_offset_term_mps"] == pytest.approx(term)
    assert row["median_drift_minus_w_mps"] == pytest.approx(term, rel=0.02)
    assert abs(row["mean_error_mps"]) < 0.05          # against the truth at the second pass's place it is none


def test_the_noise_free_pair_gives_the_differential_bias():
    case = _case("shift")
    free = _synthetic(0.0, 4000.0, 1, case, 60.0)
    rec = free[("mid_day_max", 1, ("p2", "shift", 60.0))]
    rec["z_m"] = {k: v + 30.0 for k, v in rec["z_m"].items()}
    rows = s.summarise({}, free, [case], [60.0], w_mps=25.0, rate_noise_mps=10.0, v_h_mps=7600.0)["noise_free"]
    assert [r["start"] for r in rows] == ["truth"]    # without noise the tracker has no floor to start from
    row = rows[0]
    assert row["median_abs_m"] == pytest.approx(30.0)
    assert row["mean_m"] == pytest.approx(30.0)


def test_the_tilt_of_each_pass_from_a_clean_pair():
    v = (7600.0 * np.cos(HEADING), 7600.0 * np.sin(HEADING))
    alpha, w_mps, dt = np.radians(3.0), 25.0, 120.0
    r = w_mps * np.cos(alpha) + 7600.0 * np.sin(alpha)
    a1, a2 = s.tilt_per_pass(dp_m=-w_mps * dt, dt_s=dt, rate1_mps=r, rate2_mps=r, velocity_mps=v)
    assert a1 == pytest.approx(3.0, abs=0.01)
    assert a2 == pytest.approx(3.0, abs=0.01)


@pytest.mark.parametrize("profile", ["mid_day_max", "mid_day_min", "mid_night_min", "eq_evening_max",
                                     "high_night", "smoke"])
def test_matched_frequencies_lie_between_the_spacecraft_and_the_peak(profile):
    from tss.constants import plasma_frequency
    from tss.studies import wp4_campaign as w

    lat, lt, *_ = w.PROFILES[profile]
    alt = np.arange(9.0e4, 5.0e5 + 1.0, 200.0)
    fn = plasma_frequency(w._l0_for(profile).state_at(lat, w._lon_for_local_time(lt), w.EPOCH, alt).ne)
    f = s.matched_frequencies_hz(profile, spacecraft_alt_m=5.0e5, n=25)
    assert f.size == 25 and np.all(np.diff(f) > 0)
    assert fn[-1] < f[0] < f[-1] < fn.max()      # also where the spacecraft is just above the peak


def test_the_change_of_virtual_range_is_taken_back_to_the_height_it_stands_for():
    f = np.linspace(2.0e6, 9.0e6, 8)
    mu = np.sqrt(np.clip(1.0 - (3.0e6 / f) ** 2, 0.0, None))
    first = np.full(8, 2.0e5)
    with np.errstate(divide="ignore"):
        second = np.where(f > 3.0e6, first - 3000.0 / np.where(mu > 0, mu, 1.0), np.nan)
    assert s.change_of_range_m(first, second, f, f0_hz=3.0e6) == pytest.approx(-3000.0)
    assert np.isnan(s.change_of_range_m(first, np.full(8, np.nan), f, f0_hz=3.0e6))


@pytest.mark.slow
def test_the_chain_follows_a_rigid_shift_with_no_noise():
    from tss.config import load_yaml, resolve_path

    config = load_yaml(resolve_path("default"))    # what `tss study` runs: the A1 stepped sweep
    opts = {**s.DEFAULTS}
    a = s.run_pass(("mid_day_max", 0, ("p1", 0.0)), config, opts, noise=False)
    b = s.run_pass(("mid_day_max", 0, ("p2", "shift", 120.0)), config, opts, noise=False)
    assert not a["error"] and not b["error"]
    d = (b["z_m"]["truth"] - a["z_m"]["truth"]) - (b["t_m"] - a["t_m"])
    assert np.count_nonzero(np.isfinite(d)) >= 15
    assert np.nanmedian(np.abs(d)) < 500.0
    assert np.nanmedian(b["t_m"] - a["t_m"]) == pytest.approx(3000.0, abs=20.0)


def test_the_route_two_figure_reads_the_pinned_run(tmp_path):
    from tss.config import repo_root
    from tss.figures import figures

    record = figures.FIGURES["wp5_route_two"]
    assert record.inputs == ("data/reference/wp6_startdefaults_route_two/wp5_route_two_pairs.csv",)
    rows = figures.read_table(repo_root() / record.inputs[0])
    got = figures.route_two_series(rows, "truth")
    assert got["dt_s"] == [60.0, 120.0, 264.0, 522.0]
    assert got["sigma_w_mps"][1] == pytest.approx(6.641, abs=0.01)
    assert got["formula_mps"][1] == pytest.approx(6.641 / 0.9096, abs=0.02)
    assert got["median_error_mps"][1] == pytest.approx(-0.225, abs=0.01)
    paths = record.draw(tmp_path)
    assert {p.suffix for p in paths} == {".pdf", ".png"} and all(p.stat().st_size > 1000 for p in paths)


def test_a_subset_of_cases_draws_the_same_tilt_rows_as_the_full_run():
    names = [c["name"] for c in s.cases()]
    assert len(names) >= 2
    pick = names[-1]
    case = _case(pick)
    rec = _synthetic(50.0, 0.0, 6, case, 120.0)
    kw = {"w_mps": 25.0, "rate_noise_mps": 10.0, "v_h_mps": 7600.0}
    alone = s.summarise(rec, {}, [case], [120.0], **kw)["tilt"]
    full = s.summarise(rec, {}, list(s.cases()), [120.0], **kw)["tilt"]
    a = [r for r in alone if r["case"] == pick]
    f = [r for r in full if r["case"] == pick]
    assert a and a == f


def test_a_checkpoint_keeps_finished_passes_drops_a_cut_record_and_refuses_another_run(tmp_path):
    import pickle

    path = tmp_path / "ck.pkl"
    with path.open("wb") as fh:
        pickle.dump({"key": "k1"}, fh)
        pickle.dump((0, {"a": np.arange(3)}), fh)
        pickle.dump((2, {"a": 5}), fh)
        fh.write(pickle.dumps((3, {"a": 6}))[:-4])          # cut short, as when the PC is switched off
    got = s._read_checkpoint(path, "k1")
    assert sorted(got) == [0, 2] and got[0]["a"].tolist() == [0, 1, 2]
    with pytest.raises(ValueError, match="different run"):
        s._read_checkpoint(path, "k2")
    assert s._read_checkpoint(tmp_path / "none.pkl", "k1") == {}


def test_the_checkpoint_key_ignores_workers_and_the_path_but_not_the_settings():
    base = {**s.DEFAULTS, "seeds": [1, 2]}
    key = s._checkpoint_key({}, base, 10)
    assert key == s._checkpoint_key({}, {**base, "workers": 4, "checkpoint": "x.pkl"}, 10)
    assert key != s._checkpoint_key({}, {**base, "configuration": "wp7_a1_900km_5m"}, 10)
    assert key != s._checkpoint_key({}, base, 11)


# -- the diagnostic option of WP7 (27 December 2026) -----------------------------------------


def test_the_true_trace_option_is_off_by_default_and_changes_the_key_when_on():
    assert s.DEFAULTS["truth_trace"] is False
    config = {"wp5_route_two": {}}
    on = {**s.DEFAULTS, "truth_trace": True}
    off = {**s.DEFAULTS}
    assert s._checkpoint_key(config, off, 10) != s._checkpoint_key(config, on, 10)


def test_the_true_trace_ionogram_keeps_the_frequencies_and_swaps_the_ranges():
    from tss.interfaces import EchoSet, Ionogram

    freq = np.array([2.0e6, 3.0e6, 4.0e6])
    iono = Ionogram(freq_hz=freq, virtual_range_m=np.array([[9.0e5, np.nan], [8.0e5, np.nan], [np.nan, np.nan]]),
                    snr_db=np.zeros((3, 2)), modes=("O", "X"), flags={"tracker": {"priors": {}}})
    e = EchoSet(freq_hz=np.array([2.0e6, 3.0e6, 4.0e6, 3.0e6]), mode=np.array(["O", "O", "O", "X"]),
                group_delay_s=np.array([2.0e-3, 3.0e-3, 4.0e-3, 2.5e-3]), amplitude_db=np.zeros(4),
                absorption_db=np.zeros(4))
    got = s.true_trace_ionogram(iono, e)
    np.testing.assert_array_equal(got.freq_hz, freq)
    assert got.flags == iono.flags and tuple(got.modes) == ("O", "X")
    c = 299792458.0
    np.testing.assert_allclose(got.virtual_range_m[:, 0], c * np.array([2.0e-3, 3.0e-3, 4.0e-3]) / 2.0)
    assert np.isnan(got.virtual_range_m[0, 1]) and got.virtual_range_m[1, 1] == pytest.approx(c * 2.5e-3 / 2.0)
