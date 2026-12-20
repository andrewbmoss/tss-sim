"""The M3 figures (``c3_m3``, ``c3_halo``, ``c3_budget``, ``c3_multifreq``), from small made-up tables."""

from __future__ import annotations

import io

import pytest

from tss.figures import FIGURES, figures, regenerate

M3_COLUMNS = "tau_c_s,level_db,estimator,role,echoes,formed_pct,rms_over_bound,outlier_pct,rms_over_bound_inliers"
HALO_COLUMNS = ("level_db,halo,halo_ratio,estimator,n,detected,formed,median_abs_err_mps,rms_mps,robust_mps,"
                "bias_mps,over_10mps_pct,over_50mps_pct")
BUDGET_COLUMNS = ("f_mhz,p_group_km,fading,mu_sat,width_s,sigma_t0_s,overflight_mps,doppler_mps,oscillator_mps,"
                  "ephemeris_mps,range_scale_mps,total_mps,oscillator_shared_mps,total_shared_mps")


def _write(path, header, rows):
    path.write_text("\n".join([header, *(",".join(str(v) for v in row) for row in rows)]) + "\n", encoding="utf-8")
    return path


@pytest.fixture
def m3_csv(tmp_path):
    rows = []
    for tau in ("none", "0.1", "0.5", "1.0"):
        for level, formed in (("0.0", 5.0), ("5.0", 1.0), ("10.0", 40.0), ("20.0", 90.0), ("link", 100.0)):
            for est in ("joint_fading", "pinned", "joint"):
                rows.append((tau, level, est, "scored", 900, formed, 1.3, 2.0, 1.1))
    return _write(tmp_path / "m3.csv", M3_COLUMNS, rows)


@pytest.fixture
def halo_csv(tmp_path):
    rows = []
    for level in ("10.0", "20.0"):
        for halo, ratio in (("none", "nan"), ("K10", "2.0"), ("K10", "4.0"), ("K3", "2.0"), ("K3", "4.0"),
                            ("K0", "2.0")):
            for est in ("pinned", "joint", "joint_fading"):
                rows.append((level, halo, ratio, est, 100, 100, 60, 12.0, 20.0, 15.0, 0.1, 50.0, 5.0))
    return _write(tmp_path / "halo.csv", HALO_COLUMNS, rows)


@pytest.fixture
def budget_csv(tmp_path):
    rows = [(f, p, faded, 0.9, 1.0, 0.04, 4.0 + 10 * faded, 3.0, 10.0, 0.2, 2.5, 12.0 + 10 * faded, 0.05,
             6.0 + 10 * faded)
            for f in (10.0, 3.0, 5.0) for p in (1000.0, 500.0) for faded in (0.0, 1.0)]
    return _write(tmp_path / "route_one_budget.csv", BUDGET_COLUMNS, rows)


@pytest.fixture
def multifreq_csv(tmp_path):
    rows = [(f_nf, d, n, 30.0 / d / n, 130.0 / d / n)
            for f_nf in (4.0, 2.5) for d in (0.7, 0.1, 0.4, 0.2) for n in (2, 3, 5)]
    return _write(tmp_path / "route_one_multifreq.csv",
                  "f_nf_mhz,enhancement,n_freq,drift_err_none_mps,drift_err_fading_mps", rows)


def test_the_multifreq_figure_reads_the_reference_run():
    record = FIGURES["c3_multifreq"]
    assert record.status == "implemented" and record.draw is not None
    assert record.inputs == ("data/reference/route_one_multifreq/route_one_multifreq.csv",)


def test_the_multifreq_rows_are_the_three_frequency_case_by_enhancement(multifreq_csv):
    chosen = figures.multifreq_rows(figures.read_table(multifreq_csv), 2.5)
    assert [float(r["enhancement"]) for r in chosen] == [0.1, 0.2, 0.4, 0.7]
    assert {(r["f_nf_mhz"], r["n_freq"]) for r in chosen} == {("2.5", "3")}


