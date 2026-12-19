"""Layer: support
WP: WP0
Claims: none
Status: implemented
Requirements: none

Layer contracts for the L0 to L5 simulator.

This module is the architectural keystone of the package.  It defines the data
objects that pass between tiers and the protocol each tier implementation must
satisfy.  Nothing in here computes physics.  The intent is that any tier can be
replaced by a different fidelity implementation without disturbing the rest,
which is the property Section 3.4 of the proposal asks for.

The layers are:

    L0  Ionosphere state      truth Ne, collision frequency, geomagnetic field
    L1  Propagation           echo generation from the truth state
    L2  Instrument            waveform, antenna, receive chain, impairments
    L3  Signal processing     de-chirp, transform, ionogram formation
    L4  Retrieval             virtual height to true height inversion
    L5  Assessment            score against L0 truth and against requirements

Every tier implementation registers itself with :mod:`tss.registry` under a
name, and a campaign configuration selects tiers by those names.  A tier must
also return a JSON-serialisable ``describe()`` so the run manifest records
exactly which implementation produced a result.

Contract rules that apply to every tier:

1.  Inputs are never mutated.  A tier returns new objects.
2.  Units are SI unless the attribute name carries a suffix (``_km``, ``_mhz``,
    ``_db``).  See :mod:`tss.units`.
3.  A tier that cannot answer for a given input returns a result with the
    relevant entries masked and a reason recorded in ``flags``, rather than
    raising.  Physical impossibility is a result, not an error.  The band edges
    are the motivating case: below the local plasma frequency at the spacecraft
    the wave is evanescent and there is no measurement to report.
4.  Randomness is drawn only from a ``numpy.random.Generator`` passed in, so a
    run is reproducible from its recorded seed.

OPTIONAL HOOKS
--------------
The pipeline uses four things beyond the six tier protocols.  A tier may lack
them; the requirements that depend on them are then not evaluated, and each run
records which hooks it found (``RunResult.flags["hooks"]``, :func:`hook_support`)
so that a missing one is visible rather than silent (code review F5,
2026-11-08).  The contract tests hold every implemented tier to them.

*  :class:`MeasuresTruthEchoSNR`: L3's ``snr_at``, the SNR at given cells, which
   INS-10 is scored on; with a ``floor`` keyword it also reports signal to
   noise plus clutter.
*  The ``l2_metrics`` keyword of an L5 ``score``: requirement evidence only L2
   can give (INS-11, INS-23, INS-24, INS-29 to INS-31).
*  :class:`ReportsGroupIndex`: L1's ``group_index_used``, which gates SCI-05
   and SCI-07 on L1 and L4 treating the field the same way.
*  :class:`ClutterAugmenter`: the clutter generator applied between L1 and L2.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol, runtime_checkable

import numpy as np

__all__ = [
    "IonosphereState",
    "PlatformState",
    "EchoSet",
    "ReceivedSignal",
    "Ionogram",
    "DensityProfile",
    "Assessment",
    "ReceivedSequence",
    "DriftProduct",
    "L0Ionosphere",
    "L1Propagation",
    "L2Instrument",
    "L3SignalProcessing",
    "L4Retrieval",
    "L5Assessment",
    "L3DriftProcessing",
    "Tier",
    "MeasuresTruthEchoSNR",
    "ReportsGroupIndex",
    "ClutterAugmenter",
    "accepts_keyword",
    "hook_support",
]


# ---------------------------------------------------------------------------
# Data objects
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class IonosphereState:
    """Truth ionosphere at one epoch and location.  Output of L0.

    Attributes
    ----------
    alt_m
        Monotonically increasing altitude grid, metres above the ellipsoid.
    ne
        Electron density on ``alt_m``, m^-3.
    nu
        Electron-neutral collision frequency on ``alt_m``, s^-1.  Absorption
        needs this, so a backend that cannot supply it should derive one from
        an atmosphere model rather than leave it None.
    te
        Electron temperature on ``alt_m``, K.  Optional.
    b_field_t
        Geomagnetic flux density at each altitude, tesla, as (3, N) in local
        north-east-down components.  Optional, but the magnetoionic splitting
        of L1 and the X-mode cutoff of the band-edge study both need it.
    lat_deg, lon_deg
        Geodetic location the profile applies to.
    epoch
        ISO 8601 UTC timestamp.
    source
        Free text naming the model and its options, e.g.
        ``"IRI-2020 topside=NeQuick R12=105"``.  Carried into the manifest.
    extra
        Scalar diagnostics a backend chooses to expose, such as ``nmf2``,
        ``hmf2_km``, ``solar_zenith_deg``.  Studies may read these but no tier
        may depend on a key being present.
    """

    alt_m: np.ndarray
    ne: np.ndarray
    nu: np.ndarray | None = None
    te: np.ndarray | None = None
    b_field_t: np.ndarray | None = None
    lat_deg: float = 0.0
    lon_deg: float = 0.0
    epoch: str = ""
    source: str = ""
    extra: Mapping[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class PlatformState:
    """Spacecraft position, velocity and attitude at one instant.

    C3 rests on the platform's motion being large and precisely known, so this
    object is a first-class input to L1 and to the novel L3 algorithms rather
    than a detail buried inside an orbit propagator.

    ``velocity_ned_mps`` is the velocity relative to the rotating Earth, in
    local north-east-down components at the platform, so its third component
    is the rate of descent and a circular orbit has zero there.  Every consumer
    (the L1 line of sight, the L5 along-track spacing) works in this frame.
    Until 2026-10-17 the field was ``velocity_ecef_mps`` and the orbit code
    filled it with Earth-fixed Cartesian components, which every consumer then
    read as north-east-down; :func:`tss.platform.orbits.ned_from_ecef` is the
    conversion that was missing.
    """

    alt_m: float
    lat_deg: float
    lon_deg: float
    velocity_ned_mps: np.ndarray | None = None
    attitude_quat: np.ndarray | None = None
    epoch: str = ""
    #: Seconds from the start of a drift-mode sequence (WP5 Phase 2), or None.
    #: ``epoch`` is the sequence's start; a tier that models motion through a
    #: sequence reads the time from here rather than parsing ``epoch``.
    t_s: float | None = None


@dataclass(frozen=True)
class EchoSet:
    """Echoes returned to the platform.  Output of L1.

    One entry per (sounding frequency, magnetoionic mode, ray).  Arrays are
    parallel and one-dimensional so that an analytic tier and a ray-traced tier
    can produce the same object with different row counts.

    ``mode`` is ``"O"`` or ``"X"``.  ``flags`` carries per-row physical states,
    notably ``"evanescent"`` (below local plasma frequency) and
    ``"penetrating"`` (above foF2), which are results and not failures.

    Rows flagged ``"clutter:<kind>"`` are not echoes of the profile but returns
    the clutter generator of WP4 Phase 1 added (:mod:`tss.l1_propagation.clutter`):
    L2 synthesises them, truth scoring ignores them.  ``interference`` lists
    carriers that reach the antenna from elsewhere (keys ``freq_hz``,
    ``power_dbm_iso``, ``phase_rad``), which L2 adds at the receiver input; it is
    ``None`` when there are none.

    ``phase_delay_s`` is the two-way phase path over ``c`` (WP5 Phase 2, D8
    condition 1).  L2 takes the echo's carrier phase from it and its beat and
    envelope from ``group_delay_s``; in a plasma the two differ, and a drift
    measured from sweep-to-sweep phase must follow the phase path.  ``None``,
    the default, or a NaN row means the carrier phase follows the group delay,
    which is what every tier did before 2026-11-25.  Rows flagged
    ``"facet:<id>"`` come from the facet tier (:mod:`tss.l1_propagation.facet`):
    they never join a dispersion trace, and ``<id>`` names the echo across the
    sweeps of a sequence.
    """

    freq_hz: np.ndarray
    mode: np.ndarray
    group_delay_s: np.ndarray
    amplitude_db: np.ndarray
    absorption_db: np.ndarray
    doppler_hz: np.ndarray | None = None
    aoa_deg: np.ndarray | None = None
    reflection_alt_m: np.ndarray | None = None
    flags: np.ndarray | None = None
    source: str = ""
    interference: Mapping[str, np.ndarray] | None = None
    phase_delay_s: np.ndarray | None = None


@dataclass(frozen=True)
class ReceivedSignal:
    """Complex baseband at the receiver.  Output of L2.

    Attributes
    ----------
    samples
        Complex samples, shape ``(n_channels, n_samples)``.  A scalar receive
        configuration has one channel; the vector configuration of C5 has
        three.
    fs_hz
        Sample rate.
    sweep
        The sweep schedule actually transmitted, so L3 de-chirps against what
        was sent rather than against what was requested.  INS-21's
        single-reference architecture means the same object is the de-chirp
        reference, which is what makes the range-correlation credit of
        Technical Volume Chapter 5 legitimate.
    noise_floor_dbm_hz
        The external noise density assumed, for traceability back to the
        Franklin and MacLean reference.
    flags
        Free-form record.  One key is part of the contract:
        ``flags["dechirped"]`` is ``True`` when the samples are already
        de-chirped baseband, as produced by a receiver that mixes against the
        transmit reference in hardware.  :func:`tss.l3_signal.dechirp.dechirp`
        then passes the samples through rather than mixing them a second time.
        Absent or ``False`` means the samples still carry the received sweep.
    """

    samples: np.ndarray
    fs_hz: float
    sweep: SweepSchedule
    noise_floor_dbm_hz: np.ndarray | None = None
    flags: Mapping[str, Any] = field(default_factory=dict)
    source: str = ""


@dataclass(frozen=True)
class SweepSchedule:
    """The frequency-versus-time law the instrument transmits.

    ``f_start_hz`` to ``f_stop_hz`` at rate ``k_f_hz_per_s``, repeated with
    period ``sweep_period_s``.  ``direction`` is +1 for up-sweep and -1 for
    down-sweep; the up/down pairing of C3 needs both, so a campaign supplies a
    sequence of these rather than one.

    A positive ``step_dwell_s`` makes the schedule stepped: the band is cut into
    steps of width ``min(step_fraction * f, step_cap_hz)``, the INS-02 law, and
    each step is swept linearly in ``step_dwell_s``.  ``k_f_hz_per_s`` is then
    the peak step rate.  This is the A1 ionogram sweep of Requirements Rev G,
    which replaced the uniform-rate sweep as the baseline; see
    :mod:`tss.sweep_law`.  The default of zero keeps the uniform law.
    """

    f_start_hz: float
    f_stop_hz: float
    k_f_hz_per_s: float
    sweep_period_s: float
    direction: int = 1
    nonlinearity_ppm: float = 0.0
    step_dwell_s: float = 0.0
    step_fraction: float = 0.0
    step_cap_hz: float = 0.0
    # WP4 Phase 3, dispersion option 3: a narrower cap on the steps that start
    # in [narrow_lo_hz, narrow_hi_hz).  Zero (the default) leaves the law alone.
    narrow_lo_hz: float = 0.0
    narrow_hi_hz: float = 0.0
    narrow_cap_hz: float = 0.0


@dataclass(frozen=True)
class Ionogram:
    """Virtual range against frequency.  Output of L3.

    ``virtual_range_m`` has shape ``(n_freq, n_modes)`` with NaN where no trace
    was detected.  ``snr_db`` is parallel to it.  ``doppler_mps`` is populated
    when the L3 implementation resolved it, which is the point of C3, or, in
    ionogram mode with ``ionogram_doppler`` on, predicted it from the ephemeris;
    ``flags["doppler_processing"]`` marks the second case (INS-09).
    """

    freq_hz: np.ndarray
    virtual_range_m: np.ndarray
    snr_db: np.ndarray
    modes: Sequence[str] = ("O", "X")
    doppler_mps: np.ndarray | None = None
    aoa_deg: np.ndarray | None = None
    residual_range_bias_m: np.ndarray | None = None
    flags: Mapping[str, Any] = field(default_factory=dict)
    source: str = ""


@dataclass(frozen=True)
class DensityProfile:
    """Retrieved electron density against true height.  Output of L4.

    ``alt_m`` is ascending.  ``ne_sigma`` and ``alt_sigma_m`` are the 1-sigma
    density and height errors of each point, ``None`` until a tier delivers
    them (WP6 Phase 1, behind a config switch that is off by default).

    ``alt_cov_m2`` (WP6, interface note ``WP5P6_WP6_interface.md`` items I1 to
    I3) is the covariance of the retrieved heights: an n x n array in m^2, in
    the same order as ``alt_m``, with n the length of ``alt_m``.

    * It is the random part only: the calibrated range noise and the error of
      the starting plasma frequency.  Systematic errors are not in it; they
      are in ``flags["bias_budget_m"]``, so that the errors of two independent
      passes can be added in quadrature without a bias entering the sum.  The
      sounding frequencies are taken as exact.
    * It is dense, not a diagonal: the starting-value error moves every level
      below it together.
    * ``alt_sigma_m`` is the square root of its diagonal, and ``ne_sigma`` is
      ``|dNe/dh| alt_sigma_m``.
    * A level with no estimate has NaN in its row and column.
    * It is ``None`` when the tier does not deliver it, and always ``None``
      when ``flags["no_trace"]`` is set: a profile with no trace carries no
      sigma and no covariance.

    The field comes last so that a caller that builds a profile by position
    is unchanged.
    """

    alt_m: np.ndarray
    ne: np.ndarray
    ne_sigma: np.ndarray | None = None
    alt_sigma_m: np.ndarray | None = None
    flags: Mapping[str, Any] = field(default_factory=dict)
    source: str = ""
    alt_cov_m2: np.ndarray | None = None


@dataclass(frozen=True)
class ReceivedSequence:
    """The records of a drift-mode sequence.  Output of the sequence path.

    WP5 Phase 2.  ``records[n]`` is the de-chirped baseband of the sweep that
    started at ``t_s[n]`` (seconds from the start of the sequence), received
    from the platform state ``platforms[n]``.  ``echoes``, when kept, is the
    truth echo set of each sweep, for verification only; a processor must not
    read it.
    """

    records: Sequence[ReceivedSignal]
    t_s: np.ndarray
    platforms: Sequence[PlatformState]
    echoes: Sequence[EchoSet] | None = None
    flags: Mapping[str, Any] = field(default_factory=dict)
    source: str = ""


@dataclass(frozen=True)
class DriftProduct:
    """Drift-mode products of one sequence.  Output of an L3 drift tier.

    WP5 Phase 2 defines the object; the drift tier that fills it is Phase 3.
    ``products`` maps the names of the single-node output contract
    (``docs/drift-mode.md``: ``range_m``, ``los_rate_mps``, ``drift_mps``,
    ``drift_sigma_mps``, ``t_pk_s``, ``tau_c_s``, ``facet_size_m``,
    ``echo_class`` and the rest) to arrays with one entry per echo in
    ``echo_id``, or per echo and sweep where the contract says per sweep.
    NaN is "no result"; ``flags`` carries the contract's flags and says what
    was not done.
    """

    t_s: np.ndarray
    echo_id: Sequence[str]
    products: Mapping[str, np.ndarray]
    flags: Mapping[str, Any] = field(default_factory=dict)
    source: str = ""


@dataclass(frozen=True)
class Assessment:
    """Scored result.  Output of L5.

    ``requirements`` maps a requirement ID (``"INS-01"``, ``"SCI-09"``) to a
    record carrying the achieved value, the threshold and goal it was scored
    against, and the verdict.  ``errors`` carries the truth-versus-retrieval
    comparison.  ``configuration`` names the configuration the result belongs
    to, because Section 1.3 of the proposal reports per configuration and a
    result without its configuration is not a result.
    """

    configuration: str
    requirements: Mapping[str, Mapping[str, Any]]
    errors: Mapping[str, float] = field(default_factory=dict)
    flags: Mapping[str, Any] = field(default_factory=dict)
    source: str = ""


# ---------------------------------------------------------------------------
# Tier protocols
# ---------------------------------------------------------------------------


@runtime_checkable
class Tier(Protocol):
    """Common part of every tier: it can describe itself for the manifest."""

    name: str

    def describe(self) -> Mapping[str, Any]:
        """Return a JSON-serialisable record of this tier and its settings."""
        ...


@runtime_checkable
class L0Ionosphere(Tier, Protocol):
    """Generates truth ionosphere states."""

    def state_at(
        self,
        lat_deg: float,
        lon_deg: float,
        epoch: str,
        alt_m: np.ndarray,
    ) -> IonosphereState: ...


@runtime_checkable
class L1Propagation(Tier, Protocol):
    """Turns a truth state plus a platform state into echoes."""

    def echoes(
        self,
        state: IonosphereState,
        platform: PlatformState,
        freq_hz: np.ndarray,
        rng: np.random.Generator,
    ) -> EchoSet: ...


@runtime_checkable
class L2Instrument(Tier, Protocol):
    """Applies the instrument to echoes and returns received samples."""

    def receive(
        self,
        echoes: EchoSet,
        sweep: SweepSchedule,
        rng: np.random.Generator,
    ) -> ReceivedSignal: ...


@runtime_checkable
class L3SignalProcessing(Tier, Protocol):
    """Forms an ionogram from received samples."""

    def form_ionogram(
        self,
        signal: ReceivedSignal,
        platform: PlatformState | None = None,
    ) -> Ionogram: ...


@runtime_checkable
class L3DriftProcessing(Tier, Protocol):
    """Forms drift-mode products from a sequence of records (WP5 Phase 3)."""

    def process_sequence(self, sequence: ReceivedSequence) -> DriftProduct: ...


@runtime_checkable
class L4Retrieval(Tier, Protocol):
    """Inverts an ionogram to a density profile."""

    def invert(
        self,
        ionogram: Ionogram,
        platform: PlatformState,
    ) -> DensityProfile: ...


@runtime_checkable
class L5Assessment(Tier, Protocol):
    """Scores a retrieval against truth and against the requirement set."""

    def score(
        self,
        retrieved: DensityProfile,
        truth: IonosphereState,
        ionogram: Ionogram,
        configuration: str,
        *,
        platform: PlatformState | None = None,
        truth_echo_snr: Mapping[str, Any] | None = None,
    ) -> Assessment:
        """``platform`` and ``truth_echo_snr`` are passed by the pipeline.

        ``truth_echo_snr`` is the signal to noise ratio L3 measured at every
        echo the truth returned (see :func:`tss.l5_assessment.scoring.truth_echo_cells`),
        which is what INS-10 is scored on.
        """
        ...


# ---------------------------------------------------------------------------
# Optional hooks (module docstring, OPTIONAL HOOKS)
# ---------------------------------------------------------------------------


@runtime_checkable
class MeasuresTruthEchoSNR(Protocol):
    """An L3 tier that can measure the SNR at given (frequency, range) cells.

    ``floor`` selects the noise reference (``"noise"`` or ``"column"``); a tier
    that does not take it gives INS-10 but not signal to noise plus clutter.
    """

    def snr_at(
        self,
        signal: ReceivedSignal,
        freq_hz: np.ndarray,
        range_m: np.ndarray,
        *args: Any,
        **kwargs: Any,
    ) -> np.ndarray: ...


@runtime_checkable
class ReportsGroupIndex(Protocol):
    """An L1 tier that says which group index it used (set by ``echoes``)."""

    group_index_used: str | None


@runtime_checkable
class ClutterAugmenter(Protocol):
    """Adds clutter returns to an echo set between L1 and L2."""

    last_report: Mapping[str, Any]

    def augment(
        self,
        echoes: EchoSet,
        truth: IonosphereState,
        platform: PlatformState,
        freq_hz: np.ndarray,
        rng: np.random.Generator,
    ) -> EchoSet: ...

    def describe(self) -> Mapping[str, Any]: ...


def accepts_keyword(fn: Any, name: str) -> bool:
    """Whether ``fn`` takes a keyword argument ``name`` (or ``**kwargs``)."""
    import inspect

    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return name in params or any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())


def hook_support(tiers: Mapping[str, Any], clutter: Any = None) -> dict[str, bool | None]:
    """Which optional hooks a set of tiers provides, for the run record.

    ``clutter`` is ``None`` when no clutter generator was given.
    """
    l3 = tiers.get("l3")
    l5 = tiers.get("l5")
    snr = isinstance(l3, MeasuresTruthEchoSNR)
    return {
        "l1_group_index": isinstance(tiers.get("l1"), ReportsGroupIndex),
        "l3_snr_at": snr,
        "l3_snr_floor": bool(snr and accepts_keyword(l3.snr_at, "floor")),
        "l5_l2_metrics": bool(l5 is not None and accepts_keyword(getattr(l5, "score", None), "l2_metrics")),
        "clutter": None if clutter is None else isinstance(clutter, ClutterAugmenter),
    }
