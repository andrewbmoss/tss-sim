"""Phase A2 of the oblique-echo plan: the comparison logic of the PHaRLAP wall-echo study (no MATLAB needed)."""

from __future__ import annotations

import math

import numpy as np
from tests.unit.test_l1_offvertical import _platform, _state

from tss.constants import C_LIGHT
from tss.l1_propagation import offvertical as ov
from tss.studies import oblique_a2 as a2


def test_agreement_follows_the_v2_rule():
    # within one cell (1 km above 3 MHz)
    assert a2.agreement(100.0, 100.8, 5.0, 1.0e-3)["agrees"]
    # beyond a cell but within one A1 step: 5 km at 1 km/kHz is 5 kHz, the step at 5 MHz is 150 kHz
    ag = a2.agreement(100.0, 105.0, 5.0, 1.0e-3)
    assert ag["agrees"] and not ag["within_cell"] and math.isclose(ag["eq_shift_khz"], 5.0)
    # far beyond both
    assert not a2.agreement(100.0, 300.0, 5.0, 1.0e-3)["agrees"]
    # echo in one tier only is a disagreement, no echo in both is an agreement
    one = a2.agreement(100.0, math.nan, 5.0, 1.0e-3)
    assert one["only_a1"] and not one["agrees"]
    assert a2.agreement(math.nan, math.nan, 5.0, math.nan)["agrees"]


def test_the_band_frequencies_bracket_the_echo_band():
    f = a2.band_frequencies_mhz(3.5, 10.0)
    assert f.size == a2.N_BAND + 2 and f[0] < 3.5 and f[-1] > 3.5 * math.sqrt(10.0)
    assert np.all(np.diff(f) > 0)


def test_the_request_tag_is_stable_and_follows_the_content():
    state = _state()
    structs = [{"id": "a", "distance_km": 50.0, "scale_length_km": 10.0, "ratio": 10.0}]
    r1, c1 = a2.build_request("p", structs, [3.0, 4.0], state, 0.0)
    r2, _ = a2.build_request("p", structs, [3.0, 4.0], state, 0.0)
    r3, _ = a2.build_request("p", structs, [3.0, 5.0], state, 0.0)
    assert r1["tag"] == r2["tag"] != r3["tag"] and len(r1["tag"]) == 8
    assert c1.startswith("alt_km,ne_m3\n") and r1["profile_file"].endswith(r1["tag"] + ".csv")


def test_a_fan_that_reproduces_a1_agrees_everywhere_and_a_missing_echo_does_not():
    state, plat = _state(), _platform()
    struct = {"id": "w", "distance_km": 50.0, "scale_length_km": 10.0, "ratio": 10.0}
    from tss.l1_propagation.base import plasma_frequency_at

    fn = float(plasma_frequency_at(state, plat.alt_m)) / 1e6
    freqs = a2.band_frequencies_mhz(fn, 10.0)
    wall = ov.BubbleWall(distance_m=50.0e3, scale_length_m=10.0e3, density_ratio=10.0)
    e = ov.off_vertical_echoes(state, plat, freqs * 1e6, structure=wall)
    a1 = {round(float(f) / 1e6, 6): 0.5 * C_LIGHT * float(d) / 1e3 for f, d in zip(e.freq_hz, e.group_delay_s, strict=True)}
    fan = [{"structure_id": "w", "freq_mhz": float(f), "status": 0 if round(float(f), 6) in a1 else 1, "el_deg": -8.0,
            "one_way_km": a1.get(round(float(f), 6), math.nan), "east_turn_km": 50.0, "miss_km": 0.0, "n_rays": 10, "n_roots": 1}
           for f in freqs]
    rows = a2.compare("p", state, plat, struct, fan)
    assert sum(r["both"] for r in rows) > 10
    assert all(r["agrees"] for r in rows)
    assert all(math.isclose(r["pharlap_aoa_from_nadir_deg"], 82.0) for r in rows if r["both"])
    broken = [dict(r) for r in fan]
    k = next(i for i, r in enumerate(rows) if r["both"])
    broken[k]["status"] = 1
    rows2 = a2.compare("p", state, plat, struct, broken)
    assert rows2[k]["only_a1"] and not rows2[k]["agrees"]
    s = a2.summarise(rows)
    assert s["agree_of_both"] == 1.0 and s["only_a1"] == 0