def test_the_budget_figure_reads_the_reference_run():
    record = FIGURES["c3_budget"]
    assert record.status == "implemented" and record.draw is not None
    assert record.inputs == ("data/reference/route_one_credit/route_one_budget.csv",)


def test_the_budget_rows_split_by_fading_in_case_order(budget_csv):
    rows = figures.read_table(budget_csv)
    for faded in (False, True):
        chosen = figures.budget_rows(rows, faded)
        assert [(float(r["f_mhz"]), float(r["p_group_km"])) for r in chosen] == [
            (f, p) for f in (3.0, 5.0, 10.0) for p in (500.0, 1000.0)]
        assert {float(r["fading"]) for r in chosen} == {float(faded)}


def test_both_figures_are_registered_with_the_reference_inputs():
    for name, table in (("c3_m3", "m3.csv"), ("c3_halo", "halo.csv")):
        record = FIGURES[name]
        assert record.status == "implemented" and record.draw is not None
        assert record.inputs == (f"data/reference/wp5_route_one_follow/analysis/{table}",)


def test_the_m3_points_leave_out_zero_db_and_thin_cases(m3_csv):
    points = figures.m3_points(figures.read_table(m3_csv))
    levels = {r["level_db"] for r in points}
    # 0 dB is left out; 5 dB has 1 % of 900 echoes, 9 drifts, under the 20 needed.
    assert levels == {"10.0", "20.0", "link"}
    assert len(points) == 4 * 3 * 3


@pytest.mark.parametrize("name", ["c3_m3", "c3_halo", "c3_budget", "c3_multifreq"])
def test_the_figure_draws_a_pdf_and_a_png(name, tmp_path, m3_csv, halo_csv, budget_csv, multifreq_csv):
    pytest.importorskip("matplotlib")
    source = {"c3_m3": m3_csv, "c3_halo": halo_csv, "c3_budget": budget_csv, "c3_multifreq": multifreq_csv}[name]
    out = tmp_path / "figures"
    assert regenerate(name, out, stream=io.StringIO(), source=source) == 0
    for ext in ("pdf", "png"):
        assert (out / f"{name}.{ext}").stat().st_size > 1000


@pytest.mark.parametrize("name", ["c3_m3", "c3_halo", "c3_budget", "c3_multifreq"])
def test_a_missing_table_is_reported_not_drawn(name, tmp_path):
    pytest.importorskip("matplotlib")
    said = io.StringIO()
    assert regenerate(name, tmp_path / "out", stream=said, source=tmp_path / "absent.csv") == 3
    assert "absent.csv" in said.getvalue()
    assert not (tmp_path / "out").exists()


@pytest.mark.parametrize("name", ["c3_m3", "c3_budget"])
def test_the_lettering_is_at_least_8_pt_on_the_page(name, tmp_path, m3_csv, budget_csv, monkeypatch):
    pytest.importorskip("matplotlib")
    from matplotlib.text import Text

    from tss.figures import style

    seen = {}
    save = style.savefig

    def keep(fig, path, formats=("png",)):
        fig.canvas.draw()
        box = fig.get_tightbbox()
        seen["width_in"], seen["height_in"] = box.width, box.height
        seen["sizes"] = [t.get_fontsize() for t in fig.findobj(Text) if t.get_text() and t.get_visible()]
        return save(fig, path, formats)

    monkeypatch.setattr(style, "savefig", keep)
    source = {"c3_m3": m3_csv, "c3_budget": budget_csv}[name]
    assert regenerate(name, tmp_path, stream=io.StringIO(), source=source) == 0
    # Placed at the 6.0 in text width, the lettering shrinks by the ratio of the widths.
    scale = min(1.0, 6.0 / seen["width_in"])
    assert min(seen["sizes"]) * scale >= 8.0, (seen["width_in"], min(seen["sizes"]))
    # Scaled to that width it leaves room for a caption on the 9 in text height.
    assert seen["height_in"] * 6.0 / seen["width_in"] <= 7.4, seen



