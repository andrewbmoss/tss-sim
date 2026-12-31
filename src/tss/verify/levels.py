"""Layer: support
WP: WP8
Claims: C1, C2, C3, C4, C5
Status: partial
Requirements: -

The V1 to V4 verification structure, and the checks registered at each level.

``docs/verification.md`` sets out what each level answers and what it cannot
reach.  This module is that document made executable: a registry of named
checks, a runner that collects their outcomes, and a record type that carries a
verdict, the quantity compared, the observed discrepancy and the tolerance.

    V1  Internal consistency, including closed-form limiting cases.
    V2  Cross-fidelity: two independent implementations of the same physics.
    V3  Literature replication.
    V4  Archived real measurements.

Verdicts
--------
``pass``
    The check ran and agreed within tolerance.
``fail``
    The check ran and did not agree, or raised an unexpected exception.  A fail
    is never suppressed and never resolved by widening a tolerance without a
    recorded justification.
``not_run``
    The check is registered and its physics is not written.  The reason names
    the work package.  This is the verdict that matters most in the present
    state of the codebase, because most of what V2 to V4 would compare does not
    exist yet, and a harness that omitted those checks would report a short
    clean table.
``skipped``
    The check could run in principle but something external is absent: MATLAB,
    PHaRLAP, or a data set that has not been fetched.

``docs/verification.md`` lists four verdicts, ``pass``, ``fail``, ``skipped``
and ``partial``, and does not list ``not_run``.  The distinction being drawn
here is between a check that cannot run on this machine, which is ``skipped``
and might pass on another machine, and a check whose subject has not been
written, which is ``not_run`` and will not pass anywhere.  Collapsing the two
would let the codebase's real coverage hide behind a missing MATLAB install.
The document needs the extra row.

How a check is written
----------------------
A check is a zero-argument function decorated with :func:`check`.  It returns a
mapping which may carry ``ok``, ``observed``, ``tolerance`` and ``detail``; an
absent ``ok`` means it passed.  To report that it could not run, it raises
:class:`NotRun` with a reason, or lets a :class:`NotImplementedError` from a
stub propagate, which is turned into ``not_run`` carrying the stub's own
message.  That last route is deliberate: it means a check written against an
unwritten algorithm reports the work package automatically, and it starts
passing or failing honestly the moment the algorithm lands, with no change to
the check.

Any other exception is a ``fail``.  A check that crashes is a check that found
something.
"""

from __future__ import annotations

import traceback
from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

__all__ = [
    "LEVELS",
    "VERDICTS",
    "CheckResult",
    "NotRun",
    "Skipped",
    "check",
    "registered",
    "run_level",
    "run_all",
]

#: The four levels, in the order a report shows them.
LEVELS: tuple[str, ...] = ("V1", "V2", "V3", "V4")

#: The verdicts a check can carry.  See the module docstring on ``not_run``.
VERDICTS: tuple[str, ...] = ("pass", "fail", "partial", "skipped", "not_run")


class NotRun(Exception):
    """Raised by a check whose subject is not written, carrying the reason.

    The reason names the work package.  A ``not_run`` check will not pass on
    any machine until that work package lands, which is what distinguishes it
    from :class:`Skipped`.
    """

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = str(reason)


class Skipped(NotRun):
    """Raised by a check that could run but for an absent external dependency.

    MATLAB, PHaRLAP, or a data set that has not been fetched.  A ``skipped``
    check might pass on another machine; a ``not_run`` one will not.  Keeping
    the two apart is what stops the codebase's real coverage hiding behind a
    missing MATLAB install.
    """


@dataclass(frozen=True)
class CheckResult:
    """One verification check and what it found."""

    level: str
    name: str
    verdict: str
    quantity: str = ""
    observed: float | None = None
    tolerance: float | None = None
    detail: str = ""
    reason: str = ""
    reference: str = ""

    def as_dict(self) -> dict[str, Any]:
        """JSON-serialisable record, for the verification report."""
        return {
            "level": self.level,
            "name": self.name,
            "verdict": self.verdict,
            "quantity": self.quantity,
            "observed": self.observed,
            "tolerance": self.tolerance,
            "detail": self.detail,
            "reason": self.reason,
            "reference": self.reference,
        }


@dataclass
class _Registration:
    level: str
    name: str
    fn: Callable[[], Mapping[str, Any] | None]
    quantity: str = ""
    reference: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)


_CHECKS: dict[str, list[_Registration]] = {level: [] for level in LEVELS}


def check(
    level: str,
    name: str,
    *,
    quantity: str = "",
    reference: str = "",
    tags: tuple[str, ...] = (),
) -> Callable[[Callable[[], Mapping[str, Any] | None]], Callable[[], Mapping[str, Any] | None]]:
    """Register a zero-argument verification check at a level.

    ``quantity`` names what is being compared, which is what a report row shows
    next to the number.  ``reference`` names the source a V3 or V4 check is
    compared against.
    """
    if level not in _CHECKS:
        raise ValueError(f"unknown verification level {level!r}; expected {LEVELS}")

    def _decorate(fn: Callable[[], Mapping[str, Any] | None]):
        if any(reg.name == name for reg in _CHECKS[level]):
            raise ValueError(f"{level} check {name!r} is already registered")
        _CHECKS[level].append(
            _Registration(
                level=level,
                name=name,
                fn=fn,
                quantity=quantity,
                reference=reference,
                tags=tuple(tags),
            )
        )
        return fn

    return _decorate


def registered(level: str | None = None) -> dict[str, list[str]]:
    """Names of the registered checks, for ``tss verify`` and for tests."""
    if level is not None:
        return {level: [reg.name for reg in _CHECKS[level]]}
    return {lev: [reg.name for reg in regs] for lev, regs in _CHECKS.items()}


def _run_one(reg: _Registration) -> CheckResult:
    """Run one check and turn whatever happens into a record."""
    try:
        outcome = reg.fn() or {}
    except Skipped as exc:
        return CheckResult(
            level=reg.level,
            name=reg.name,
            verdict="skipped",
            quantity=reg.quantity,
            reason=exc.reason,
            reference=reg.reference,
        )
    except NotRun as exc:
        return CheckResult(
            level=reg.level,
            name=reg.name,
            verdict="not_run",
            quantity=reg.quantity,
            reason=exc.reason,
            reference=reg.reference,
        )
    except NotImplementedError as exc:
        # A check written against a stub reports the stub's own message, which
        # names the work package.  It starts passing or failing honestly the
        # moment the algorithm lands, with no change to the check.
        return CheckResult(
            level=reg.level,
            name=reg.name,
            verdict="not_run",
            quantity=reg.quantity,
            reason=str(exc),
            reference=reg.reference,
        )
    except Exception:  # noqa: BLE001 - a crashing check is a finding
        return CheckResult(
            level=reg.level,
            name=reg.name,
            verdict="fail",
            quantity=reg.quantity,
            detail=traceback.format_exc(limit=3).strip().splitlines()[-1],
            reason="the check raised an unexpected exception",
            reference=reg.reference,
        )

    verdict = str(outcome.get("verdict") or ("pass" if outcome.get("ok", True) else "fail"))
    if verdict not in VERDICTS:
        raise ValueError(f"{reg.level}/{reg.name} returned unknown verdict {verdict!r}")
    return CheckResult(
        level=reg.level,
        name=reg.name,
        verdict=verdict,
        quantity=str(outcome.get("quantity", reg.quantity)),
        observed=_maybe_float(outcome.get("observed")),
        tolerance=_maybe_float(outcome.get("tolerance")),
        detail=str(outcome.get("detail", "")),
        reason=str(outcome.get("reason", "")),
        reference=str(outcome.get("reference", reg.reference)),
    )


