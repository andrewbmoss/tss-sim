"""Layer: support
WP: WP0
Claims: none
Status: implemented
Requirements: none

The L0 to L5 orchestrator.

The pipeline owns the sequencing and nothing else.  It builds the tier
implementations a campaign names, runs one configuration end to end, and hands
the result to the assessment tier.  It contains no physics, so a change of
fidelity in any tier requires no change here.

Two properties are deliberate.  First, every intermediate product is retained
when ``keep_intermediates`` is set, because verification level V1 compares a
layer against the one beneath it and cannot do that if only the final profile
survives.  Second, the RNG is created once from the campaign seed and split per
configuration, so two configurations in the same campaign do not share a noise
realisation and a single configuration reruns identically.

Between L1 and L2 the pipeline applies the clutter generator of WP4 Phase 1
(:mod:`tss.l1_propagation.clutter`) when it is given one.  It is not a tier: it
adds returns that are not echoes of the profile to whatever echo set L1 made,
so it works with any L1 tier.  It draws from a generator of its own, derived
from the same seed and configuration with a further spawn key, so clutter on or
off does not by itself redraw L2's noise.  The default is no clutter; the
campaign runner passes one when the configuration's ``clutter`` block is on.

L1 likewise draws from a stream of its own (spawn key 0x11), and L2 is given
the configuration's main stream.  Until 2026-11-08 L1 and L2 shared one
generator, so an L1 tier that drew would have changed L2's noise (code review
F3); the analytic L1 tier draws nothing, so no earlier result depends on it.

Drift-mode sequences (WP5 Phase 2) run through :meth:`Pipeline.run_sequence`:
L0 once, L1 once per sweep with the platform state of that sweep (its
``t_s`` set), and L2 over the whole sequence through ``receive_sequence``
when the L2 tier has it, so the oscillator and the fading can be continuous
from sweep to sweep.  An L2 tier without it is called per sweep and the result
says so (``flags["l2_sequence"]``).  The ionogram path is not touched.

The optional hooks the pipeline uses beyond the tier protocols (L3 ``snr_at``,
L5 ``l2_metrics``, L1 ``group_index_used``, the clutter generator) are declared
in :mod:`tss.interfaces`, and every run records which it found in
``RunResult.flags["hooks"]`` (code review F5).
"""

from __future__ import annotations

import zlib
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from tss.interfaces import (
    Assessment,
    DensityProfile,
    EchoSet,
    Ionogram,
    IonosphereState,
    MeasuresTruthEchoSNR,
    PlatformState,
    ReceivedSequence,
    ReceivedSignal,
    ReportsGroupIndex,
    SweepSchedule,
    accepts_keyword,
    hook_support,
)
from tss.registry import build

__all__ = ["Pipeline", "RunResult", "SequenceResult", "build_tiers"]


@dataclass
class RunResult:
    """Everything one configuration produced."""

    configuration: str
    assessment: Assessment | None = None
    truth: IonosphereState | None = None
    echoes: EchoSet | None = None
    signal: ReceivedSignal | None = None
    ionogram: Ionogram | None = None
    retrieved: DensityProfile | None = None
    timing_s: dict[str, float] = field(default_factory=dict)
    flags: dict[str, Any] = field(default_factory=dict)
    truth_echo_snr: dict[str, Any] | None = None


@dataclass
class SequenceResult:
    """Everything one drift-mode sequence produced (WP5 Phase 2)."""

    configuration: str
    sequence: ReceivedSequence | None = None
    truth: IonosphereState | None = None
    echoes: list[EchoSet] = field(default_factory=list)
    timing_s: dict[str, float] = field(default_factory=dict)
    flags: dict[str, Any] = field(default_factory=dict)


def build_tiers(tiers: Mapping[str, Any]) -> dict[str, Any]:
    """Instantiate every tier a campaign names.

    A tier entry is either a bare name (``l0: chapman``) or a mapping with a
    ``name`` and keyword arguments (``l0: {name: iri2020, topside: NeQuick}``).
    """
    built: dict[str, Any] = {}
    for layer, spec in tiers.items():
        if isinstance(spec, str):
            built[layer] = build(layer, spec)
        elif isinstance(spec, Mapping):
            kwargs = {k: v for k, v in spec.items() if k != "name"}
            built[layer] = build(layer, spec["name"], **kwargs)
        else:
            raise TypeError(f"tier spec for {layer} must be a name or a mapping")
    return built