def test_the_sheet_branch_figure_draws_from_the_reference_run(tmp_path):
    """WP5 P4 B3: ``c3_sheet_branch`` reads ``data/reference/wp5_sheet`` and draws both formats."""
    pytest.importorskip("matplotlib")
    out = tmp_path / "figures"
    assert regenerate("c3_sheet_branch", out, stream=io.StringIO()) == 0
    for ext in ("pdf", "png"):
        assert (out / f"c3_sheet_branch.{ext}").stat().st_size > 1000


def test_the_sheet_branch_figure_reports_a_missing_folder(tmp_path):
    pytest.importorskip("matplotlib")
    said = io.StringIO()
    assert regenerate("c3_sheet_branch", tmp_path / "out", stream=said, source=tmp_path / "absent") == 3
    assert "absent" in said.getvalue()

def test_the_multifreq_signal_figure_draws_from_the_reference_run(tmp_path):
    """WP5 P4 B2: ``c3_multifreq_signal`` reads ``wp5_multifreq/analysis/lever_factors.csv`` and draws both formats."""
    pytest.importorskip("matplotlib")
    out = tmp_path / "figures"
    assert regenerate("c3_multifreq_signal", out, stream=io.StringIO()) == 0
    for ext in ("pdf", "png"):
        assert (out / f"c3_multifreq_signal.{ext}").stat().st_size > 1000


def test_the_multifreq_signal_figure_reports_a_missing_table(tmp_path):
    pytest.importorskip("matplotlib")
    said = io.StringIO()
    assert regenerate("c3_multifreq_signal", tmp_path / "out", stream=said, source=tmp_path / "absent.csv") == 3
    assert "absent.csv" in said.getvalue()


def test_the_multifreq_signal_points_are_one_estimator_at_the_link_snr():
    rows = figures.multifreq_points(figures.read_table("data/reference/wp5_multifreq/analysis/lever_factors.csv"))
    assert rows and {r["level_db"] for r in rows} == {"link"} and {r["estimator"] for r in rows} == {"joint_fading"}

def test_the_roughpatch_figure_draws_from_the_reference_run(tmp_path):
    """WP5 P4 B1: ``c3_roughpatch`` reads ``data/reference/wp5_halo_fading/flag_table.csv`` and draws both formats."""
    pytest.importorskip("matplotlib")
    out = tmp_path / "figures"
    assert regenerate("c3_roughpatch", out, stream=io.StringIO()) == 0
    for ext in ("pdf", "png"):
        assert (out / f"c3_roughpatch.{ext}").stat().st_size > 1000


def test_the_roughpatch_figure_reports_a_missing_table(tmp_path):
    pytest.importorskip("matplotlib")
    said = io.StringIO()
    assert regenerate("c3_roughpatch", tmp_path / "out", stream=said, source=tmp_path / "absent.csv") == 3
    assert "absent.csv" in said.getvalue()


def test_the_roughpatch_rows_are_the_held_out_seeds_by_case_fading_and_level():
    rows = figures.rough_rows(figures.read_table("data/reference/wp5_halo_fading/flag_table.csv"))
    assert ("none", "0.5", "link") in rows and ("K3f", "none", "10.0") in rows
    assert all(r["set"] == "held_out" for r in rows.values())


def test_every_registered_figure_says_which_pins_it_reads():
    from tss.figures import FIGURES, pin_set

    kinds = {name: pin_set(f) for name, f in FIGURES.items()}
    assert set(kinds.values()) <= {"rebaselined", "earlier", "mixed", "none"}
    assert kinds["wp5_route_two"] == "rebaselined" and kinds["c3_sheet_branch"] == "earlier"
    assert kinds["verification_summary"] == "none"
