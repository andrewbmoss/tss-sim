"""Code review F9: every seed a study draws from is named and reaches its manifest.

``Manifest.seed`` is the campaign seed from ``config["seed"]``.  A study that
seeds its own generators from a literal buried in a function leaves a manifest
that cannot reproduce it, so such seeds are module constants and the study
records them in ``Manifest.seeds``.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

import tss.studies as studies_pkg
from tss.provenance import Manifest
from tss.studies import leakage_budget, leakage_receive_chain, wp4_dispersion

_LITERAL_SEED = re.compile(r"default_rng\(\s*\d+\s*\)")


def test_the_manifest_writes_the_seeds_it_was_given(tmp_path):
    m = Manifest(study="x", seeds={"leakage": 0, "receive": [1, 2]})
    data = json.loads(m.write(tmp_path).read_text())
    assert data["seeds"] == {"leakage": 0, "receive": [1, 2]}


def test_a_manifest_starts_with_no_seeds():
    assert Manifest(study="x").seeds == {}


def test_no_study_seeds_a_generator_from_a_buried_literal():
    """``default_rng(<int>)`` is allowed only as the ``rng is None`` fallback of a
    helper whose study passes its own generator."""
    offenders = []
    for path in sorted(Path(studies_pkg.__file__).parent.glob("*.py")):
        for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if _LITERAL_SEED.search(line) and "if rng is None" not in line:
                offenders.append(f"{path.name}:{no}: {line.strip()}")
    assert not offenders, "\n".join(offenders)


class _Stop(Exception):
    pass


def _stop(*args, **kwargs):
    raise _Stop


@pytest.mark.parametrize(
    ("module", "expected"),
    [
        (leakage_receive_chain, {"leakage": leakage_receive_chain.LEAKAGE_SEED}),
        (leakage_budget, {"receive": list(leakage_budget.SEEDS),
                          "start_up": leakage_budget.START_UP_SEED,
                          "validation_sample": leakage_budget.VALIDATION_SAMPLE_SEED}),
        (wp4_dispersion, {"l1_echoes": wp4_dispersion.L1_ECHO_SEED,
                          "receive": [int(s) for s in wp4_dispersion.DEFAULT_SEEDS]}),
    ],
    ids=lambda v: getattr(v, "__name__", "").rsplit(".", 1)[-1] or None,
)
def test_the_study_records_its_seeds_before_it_computes(module, expected, monkeypatch, tmp_path):
    monkeypatch.setattr(module, "compute", _stop)
    m = Manifest(study=module.__name__)
    with pytest.raises(_Stop):
        module.run(tmp_path, config={}, manifest=m)
    assert m.seeds == expected


def test_the_seeds_keep_their_historical_values():
    """Naming the seeds must not move the published numbers."""
    assert leakage_receive_chain.LEAKAGE_SEED == 0
    assert leakage_budget.VALIDATION_SAMPLE_SEED == 12345
    assert leakage_budget.START_UP_SEED == 0
    assert wp4_dispersion.L1_ECHO_SEED == 0


#: Studies that draw nothing at random (closed forms, reads of pinned outputs, transcriptions).
_NO_RANDOMNESS = {
    "antenna_scale", "chartier_fig2_vertical", "data_volume", "franklin_maclean_check", "isis_validation", "link_budget", "reference_echo",
    "route_one_multifreq", "route_two_network", "sky_noise", "sky_noise_bracket", "transcription",
    "wp5_wideband", "wp6_field_model_budget", "wp6_first_lamina_budget", "wp6_sigma_calibration",
    "wp6_start_fix", "wp6_f0_threshold", "wp6_p4_lateral", "isr_echo_census", "isr_no_echo", "ox_jump_sort",
    "wp2_p1_iri3d_lateral", "wp6_tilt_sweep", "wp12_wind_sky_floor",
    "wp12_akr_availability", "wp12_band_edge_working", "wp12_isis_noise_bands", "zawdie_absorption", "zawdie_absorption_field", "topside_bottomside_link_isr", "oblique_a5", "oblique_a2", "oblique_b2",
}


def test_every_study_that_draws_at_random_records_its_seeds():
    """Code review L-06: a study either records its seeds in the manifest (itself, or through
    ``record_seeds`` or the runner's reading of its settings block) or is listed as drawing nothing,
    and a listed study must not make a generator."""
    import inspect

    offenders = []
    for name, study in sorted(studies_pkg.STUDIES.items()):
        text = Path(inspect.getmodule(study.run).__file__).read_text(encoding="utf-8")
        records = "manifest.seeds" in text or "record_seeds" in text
        if name in _NO_RANDOMNESS:
            if "default_rng(" in text:
                offenders.append(f"{name} is listed as drawing nothing but makes a generator")
        elif not records:
            offenders.append(f"{name} records no seeds in its manifest")
    assert not offenders, "\n".join(offenders)


def test_the_runner_reads_seeds_from_the_settings_block_and_the_metrics():
    m = Manifest(study="x")
    studies_pkg.record_settings_seeds(
        m, {"x": {"seed": 5, "seeds": [1, 2], "samples": 9, "flag": True}}, "x", {"seed": 7, "options": {"sample_seed": 8}}
    )
    assert m.seeds == {"settings.seed": 5, "settings.seeds": [1, 2], "metrics.seed": 7, "metrics.sample_seed": 8}