class Pipeline:
    """Runs configurations through L0 to L5."""

    def __init__(self, tiers: Mapping[str, Any], *, seed: int = 0,
                 keep_intermediates: bool = True, clutter: Any = None,
                 uncertainty: Mapping[str, Any] | None = None,
                 peak: Mapping[str, Any] | None = None,
                 depletion: Mapping[str, Any] | None = None) -> None:
        self.tiers = dict(tiers)
        self.seed = int(seed)
        self.keep_intermediates = keep_intermediates
        self.clutter = clutter
        # WP6 Phase 1a: propagated uncertainty after L4, off unless the campaign's
        # ``uncertainty`` block says ``enabled`` (the keys other than ``enabled``
        # are the keyword arguments of ``error_budget.with_uncertainty``).  One of them,
        # ``first_lamina``, puts the first-lamina term in the bias budget; it is off by default
        # and stays off (Andrew, 2026-12-07) because it would move tab:wp6cover and the Phase 2
        # weights (tss.l4_retrieval.first_lamina, docs/error-budget.md, first-lamina sections).
        # Another, ``field_model`` (WP6 Phase 3), puts the field-model term in; it is off by
        # default and moves no cited number (tss.l4_retrieval.field_model_error).
        block = dict(uncertainty or {})
        self.uncertainty_enabled = bool(block.pop("enabled", False))
        self.uncertainty = block
        # WP6 Phase 2: the F2 peak after L4 (``tss.l4_retrieval.peak.attach_peak``), off unless the
        # ``peak`` block says ``enabled``; the other keys are its keyword arguments.  It adds the
        # estimate to the profile's flags and changes no measured point.
        pk = dict(peak or {})
        self.peak_enabled = bool(pk.pop("enabled", False))
        self.peak = pk
        # WP6 Phase 5: the depletion screen after L4 (``tss.l4_retrieval.depletion.screen_depletion``),
        # off unless the ``depletion`` block says ``enabled``; the other keys are its keyword
        # arguments.  Where it detects a crossing it withholds the levels under it, so no peak is
        # estimated from them.  ``reader: second`` judges the second reading of
        # ``tss.l3_signal.second_reading`` with that reading's own thresholds, instead of the trace.
        dep = dict(depletion or {})
        self.depletion_enabled = bool(dep.pop("enabled", False))
        self.depletion_reader = str(dep.pop("reader", "trace"))
        if self.depletion_reader not in ("trace", "second"):
            raise ValueError(f"depletion reader must be 'trace' or 'second', not {self.depletion_reader!r}")
        self.depletion = dep

    def _clutter_rng(self, configuration: str) -> np.random.Generator:
        """The clutter generator's own stream (spawn key 0xC1 after the configuration's)."""
        mixed = np.random.SeedSequence(
            entropy=self.seed,
            spawn_key=(zlib.crc32(configuration.encode("utf-8")), 0xC1),
        )
        return np.random.default_rng(mixed)

    def _l1_rng(self, configuration: str) -> np.random.Generator:
        """L1's own stream (spawn key 0x11 after the configuration's)."""
        mixed = np.random.SeedSequence(
            entropy=self.seed,
            spawn_key=(zlib.crc32(configuration.encode("utf-8")), 0x11),
        )
        return np.random.default_rng(mixed)

    def _rng(self, configuration: str) -> np.random.Generator:
        """A generator unique to (seed, configuration) and stable across runs.

        The configuration name is folded in with CRC-32 rather than the built-in
        ``hash``, which Python salts per process (``PYTHONHASHSEED``).  With
        ``hash`` the same seed drew different noise in every process, so no two
        runs of a campaign were the same run.
        """
        mixed = np.random.SeedSequence(
            entropy=self.seed,
            spawn_key=(zlib.crc32(configuration.encode("utf-8")),),
        )
        return np.random.default_rng(mixed)

    def run_configuration(
        self,
        configuration: str,
        *,
        platform: PlatformState,
        sweep: SweepSchedule,
        freq_hz: np.ndarray,
        alt_m: np.ndarray,
        epoch: str,
    ) -> RunResult:
        """Run one configuration end to end."""
        import time

        rng = self._rng(configuration)
        result = RunResult(configuration=configuration)
        result.flags["hooks"] = hook_support(self.tiers, self.clutter)
        t: dict[str, float] = {}

        t0 = time.perf_counter()
        truth = self.tiers["l0"].state_at(
            platform.lat_deg, platform.lon_deg, epoch, alt_m
        )
        t["l0"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        echoes = self.tiers["l1"].echoes(truth, platform, freq_hz, self._l1_rng(configuration))
        t["l1"] = time.perf_counter() - t0

        if self.clutter is not None:
            t0 = time.perf_counter()
            echoes = self.clutter.augment(echoes, truth, platform, freq_hz, self._clutter_rng(configuration))
            t["clutter"] = time.perf_counter() - t0
            result.flags["clutter"] = dict(getattr(self.clutter, "last_report", {}) or {})

        t0 = time.perf_counter()
        signal = self.tiers["l2"].receive(echoes, sweep, rng)
        t["l2"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        ionogram = self.tiers["l3"].form_ionogram(signal, platform)
        t["l3"] = time.perf_counter() - t0

        # INS-10 is scored at every echo the truth returned (2026-10-17).  The
        # cells come from the echo set and the measurement from L3, which is
        # the layer that knows how a range cell's SNR is measured; the
        # pipeline only hands one to the other.  A tier without the
        # measurement leaves INS-10 not evaluated.
        truth_echo_snr: dict[str, Any] | None = None
        if isinstance(self.tiers["l3"], MeasuresTruthEchoSNR):
            from tss.l5_assessment.scoring import truth_echo_cells

            measure = self.tiers["l3"].snr_at

            t0 = time.perf_counter()
            cells = truth_echo_cells(echoes)
            truth_echo_snr = {
                **cells,
                "snr_db": np.asarray(measure(signal, cells["freq_hz"], cells["range_m"])),
            }
            # WP4 Phase 2 (G1): INS-10 is scored against the noise floor; the
            # same cells measured against the column, which a clutter continuum
            # raises, are reported beside it as signal to noise plus clutter.
            if accepts_keyword(measure, "floor"):
                truth_echo_snr["snr_db_column"] = np.asarray(
                    measure(signal, cells["freq_hz"], cells["range_m"], floor="column"))
            t["l3_truth_echo_snr"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        retrieved = self.tiers["l4"].invert(ionogram, platform)
        if self.uncertainty_enabled:
            from tss.l4_retrieval.error_budget import with_uncertainty

            try:
                retrieved = with_uncertainty(retrieved, ionogram, platform, l4=self.tiers["l4"],
                                                 **{"k_f_hz_per_s": sweep.k_f_hz_per_s, "direction": sweep.direction,
                                                    **self.uncertainty})
            except ValueError as exc:   # not hidden: recorded on the profile, the run goes on
                retrieved = replace(retrieved, flags={**dict(retrieved.flags or {}), "uncertainty_error": str(exc)})
        if self.depletion_enabled:
            from tss.l4_retrieval.depletion import screen_depletion

            settings = dict(self.depletion)
            if self.depletion_reader == "second" and not (retrieved.flags or {}).get("no_trace"):
                from tss.l3_signal import second_reading

                settings = {**second_reading.load_model()["signatures"], **settings}
                settings["reading"] = second_reading.second_reading(
                    self.tiers["l3"], signal, platform, ionogram,
                    f0_hz=(retrieved.flags or {}).get("start_plasma_hz"))
            retrieved = screen_depletion(retrieved, ionogram, **settings)
        crossed = bool(((retrieved.flags or {}).get("depletion") or {}).get("detected"))
        if self.peak_enabled and not crossed:
            from tss.l4_retrieval.peak import attach_peak

            try:
                retrieved = attach_peak(retrieved, ionogram, **self.peak)
            except ValueError as exc:   # a setting the module refuses; not hidden, the run goes on
                retrieved = replace(retrieved, flags={**dict(retrieved.flags or {}), "peak_error": str(exc)})
        t["l4"] = time.perf_counter() - t0

        # L5 scores a profile against SCI-05 and SCI-07 only when the echoes
        # and the inversion treat the magnetic field the same way.  The
        # retrieval cannot know how its echoes were made, so that is recorded
        # here, where both tiers are in hand.  This is bookkeeping, not physics.
        forward = (self.tiers["l1"].group_index_used
                   if isinstance(self.tiers["l1"], ReportsGroupIndex) else None)
        if forward is not None:
            retrieved = replace(
                retrieved,
                flags={**dict(retrieved.flags or {}), "forward_group_index": str(forward)},
            )

        # Requirement evidence that only L2 can give (WP3 Phase 4): the
        # leakage scores and the declared values, carried on the record.  Only
        # an assessment tier that takes them is given them.
        l5_kwargs: dict[str, Any] = {"platform": platform, "truth_echo_snr": truth_echo_snr}
        l2_metrics = (signal.flags or {}).get("l2_metrics") if signal is not None else None
        if l2_metrics is not None and accepts_keyword(self.tiers["l5"].score, "l2_metrics"):
            l5_kwargs["l2_metrics"] = l2_metrics

        t0 = time.perf_counter()
        assessment = self.tiers["l5"].score(
            retrieved, truth, ionogram, configuration, **l5_kwargs
        )
        t["l5"] = time.perf_counter() - t0

        result.assessment = assessment
        result.timing_s = t
        result.truth_echo_snr = truth_echo_snr
        if self.keep_intermediates:
            result.truth = truth
            result.echoes = echoes
            result.signal = signal
            result.ionogram = ionogram
            result.retrieved = retrieved
        return result

    def run_sequence(
        self,
        configuration: str,
        *,
        sweep: SweepSchedule | Sequence[SweepSchedule],
        t_s: np.ndarray,
        platforms: list[PlatformState],
        alt_m: np.ndarray,
        epoch: str,
        freq_hz: np.ndarray | None = None,
        truth_at: tuple[float, float] | None = None,
    ) -> SequenceResult:
        """Run one drift-mode sequence through L0 to L2 (module docstring).

        ``t_s[n]`` is the start of sweep ``n`` from the start of the sequence
        and ``platforms[n]`` the platform state at that sweep's centre,
        ``t_s[n] + T/2``; its ``t_s`` is set to that time here, and L1 is
        evaluated there, so that L2 holds the phase exactly at the centre and
        the Doppler fixed about it.
        The truth state is taken once, at ``truth_at`` (latitude, longitude;
        the facet's sub-point, say) or else at the first platform state; the
        medium is horizontally stratified over a sequence.  ``freq_hz``
        defaults to the centre of the sweep.  ``sweep`` may be one schedule per
        record, such as an up and a down sweep (WP5 Phase 5).
        """
        import time

        t = np.asarray(t_s, dtype=float)
        if len(platforms) != t.size:
            raise ValueError("one platform state per sweep is needed")
        rng = self._rng(configuration)
        l1_rng = self._l1_rng(configuration)
        result = SequenceResult(configuration=configuration)
        timing: dict[str, float] = {}
        sweeps = [sweep] * t.size if isinstance(sweep, SweepSchedule) else list(sweep)
        if len(sweeps) != t.size:
            raise ValueError("one sweep schedule per record is needed")
        freq = (np.array([0.5 * (sweeps[0].f_start_hz + sweeps[0].f_stop_hz)]) if freq_hz is None
                else np.atleast_1d(np.asarray(freq_hz, dtype=float)))

        t0 = time.perf_counter()
        p0 = platforms[0]
        lat0, lon0 = (p0.lat_deg, p0.lon_deg) if truth_at is None else (float(truth_at[0]), float(truth_at[1]))
        truth = self.tiers["l0"].state_at(lat0, lon0, epoch, alt_m)
        result.flags["truth_at"] = [float(lat0), float(lon0)]
        timing["l0"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        plats = [replace(p, t_s=float(tn) + 0.5 * float(sw.sweep_period_s))
                 for p, tn, sw in zip(platforms, t, sweeps, strict=True)]
        echo_sets = [self.tiers["l1"].echoes(truth, p, freq, l1_rng) for p in plats]
        timing["l1"] = time.perf_counter() - t0

        t0 = time.perf_counter()
        l2 = self.tiers["l2"]
        if hasattr(l2, "receive_sequence"):
            records = list(l2.receive_sequence(echo_sets, sweep, t, rng))
            result.flags["l2_sequence"] = True
        else:
            records = [l2.receive(e, sw, rng) for e, sw in zip(echo_sets, sweeps, strict=True)]
            result.flags["l2_sequence"] = False
        timing["l2"] = time.perf_counter() - t0

        result.sequence = ReceivedSequence(
            records=records, t_s=t, platforms=plats,
            echoes=echo_sets if self.keep_intermediates else None,
            flags={"l2_sequence": result.flags["l2_sequence"], "n_sweeps": int(t.size)},
            source="pipeline.run_sequence",
        )
        result.timing_s = timing
        if self.keep_intermediates:
            result.truth = truth
            result.echoes = echo_sets
        return result

    def run_prior_ionogram(
        self,
        configuration: str,
        *,
        tiers: Mapping[str, Any],
        platform: PlatformState,
        sweep: SweepSchedule,
        freq_hz: np.ndarray,
        alt_m: np.ndarray,
        epoch: str,
        truth_at: tuple[float, float] | None = None,
    ) -> RunResult:
        """An ionogram of a drift sequence's scene, for its onboard prior (WP5 Phase 3).

        L0 is this pipeline's own (``self.tiers["l0"]``, the scene the drift
        sequence runs in), taken at ``truth_at`` or the platform's sub-point;
        L1, L2 and L3 are the ionogram chain's, given in ``tiers`` (``l1``,
        ``l2``, ``l3``, and optionally ``clutter``).  The ionogram is formed
        at ``platform`` and goes no further: no retrieval, no scoring.  It
        draws from streams of its own (spawn keys 0xD0 for L2 and 0xD1 for L1
        and the clutter after the configuration's), so running it does not
        change the drift sequence's noise.  Nothing else in the pipeline
        calls it, so the ionogram path of :meth:`run_configuration` is not
        touched.
        """
        import time

        def stream(key: int) -> np.random.Generator:
            return np.random.default_rng(np.random.SeedSequence(
                entropy=self.seed, spawn_key=(zlib.crc32(configuration.encode("utf-8")), key)))

        result = RunResult(configuration=configuration)
        t: dict[str, float] = {}
        lat, lon = (platform.lat_deg, platform.lon_deg) if truth_at is None else (
            float(truth_at[0]), float(truth_at[1]))
        t0 = time.perf_counter()
        truth = self.tiers["l0"].state_at(lat, lon, epoch, alt_m)
        t["l0"] = time.perf_counter() - t0
        freq = np.asarray(freq_hz, dtype=float)
        t0 = time.perf_counter()
        l1_rng = stream(0xD1)
        echoes = tiers["l1"].echoes(truth, platform, freq, l1_rng)
        clutter = tiers.get("clutter")
        if clutter is not None:
            echoes = clutter.augment(echoes, truth, platform, freq, l1_rng)
        t["l1"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        signal = tiers["l2"].receive(echoes, sweep, stream(0xD0))
        t["l2"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        ionogram = tiers["l3"].form_ionogram(signal, platform)
        t["l3"] = time.perf_counter() - t0
        result.timing_s = t
        result.flags["prior_pass"] = {"truth_at": [float(lat), float(lon)], "clutter": clutter is not None}
        result.ionogram = ionogram
        if self.keep_intermediates:
            result.truth, result.echoes, result.signal = truth, echoes, signal
        return result

    def describe(self) -> dict[str, Any]:
        """Tier descriptions for the run manifest."""
        out: dict[str, Any] = {"seed": self.seed}
        for layer, tier in self.tiers.items():
            out[layer] = dict(tier.describe()) if hasattr(tier, "describe") else {
                "name": getattr(tier, "name", type(tier).__name__)
            }
        out["clutter"] = dict(self.clutter.describe()) if self.clutter is not None else {"enabled": False}
        if self.uncertainty_enabled:   # absent when off, so existing manifests are unchanged
            out["uncertainty"] = {"enabled": True, **self.uncertainty}
        if self.peak_enabled:          # likewise
            out["peak"] = {"enabled": True, **self.peak}
        if self.depletion_enabled:     # likewise
            out["depletion"] = {"enabled": True, **self.depletion}
            if self.depletion_reader != "trace":
                out["depletion"]["reader"] = self.depletion_reader
        return out