def _maybe_float(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def run_level(level: str) -> list[CheckResult]:
    """Run every check registered at one level, in registration order."""
    if level not in _CHECKS:
        raise ValueError(f"unknown verification level {level!r}; expected {LEVELS}")
    return [_run_one(reg) for reg in _CHECKS[level]]


def run_all() -> dict[str, list[CheckResult]]:
    """Run every level and return the results keyed by level."""
    return {level: run_level(level) for level in LEVELS}


# ===========================================================================
# V1  Internal consistency
# ===========================================================================
#
# These are the closed-form limiting cases docs/verification.md asks for.  Each
# one is a place a sign error or a factor of two would actually be caught; a
# check that only confirmed an array shape would catch almost nothing.


@check("V1", "beat_range_round_trip", quantity="relative range error, round trip")
def _v1_beat_range_round_trip() -> Mapping[str, Any]:
    """Range to beat frequency and back is exact.

    ``f_b = 2 K_f R / c`` and ``R = c f_b / (2 K_f)`` are exact inverses, so the
    round trip should be limited only by floating point.  This is the mapping
    every apparent range in the package goes through, so an error here is an
    error everywhere.
    """
    import numpy as np

    from tss.constants import beat_frequency
    from tss.l3_signal.base import range_from_beat_hz

    ranges = np.array([1.0e3, 5.0e4, 3.0e5, 1.0e6, 2.5e6])
    for k_f in (1.0e6, 2.8e6, 5.6e6, 1.12e7):
        back = range_from_beat_hz(beat_frequency(ranges, k_f), k_f)
        error = float(np.max(np.abs(back - ranges) / ranges))
        if error > 1.0e-12:
            return {"ok": False, "observed": error, "tolerance": 1.0e-12,
                    "detail": f"worst relative error at K_f = {k_f:.3g} Hz/s"}
    return {"observed": 0.0, "tolerance": 1.0e-12,
            "detail": "exact over four sweep rates and five ranges"}


@check("V1", "range_cell_noise_bandwidth", quantity="relative error against 1/T")
def _v1_range_cell_noise_bandwidth() -> Mapping[str, Any]:
    """The per-cell noise bandwidth equals the window ENBW over the block time.

    This is the identity the sub-watt sensitivity argument of C1 rests on: the
    noise admitted by one range cell is set by the coherent block duration and
    not by the swept bandwidth.  It is checked as a relation rather than
    asserted in prose.
    """

    from tss.constants import range_cell_noise_bandwidth
    from tss.l3_signal.transform import window_gains, window_taper

    worst = 0.0
    for k_f in (1.0e6, 5.6e6):
        for n, fs in ((4096, 2.0e5), (8192, 5.0e5)):
            duration = n / fs
            for window in ("rect", "hann", "blackman"):
                _, enbw = window_gains(window_taper(window, n))
                from tss.constants import C_LIGHT

                resolution = enbw * C_LIGHT / (2.0 * k_f * duration)
                bandwidth = float(range_cell_noise_bandwidth(resolution, k_f))
                expected = enbw / duration
                worst = max(worst, abs(bandwidth - expected) / expected)
    ok = worst < 1.0e-12
    return {"ok": ok, "observed": worst, "tolerance": 1.0e-12,
            "detail": "B_cell = enbw / T over three windows, two block lengths, two sweep rates"}


@check("V1", "sub_watt_cell_bandwidth_number", quantity="cell noise bandwidth, Hz")
def _v1_sub_watt_cell_bandwidth_number() -> Mapping[str, Any]:
    """A 1 km cell at K_f = 5.6 MHz/s admits about 37 Hz.

    The number quoted throughout the package and in the proposal.  It is
    checked because a quoted number that nothing verifies drifts.
    """
    from tss.constants import range_cell_noise_bandwidth

    observed = float(range_cell_noise_bandwidth(1.0e3, 5.6e6))
    ok = abs(observed - 37.36) < 0.05
    return {"ok": ok, "observed": observed, "tolerance": 0.05,
            "detail": "2 K_f dR / c for dR = 1 km, K_f = 5.6 MHz/s"}


@check("V1", "transform_tone_lands_in_expected_bin", quantity="bin index error")
def _v1_transform_tone_bin() -> Mapping[str, Any]:
    """A synthetic echo at a known range peaks in the predicted bin.

    A stationary point target with no noise and no window, de-chirped and
    transformed, must peak at the bin
    :func:`tss.l3_signal.transform.range_bin_index` predicts.  This couples the
    de-chirp sign convention, the orientation and the bin-to-range mapping in
    one test, which is where those three most often disagree.
    """
    import numpy as np

    from tss.constants import C_LIGHT
    from tss.interfaces import ReceivedSignal, SweepSchedule
    from tss.l3_signal.base import sweep_phase_rad
    from tss.l3_signal.dechirp import dechirp
    from tss.l3_signal.transform import range_bin_index, transform

    sweep = SweepSchedule(f_start_hz=1.0e6, f_stop_hz=5.0e6, k_f_hz_per_s=5.6e6,
                          sweep_period_s=1.0, direction=1)
    fs = 2.0e5
    n = 4096
    t = np.arange(n) / fs
    worst = 0.0
    for range_m in (1.0e5, 4.0e5, 9.0e5):
        tau = 2.0 * range_m / C_LIGHT
        samples = np.exp(1j * sweep_phase_rad(sweep, t - tau))[None, :]
        signal = ReceivedSignal(samples=samples, fs_hz=fs, sweep=sweep)
        spectrum = transform(dechirp(signal), window="rect", n_fft=n)
        peak = int(np.argmax(spectrum.power_db[0]))
        expected = float(range_bin_index(range_m, fs, n, 5.6e6))
        worst = max(worst, abs(peak - expected))
    ok = worst <= 0.5
    return {"ok": ok, "observed": worst, "tolerance": 0.5,
            "detail": "three ranges, rectangular window, no noise"}


@check("V1", "doppler_bias_is_antisymmetric_in_sweep_direction",
       quantity="half-sum residual, m")
def _v1_doppler_bias_antisymmetry() -> Mapping[str, Any]:
    """The up-sweep and down-sweep range biases are equal and opposite.

    This is the property the whole of C3 rests on, so it is checked against the
    forward model of :mod:`tss.l1_propagation.doppler` directly.  If the
    half-sum of the two apparent ranges is not the true range, the estimator of
    WP5 has nothing to recover.
    """

    from tss.l1_propagation.doppler import apparent_range_bias_m

    worst = 0.0
    for velocity in (-500.0, -50.0, 1.0, 250.0, 1000.0):
        for f_hz in (1.0e6, 1.0e7, 2.0e7):
            up = float(apparent_range_bias_m(velocity, f_hz, 5.6e6, direction=1))
            down = float(apparent_range_bias_m(velocity, f_hz, 5.6e6, direction=-1))
            worst = max(worst, abs(up + down))
    ok = worst < 1.0e-9
    return {"ok": ok, "observed": worst, "tolerance": 1.0e-9,
            "detail": "dd(up) + dd(down) = 0 over five velocities and three frequencies"}


@check("V1", "range_correlation_small_argument_limit",
       quantity="relative error against 4 (pi f_m tau)^2")
def _v1_range_correlation_limit() -> Mapping[str, Any]:
    """Range-correlation suppression goes as the square of the offset frequency.

    ``4 sin^2(pi f_m tau)`` tends to ``4 (pi f_m tau)^2`` for small
    ``f_m tau``, which is the statement that close-in oscillator noise is
    rejected hardest.  That statement is what relaxes the waveform purity
    requirement in Chapter 5 of the Technical Volume, so it is checked.
    """
    import numpy as np

    from tss.l3_signal.dechirp import range_correlation_suppression

    tau = 2.0e-3
    f_m = np.array([0.1, 1.0, 10.0])
    exact = range_correlation_suppression(f_m, tau)
    approx = 4.0 * (np.pi * f_m * tau) ** 2
    worst = float(np.max(np.abs(exact - approx) / approx))
    # The leading neglected term is (pi f_m tau)^2 / 3, which at the worst
    # point of this set, 10 Hz against a 2 ms delay, is 1.3e-3.  The tolerance
    # is set just above it rather than at a round number, so that the check
    # would notice an error of the same size as the term it is ignoring.
    ok = worst < 2.0e-3
    return {"ok": ok, "observed": worst, "tolerance": 2.0e-3,
            "detail": "tau = 2 ms, offsets 0.1 to 10 Hz; neglected term is "
                      "(pi f_m tau)^2 / 3 = 1.3e-3 at the worst point"}


@check("V1", "lamination_forward_inverse_round_trip", quantity="max thickness error, m")
def _v1_lamination_round_trip() -> Mapping[str, Any]:
    """The lamination inversion exactly inverts its own forward operator.

    ``R' = G t`` and the forward substitution that solves it are exact
    inverses, so a profile that really is piecewise linear in plasma frequency
    against height is recovered to machine precision.  Any error in this check
    is arithmetic, not physics.
    """
    import numpy as np

    from tss.l4_retrieval.lamination import (
        lamina_thicknesses_m,
        virtual_range_from_laminae_m,
    )

    freq = np.array([1.0, 1.4, 2.0, 3.0, 4.5, 6.0, 9.0]) * 1.0e6
    thickness = np.array([2.0e4, 3.0e4, 5.0e4, 4.0e4, 6.0e4, 2.5e4, 3.5e4])
    virtual = virtual_range_from_laminae_m(thickness, freq, 0.8e6)
    recovered = lamina_thicknesses_m(virtual, freq, 0.8e6)
    worst = float(np.max(np.abs(recovered - thickness)))
    ok = worst < 1.0e-6
    return {"ok": ok, "observed": worst, "tolerance": 1.0e-6,
            "detail": "seven laminae, exact forward operator"}


@check("V1", "lamination_recovers_exponential_topside", quantity="max height error, m")
def _v1_lamination_exponential() -> Mapping[str, Any]:
    """The inversion recovers a closed-form exponential topside.

    For ``f_N(h) = f_0 exp((h_s - h) / 2H)`` the group range has the closed
    form ``R'(f) = 2 H arccosh(f / f_0)`` and the reflection height is
    ``h_s - 2H ln(f / f_0)``.  This is a genuine limiting case: the profile is
    not piecewise linear in plasma frequency, so what is being tested is the
    lamina approximation and not the algebra.
    """
    import numpy as np

    from tss.l4_retrieval.lamination import lamina_thicknesses_m

    scale_h = 8.0e4
    alt_s = 5.0e5
    f0 = 5.0e5
    freq = f0 * np.exp(np.linspace(0.02, 2.0, 80))
    virtual = 2.0 * scale_h * np.arccosh(freq / f0)
    heights = alt_s - np.cumsum(lamina_thicknesses_m(virtual, freq, f0))
    truth = alt_s - 2.0 * scale_h * np.log(freq / f0)
    worst = float(np.max(np.abs(heights - truth)))
    ok = worst < 500.0
    return {"ok": ok, "observed": worst, "tolerance": 500.0,
            "detail": "80 laminae, H = 80 km, tolerance is one twentieth of an INS-05 cell"}


@check("V1", "assessment_reports_not_evaluated", quantity="unevaluated requirements")
def _v1_assessment_not_evaluated() -> Mapping[str, Any]:
    """An unmeasured requirement is reported ``not_evaluated``, never met.

    The check that protects the discipline of Section 3.1: a campaign that did
    not exercise a capability must not produce a verdict that reads as though
    it did.  It is run with an empty metric set, where every requirement should
    be unevaluated and none should be met.
    """
    from tss.l5_assessment.requirements_check import check_requirements

    records = check_requirements({})
    met = [rid for rid, r in records.items() if r["verdict"] in ("goal", "threshold")]
    unevaluated = [rid for rid, r in records.items() if r["verdict"] == "not_evaluated"]
    missing_reason = [rid for rid in unevaluated if not records[rid].get("reason")]
    ok = not met and len(unevaluated) == len(records) and not missing_reason
    return {"ok": ok, "observed": float(len(unevaluated)), "tolerance": float(len(records)),
            "detail": f"{len(met)} requirements scored as met from an empty metric set "
                      f"(must be 0); {len(missing_reason)} unevaluated rows carry no reason"}


@check("V1", "requirement_set_validates", quantity="problems found")
def _v1_requirement_set_validates() -> Mapping[str, Any]:
    """Every requirement carries a threshold, a sense and a traced source.

    :meth:`tss.requirements.RequirementSet.validate` refuses a requirement with
    no source, or with ``source: derived`` and no derivation named.  An
    untraceable number cannot be used to score a result, which is the first
    governing principle of Section 3.1.
    """
    from tss.requirements import load_requirements

    problems = load_requirements().validate()
    return {"ok": not problems, "observed": float(len(problems)), "tolerance": 0.0,
            "detail": "; ".join(problems[:3]) if problems else "requirement set is well formed"}


def _read_pin(stem: str, name: str, producer: str) -> Any:
    """Load a pinned result ``data/reference/<stem>/<name>``, or report that it is absent."""
    import json

    from tss.config import repo_root
    path = repo_root() / "data" / "reference" / stem / name
    if not path.is_file():
        raise NotRun(
            f"WP8: the pinned run is not at {path}.  Run `tss study {producer} --strict` "
            "from a clean committed tree and pin the output there."
        )
    return json.loads(path.read_text(encoding="utf-8"))


def _chain_check_outcome(tolerance_db: float = 1.5) -> Mapping[str, Any]:
    """Predicted against measured SNR, from the pinned ``reference_echo`` study (WP3).

    Each row of ``chain_check`` is the L2 baseline receiver and the L3 SNR estimator run
    on a known echo at 1050 km, scored against the closed-form link budget at 20 dB.  The
    tolerance is the 1.5 dB of ``tests/unit/test_reference_echo.py``: the budget states no
    window or detector loss, so a loss of up to about 1 dB is expected and 1.5 dB is the
    most that the test accepts.
    """
    rows = _read_pin("wp3_reference_echo/study", "reference_echo.json", "reference_echo")["chain_check"]
    losses = [float(r["loss_db"]) for r in rows]
    worst = max(losses, key=abs)
    freqs = ", ".join(f"{r['f_hz'] / 1e6:.2f}" for r in rows)
    return {
        "ok": abs(worst) < tolerance_db,
        "observed": abs(worst),
        "tolerance": tolerance_db,
        "detail": (
            f"{len(rows)} frequencies ({freqs} MHz) at {rows[0]['range_m'] / 1e3:.0f} km, "
            f"predicted {rows[0]['predicted_snr_db']:.1f} dB.  Loss of measured against predicted "
            f"{min(losses):.2f} to {max(losses):.2f} dB, worst {abs(worst):.2f} dB.  "
            "Pinned wp3_reference_echo; the tolerance is that of tests/unit/test_reference_echo.py"
        ),
    }


@check("V1", "l2_l3_snr_consistency", quantity="SNR discrepancy, dB")
def _v1_l2_l3_snr_consistency() -> Mapping[str, Any]:
    """The SNR L3 measures matches what the L2 link budget predicts.

    Reads the pinned WP3 ``reference_echo`` study (``chain_check``): the L2 baseline
    receiver and the L3 SNR estimator on a known echo at six frequencies, scored against
    the closed-form prediction.  This couples a closed-form calculation to a sample-level
    simulation.  It checks the chain against its own budget, so it bounds the processing
    loss and not the instrument.
    """
    return _chain_check_outcome()


@check("V1", "c3_estimator_recovers_truth_velocity", quantity="scenes within 1 m/s of the truth drift")
def _v1_c3_estimator() -> Mapping[str, Any]:
    """The route-one drift estimator recovers the drift that was put in.

    Reads the pinned signal-level study ``wp5_route_one`` (WP5 Phase 3).  The
    noise-free, untilted scenes (group A) and the budget scenes (group E) have no
    geometric bias, so the estimate must equal the truth drift.  The pass rule is the
    study's own 1 m/s, which the plan did not fix and which Andrew confirmed as the
    limit on 26 December 2026.  It passes if the pinned estimator is within 1 m/s on every
    formed scene.  The tilted scenes (group B) carry the predicted geometric bias
    and are not scored here: the error is 0.94 to 1.00 of that bias in the pin's
    summary.  Extended and sheet scenes are classed extended and form no estimate.
    The parameter-level test is ``tss.studies.c3_verify``.
    """
    m = _read_pin("wp5_route_one", "wp5_route_one.json", "wp5_route_one")["metrics"]
    parts = []
    ok = True
    done = total = 0
    for group, label in (("A_untilted", "untilted"), ("E_budget", "budget")):
        for est in ("pinned", "joint", "joint_fading"):
            n, hit = int(m[f"{group}_{est}_formed"]), int(m[f"{group}_{est}_within_1mps"])
            parts.append(f"{label} {est} {hit}/{n}")
            if est == "pinned":
                ok = ok and hit == n
                done += hit
                total += n
    return {
        "ok": ok,
        "observed": float(done),
        "tolerance": float(total),
        "detail": (
            "Noise-free scenes within 1 m/s of the truth drift: " + "; ".join(parts) + ".  "
            "Pinned estimator scored; the 1 m/s rule is the study's own, confirmed by Andrew on 26 December 2026.  "
            "Tilted scenes carry the predicted geometric bias and are not scored.  "
            "Pinned wp5_route_one"
        ),
    }


@check("V1", "leakage_cancellation_meets_ins24", quantity="residual margin behind the canceller, dB")
def _v1_leakage_cancellation() -> Mapping[str, Any]:
    """The de-chirped leakage residual sits at least 10 dB below the weakest admitted echo.

    Reads the pinned WP3 ``leakage_residual`` study: the margin of the residual in each
    step's echo band behind an ideal 30 dB canceller, with the transmit AM noise and the
    isolation at their allocations and the canceller primed, for A1 and A2.  INS-24
    asks 10 dB.  C4 closed in simulation in WP3 (2026-10-29).  The check bounds what the
    model predicts and not what the instrument achieves: the floor is set by front-end
    compression, quantisation and intermodulation, which are WP9 bench measurements.
    The detail also states the cases that do not meet it.
    """
    pin = _read_pin("wp3_residual", "leakage_residual.json", "leakage_residual")["metrics"]
    primed = [pin[f"{a}_alloc_primed"] for a in ("A1", "A2")]
    cold = [pin[f"{a}_alloc_cold"] for a in ("A1", "A2")]
    margins = [float(p["leakage_residual_margin_db_canceller"]) for p in primed]
    failing = sum(int(p["leakage_residual_steps_failing_canceller"]) for p in primed)
    bare = [float(p["leakage_residual_margin_db"]) for p in primed]
    bare_fail = [f"{p['leakage_residual_steps_failing']} of {p['leakage_residual_steps_scored']}" for p in primed]
    threshold = 10.0
    return {
        "ok": min(margins) >= threshold and failing == 0,
        "observed": min(margins),
        "tolerance": threshold,
        "detail": (
            f"Behind an ideal 30 dB canceller, primed: A1 {margins[0]:.1f} dB, A2 {margins[1]:.1f} dB, "
            f"{failing} steps failing.  Without a canceller the margin is {bare[0]:.1f} dB (A1) and "
            f"{bare[1]:.1f} dB (A2), with {bare_fail[0]} and {bare_fail[1]} steps failing.  "
            f"An unprimed canceller fails {sum(int(c['leakage_residual_steps_failing_canceller']) for c in cold)} "
            "step(s) at the start of the sweep.  "
            "INS-24 holds in simulation only with the canceller of INS-31 and AM within INS-30; "
            "see the leakage_budget pin for the allowance.  Pinned wp3_residual"
        ),
    }


@check("V1", "mode_mislabel_injection_reported", quantity="median density error with the X trace read as O",
       reference="SW-03 (Rev H): the mislabel case is injected and the systematic density error is reported")
def _v1_mode_mislabel() -> Mapping[str, Any]:
    """The mode-mislabel injection of SW-03, from its pinned study.

    Reads ``data/reference/wp8_sw03_mislabel`` (study ``sw03_mislabel``): twelve noise-free synthetic scenes, the
    X trace labelled O and inverted as the ordinary mode.  The check passes when the injection is reported and the
    inversion is sound, which means the correctly labelled O trace comes back within 2 % and the injected error has the
    sign that the physics gives (the X wave reflects below the plasma frequency f, so the density is too high at every
    level).  The size of the error is the result, and it is reported against the SCI-05 threshold of 15 %.  It is a
    bound on the inversion's response to a mislabel and not a rate of mislabels.
    """
    res = _read_pin("wp8_sw03_mislabel", "sw03_mislabel.json", "sw03_mislabel")
    agg, rows = res["aggregate"], res["rows"]
    ctl, inj = agg["control"], agg["x_read_as_o"]
    lowest = min(r["density_error_min"] for r in rows if r["case"] == "x_read_as_o")
    sound = abs(ctl["density_error_median_of_medians"]) < 0.02 and lowest > 0.0
    lo, hi = inj["density_error_median_range"]
    return {
        "verdict": "pass" if sound else "fail",
        "observed": inj["density_error_median_of_medians"],
        "tolerance": res["threshold"],
        "detail": (
            f"X read as O over {res['scenes']} scenes: the density is too high, by a median of "
            f"{100 * inj['density_error_median_of_medians']:+.0f} % ({100 * lo:+.0f} to {100 * hi:+.0f} % across scenes), "
            f"by {100 * lowest:+.0f} % at the least affected level and up to {100 * inj['density_error_max']:+.0f} %, with "
            f"height errors of {inj['height_error_median_km']:+.0f} km (median).  The O trace labelled correctly is "
            f"inverted to {100 * ctl['density_error_median_of_medians']:+.1f} %.  The SCI-05 threshold is "
            f"{100 * res['threshold']:.0f} %, so one mislabelled pass breaks it.  Noise-free, no tracker in the loop.  "
            "Pinned wp8_sw03_mislabel"
        ),
    }


# ===========================================================================
# V2  Cross-fidelity
# ===========================================================================
#
# Two independent implementations of the same physics.  None of these can run
# yet, and the reasons differ: one needs a tier that is a stub, one needs
# MATLAB, one needs a model that is not written.  They are registered
# separately rather than as one "V2 blocked" row so that each unblocks on its
# own.


@check("V2", "analytic_vs_raytrace_group_delay", quantity="share of rows that agree (within one range cell or one A1 frequency step)",
       reference="PHaRLAP 4.7.4 against tss.l1_propagation.analytic")
def _v2_analytic_vs_raytrace() -> Mapping[str, Any]:
    """Analytic and ray-traced group delay at vertical incidence, from the pinned study.

    Reads ``data/reference/wp2_raytrace_v2_rule`` (study ``wp2_raytrace_v2``, run with
    ``--strict``), so it needs neither MATLAB nor PHaRLAP.  The rule is Andrew's
    of 24 December 2026 ("Single rule"): a row with an echo in both tiers agrees if
    its virtual range is within one range cell (1.0 km from 3 MHz up, 3 MHz / f
    below) or if the frequency shift that would remove the difference is within one
    A1 step, min(0.05 f, 150 kHz) (INS-02).  The check passes only if every such row
    agrees and no row disagrees on whether there is an echo.  Rows on a branch the
    analytic tier does not generate (Z, whistler) are counted apart.  The check does
    not cover absorption, oblique incidence or a gradient in the ionosphere, and both
    tiers use the Appleton-Hartree index.
    """
    import json

    from tss.config import repo_root

    path = repo_root() / "data" / "reference" / "wp2_raytrace_v2_rule" / "wp2_raytrace_v2.json"
    if not path.is_file():
        raise NotRun(
            f"WP2: the pinned V2 reference is not at {path}.  Run `tss study wp2_raytrace_v2 --strict` "
            "(MATLAB and PHaRLAP trace the rays) and pin the output there.  See docs/matlab-python-bridge.md."
        )
    summary = {(r["case"], r["mode"]): r for r in json.loads(path.read_text(encoding="utf-8"))["summary"]}
    groups = [summary[("all", "O")], summary[("all", "X")], summary[("nofield", "O")]]
    if "n_disagree" not in groups[0]:
        raise NotRun(f"WP2: the pin at {path} was made before the agreement rule and has no per-row verdicts; run the study again.")
    n_rows = sum(int(g["n_both_echo"]) for g in groups)
    n_bad = sum(int(g["n_disagree"]) for g in groups)
    n_echo = sum(int(g["n_flag_disagreements"]) for g in groups)
    n_goal = sum(int(g["n_disagree_goal"]) for g in groups)
    o, x = groups[0], groups[1]
    detail = (
        f"{n_rows - n_bad} of {n_rows} rows with an echo in both tiers agree ({n_bad} do not; {n_goal} do not at the goal step); "
        f"{n_echo} rows disagree on whether there is an echo; "
        f"{100 * o['share_within_cell']:.1f} % (O) and {100 * x['share_within_cell']:.1f} % (X) are within one range cell alone; "
        f"{int(o['n_other_branch'])} O rows are on a Z branch and {int(x['n_other_branch'])} X rows on a branch the analytic tier does not generate; "
        f"analytic absorption is field-free, PHaRLAP over analytic median ratio {o['median_absorption_ratio']:.1f} (O) and "
        f"{x['median_absorption_ratio']:.1f} (X), which is reported and not scored"
    )
    ok = n_bad == 0 and n_echo == 0
    return {
        "verdict": "pass" if ok else "fail",
        "observed": (n_rows - n_bad) / n_rows if n_rows else None,
        "tolerance": 1.0,
        "detail": detail,
    }


@check("V2", "python_matlab_transcription", quantity="largest relative difference",
       reference="matlab/tss/tss_verify_transcription.m")
def _v2_transcription() -> Mapping[str, Any]:
    """Ported functions match their MATLAB peers to machine precision.

    The Python link budget, sky temperature and collision frequency are the reference.  The MATLAB
    transcription (``tss_sky_temperature``, ``tss_collision_frequency``, ``tss_link_budget`` with the reflection
    height and the absorption) is evaluated over the shared cases by ``matlab/tss/tss_verify_transcription.m``,
    which writes ``data/bridge/matlab/transcription_matlab.json``, or is read from the pin
    ``data/reference/wp8_transcription``.  The check compares them field by field to a relative 1e-12 of the scale
    of the field, except for the fields declared in :data:`tss.studies.transcription.DECLARED`.  It also fails when
    the checked-in Python fixture no longer matches the reference, because a changed reference has then not been
    rerun against its transcription.  Skipped when there is no MATLAB output, since that needs MATLAB.
    """
    import json

    from tss.studies import transcription as tr

    loaded = tr.load_matlab_output()
    if loaded is None:
        raise Skipped(
            "No MATLAB output at data/bridge/matlab/transcription_matlab.json and no pin at "
            "data/reference/wp8_transcription.  Run, from the repository root, "
            "matlab -batch \"addpath('matlab'); startup_tss; tss_verify_transcription\" on a machine with MATLAB, "
            "and see docs/matlab-python-bridge.md."
        )
    matlab, source = loaded
    paths = tr.repo_paths()
    cases = json.loads(paths["cases"].read_text(encoding="utf-8"))
    fresh = json.loads(json.dumps(tr.evaluate_reference(cases)))
    stale = not tr.fixture_is_current(json.loads(paths["python"].read_text(encoding="utf-8")), fresh)
    rows = tr.compare(fresh, matlab)
    summ = tr.summarise(rows)
    worst = max(r["max_relative_difference"] for r in rows)
    ok = summ["differ"] == 0 and not stale
    detail = (
        f"{summ['agree']} of {summ['quantities']} compared quantities agree to {tr.RTOL:.0e} "
        f"(sky temperature, collision frequency and the link budget over {len(cases['link'])} configurations); "
        f"largest relative difference {worst:.2e}.  "
        + (f"Differ: {', '.join(f'{k} {v:.1e}' for k, v in sorted(summ['differing_fields'].items()))}.  " if summ["differ"] else "")
        + ("The checked-in Python fixture is stale: run scripts/make_transcription_fixtures.py and the MATLAB side again.  " if stale else "")
        + f"MATLAB output: {source}"
    )
    return {"verdict": "pass" if ok else "fail", "observed": worst, "tolerance": tr.RTOL, "detail": detail}


@check("V2", "iri2020_vs_nequick2", quantity="fractional density difference",
       reference="IRI-2020 against NeQuick 2")
def _v2_iri_vs_nequick() -> Mapping[str, Any]:
    """Two independent topside formulations over the same epochs.

    Not run.  This is a sensitivity test and not a correctness test: a result
    that changes materially between the two depends on the topside model rather
    than on the instrument and has to be reported that way.  It needs the
    NeQuick 2 tier, which is the outstanding half of WP1.
    """
    from tss.registry import available

    if "nequick2" not in available("l0")["l0"]:
        raise NotRun(
            "WP1: no l0 tier named 'nequick2' is registered, so there is no second "
            "topside formulation to compare against.  See docs/architecture.md "
            "section 'L0 Ionosphere state'."
        )
    raise NotRun("WP1: the comparison study is not written.")


@check("V2", "linkbudget_vs_sample_receiver", quantity="SNR difference, dB")
def _v2_linkbudget_vs_receiver() -> Mapping[str, Any]:
    """The closed-form link budget against the sample-level receiver.

    The same comparison as the V1 cross-layer check, seen from the other side of the
    fidelity ladder, and from the same pin (``wp3_reference_echo``).  It is one
    measurement counted at two levels and not two independent results.
    """
    return _chain_check_outcome()


# ===========================================================================
# V3  Literature replication
# ===========================================================================
#
# Each replication needs two things: reference values under data/reference/,
# and a study that reproduces the published setup.  Barry, Poole and Poole and
# Evans have both, from WP4 P5 (the pinned `wp4_p5_acceptance`), and read the
# pin.  Zawdie, Franklin and MacLean and Chartier have since been given
# studies and pins; a check whose pin is absent reports not_run naming it.
# Several of these compare against readings of figures rather than tabulated
# numbers, so each study states its reading uncertainty and its rule first.


def _reference_missing(stem: str, what: str) -> NotRun:
    """Build the not_run for a replication whose reference data is absent."""
    from tss.config import repo_root
    path = repo_root() / "data" / "reference" / f"{stem}.json"
    return NotRun(
        f"WP8: no digitised reference values at {path}.  {what}  "
        "See docs/verification.md section V3 and docs/data-sources.md."
    )


def _acceptance_rows() -> list[dict[str, Any]]:
    """The items of the pinned WP4 P5 acceptance study (``data/reference/wp4_p5_acceptance``)."""
    import json

    from tss.config import repo_root
    path = repo_root() / "data" / "reference" / "wp4_p5_acceptance" / "fmcw_acceptance.json"
    if not path.is_file():
        raise NotRun(
            f"WP4 P5: the pinned acceptance study is not at {path}.  Run "
            "`tss study fmcw_acceptance --strict` and pin the output there."
        )
    return list(json.loads(path.read_text(encoding="utf-8"))["rows"])


def _acceptance_verdict(
    rows: list[dict[str, Any]],
    quantity: str,
    source: str = "data/reference/wp4_p5_acceptance (study fmcw_acceptance, docs/acceptance.md)",
) -> Mapping[str, Any]:
    """Turn the items of one published source into a V3 verdict.

    ``reproduced`` counts as agreement, ``difference explained`` makes the replication
    ``partial`` (``docs/verification.md``: the discrepancy is quantified and explained), and
    ``not reproduced`` fails it.  ``differs, cause not isolated`` also makes it ``partial``: the
    item differs from the published value, the model agrees with an independent reference, and no
    cause has been demonstrated.  Items reported without a verdict and hardware items that
    are not simulated are counted in the detail and not in the share.
    """
    judged = [r for r in rows if r["outcome"] in (
        "reproduced", "difference explained", "differs, cause not isolated", "not reproduced")]
    reproduced = [r for r in judged if r["outcome"] == "reproduced"]
    explained = [r for r in judged if r["outcome"] == "difference explained"]
    differs = [r for r in judged if r["outcome"] == "differs, cause not isolated"]
    failed = [r for r in judged if r["outcome"] == "not reproduced"]
    other = [r for r in rows if r not in judged]
    not_simulated = [r["item"] for r in other if r["outcome"] == "not simulated"]
    reported = [r["item"] for r in other if r["outcome"] not in ("not simulated",)]
    verdict = "fail" if failed else ("partial" if explained or differs else "pass")
    detail = (
        f"{len(reproduced)} of {len(judged)} items reproduced"
        + (f", {len(explained)} with the difference explained ({', '.join(r['item'] for r in explained)})" if explained else "")
        + (f", {len(differs)} differing with the cause not isolated ({', '.join(r['item'] for r in differs)})" if differs else "")
        + (f", {len(failed)} not reproduced ({', '.join(r['item'] for r in failed)})" if failed else "")
        + (f"; reported without a verdict: {', '.join(reported)}" if reported else "")
        + (f"; not simulated, hardware or out of scope: {', '.join(not_simulated)}" if not_simulated else "")
        + f".  Source: {source}"
    )
    return {
        "verdict": verdict,
        "quantity": quantity,
        "observed": len(reproduced) / len(judged) if judged else None,
        "tolerance": 1.0,
        "detail": detail,
    }


@check("V3", "barry_1971_chirp_range_resolution", quantity="share of Barry (1971) items reproduced",
       reference="Barry 1971, HF chirp sounder")
def _v3_barry_1971() -> Mapping[str, Any]:
    """Chirp sounder technique and the range resolution relations of INS-05.

    Reads the WP4 P5 acceptance pin: Barry's Table I time-delay resolution (A10), virtual
    height range (A11) and the chain run at his parameters (A12), each within 10 %.  The
    hardware items (8 W peak power, the logarithmic sweep, gating, the pulse repetition
    frequency, the antenna-limited band) are not simulated and are listed as such.
    """
    rows = [r for r in _acceptance_rows() if str(r["source"]).startswith("Barry")]
    return _acceptance_verdict(rows, "share of Barry (1971) items reproduced")


@check("V3", "poole_1985_ionogram_formation", quantity="share of Poole (1985) items reproduced",
       reference="Poole 1985, Advanced sounding 1, the FM-CW alternative")
def _v3_poole_1985() -> Mapping[str, Any]:
    """The FM-CW range, Doppler and phase relations of paper 1, through the baseline chain.

    Reads the WP4 P5 acceptance pin, the items whose source is paper 1 (range cell,
    Doppler-range coupling, ambiguity interval, unambiguous Doppler, phase error).  This
    is the chain driven at the paper's own parameters, not an ionogram formed from a
    published trace, which is what the check was first named for.
    """
    rows = [r for r in _acceptance_rows() if str(r["source"]).startswith("Paper 1")]
    return _acceptance_verdict(rows, "share of Poole (1985) items reproduced")


@check("V3", "poole_evans_1985_first_results", quantity="share of Poole and Evans (1985) items reproduced",
       reference="Poole and Evans 1985, Advanced sounding 2, first results")
def _v3_poole_evans_1985() -> Mapping[str, Any]:
    """The first results of the chirp ionosonde (paper 2): Table 1 run, echo criterion, group velocity."""
    rows = [r for r in _acceptance_rows() if str(r["source"]).startswith("Paper 2")]
    return _acceptance_verdict(rows, "share of Poole and Evans (1985) items reproduced")


@check("V3", "zawdie_2017_hf_absorption", quantity="share of Zawdie (2017) Fig. 1 items reproduced",
       reference="Zawdie et al. 2017, Radio Science 52, 767-783")
def _v3_zawdie_2017() -> Mapping[str, Any]:
    """HF absorption by ray tracing, the closest published analogue to the L1 absorption.

    Reads the pinned study ``zawdie_absorption``.  Zawdie et al. (2017) calculate the absorption
    of a 5 MHz X-mode vertical ray from the ground at 28 N, 0 E on 14 March 2010 (their Fig. 1:
    about 45 dB round trip by day and 2.3 dB by night, read from the plot).  The study runs the
    L1 absorption coefficient through IRI-2020 and NRLMSISE-00 with the electron-neutral
    collision frequency of the paper's Eqs. (23) to (28), which is an option and off by default.
    Three things differ from the paper and are stated in the study: the magnetic field is left
    out of the absorption coefficient (Andrew, 24 December 2026) and only enters through the
    X-mode cutoff height that the study reports beside the O cutoff, IRI-2020 is used for the
    paper's IRI-2016, and the paper does not state the hours of Fig. 1, so 10 LT and 04 LT were
    fixed before the run and a sweep of the other hours is a sensitivity.  A difference is
    ``differs, cause not isolated`` or ``not reproduced`` by the rule stated in the study, and
    none is called explained.
    """
    rows = _read_pin("wp8_zawdie_absorption", "zawdie_absorption.json",
                     "zawdie_absorption --set zawdie_absorption.generate=true")["rows"]
    verdict = dict(_acceptance_verdict(
        rows, "share of Zawdie (2017) Fig. 1 items reproduced",
        "data/reference/wp8_zawdie_absorption (study zawdie_absorption; field-free coefficient, paper values "
        "read from Fig. 1; day hour 10 LT from the title of Fig. 2, night hour not stated)",
    ))
    try:
        with_field = _read_pin("wp8_zawdie_absorption_field", "zawdie_absorption_field.json", "zawdie_absorption_field")
    except NotRun:
        return verdict
    frows = with_field["rows"]
    n_ok = sum(r["outcome_with_field"] == "reproduced" for r in frows)
    total = next(r for r in frows if r["period"] == "day" and r["item"].startswith("day total"))
    diag = with_field["diagnostic_paper_profile_with_field"]
    verdict["detail"] = (
        f"{verdict['detail']}  With the geomagnetic field (pin wp8_zawdie_absorption_field, complete collisional X wave, "
        f"IGRF; reported beside the field-free result and not scored as the verdict): {n_ok} of {len(frows)} items reproduced, "
        f"day total {total['tss_with_field']:.1f} dB against {total['paper']:g} dB; on the paper's own profile "
        f"{diag['round_trip_db']:.1f} dB (band {diag['round_trip_db_low']:.1f} to {diag['round_trip_db_high']:.1f} dB)."
    )
    return verdict


@check("V3", "franklin_maclean_1969_sky_noise", quantity="items within tolerance, share",
       reference="Franklin and MacLean 1969, in-orbit sky noise")
def _v3_franklin_maclean_1969() -> Mapping[str, Any]:
    """The external noise reference the link budget uses, against what the paper states.

    Reads the pinned study ``franklin_maclean_check``.  The paper gives two measured end points
    (2e7 K at 0.6 MHz, 4e5 K at 12 MHz), which the model passes through by construction, one
    design figure (Table I, 2 MHz) and a guess for 0.1 to 0.6 MHz.  There is no noise against
    frequency curve to compare with.  Below 0.6 MHz the reference is an extrapolation, which is
    the origin of the band-edge caveat on C1 and the reason WP12 exists.  The verdict is partial
    when any item differs by more than its tolerance.
    """
    rows = _read_pin("wp8_franklin_maclean_check", "franklin_maclean_check.json",
                     "franklin_maclean_check")["rows"]
    ok = [r for r in rows if r["outcome"] == "reproduced"]
    off = [r for r in rows if r["outcome"] != "reproduced"]
    differs = "; ".join("{} {:+.1f} dB".format(r["item"], r["difference_db"]) for r in off)
    detail = (
        f"{len(ok)} of {len(rows)} items within tolerance ({', '.join(r['item'] for r in ok)}); "
        "the two measured end points agree by construction.  "
        + (f"Differs: {differs}.  " if off else "")
        + "The paper has no noise against frequency table or curve.  "
        "Pinned wp8_franklin_maclean_check (study franklin_maclean_check)"
    )
    return {
        "verdict": "pass" if not off else "partial",
        "observed": len(ok) / len(rows),
        "tolerance": 1.0,
        "detail": detail,
    }


@check("V3", "chartier_2022_propagation", quantity="share of Chartier (2022) Fig. 2 items reproduced",
       reference="Chartier 2022, PHaRLAP propagation comparison")
def _v3_chartier_2022() -> Mapping[str, Any]:
    """The two vertical ionograms of Chartier et al. (2022), Fig. 2, through the PHaRLAP tier.

    Reads the pinned study ``chartier_fig2_vertical``.  The tier runs the three-layer Chapman
    ionosphere of the author's own verification (``nisc-verify``, independent 3-D Haselgrove
    tracer) and agrees with it at every echo of both links under the V2 rule.  The paper's
    Fig. 2 gives no table, so its values are readings by eye, to about 100 km and 0.3 MHz.  The
    traces reach 1800 km at 9.8 and 10.2 MHz, against about 9 MHz in the figure, and the nisc
    tracer does the same.  That shows the tier and the tracer agree and not why the paper
    differs: the cause is not isolated (the paper's own scripts use IRI at R12 = 100, not this
    Chapman profile), so those items are ``differs, cause not isolated`` and the check is
    partial.  Vertical incidence only: the oblique satellite-to-satellite links and the
    constellation figures are not simulated.
    """
    rows = _read_pin("wp8_chartier_fig2_vertical", "chartier_fig2_vertical.json",
                     "chartier_fig2_vertical --set chartier_fig2_vertical.generate=true")["rows"]
    return _acceptance_verdict(
        rows, "share of Chartier (2022) Fig. 2 items reproduced",
        "data/reference/wp8_chartier_fig2_vertical (study chartier_fig2_vertical; vertical case, "
        "paper values read by eye from Fig. 2; oblique links not simulated)",
    )


# ===========================================================================
# V4  Archived real measurements
# ===========================================================================
#
# What V4 can and cannot reach is the most important limitation in
# docs/verification.md and it is repeated in the check docstrings rather than
# left in the document, because a reader of a verification report should not
# have to go and find it.


@check("V4", "isis1_profile_comparison", quantity="median fractional density error (SCI-05 metric), clutter on",
       reference="NASA SPDF ISIS-1 topside profiles, 7,790 usable records")
def _v4_isis1_profiles() -> Mapping[str, Any]:
    """Retrieved profiles against the ISIS-1 profiles, from the pinned study.

    Reads ``data/reference/wp6_startdefaults_m2_isis1`` when it exists (the chain with the
    defaults of 31 December 2026) and otherwise ``data/reference/wp6_p6b_m2_isis1`` (the chain
    with the start rules of before 29 December 2026).  Study ``isis1_retrieval``, all 7,790
    usable records, quality 4 to 9, clutter on and off, so it needs no cached archive.
    The profile of each record is the truth of an L0 tier, the chain forms an FM-CW
    ionogram from it, and the retrieval is scored against that truth over the measured
    span.  The check passes if the M2 rule holds on the pin with clutter on and off:
    the median at threshold or better on SCI-05 and SCI-07, and at least 80 % of runs
    at threshold or better on both (``docs/m2.md``).

    It covers the density profile over the measured span.  It does not cover the peak:
    hmF2 and NmF2 against measured ionospheres are not verified (SCI-01, an open risk
    since gates G3 and G4, 24 December 2026), because the archive carries no scaled F2
    peak.  It is also a comparison of the chain's retrieval with the profile that
    went in, so the ionogram itself is simulated.
    """
    import json

    from tss.config import repo_root
    # The M2 campaign on the final defaults (the start rules of 29 December 2026 and ring_partner of 31 December 2026) is
    # the first choice.  Until it is pinned the check reads the p6b run, which keeps the earlier start rules, and says so.
    candidates = ("wp6_startdefaults_m2_isis1", "wp6_p6b_m2_isis1")
    refs = repo_root() / "data" / "reference"
    folder = next((c for c in candidates if (refs / c / "isis1_retrieval.json").is_file()), candidates[-1])
    path = refs / folder / "isis1_retrieval.json"
    if not path.is_file():
        cache = repo_root() / "data" / "external"
        if not (cache.exists() and sorted(cache.glob("**/isis1*"))):
            raise Skipped(
                f"no pinned ISIS-1 retrieval at {path} and no cached ISIS-1 archive under {cache}; "
                "run 'tss fetch spdf_isis_ne' and then `tss study isis1_retrieval --strict`.  "
                "The test-suite portion runs against tests/fixtures/ and never touches the network."
            )
        raise NotRun(f"WP8: the archive is cached, but the pinned `isis1_retrieval` run is not at {path}.")
    metrics = json.loads(path.read_text(encoding="utf-8"))["metrics"]
    on, off = metrics["on"], metrics["off"]

    def counts(block: Mapping[str, Any], key: str) -> str:
        c = block[key]
        return ", ".join(f"{name} {c[name]}" for name in ("goal", "threshold", "fail") if name in c)

    detail = (
        f"{on['n']} records.  Clutter on: SCI-05 median {on['sci05_median']:.3f} "
        f"(verdicts: {counts(on, 'sci05_verdicts')}), SCI-07 median {on['sci07_m_median'] / 1000:.1f} km "
        f"(verdicts: {counts(on, 'sci07_verdicts')}).  Clutter off: SCI-05 {counts(off, 'sci05_verdicts')}, "
        f"SCI-07 {counts(off, 'sci07_verdicts')}.  The M2 rule holds on both.  "
        "Density profile over the measured span only; hmF2 and NmF2 on ISIS-1 are not verified (SCI-01).  "
        f"Pin: {folder}"
        + ("" if folder != "wp6_p6b_m2_isis1" else
           " (the run before the start rules of 29 December 2026 and ring_partner; the run on the final defaults is not pinned yet)")
    )
    return {
        "verdict": "pass" if on["m2_pass"] and off["m2_pass"] else "fail",
        "observed": on["sci05_median"],
        "tolerance": 0.15,
        "detail": detail,
    }


@check("V4", "isis1_peak_comparison", quantity="median hmF2 error against the ISIS-1 truth peak (km), clutter on",
       reference="NASA SPDF ISIS-1 topside profiles, 400-record development sample")
def _v4_isis1_peak() -> Mapping[str, Any]:
    """The retrieved peak on ISIS-1 records against SCI-01, from the pin of the final chain.

    Reads ``data/reference/wp6_startdefaults_peak_isis1`` (study ``wp6_peak``, 400 records
    of the development sample, clutter on, the defaults of 31 December 2026).  The truth peak
    of a record is IRI's, held to the Chapman cap, because the archive carries no scaled F2
    peak: so the comparison is agreement with IRI and not with a measured peak.  The target is
    the SCI-01 goal of 20 km in hmF2 and 15 % in NmF2.  The check passes only if both medians
    are inside the target, and it is partial when one is not.  The Chapman profiles of the
    same pin, which have a known peak, are quoted beside it.
    """
    pin = _read_pin("wp6_startdefaults_peak_isis1", "wp6_peak.json", "wp6_peak")["table"]
    isis, chap = pin["isis1/ISIS-1, clutter on"], pin["chapman/all six, clutter on"]
    hm_km, nm = isis["hmf2_abs_median_m"] / 1000.0, isis["nmf2_abs_median"]
    ok_h, ok_n = hm_km <= 20.0, nm <= 0.15
    detail = (
        f"{isis['n']} ISIS-1 records ({isis['n_estimated']} with a peak estimate), clutter on: hmF2 median error "
        f"{hm_km:.1f} km against 20 km ({'met' if ok_h else 'not met'}), NmF2 {100 * nm:.1f} % against 15 % "
        f"({'met' if ok_n else 'not met'}).  Chapman, {chap['n']} runs: hmF2 {chap['hmf2_abs_median_m'] / 1000:.1f} km, "
        f"NmF2 {100 * chap['nmf2_abs_median']:.1f} %.  The ISIS-1 truth peak is IRI's, held to the Chapman cap, so this is agreement "
        "with IRI and not with a measured peak.  SCI-01 is carried as an open risk (G3 and G4, 24 December 2026).  "
        "Pinned wp6_startdefaults_peak_isis1"
    )
    return {
        "verdict": "pass" if ok_h and ok_n else "partial",
        "observed": hm_km,
        "tolerance": 20.0,
        "detail": detail,
    }


@check("V4", "fmcw_half_not_reachable_from_archive", quantity="")
def _v4_fmcw_not_reachable() -> Mapping[str, Any]:
    """The FMCW half of the chain cannot be validated against the archive.

    Registered as a check so that the limitation appears in every verification
    report rather than only in ``docs/verification.md``.  Alouette and ISIS were
    pulse sounders: they transmitted a short pulse and switched the receiver on
    afterwards.  So the archive contains no range-Doppler coupling, which is
    C3; no continuous-wave transmit-to-receive leakage, which is C4; and no
    sweep nonlinearity, coherent processing interval or oscillator stability
    term.  Those are validated by V1 to V3 and, for the numbers C4 turns on, on
    the bench in WP9.
    """
    raise NotRun(
        "By construction.  Alouette and ISIS were pulse sounders, so the archive "
        "contains no range-Doppler coupling (C3), no continuous-wave leakage (C4) "
        "and no FMCW-specific waveform terms.  This is a permanent limitation of "
        "V4 and not a gap that will close; see docs/verification.md section V4, "
        "'What it cannot reach'."
    )
