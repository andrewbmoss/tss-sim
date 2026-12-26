"""The Zawdie et al. (2017) Fig. 1 replication: the arithmetic, on a synthetic profile (WP8, V3).  No MATLAB is run."""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pytest

from tss.constants import C_LIGHT, plasma_frequency
from tss.l1_propagation.absorption import absorption_coefficient
from tss.studies import StudyInputMissing
from tss.studies import zawdie_absorption as z


class _Manifest:
    def __init__(self) -> None:
        self.inputs: list[str] = []

    def add_input(self, path, role=""):  # noqa: ANN001
        self.inputs.append(str(path))


def synthetic(peak_ne: float = 5.0e11) -> dict[str, np.ndarray]:
    h = z.START_KM + z.STEP_KM * np.arange(z.COUNT)
    zz = (h - 250.0) / 50.0
    ne = peak_ne * np.exp(0.5 * (1.0 - zz - np.exp(-zz))) + 1.0e9 * np.exp(-((h - 100.0) / 20.0) ** 2)
    return {
        "alt_km": h, "ne_m3": ne, "tn_iri_k": np.full_like(h, 900.0), "ti_k": np.full_like(h, 900.0),
        "te_k": np.full_like(h, 1000.0), "n_n2_cm3": 1e13 * np.exp(-(h - 100.0) / 8.0),
        "n_o2_cm3": 3e12 * np.exp(-(h - 100.0) / 8.0), "n_o_cm3": 5e11 * np.exp(-(h - 100.0) / 15.0),
        "n_he_cm3": 1e7 * np.ones_like(h), "n_h_cm3": 1e5 * np.ones_like(h), "tn_msis_k": np.full_like(h, 900.0),
    }


def write_profile(path: Path, p: dict[str, np.ndarray]) -> None:
    names = list(p)
    rows = [",".join(names)] + [",".join(f"{p[n][i]:.8e}" for n in names) for i in range(p["alt_km"].size)]
    path.write_text("\n".join(rows) + "\n", encoding="utf-8")


def test_the_electron_neutral_term_dominates_in_the_d_and_e_regions_and_not_in_the_topside():
    p = synthetic()
    nu_ei, nu_en = z.collisions(p)
    i100, i400 = int(np.argmin(abs(p["alt_km"] - 100.0))), int(np.argmin(abs(p["alt_km"] - 400.0)))
    assert nu_en[i100] > 10.0 * nu_ei[i100]
    assert nu_en[i400] < nu_ei[i400]


def test_the_reflection_height_is_where_the_plasma_frequency_reaches_the_sounding_frequency():
    p = synthetic()
    h = z.reflection_km(p["alt_km"], p["ne_m3"], z.F_HZ)
    fp = plasma_frequency(np.interp(h, p["alt_km"], p["ne_m3"])) / 1e6
    assert abs(fp - 5.0) < 0.01
    assert h < 250.0                                    # on the bottom side of the peak


def test_the_x_cutoff_is_below_the_o_cutoff():
    p = synthetic()
    f_h = np.full_like(p["alt_km"], 1.0e6)
    assert z.reflection_km(p["alt_km"], p["ne_m3"], z.F_HZ, f_h) < z.reflection_km(p["alt_km"], p["ne_m3"], z.F_HZ)


def test_a_layer_with_no_reflection_returns_nan():
    p = synthetic(peak_ne=1.0e11)                       # fp max 2.8 MHz
    assert math.isnan(z.reflection_km(p["alt_km"], p["ne_m3"], z.F_HZ))


def test_a_uniform_slab_integrates_to_the_coefficient_times_its_length():
    h = np.arange(65.0, 101.0, 1.0)
    ne = np.full_like(h, 1.0e9)
    nu = np.full_like(h, 1.0e6)
    _, _, total = z.absorption_profile(h, ne, nu, z.F_HZ, 100.0)
    expect = float(absorption_coefficient(z.F_HZ, 1.0e9, 1.0e6)) * 35.0e3 * z.NEPER_TO_DB
    assert abs(total / expect - 1.0) < 1e-6
    assert C_LIGHT > 0


def test_adding_the_electron_neutral_term_raises_the_absorption():
    p = synthetic()
    b = np.full_like(p["alt_km"], 4.0e-5)
    on, off = z.analyse(p, b, with_en=True), z.analyse(p, b, with_en=False)
    assert on["o_one_way_db"] > off["o_one_way_db"]
    assert abs(on["share_d"] + on["share_e"] + on["share_f"] - 1.0) < 1e-6
    assert on["x_one_way_db"] < on["o_one_way_db"]      # the X wave turns lower and has less path


def test_the_rule_is_reproduced_then_differs_then_not_reproduced():
    assert z.classify(44.0, (44.5, 2.0), "factor") == "reproduced"
    assert z.classify(60.0, (44.5, 2.0), "factor") == "differs, cause not isolated"
    assert z.classify(120.0, (44.5, 2.0), "factor") == "not reproduced"
    assert z.classify(185.0, (175.0, 5.0), "km") == "differs, cause not isolated"
    assert z.classify(260.0, (175.0, 5.0), "km") == "not reproduced"
    assert z.classify(math.nan, (175.0, 5.0), "km") == "not reproduced"


def test_the_request_is_the_same_every_time():
    assert z.request_for() == z.request_for()
    assert len(z.request_for()["tag"]) == 8
    names = [pt["name"] for pt in z.request_for()["points"]]
    assert len(names) == 12 and z.PRIMARY["day"] in names and z.PRIMARY["night"] in names


def test_the_study_stops_with_instructions_when_the_profiles_are_missing(tmp_path):
    with pytest.raises(StudyInputMissing):
        z.run(tmp_path / "out", config={"zawdie_absorption": {"bridge_dir": str(tmp_path / "bridge")}}, manifest=_Manifest())
    assert (tmp_path / "bridge" / "python" / f"zawdie_request_{z.request_for()['tag']}.json").is_file()


def test_the_study_runs_on_synthetic_profiles_and_a_night_that_does_not_reflect_is_not_reproduced(tmp_path):
    bridge = tmp_path / "bridge"
    (bridge / "matlab").mkdir(parents=True)
    tag = z.request_for()["tag"]
    for c in z.CASES:
        peak = 1.0e11 if c[0] == z.PRIMARY["night"] else 5.0e11
        write_profile(bridge / "matlab" / f"zawdie_profile_{tag}_{c[0]}.csv", synthetic(peak))
    res = z.run(tmp_path / "out", config={"zawdie_absorption": {"bridge_dir": str(bridge)}}, manifest=_Manifest())
    assert (tmp_path / "out" / "zawdie_absorption.json").is_file()
    assert "Sweep over the local hour" in res.summary
    assert res.metrics["items"] == len(z.PAPER["day"]) + len(z.PAPER["night"])
    import json

    rows = json.loads((tmp_path / "out" / "zawdie_absorption.json").read_text())["rows"]
    night = [r for r in rows if r["period"] == "night"]
    assert night and all(r["outcome"] == "not reproduced" for r in night if r["unit"] != "")
    assert any("does not reach its cutoff" in r["note"] for r in night)


def test_the_paper_profile_diagnostic_brackets_its_middle_value_and_has_the_d_e_f_shape():
    d = z.paper_profile_diagnostic()
    assert d["round_trip_db_low"] < d["round_trip_db"] < d["round_trip_db_high"]
    assert d["e_peak_db_per_km_low"] < d["e_peak_db_per_km"] < d["e_peak_db_per_km_high"]
    assert 90.0 <= d["e_peak_km"] <= 100.0
    assert d["ratio_total"] > 1.0 and d["ratio_e_peak"] > 1.0     # the paper's value is above the field-free coefficient's
