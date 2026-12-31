"""Layer: L2
WP: WP3
Claims: C1, C4
Status: partial
Requirements: INS-11, INS-12, INS-14, INS-21, INS-26

The baseline L2 tier: echoes in, complex baseband samples out.

This is the tier registered as ``l2/baseline`` and named by
``config/default.yaml``.  It composes the other modules in this package rather
than computing anything itself, which is the point: the antenna model, the noise
reference, the sweep law, the receive chain and the oscillator are each testable
on their own, and this module is the wiring.

WHAT IT PRODUCES
----------------
De-chirped complex baseband, one record per sweep.  The instrument de-chirps in
hardware against the same reference that generated the transmission, which is
INS-21, so the samples that leave the receiver are already at baseband and an
echo appears as a tone rather than as a delayed sweep.  Generating the passband
signal and then mixing it down in software would be a more literal simulation
and would cost a factor of several hundred in sample rate for no change in the
answer, so it is not done.

The de-chirped phase of an echo at two-way group delay ``tau`` is exact rather
than approximated:

    phi_b(t) = 2 pi [ f0 tau + d K tau t - d K tau^2 / 2 ]

from subtracting the transmit phase law of :mod:`tss.l2_instrument.waveform` at
``t - tau`` from the same law at ``t``.  The middle term is the beat frequency,
``d K tau``, which is negative for a down-sweep; carrying the sign rather than
the magnitude is what lets an up/down pair be processed as a pair, which C3
needs.  The last term is a constant phase and is the piece a first-order
treatment drops.

DISPERSION WITHIN A DWELL
-------------------------
The delay of an ionospheric echo depends on frequency, and the sweep moves
through frequency while a step is being collected.  The delay therefore changes
during the dwell: over a 5 per cent step in an exponential topside of scale
height ``H`` the virtual range changes by about ``0.1 H / mu_sat``, which at
3 MHz is ten to forty of the 1 km range cells, and near foF2 it is far more.  A
tier that gives each step one delay produces a tone where the instrument would
see a slide, and every resolution and sensitivity figure taken from it is the
undispersed case.

With ``in_dwell_dispersion`` on, which is the default, the rows of each
magnetoionic mode are joined into a trace ``tau_g(f)``, piecewise linear through
the rows and extended linearly past its ends, and the echo is built from that
trace rather than from one delay per row.  The received sample at time ``t``
left the antenna at ``t_e``, where

    t = t_e + tau_g(f(t_e))

and its phase is that of the transmitted law at ``t_e`` advanced along the phase
path, so the de-chirped phase is

    phi_b(t) = phi(t) - phi(t_e) - 2 pi f_e tau_g(f_e) + 2 pi int^f_e tau_g df

with ``f_e = f(t_e)``.  This is the stationary-phase result for a signal whose
frequency changes slowly against the dispersion.  Its derivative is
``2 pi (f(t) - f_e)``, the beat against the frequency that is arriving, and for
a constant delay the last two terms cancel and it reduces to the expression
above.  ``t_e`` is found by fixed-point iteration, which converges quickly
because ``d tau / d t`` is of order one per cent.

A mode whose rows are not single valued in frequency, as a ray-traced tier with
several rays per frequency would give, has no unique trace.  Its rows keep one
delay each and the count is reported in ``flags["rows_without_trace"]``.

WHEN AN ECHO IS PRESENT
-----------------------
An echo at sounding frequency ``f_k`` is only there while the sweep is near
``f_k``.  The tier gives each row a rectangular window centred on the time the
sweep crosses that row's frequency, of width equal to the frequency spacing of
the echo set divided by the sweep rate.  That is the dwell the sounding actually
gets at that frequency, and it is why a fine frequency step costs dwell.

The window is rectangular and not tapered.  A taper would put a more realistic
skirt on each tone, and it would also be a processing choice made at L2 where it
belongs at L3, so the taper is left for the transform to apply.

ABSORPTION IS NOT APPLIED HERE
------------------------------
``EchoSet.amplitude_db`` from the L1 analytic tier already includes the
absorption integral; ``EchoSet.absorption_db`` is carried beside it for
traceability, not as a second loss to apply.  This tier therefore uses
``amplitude_db`` and records ``absorption_db`` in the flags.  Applying both
would double-count the absorption, which at the top of the band near foF2 is
several decibels.

THE SAMPLE RATE
---------------
The digitiser rate is a property of the instrument, not of the echoes.  It is
``sample_rate_hz`` when the configuration fixes one, and otherwise the INS-06
rate ``4 K_f R / c`` at the sweep's fastest rate, with ``R`` the design range
(INS-04's 1050 km by default), so that the unambiguous range ``c fs / (4 K_f)``
equals the design range.  Until 2026-10-17 the rate was 2.5 times the largest
beat among the simulated echoes, which made the INS-04 score a statement about
the simulated ionosphere (always 1.25 times its deepest echo) and sampled a
record with no usable echo at 2.5 Hz.  Echoes beyond the unambiguous range fold
back into the record, as they would in the instrument, because the analytic
phase is evaluated at the sample times; they are counted in
``flags["rows_beyond_unambiguous_range"]``.

RANDOM STREAMS
--------------
The transmit impairments, the leakage and the RF canceller each draw from a
child stream spawned from the generator the tier is given, which does not
advance it; the thermal noise and the extra receive channels draw from that
generator itself.  The fading of a sequence draws from a stream keyed on the seed
sequence rather than spawned, so that it does not shift the counter either.
Switching a sub-model on or off therefore leaves every
other draw as it was, and a record with all three off is the record this tier
made before 2026-11-08, when one stream served every draw in turn (code review
F3).  ``flags["l2_substreams"]`` records whether the generator could spawn.

THE PHASE PATH (WP5 PHASE 2)
----------------------------
An echo row may carry ``phase_delay_s``, its two-way phase path over ``c``
(:class:`tss.interfaces.EchoSet`).  The beat and the envelope follow the group
delay ``tau_g`` as above, and the carrier phase follows the phase delay
``tau_p``: by stationary phase, with ``d(f tau_p)/df = tau_g`` across the
sub-band, the echo's phase is the group-delay form plus

    2 pi f_k (tau_p - tau_g)

at the row's frequency ``f_k``, a constant over the sweep.  A drift measured
from the sweep-to-sweep phase then follows the phase path, which is D8's
condition 1 (without it the error is 183, 54 and 12.7 m/s at 3, 5 and 10 MHz in
the reference case).  A row without the field, or with it equal to the group
delay, gives the samples this tier always gave.  The sign is this tier's:
phase ``+2 pi f tau``, so a closing echo's phase falls from sweep to sweep, as
its Doppler ``-2 pi f_d t`` makes it fall within a sweep.

Rows flagged ``facet:<id>`` (the facet tier), and the ``halo:<id>`` rows of a
facet's diffuse halo, never join a dispersion trace.

SEQUENCES (WP5 PHASE 2)
-----------------------
:meth:`BaselineInstrument.receive` takes an optional :class:`SequenceContext`
when it is called for one sweep of a drift-mode sequence.  Its
``apply_doppler`` applies each row's Doppler within the sweep whatever the
impairments say (a drift-mode record always carries it); ``blank_first_delay``
leaves the first ``tau_g`` of each echo empty on a uniform sweep: in a repeated chirp that interval holds the previous sweep's
echo at another beat, which is not modelled, and a processor must gate it out
(``flags["first_delay_blanked"]``).  Its ``realization`` is a window on one
impairment draw that spans the whole sequence, so the oscillator's phase is
continuous from sweep to sweep (:meth:`receive_sequence`).

Geometry time and receive time (WP5 Phase 3, 2026-11-25).  An echo received
at ``t`` was reflected at ``t - tau / 2``, so the echo set L1 evaluates for the
sweep's centre ``T/2`` describes what arrives at ``T/2 + tau / 2``; the
Doppler turns each row's phase about that receive time
(``SequenceContext.geometry_delay_fraction``).  Phase 2 turned it about
``T/2``, which put an echo's phase half a delay early against its amplitude;
route one read that as a drift of ``v^2 / (mu_sat c)``, about 0.2 m/s at any
range.  A processor that time-stamps an echo measured at receive time ``t``
with ``t - tau / 2`` recovers the geometry's time.

``thermal_noise=False`` leaves the thermal noise out, for noise-free checks.
It is a verification switch; every campaign keeps the default.

LEAKAGE
-------
Transmit-to-receive leakage (:mod:`tss.l2_instrument.leakage`) is added to the samples when the configuration
enables it (``baseline_6u.yaml`` does, WP3 Phase 3).  Without it the samples have no leakage in them and the receiver
never clips on leakage.  Every ``ReceivedSignal`` this tier returns records whether it was modelled under the flag
``leakage_modelled``, and no verdict on INS-11 or INS-24 may be taken from a run made without it (code review A-L05).
"""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from dataclasses import replace as _replace
from typing import Any

import numpy as np

from tss import sweep_law
from tss.constants import C_LIGHT, K_BOLTZ
from tss.interfaces import EchoSet, ReceivedSignal, SweepSchedule
from tss.l2_instrument.antenna import ShortDipole, antenna_noise_temperature_k
from tss.l2_instrument.impairments import TransmitImpairments
from tss.l2_instrument.noise import (
    is_extrapolated,
    noise_density_dbm_per_hz,
    sky_temperature,
)
from tss.l2_instrument.oscillator import Oscillator
from tss.l2_instrument.receive_chain import FrontEnd, LeakageHighpass
from tss.l2_instrument.receiver import Receiver
from tss.l2_instrument.waveform import (
    sweep_bandwidth_hz,
    sweep_duration_s,
    sweep_frequency_hz,
    validate_schedule,
)
from tss.registry import register
from tss.units import db, undb, w_to_dbm

__all__ = [
    "BaselineInstrument",
    "SequenceContext",
    "DEFAULT_DESIGN_RANGE_M",
    "DEFAULT_POLARIZATION_LOSS_DB",
    "DelayTrace",
]

#: Design unambiguous range, m: the INS-04 threshold.  With no configured
#: sample rate the digitiser runs at the INS-06 rate that reaches it.
DEFAULT_DESIGN_RANGE_M = 1.05e6

MAX_ECHO_DELAY_S = 3.0e3
"""An echo delayed longer than this is ignored.

A sounding frequency that lands on a layer's peak gets a delay without bound from the analytic L1 tier (18,653 s in
one depletion case), and the impairment draw of the record is sized by the longest delay, so one such echo can ask for
more memory than there is.  This is a bound on that size, not the record's length: an echo delayed longer than the
record adds nothing to it either, but those up to this bound still size the draw, as they did in the pinned depletion
runs (longest 1,876 s), so that their samples stay the same.
"""

#: Relative guard on the INS-06 rate, so that the unambiguous range computed
#: back from it is not a rounding error short of the design range.
_RATE_GUARD = 1.0e-9

#: Fixed-point passes used to find the emission time of a dispersed echo.  The
#: contraction factor is ``|d tau_g / d f| K``, about 0.005 for the A1 sweep in
#: a 150 km scale height, so six passes are far more than double precision needs.
_DISPERSION_ITERATIONS = 6


class DelayTrace:
    """Group delay against frequency along one echo trace, and its integral.

    Piecewise linear through the knots and extended linearly beyond them with
    the slope of the end segment, so that the delay and its frequency integral
    are exact for the model and continuous everywhere.  A trace needs at least
    two knots at distinct frequencies.
    """

    def __init__(self, freq_hz: np.ndarray, delay_s: np.ndarray) -> None:
        f = np.asarray(freq_hz, dtype=float)
        tau = np.asarray(delay_s, dtype=float)
        order = np.argsort(f)
        f, tau = f[order], tau[order]
        if f.size < 2 or np.any(np.diff(f) <= 0.0):
            raise ValueError("a delay trace needs two or more distinct frequencies")
        self.freq_hz = f
        self.tau_s = tau
        self.slope_s_per_hz = np.diff(tau) / np.diff(f)
        # Cycles of phase path at each knot, int tau df, anchored so that a
        # constant delay gives f * tau exactly.
        self.cycles = np.concatenate(
            [[f[0] * tau[0]], f[0] * tau[0] + np.cumsum(0.5 * (tau[:-1] + tau[1:]) * np.diff(f))]
        )

    def _segment(self, f_hz: np.ndarray | float) -> tuple[np.ndarray, np.ndarray]:
        f = np.asarray(f_hz, dtype=float)
        j = np.clip(np.searchsorted(self.freq_hz, f, side="right") - 1, 0, self.freq_hz.size - 2)
        return j, f - self.freq_hz[j]

    def delay_s(self, f_hz: np.ndarray | float) -> np.ndarray:
        """Group delay at ``f_hz``."""
        j, d = self._segment(f_hz)
        return self.tau_s[j] + self.slope_s_per_hz[j] * d

    def phase_cycles(self, f_hz: np.ndarray | float) -> np.ndarray:
        """``int tau_g df`` up to ``f_hz``, in cycles."""
        j, d = self._segment(f_hz)
        return self.cycles[j] + self.tau_s[j] * d + 0.5 * self.slope_s_per_hz[j] * d**2


def _traces_by_mode(
    freq: np.ndarray, delay: np.ndarray, mode: np.ndarray | None, usable: np.ndarray
) -> dict[str, DelayTrace]:
    """One trace per mode, for the modes whose usable rows define one."""
    if mode is None or np.shape(mode) != np.shape(freq):
        labels = np.array([""] * freq.size, dtype=object)
    else:
        labels = np.array([str(m) for m in np.asarray(mode, dtype=object).ravel()], dtype=object)
    out: dict[str, DelayTrace] = {}
    for label in sorted(set(labels[usable].tolist())):
        sel = usable & (labels == label)
        f = freq[sel]
        if f.size < 2 or np.unique(f).size != f.size:
            continue
        out[label] = DelayTrace(f, delay[sel])
    return out


@dataclass(frozen=True)
class SequenceContext:
    """How one sweep sits in a drift-mode sequence (module docstring, SEQUENCES).

    ``realization`` is an impairment realization (or a window on one) for this
    sweep's record, used in place of a fresh draw; ``blank_first_delay``
    leaves the first group delay of each echo empty on a uniform sweep.
    """

    realization: Any = None
    blank_first_delay: bool = False
    #: Apply ``EchoSet.doppler_hz`` inside the sweep whatever the impairments
    #: say.  The drift mode always does: a sequence without it would carry the
    #: Doppler between sweeps and not within them.
    apply_doppler: bool = False
    #: Entries added to the record's flags (the sequence's own bookkeeping).
    extra_flags: Mapping[str, Any] | None = None
    #: Time in the record, s, at which the echo set was evaluated: the Doppler
    #: turns the phase by ``-2 pi f_d (t - t_row)`` with
    #: ``t_row = doppler_reference_s + geometry_delay_fraction * tau_g``.  A
    #: sequence evaluates L1 at each sweep's centre, so its phase there is exact
    #: and the error of holding the Doppler fixed is second order about it.
    doppler_reference_s: float = 0.0
    #: An echo received at ``t`` left at ``t - tau`` and was reflected at
    #: ``t - tau / 2``, so the echo set evaluated for the platform and medium
    #: at a time describes what arrives half a delay later.  A sequence sets 0.5
    #: (WP5 Phase 3, 2026-11-25): with 0, the phase of an echo stood half a
    #: delay early against its amplitude, which biased route one by
    #: ``v^2 / (mu_sat c)``, about 0.2 m/s.
    geometry_delay_fraction: float = 0.0


class RealizationWindow:
    """One sweep's record on an impairment draw that spans a sequence.

    Gives the methods :meth:`BaselineInstrument.receive` and the leakage use,
    on samples ``offset`` to ``offset + n`` of the sequence's draw, so that
    the oscillator's phase runs on from one sweep into the next (WP5 Phase 2).
    """

    def __init__(self, realization: Any, offset: int, n: int) -> None:
        self.base = realization
        self.offset = int(offset)
        self.n = int(n)
        self.fs = realization.fs
        self.t0 = 0.0  # each record's own time starts at zero
        self.imp = realization.imp

    def _cut(self, x: np.ndarray) -> np.ndarray:
        return np.asarray(x)[self.offset : self.offset + self.n]

    def ref_phase(self) -> np.ndarray:
        return self._cut(self.base.ref_phase())

    def tx_phase(self, tau_s: float = 0.0) -> np.ndarray:
        return self._cut(self.base.tx_phase(tau_s))

    def tx_amplitude(self, tau_s: float = 0.0) -> np.ndarray:
        return self._cut(self.base.tx_amplitude(tau_s))

    def residual_phase(self, tau_s: float) -> np.ndarray:
        return self._cut(self.base.residual_phase(tau_s))

    def tx_phase_window(self, tau_s: float, lo: int, hi: int) -> np.ndarray:
        return self.base.tx_phase_window(tau_s, lo + self.offset, hi + self.offset)

    def tx_amplitude_window(self, tau_s: float, lo: int, hi: int) -> np.ndarray:
        return self.base.tx_amplitude_window(tau_s, lo + self.offset, hi + self.offset)


def _is_facet(flag: Any) -> bool:
    return str(flag).startswith("facet:")


def _is_halo(flag: Any) -> bool:
    """A scatterer of a facet's diffuse halo (``l1_propagation.facet``)."""
    return str(flag).startswith("halo:")


def _substreams(rng: np.random.Generator, n: int) -> list[np.random.Generator]:
    """``n`` independent child generators of ``rng``, without advancing it.

    A generator that cannot spawn (one built without a SeedSequence, or a test
    double) is returned ``n`` times, which is the single shared stream this
    tier used before 2026-11-08.
    """
    try:
        return list(rng.spawn(n))
    except (AttributeError, TypeError, ValueError):
        return [rng] * n


#: Spawn-key element of the fading stream.  It is far above any child counter, so
#: the stream cannot coincide with a spawned child of the same generator.
_FADING_STREAM_KEY = 0xFAD1

def _keyed_stream(rng: np.random.Generator, key: int) -> np.random.Generator:
    """An independent child stream of ``rng`` named by ``key``, which leaves ``rng`` alone.

    :meth:`numpy.random.Generator.spawn` advances the generator's child counter,
    so a sub-model that spawns when it is switched on shifts every stream spawned
    after it.  A stream built from the seed sequence and a fixed key does not, so
    switching fading on leaves the oscillator, leakage and canceller draws as
    they were (code review A-H01).  A generator without a seed sequence falls
    back to :func:`_substreams`.
    """
    seed_seq = getattr(getattr(rng, "bit_generator", None), "seed_seq", None)
    if seed_seq is None or not hasattr(seed_seq, "spawn_key"):
        return _substreams(rng, 1)[0]
    child = np.random.SeedSequence(entropy=seed_seq.entropy,
                                   spawn_key=(*seed_seq.spawn_key, int(key)))
    return np.random.Generator(type(rng.bit_generator)(child))


def _leakage_model_from_config(leak: Mapping[str, Any], isolation: Mapping[str, Any]) -> Any:
    """The leakage model a ``leakage`` block asks for.

    ``profile: mom_bus`` (the default when leakage is on, decision of
    2026-10-28) loads the moment-method isolation of the dipoles on the 6U
    bus, ``mom_geometry`` and ``mom_match`` choosing the column; ``flat`` takes
    ``isolation.transmit_receive_db``.  The coupling delay is
    ``isolation.coupling_delay_s`` either way.
    """
    from tss.l2_instrument import leakage as _lk

    profile = str(leak.get("profile", "mom_bus"))
    delay = float(isolation.get("coupling_delay_s", _lk.BASELINE_COUPLING_DELAY_S))
    if profile == "flat":
        return _lk.LeakageModel.from_config(isolation)
    if profile == "mom_bus":
        return _lk.mom_anchor_model(
            str(leak.get("mom_geometry", "bus_crossed_ends_offset")),
            str(leak.get("mom_match", "simultaneous")),
            coupling_delay_s=delay,
        )
    raise ValueError(f"leakage profile must be 'mom_bus' or 'flat', got {profile!r}")


#: Headroom the INS-11 noise rule keeps between the residual leakage and the
#: digitiser's clip level (Requirements Rev G sec. 5.9; decision G5b).
_INS11_HEADROOM_DB = 10.0


#: Polarization loss, dB.  -3 dB for the O and X split and -3 dB for an
#: elliptically polarized wave received on a linear antenna.  The same figure
#: the link budget uses as its default.  It is not in the instrument
#: configuration because it is a property of the propagation and the antenna
#: together rather than of the instrument alone.
DEFAULT_POLARIZATION_LOSS_DB = -6.0


@register("l2", "baseline")
class BaselineInstrument:
    """Compose the L2 modules into an :class:`~tss.interfaces.L2Instrument`.

    Parameters
    ----------
    tx_power_w
        Transmit power at the power amplifier output.  INS-14's threshold is 1 W.
    tx_chain_efficiency_db
        Loss between the amplifier and the antenna terminals, negative, not
        counting the matching network.  The matching-network loss is part of
        the antenna's radiation efficiency and is carried there only (decision
        of 2026-10-17); the baseline configuration states 0 dB here.
    antenna
        A :class:`~tss.l2_instrument.antenna.ShortDipole`, or ``None`` to build
        the default 5 m one.  The same antenna is used for transmit and receive;
        the instrument shares one aperture and a separate receive antenna would
        be a different configuration.
    receiver, oscillator
        The receive chain and the frequency reference.
    stated_efficiency_db
        When given, this flat radiation efficiency replaces the frequency
        dependent one the physical antenna model computes.  The baseline
        configuration does not state one (decision of 2026-10-17): its
        efficiency follows the sounding frequency, matching-coil loss included.
    polarization_loss_db, extra_loss_db
        Applied to every echo.
    sample_rate_hz
        Complex digitiser rate, Hz.  ``None``, the default, runs at the INS-06
        rate for the sweep in use: see :meth:`sample_rate_for` and the module
        docstring, THE SAMPLE RATE.
    design_range_m
        The unambiguous range the INS-06 rate is set to reach.  Default
        :data:`DEFAULT_DESIGN_RANGE_M`, the INS-04 threshold.  Ignored when
        ``sample_rate_hz`` is given.
    max_samples
        Cap on the record length.  A sweep longer than this is generated only up
        to the cap and the truncation is recorded in the flags, together with
        how many echo rows fell outside the generated window.  A silently
        shortened record would read as an ionogram with a missing top end.
    sky_model
        Passed to :func:`tss.l2_instrument.noise.sky_temperature`.
    sky_edge_k
        The sky brightness temperature at the band edge, 0.33 MHz, in K, or ``None`` (the default) for the
        model as it is.  Only with ``sky_model="franklin"``.  It is how the WP12 bracket (1e7 to 4e7 K) is
        carried through the chain; see :func:`tss.l2_instrument.linkbudget.sky_temperature` for the curve.
        The sky slice of the WP7 trade study sets it.  It is in the record only when it is set.
    sky_reference
        The name of a WP12 sky level (:mod:`tss.l2_instrument.sky_reference`), or ``None`` (the default) for the model as
        it is.  It resolves to ``sky_edge_k`` and cannot be given together with it.  ``wp12_working_*`` is the
        range Andrew adopted on 31 December 2026; the default stays ``None``.  The record carries the name when it is set.
    sky_offset_db
        A level in dB added to the sky temperature at every frequency (``T_sky * 10**(sky_offset_db / 10)``), or ``None`` (the
        default) for the sky as it is.  It applies to whichever sky the other options give and must be finite.  It is the
        sensitivity run of 31 December 2026 for the second sky of Hartz (1969), about 2.4 dB above the L2 default near 1 MHz.
        The record carries it only when it is set, so every other record is as it was.
    quantise
        Whether to run the quantiser.  Off is useful for isolating whether an
        effect is quantisation or something else.
    in_dwell_dispersion
        Whether the delay of an echo follows its trace through the dwell, as it
        does in the ionosphere, or is held at one value per row.  On by default.
        Off reproduces the undispersed samples this tier produced before
        2026-10-05 and is there so the two can be compared.
    """

    def __init__(
        self,
        *,
        tx_power_w: float = 1.0,
        tx_chain_efficiency_db: float = 0.0,
        antenna: ShortDipole | None = None,
        receiver: Receiver | None = None,
        oscillator: Oscillator | None = None,
        stated_efficiency_db: float | None = None,
        polarization_loss_db: float = DEFAULT_POLARIZATION_LOSS_DB,
        extra_loss_db: float = 0.0,
        sample_rate_hz: float | None = None,
        design_range_m: float = DEFAULT_DESIGN_RANGE_M,
        max_samples: int = 1 << 20,
        sky_model: str = "franklin",
        sky_edge_k: float | None = None,
        sky_reference: str | None = None,
        sky_offset_db: float | None = None,
        quantise: bool = True,
        in_dwell_dispersion: bool = True,
        isolation: Mapping[str, Any] | None = None,
        impairments: TransmitImpairments | None = None,
        leakage: Any = None,
        leakage_enabled: bool = False,
        front_end: FrontEnd | None = None,
        front_end_enabled: bool | None = None,
        highpass: LeakageHighpass | None = None,
        highpass_enabled: bool | None = None,
        leakage_primed: bool = True,
        canceller_bound_db: float | None = 30.0,
        canceller: Any = None,
        resources: Mapping[str, Any] | None = None,
        configuration_name: str = "",
        configuration_notes: tuple[str, ...] = (),
        thermal_noise: bool = True,
        fading: Any = None,
    ) -> None:
        if tx_power_w <= 0.0:
            raise ValueError("tx_power_w must be positive")
        if sample_rate_hz is not None and not float(sample_rate_hz) > 0.0:
            raise ValueError("sample_rate_hz must be positive")
        if not float(design_range_m) > 0.0:
            raise ValueError("design_range_m must be positive")
        if max_samples < 16:
            raise ValueError("max_samples must be at least 16")
        self.tx_power_w = float(tx_power_w)
        self.tx_chain_efficiency_db = float(tx_chain_efficiency_db)
        self.antenna = antenna if antenna is not None else ShortDipole()
        self.receiver = receiver if receiver is not None else Receiver()
        self.oscillator = oscillator if oscillator is not None else Oscillator()
        self.stated_efficiency_db = (
            None if stated_efficiency_db is None else float(stated_efficiency_db)
        )
        self.polarization_loss_db = float(polarization_loss_db)
        self.extra_loss_db = float(extra_loss_db)
        self.sample_rate_hz = None if sample_rate_hz is None else float(sample_rate_hz)
        self.design_range_m = float(design_range_m)
        self.max_samples = int(max_samples)
        self.sky_model = str(sky_model)
        self.sky_reference = None if sky_reference is None else str(sky_reference)
        if self.sky_reference is not None:
            if sky_edge_k is not None:
                raise ValueError("give sky_reference or sky_edge_k, not both")
            from tss.l2_instrument.sky_reference import edge_k as _named_edge_k

            sky_edge_k = _named_edge_k(self.sky_reference)
        if sky_edge_k is not None:
            if self.sky_model != "franklin":
                raise ValueError("sky_edge_k applies to sky_model 'franklin' only")
            if not float(sky_edge_k) > 0.0:
                raise ValueError("sky_edge_k must be positive")
        self.sky_edge_k = None if sky_edge_k is None else float(sky_edge_k)
        if sky_offset_db is not None and not math.isfinite(float(sky_offset_db)):
            raise ValueError("sky_offset_db must be finite")
        self.sky_offset_db = None if sky_offset_db is None else float(sky_offset_db)
        self.quantise = bool(quantise)
        self.in_dwell_dispersion = bool(in_dwell_dispersion)
        self.isolation = dict(isolation or {})
        self.impairments = impairments if impairments is not None else TransmitImpairments.none()
        # WP3 Phase 3.  The leakage is off unless asked for (decision of
        # 2026-10-28: off until Phase 4 scores it).  The front end and the
        # high-pass follow the leakage switch unless set explicitly.
        self.leakage_enabled = bool(leakage_enabled)
        if self.leakage_enabled and leakage is None:
            from tss.l2_instrument import leakage as _lk

            leakage = _lk.LeakageModel.from_config(self.isolation)
        self.leakage = leakage
        self.front_end = front_end if front_end is not None else FrontEnd()
        self.front_end_enabled = (
            self.leakage_enabled if front_end_enabled is None else bool(front_end_enabled)
        )
        self.highpass = highpass if highpass is not None else LeakageHighpass()
        self.highpass_enabled = (
            self.leakage_enabled if highpass_enabled is None else bool(highpass_enabled)
        )
        # WP3 Phase 4.  The transmitter runs between sweeps (operating
        # assumption of 2026-10-28), so the leakage is already present and the
        # high-pass already settled on it when a record starts.  The canceller
        # bound is the residual with the leakage taken down by that much ahead
        # of the receiver, an ideal canceller reported beside the score (WP5
        # owns the real one).
        self.leakage_primed = bool(leakage_primed)
        self.canceller_bound_db = None if canceller_bound_db is None else float(canceller_bound_db)
        # WP3 Phase 5: an RF canceller ahead of the front end
        # (tss.l2_instrument.leakage.RFCanceller), or None.
        self.canceller = canceller
        self.resources = dict(resources or {})
        self.configuration_name = str(configuration_name)
        self.configuration_notes = tuple(str(n) for n in configuration_notes)
        self.thermal_noise = bool(thermal_noise)
        # WP5 Phase 2: the fading model applied by receive_sequence to facet
        # rows, or None (tss.l2_instrument.fading.FadingModel).
        self.fading = fading

    # -- configuration -------------------------------------------------------

    @classmethod
    def from_config(cls, cfg: Mapping[str, Any], **overrides: Any) -> BaselineInstrument:
        """Build from the instrument configuration shape.

        The shape is the one in ``config/instrument/baseline_6u.yaml``: blocks
        named ``transmit``, ``antenna``, ``receiver``, ``isolation``,
        ``oscillator`` and ``resources``.  Keys that are not recognised are
        ignored rather than rejected, so that adding a key to the configuration
        for another consumer does not break this one.
        """
        transmit = dict(cfg.get("transmit", {}))
        antenna_cfg = dict(cfg.get("antenna", {}))
        antenna = ShortDipole.from_config(antenna_cfg)
        receiver_cfg = dict(cfg.get("receiver", {}))
        rate = receiver_cfg.get("sample_rate_hz")
        kwargs: dict[str, Any] = dict(
            tx_power_w=float(transmit.get("power_w", 1.0)),
            tx_chain_efficiency_db=float(transmit.get("efficiency_db", 0.0)),
            antenna=antenna,
            receiver=Receiver.from_config(dict(cfg.get("receiver", {}))),
            oscillator=Oscillator.from_config(dict(cfg.get("oscillator", {}))),
            stated_efficiency_db=antenna_cfg.get("radiation_efficiency_db"),
            in_dwell_dispersion=bool(cfg.get("in_dwell_dispersion", True)),
            isolation=dict(cfg.get("isolation", {})),
            resources=dict(cfg.get("resources", {})),
            configuration_name=str(cfg.get("name", "")),
            configuration_notes=tuple(cfg.get("configuration_overrides", ()) or ()),
            sample_rate_hz=None if rate is None else float(rate),
            design_range_m=float(receiver_cfg.get("design_range_m", DEFAULT_DESIGN_RANGE_M)),
        )
        if "impairments" not in overrides:
            kwargs["impairments"] = TransmitImpairments.from_config(
                cfg.get("transmit_impairments"), oscillator=kwargs["oscillator"]
            )
        leak_cfg = dict(cfg.get("leakage") or {})
        kwargs["leakage_enabled"] = bool(leak_cfg.get("enabled", False))
        if kwargs["leakage_enabled"] and "leakage" not in overrides:
            kwargs["leakage"] = _leakage_model_from_config(leak_cfg, dict(cfg.get("isolation") or {}))
        fe_cfg = dict(cfg.get("front_end") or {})
        kwargs["front_end"] = FrontEnd.from_config(fe_cfg)
        kwargs["front_end_enabled"] = fe_cfg.get("enabled")
        hp_cfg = dict(cfg.get("leakage_highpass") or {})
        kwargs["highpass"] = LeakageHighpass.from_config(hp_cfg)
        kwargs["highpass_enabled"] = hp_cfg.get("enabled")
        kwargs["leakage_primed"] = bool(leak_cfg.get("primed", True))
        cb = leak_cfg.get("canceller_bound_db", 30.0)
        kwargs["canceller_bound_db"] = None if cb is None else float(cb)
        if "canceller" not in overrides:
            from tss.l2_instrument.leakage import RFCanceller

            kwargs["canceller"] = RFCanceller.from_config(cfg.get("canceller"))
        kwargs.update(overrides)
        return cls(**kwargs)

    def sample_rate_for(self, sweep: SweepSchedule) -> float:
        """Complex digitiser rate for a sweep, Hz.

        The configured ``sample_rate_hz`` when there is one.  Otherwise the
        INS-06 rate ``4 K_f R / c`` at the sweep's fastest rate (for a stepped
        sweep ``k_f_hz_per_s`` is the peak step rate), with ``R`` the design
        range, so that ``c fs / (4 K_f)`` is the design range.  It never
        depends on the echoes.
        """
        if self.sample_rate_hz is not None:
            return self.sample_rate_hz
        k = abs(float(sweep.k_f_hz_per_s))
        if k <= 0.0:
            raise ValueError("SweepSchedule.k_f_hz_per_s must be non-zero")
        return 4.0 * k * self.design_range_m / C_LIGHT * (1.0 + _RATE_GUARD)

    # -- antenna terms -------------------------------------------------------

    def efficiency_db(self, f_mhz: np.ndarray | float) -> np.ndarray:
        """Radiation efficiency used for this run, dB.

        The stated figure when the configuration gives one, otherwise the
        physical model.  Which was used is in :meth:`describe`.
        """
        if self.stated_efficiency_db is not None:
            return np.full(np.shape(np.asarray(f_mhz, dtype=float)), self.stated_efficiency_db)
        return np.asarray(self.antenna.efficiency_db(f_mhz), dtype=float)

    def gain_dbi(self, f_mhz: np.ndarray | float) -> np.ndarray:
        """``G = D + eta``.  Directivity and efficiency added, never lumped."""
        return self.efficiency_db(f_mhz) + self.antenna.directivity_dbi

    def antenna_temperature_k(self, f_mhz: np.ndarray | float) -> np.ndarray:
        """``T_a = eta T_sky + (1-eta) T_phys`` at the given frequencies."""
        eta = undb(self.efficiency_db(f_mhz))
        t_sky = np.asarray(sky_temperature(f_mhz, self.sky_model, edge_k=self.sky_edge_k), dtype=float)
        if self.sky_offset_db is not None:
            t_sky = t_sky * 10.0 ** (self.sky_offset_db / 10.0)
        return antenna_noise_temperature_k(eta, t_sky, self.antenna.physical_temperature)

    # -- the contract --------------------------------------------------------

    def receive(
        self,
        echoes: EchoSet,
        sweep: SweepSchedule,
        rng: np.random.Generator,
        *,
        sequence: SequenceContext | None = None,
    ) -> ReceivedSignal:
        """De-chirped baseband for one sweep.  Inputs are never modified.

        ``sequence`` is given when the sweep is one of a drift-mode sequence
        (module docstring, SEQUENCES); without it the record is the one this
        tier always made.
        """
        validate_schedule(sweep)
        blank_first = bool(sequence is not None and sequence.blank_first_delay)
        imp = self.impairments
        # Each L2 sub-model draws from a stream of its own (module docstring,
        # RANDOM STREAMS; code review F3, 2026-11-08).
        imp_rng, leak_rng, canc_rng = _substreams(rng, 3)
        substreams = imp_rng is not rng
        freq = np.asarray(echoes.freq_hz, dtype=float)
        delay = np.asarray(echoes.group_delay_s, dtype=float)
        amp_db = np.asarray(echoes.amplitude_db, dtype=float)
        if not (freq.shape == delay.shape == amp_db.shape):
            raise ValueError(
                "EchoSet.freq_hz, .group_delay_s and .amplitude_db must be parallel; "
                f"got {freq.shape}, {delay.shape}, {amp_db.shape}"
            )

        flags_in = (
            np.asarray(echoes.flags, dtype=object)
            if echoes.flags is not None
            else np.array([""] * freq.size, dtype=object)
        )
        usable = (
            np.isfinite(freq)
            & np.isfinite(delay)
            & np.isfinite(amp_db)
            & (delay > 0.0)
            & ~(delay > MAX_ECHO_DELAY_S)  # see the constant
            & np.array(
                [str(f) not in ("evanescent", "penetrating") for f in flags_in.ravel()[: freq.size]],
                dtype=bool,
            )
        )

        rows_unbounded = int(np.count_nonzero(np.isfinite(delay) & (delay > MAX_ECHO_DELAY_S)))

        duration_s = sweep_duration_s(sweep)
        direction = int(sweep.direction)
        k = float(sweep.k_f_hz_per_s)
        f0 = float(sweep.f_start_hz) if direction > 0 else float(sweep.f_stop_hz)

        max_delay = float(np.max(delay[usable])) if np.any(usable) else 0.0
        beat_max = k * max_delay
        # The digitiser rate is the instrument's (INS-06), never the echoes'.
        fs_hz = self.sample_rate_for(sweep)
        unambiguous_m = C_LIGHT * fs_hz / (4.0 * k)
        n_full = int(np.floor(duration_s * fs_hz))
        n_samples = int(min(max(n_full, 16), self.max_samples))
        truncated = n_samples < n_full
        modelled_s = n_samples / fs_hz

        t = np.arange(n_samples, dtype=float) / fs_hz
        stepped = sweep_law.is_stepped(sweep)
        if stepped:
            # The A1 stepped law: each step has its own rate, so the beat of an
            # echo depends on which step it was transmitted in and which step
            # it is received in.  The ideal law is used, as it is for the
            # uniform sweep below.
            # The transmitted law carries the sweep's nonlinearity only when
            # the impairments say so (WP3 Phase 2); an independent reference
            # (INS-21 off) sweeps the ideal law.
            ideal = _replace(sweep, nonlinearity_ppm=0.0)
            law = sweep if imp.sweep_nonlinearity else ideal
            ref_law = law if imp.single_reference else ideal
            f_tx = sweep_law.frequency_hz(law, t)
            phi_rx = sweep_law.phase_rad(ref_law, t)

            def tx_frequency(x: np.ndarray) -> np.ndarray:
                return sweep_law.frequency_hz(law, x)

            def tx_phase(x: np.ndarray) -> np.ndarray:
                return sweep_law.phase_rad(law, x)

            def ref_phase_law(x: np.ndarray) -> np.ndarray:
                return sweep_law.phase_rad(ref_law, x)
        else:
            f_tx = f0 + direction * k * t

            def tx_frequency(x: np.ndarray) -> np.ndarray:
                return f0 + direction * k * x

            def tx_phase(x: np.ndarray) -> np.ndarray:
                return 2.0 * np.pi * (f0 * x + direction * k * x**2 / 2.0)

            ref_phase_law = tx_phase

        # Clutter rows (WP4 Phase 1, tss.l1_propagation.clutter) are synthesised
        # like echoes but never join a mode's dispersion trace: they are not on
        # it, and a trace with two delays at one frequency is not a trace.
        is_clutter = np.array([str(f).startswith("clutter:") for f in flags_in.ravel()[: freq.size]],
                              dtype=bool)
        is_facet = np.array([_is_facet(f) for f in flags_in.ravel()[: freq.size]], dtype=bool)
        is_halo = np.array([_is_halo(f) for f in flags_in.ravel()[: freq.size]], dtype=bool)
        off_trace = is_clutter | is_facet | is_halo
        pd_in = getattr(echoes, "phase_delay_s", None)
        phase_delay = (
            np.asarray(pd_in, dtype=float) if pd_in is not None and np.shape(pd_in) == freq.shape else None
        )
        rows_phase_path = 0
        traces = (
            _traces_by_mode(freq, delay, getattr(echoes, "mode", None), usable & ~off_trace)
            if self.in_dwell_dispersion
            else {}
        )
        mode_in = getattr(echoes, "mode", None)
        if mode_in is None or np.shape(mode_in) != freq.shape:
            row_mode = np.array([""] * freq.size, dtype=object)
        else:
            row_mode = np.array([str(m) for m in np.asarray(mode_in, dtype=object).ravel()], dtype=object)

        # Per-row visit time and dwell window.  The spacing is taken from the
        # echo set itself, because that is the frequency step the sounding
        # actually used, and the dwell that follows from it is the dwell the
        # sounding actually got.
        unique_f = np.unique(freq[usable]) if np.any(usable) else np.array([], dtype=float)
        if stepped:
            # A stepped sweep fixes the dwell: each row is filed in the step
            # that contains its frequency and fills that step.
            dwell_s = float(sweep.step_dwell_s)
        elif unique_f.size > 1:
            df = float(np.median(np.diff(unique_f)))
            dwell_s = max(abs(df) / k, 2.0 / fs_hz)
        else:
            df = sweep_bandwidth_hz(sweep)
            dwell_s = max(abs(df) / k, 2.0 / fs_hz)

        # Transmitter impairments (WP3 Phase 2): one draw for the record, which
        # the leakage of the same record must share (Phase 3).
        realization = None
        ref_noise = None
        if sequence is not None and sequence.realization is not None:
            realization = sequence.realization
            ref_noise = realization.ref_phase()
        elif imp.needs_realization:
            realization = imp.realize(
                sweep, fs_hz, n_samples, imp_rng, max_delay_s=1.2 * max_delay + 1.0e-3
            )
            ref_noise = realization.ref_phase()
        dopp_in = getattr(echoes, "doppler_hz", None)
        want_doppler = imp.doppler or bool(sequence is not None and sequence.apply_doppler)
        dopp = (
            np.asarray(dopp_in, dtype=float)
            if want_doppler and dopp_in is not None and np.shape(dopp_in) == freq.shape
            else None
        )
        rows_doppler = 0

        samples = np.zeros(n_samples, dtype=complex)
        rows_used = 0
        rows_outside = 0
        rows_dispersed = 0
        max_delay_change_s = 0.0
        for row in np.nonzero(usable)[0]:
            f_k = float(freq[row])
            if stepped:
                t_k = float(sweep_law.time_at_frequency_s(sweep, f_k))
            else:
                t_k = direction * (f_k - f0) / k
            if not (0.0 <= t_k <= modelled_s):
                rows_outside += 1
                continue
            if stepped:
                i_step = int(sweep_law.step_index(sweep, t_k))
                w_lo, w_hi = i_step * dwell_s, (i_step + 1) * dwell_s
            else:
                w_lo, w_hi = t_k - dwell_s / 2.0, t_k + dwell_s / 2.0
            lo = int(np.floor(max(w_lo, 0.0) * fs_hz))
            hi = int(np.ceil(min(w_hi, modelled_s) * fs_hz))
            if hi <= lo:
                rows_outside += 1
                continue

            tau = float(delay[row])
            f_mhz = f_k / 1.0e6
            # The same antenna transmits and receives, so its gain appears
            # twice.  amp_db already carries the spreading and the absorption.
            gain_dbi = float(self.gain_dbi(f_mhz))
            power_dbw = (
                db(self.tx_power_w)
                + self.tx_chain_efficiency_db
                + gain_dbi
                + float(amp_db[row])
                + self.polarization_loss_db
                + self.extra_loss_db
                + gain_dbi
            )
            amplitude = np.sqrt(undb(power_dbw))

            tt = t[lo:hi]
            imp_phase: np.ndarray | float = 0.0
            imp_amp: np.ndarray | float = 1.0
            if realization is not None:
                imp_phase = ref_noise[lo:hi] - realization.tx_phase_window(tau, lo, hi)
                imp_amp = realization.tx_amplitude_window(tau, lo, hi)
            if dopp is not None and np.isfinite(dopp[row]):
                # A closing echo beats at f_R - f_d on an up-sweep and
                # -(f_R + f_d) on a down-sweep (tss.l1_propagation.doppler).
                t_ref = 0.0 if sequence is None else (
                    float(sequence.doppler_reference_s) + float(sequence.geometry_delay_fraction) * tau
                )
                imp_phase = imp_phase - 2.0 * np.pi * float(dopp[row]) * (tt - t_ref)
                rows_doppler += 1
            trace = None if off_trace[row] else traces.get(str(row_mode[row]))
            if phase_delay is not None and np.isfinite(phase_delay[row]):
                # The carrier follows the phase path (module docstring, THE
                # PHASE PATH).  Zero when the two delays are equal.  A row on a
                # dispersion trace takes its phase from the trace, whose phase
                # path d(f tau_p)/df = tau_g already holds ``2 pi f (tau_p - tau_g)``;
                # adding the row correction as well would count it twice (code
                # review A-M01).
                d_path = float(phase_delay[row]) - tau
                if d_path != 0.0 and trace is None:
                    imp_phase = imp_phase + 2.0 * np.pi * f_k * d_path
                rows_phase_path += 1
            if trace is not None:
                # The delay follows the trace through the dwell.  Find when each
                # received sample left the antenna, t = t_e + tau_g(f(t_e)), and
                # take the phase of the transmitted law there advanced along the
                # phase path (module docstring, DISPERSION WITHIN A DWELL).  The
                # step transition needs no separate case here either, because
                # f(t_e) is read from the law whichever step t_e falls in.
                t_e = tt - tau
                for _ in range(_DISPERSION_ITERATIONS):
                    t_e = tt - np.clip(trace.delay_s(tx_frequency(t_e)), 0.0, None)
                f_e = tx_frequency(t_e)
                tau_e = tt - t_e
                phase = (
                    ref_phase_law(tt)
                    - tx_phase(t_e)
                    - 2.0 * np.pi * f_e * tau_e
                    + 2.0 * np.pi * trace.phase_cycles(f_e)
                )
                live = t_e >= 0.0
                samples[lo:hi] += np.where(live, amplitude * imp_amp * np.exp(1j * (phase + imp_phase)), 0.0)
                rows_used += 1
                rows_dispersed += 1
                if np.any(live):
                    seen = tau_e[live]
                    max_delay_change_s = max(max_delay_change_s, float(seen.max() - seen.min()))
                continue
            if stepped:
                # The exact de-chirped phase, phi(t) - phi(t - tau), from the
                # transmitted law itself.  Inside a step it is the uniform form
                # below with that step's start frequency and rate.  In the first
                # tau of a step the echo left the antenna during the previous
                # step, and the beat ramps from K_(i-1) tau to K_i tau; the
                # difference of the exact phases carries that transition with no
                # separate case.  Nothing had been transmitted before the sweep
                # started, so samples earlier than tau carry no echo.
                phase = phi_rx[lo:hi] - tx_phase(tt - tau)
                live = tt >= tau
                samples[lo:hi] += np.where(live, amplitude * imp_amp * np.exp(1j * (phase + imp_phase)), 0.0)
                rows_used += 1
                continue
            else:
                phase = 2.0 * np.pi * (
                    f0 * tau + direction * k * tau * tt - direction * k * tau**2 / 2.0
                )
            if blank_first:
                live = tt >= tau
                samples[lo:hi] += np.where(live, amplitude * imp_amp * np.exp(1j * (phase + imp_phase)), 0.0)
            else:
                samples[lo:hi] += amplitude * imp_amp * np.exp(1j * (phase + imp_phase))
            rows_used += 1

        # Echoes beyond the unambiguous range fold back into the record, as they
        # would in the instrument.  They are counted against the rate of the
        # step that sounds them, so a reader can tell a folded trace from a
        # measured one.
        rows_beyond = 0
        if np.any(usable):
            f_u = freq[usable]
            if stepped:
                k_u = np.asarray(
                    sweep_law.rate_hz_per_s(sweep, sweep_law.time_at_frequency_s(sweep, f_u)),
                    dtype=float,
                )
            else:
                k_u = np.full(f_u.shape, k)
            rows_beyond = int(np.count_nonzero(k_u * delay[usable] > fs_hz / 2.0))

        # Interference (WP4 Phase 1): carriers listed by the clutter generator,
        # added at the receiver input like the echoes, before the leakage, the
        # noise and the receive chain (tss.l2_instrument.interference).
        carriers = getattr(echoes, "interference", None)
        carrier_info: dict[str, Any] = {"carriers_listed": 0, "carriers_rendered": 0,
                                        "carrier_power_dbm_max": None}
        if carriers:
            from tss.l2_instrument.interference import render_carriers

            if stepped:
                ref_phase_t = phi_rx
            else:
                ref_phase_t = ref_phase_law(t)
            x_c, carrier_info = render_carriers(
                carriers, phi_ref_rad=ref_phase_t, f_ref_hz=f_tx, t_s=t, fs_hz=fs_hz,
                gain_dbi=self.gain_dbi, polarization_loss_db=self.polarization_loss_db,
            )
            samples = samples + x_c

        # Leakage (WP3 Phase 3).  Added at the receiver input, before the noise
        # and the receive chain, and drawn from the record's impairment
        # realization so that it and the echoes share one oscillator.
        leak = None
        leak_uncancelled = None
        g_canc = None
        if self.leakage_enabled and self.leakage is not None:
            from tss.l2_instrument import leakage as _lk

            leak = _lk.leakage_signal(
                sweep, fs_hz, self.leakage, leak_rng, n_samples=n_samples, t0_s=0.0,
                transmit_power_w=self.tx_power_w,
                tx_chain_efficiency_db=self.tx_chain_efficiency_db,
                impairments=imp, realization=realization, primed=self.leakage_primed,
            )
            leak_uncancelled = leak
            g_canc = None
            if self.canceller is not None:
                # WP3 Phase 5: the RF canceller subtracts a weighted sample of
                # the transmitted signal, so the leakage keeps its noise in
                # proportion; it adds its own noise when it is active.
                g_canc = self.canceller.residual_factor(sweep, t, self.leakage, canc_rng)
                leak = leak * g_canc
                c_noise = self.canceller.added_noise(n_samples, fs_hz, canc_rng)
                if c_noise is not None:
                    leak = leak + c_noise
            samples = samples + leak

        # Noise.  The antenna temperature follows the sweep, because the sky is
        # three orders of magnitude colder at the top of the band than at the
        # bottom and a single band-averaged figure would be wrong at both ends.
        t_ant = self.antenna_temperature_k(np.clip(f_tx, 1.0, None) / 1.0e6)
        t_sys = t_ant + self.receiver.noise_temperature_k
        sigma = np.sqrt(K_BOLTZ * t_sys * fs_hz / 2.0)
        # The noise-free input is kept for the extra receive channels below,
        # each of which adds its own noise to it (code review F1, 2026-11-08).
        clean = samples
        if self.thermal_noise:
            samples = clean + rng.normal(0.0, sigma) + 1j * rng.normal(0.0, sigma)
        else:
            samples = clean.copy()

        # Receive chain.  Front end (bandpass-equivalent compression of the
        # composite), the leakage high-pass after the de-chirp (WP3 Phase 3),
        # then gain, clipping against the instantaneous dynamic range referred
        # to the median noise floor, and quantisation.
        hp_state = None
        if leak is not None and self.leakage_primed and self.highpass_enabled:
            hp_state = self.highpass.steady_state(self._front(samples[:1])[0], sweep, fs_hz)
        amplified = self.receiver.apply_gain(self._analog(samples, sweep, fs_hz, state=hp_state))
        noise_floor_w = float(np.median(K_BOLTZ * t_sys * fs_hz)) * float(
            undb(self.receiver.gain_db)
        )
        clip_level_w = self.receiver.clip_level_w(noise_floor_w)
        clipped, n_clipped = self.receiver.clip(amplified, clip_level_w)
        out = self.receiver.quantise(clipped, clip_level_w) if self.quantise else clipped

        channels = max(int(self.receiver.channels), 1)
        rows_out = [out]
        # The vector configuration of C5 is three channels.  Until
        # tss.l2_instrument.vector_array exists the extra channels carry the same
        # signal with an independent noise realisation, which is enough to
        # exercise the interface and is not enough to test anything about C5.
        # The flag ``vector_channels_are_placeholders`` says so on every record.
        # Each channel's noise is added to the noise-free input; until
        # 2026-11-08 it was added to channel 1's noisy samples, which gave the
        # extra channels +3 dB of noise correlated with channel 1 (review F1).
        for _ in range(channels - 1):
            extra_noise = (rng.normal(0.0, sigma) + 1j * rng.normal(0.0, sigma)) if self.thermal_noise else 0.0
            chain = self.receiver.apply_gain(
                self._analog(clean + extra_noise, sweep, fs_hz, state=hp_state)
            )
            chain, _ = self.receiver.clip(chain, clip_level_w)
            rows_out.append(
                self.receiver.quantise(chain, clip_level_w) if self.quantise else chain
            )
        block = np.vstack(rows_out)

        # Requirement evidence owned by L2 (WP3 Phase 4): the declared values
        # always, and the leakage scores when the leakage is in the record.
        l2_metrics = self._declared_metrics()
        per_step: dict[str, Any] | None = None
        if leak is not None:
            leak_metrics, per_step = self._leakage_metrics(
                leak, sweep, fs_hz, t_sys, clip_level_w, uncancelled=leak_uncancelled,
                canceller_factor=g_canc,
            )
            l2_metrics.update(leak_metrics)

        floor_f_mhz = unique_f / 1.0e6 if unique_f.size else np.array([1.0])
        noise_floor = noise_density_dbm_per_hz(
            self.antenna_temperature_k(floor_f_mhz) + self.receiver.noise_temperature_k
        )

        flags: dict[str, Any] = {
            # The samples are de-chirped baseband (see the module docstring).
            # L3 reads this and must not mix them against the sweep again.
            "dechirped": True,
            "fs_hz": fs_hz,
            "n_samples": n_samples,
            "sweep_duration_s": duration_s,
            "sweep_law": "stepped" if stepped else "uniform",
            # For a stepped sweep the de-chirped phase is the exact difference
            # phi(t) - phi(t - tau), so the transition in the first tau of each
            # step is in the samples (Technical Volume, stepped-rate sweep).
            "step_transition_modelled": bool(stepped),
            # Whether the delay of each echo follows its trace through the dwell
            # (Technical Volume, dispersion within a dwell).  rows_without_trace
            # counts the rows that kept one delay because their mode had no
            # single-valued trace; max_in_dwell_delay_change_s is the largest
            # change of delay any one row saw inside its window.
            "in_dwell_dispersion_modelled": bool(self.in_dwell_dispersion and rows_dispersed > 0),
            "rows_dispersed": rows_dispersed,
            "rows_without_trace": rows_used - rows_dispersed,
            "max_in_dwell_delay_change_s": max_delay_change_s,
            "modelled_duration_s": modelled_s,
            "truncated": bool(truncated),
            "rows_in": int(freq.size),
            "rows_used": rows_used,
            "rows_unusable": int(freq.size - int(np.count_nonzero(usable))),
            "rows_outside_window": rows_outside,
            "dwell_s": dwell_s,
            "max_beat_frequency_hz": beat_max,
            "sample_rate_rule": (
                "configured sample_rate_hz" if self.sample_rate_hz is not None
                else f"INS-06: 4 K_f R / c at the peak rate, R = {self.design_range_m:g} m"
            ),
            "unambiguous_range_m": unambiguous_m,
            "rows_beyond_unambiguous_range": rows_beyond,
            # Written only when a row was ignored, so that every other record is as it was.
            **({"rows_delay_unbounded": rows_unbounded} if rows_unbounded else {}),
            "clip_level_dbm": float(w_to_dbm(clip_level_w)),
            "n_clipped": n_clipped,
            "quantised": bool(self.quantise and self.receiver.n_bits is not None),
            "n_bits": self.receiver.n_bits,
            "sky_model": self.sky_model,
            **({"sky_edge_k": self.sky_edge_k} if self.sky_edge_k is not None else {}),
            **({"sky_reference": self.sky_reference} if self.sky_reference is not None else {}),
            **({"sky_offset_db": self.sky_offset_db} if self.sky_offset_db is not None else {}),
            "noise_floor_f_mhz": floor_f_mhz.tolist(),
            "noise_reference_extrapolated": bool(np.any(is_extrapolated(floor_f_mhz))),
            "transmit_impairments": dict(imp.describe()),
            "rows_doppler_applied": rows_doppler,
            # WP4 Phase 1: clutter rows synthesised, and carriers at the input.
            "clutter_rows_used": int(np.count_nonzero(usable & is_clutter)),
            "interference": carrier_info,
            "leakage_modelled": leak is not None,
            "leakage_note": (
                "Transmit-to-receive leakage is in these samples (WP3 Phase 3), "
                f"profile: {getattr(self.leakage, 'label', '') or 'flat'}, "
                f"{'primed (transmitter running between sweeps)' if self.leakage_primed else 'cold start'}.  "
                "INS-11, INS-23 and INS-24 are scored from it (l2_metrics, WP3 Phase 4)."
                if leak is not None
                else "Leakage is off in this configuration, so the receiver never sees it "
                "and INS-11, INS-23 and INS-24 are not evaluated from this run."
            ),
            "leakage_power_dbm_mean": (
                float(w_to_dbm(float(np.mean(np.abs(leak) ** 2)))) if leak is not None else None
            ),
            "front_end": {"enabled": self.front_end_enabled, **dict(self.front_end.describe())},
            "leakage_highpass": {"enabled": self.highpass_enabled, **dict(self.highpass.describe())},
            "leakage_primed": bool(leak is not None and self.leakage_primed),
            "rf_canceller": (
                dict(self.canceller.describe()) if (leak is not None and self.canceller is not None) else None
            ),
            "l2_metrics": l2_metrics,
            "leakage_per_step": per_step,
            "vector_channels_are_placeholders": channels > 1,
            "l2_substreams": bool(substreams),
            "absorption_db_carried_not_applied": True,
            # WP5 Phase 2.
            "rows_phase_path": rows_phase_path,
            "facet_rows_used": int(np.count_nonzero(usable & is_facet)),
            "halo_rows_used": int(np.count_nonzero(usable & is_halo)),
            "first_delay_blanked": blank_first,
            "thermal_noise": self.thermal_noise,
            "oscillator_continuous": False,
        }
        if sequence is not None and sequence.extra_flags:
            flags.update(dict(sequence.extra_flags))

        return ReceivedSignal(
            samples=block,
            fs_hz=fs_hz,
            sweep=sweep,
            noise_floor_dbm_hz=np.asarray(noise_floor, dtype=float),
            flags=flags,
            source=self.source_label(),
        )

    def receive_sequence(
        self,
        echo_sets: list[EchoSet],
        sweep: SweepSchedule | Sequence[SweepSchedule],
        t_s: np.ndarray,
        rng: np.random.Generator,
    ) -> list[ReceivedSignal]:
        """De-chirped baseband for every sweep of a drift-mode sequence.

        ``echo_sets[n]`` is the echo set of the sweep starting at ``t_s[n]``,
        evaluated at that sweep's centre, ``t_s[n] + T/2`` (module docstring,
        SEQUENCES); an echo of delay ``tau`` carries that geometry at receive
        time ``T/2 + tau/2`` in its record.  Each record blanks the first group
        delay of its echoes.  Inputs are never modified.

        ``sweep`` is one schedule for every record, or one per record (an up and
        a down sweep, WP5 Phase 5); they must give records of one length.
        """
        t = np.asarray(t_s, dtype=float)
        if len(echo_sets) != t.size:
            raise ValueError("one echo set per sweep is needed")
        sweeps = self._sweeps_of(sweep, t.size)
        sets = list(echo_sets)
        fading_info: dict[str, Any] = {}
        if self.fading is not None:
            gains = self.fading_gains(sets, t, _keyed_stream(rng, _FADING_STREAM_KEY))
            sets = [self._apply_gains(e, gains, n) for n, e in enumerate(sets)]
            fading_info = {k: {"tau_i_s": d.tau_i_s, "specular": self.fading.specular,
                               "kind": self.fading.kind} for k, d in gains.items()}
        windows: list[Any] = [None] * len(sets)
        if self.impairments.needs_realization:
            real, offsets = self.sequence_realization(sets, sweep, t, _substreams(rng, 1)[0])
            n = self._record_length(sweeps[0])
            windows = [RealizationWindow(real, off, n) for off in offsets]
        out = []
        for e, win, sw in zip(sets, windows, sweeps, strict=True):
            extra = {"oscillator_continuous": win is not None, "fading": fading_info}
            ctx = SequenceContext(realization=win, blank_first_delay=True, apply_doppler=True,
                                  extra_flags=extra, doppler_reference_s=0.5 * float(sw.sweep_period_s),
                                  geometry_delay_fraction=0.5)
            out.append(self.receive(e, sw, rng, sequence=ctx))
        return out

    def _sweeps_of(self, sweep: SweepSchedule | Sequence[SweepSchedule], n: int) -> list[SweepSchedule]:
        """One schedule per record of a sequence."""
        if isinstance(sweep, SweepSchedule):
            return [sweep] * n
        sweeps = list(sweep)
        if len(sweeps) != n:
            raise ValueError(f"one sweep schedule per record is needed: {len(sweeps)} for {n}")
        shapes = {(self.sample_rate_for(s), self._record_length(s), float(s.sweep_period_s)) for s in sweeps}
        if len(shapes) > 1:
            raise ValueError("the sweeps of one sequence must give records of one rate, length and period")
        return sweeps

    def _record_length(self, sweep: SweepSchedule) -> int:
        """Samples in one record, as :meth:`receive` makes it."""
        fs = self.sample_rate_for(sweep)
        n_full = int(np.floor(sweep_duration_s(sweep) * fs))
        return int(min(max(n_full, 16), self.max_samples))

    def sequence_realization(
        self,
        echo_sets: list[EchoSet],
        sweep: SweepSchedule,
        t_s: np.ndarray,
        rng: np.random.Generator,
    ) -> tuple[Any, list[int]]:
        """One impairment draw spanning a sequence, and each record's offset on it.

        The carrier the oscillator noise is scaled to is the repeated chirp,
        ``f0 + K mod(t, T)``.  Record ``n`` starts ``round(t_n fs)`` samples in.
        """
        t = np.asarray(t_s, dtype=float)
        sweeps = self._sweeps_of(sweep, len(echo_sets))
        sweep = sweeps[0]
        fs = self.sample_rate_for(sweep)
        n = self._record_length(sweep)
        offsets = [int(round((tn - t[0]) * fs)) for tn in t]
        total = offsets[-1] + n
        every = [np.asarray(e.group_delay_s, dtype=float).ravel() for e in echo_sets]
        delays = [float(np.max(d)) for d in (d[np.isfinite(d) & ~(d > MAX_ECHO_DELAY_S)] for d in every) if d.size]
        max_delay = max(delays) if delays else 0.0
        period = float(sweep.sweep_period_s)
        d = 1.0 if int(sweep.direction) >= 0 else -1.0
        f0 = float(sweep.f_start_hz) if d > 0 else float(sweep.f_stop_hz)
        k = float(sweep.k_f_hz_per_s)

        def carrier(x: np.ndarray) -> np.ndarray:
            return f0 + d * k * np.mod(np.asarray(x, dtype=float), period)

        if any(int(s.direction) != int(sweep.direction) for s in sweeps):
            # up and down records on one draw: each record's carrier runs its own way
            starts = t - t[0]
            d_n = np.array([1.0 if int(s.direction) >= 0 else -1.0 for s in sweeps])
            f0_n = np.array([float(s.f_start_hz if di > 0 else s.f_stop_hz) for s, di in zip(sweeps, d_n, strict=True)])

            def carrier(x: np.ndarray) -> np.ndarray:
                x = np.asarray(x, dtype=float)
                i = np.clip(np.searchsorted(starts, x, side="right") - 1, 0, starts.size - 1)
                return f0_n[i] + d_n[i] * k * np.mod(x - starts[i], period)

        real = self.impairments.realize(
            sweep, fs, total, rng, max_delay_s=1.2 * max_delay + 1.0e-3, carrier=carrier
        )
        return real, offsets

    def fading_gains(
        self, echo_sets: list[EchoSet], t_s: np.ndarray, rng: np.random.Generator
    ) -> dict[str, Any]:
        """The specular fading of each facet across the sequence, keyed by its id.

        One stream per facet, spawned in the sorted order of the ids, so a
        facet's draw does not depend on which other facets are present in
        which row.  Only the specular part: a diffuse halo wider than the facet
        does not share its envelope and cannot be a gain on it.  The facet tier
        draws that halo as its own scatterers (``halo:<id>`` rows), which this
        leaves alone.
        """
        from tss.l2_instrument.fading import echo_streams

        model = self.fading
        if model is None:
            return {}
        if not math.isinf(float(model.k_factor)):
            raise ValueError("the diffuse part of the fading is not a gain on the facet; use "
                             "k_factor=inf here and give the facet a halo (l1/facet)")
        ids = sorted({str(fl).split(";")[0][len("facet:"):]
                      for e in echo_sets for fl in (e.flags if e.flags is not None else [])
                      if _is_facet(fl)})
        t = np.asarray(t_s, dtype=float)
        streams = echo_streams(rng, len(ids))
        return {fid: model.realise_parts(t, s) for fid, s in zip(ids, streams, strict=True)}

    @staticmethod
    def _apply_gains(e: EchoSet, gains: Mapping[str, Any], n: int) -> EchoSet:
        """A copy of ``e`` with each facet row's gain at sweep ``n`` applied."""
        if not gains or e.flags is None:
            return e
        amp = np.array(e.amplitude_db, dtype=float, copy=True)
        freq = np.asarray(e.freq_hz, dtype=float)
        base_pd = e.phase_delay_s if e.phase_delay_s is not None else e.group_delay_s
        pd = np.array(base_pd, dtype=float, copy=True)
        for i, fl in enumerate(e.flags):
            if not _is_facet(fl):
                continue
            fid = str(fl).split(";")[0][len("facet:"):]
            g = complex(gains[fid].gain[n])
            if abs(g) > 0.0:
                amp[i] = amp[i] + 20.0 * math.log10(abs(g))
            pd[i] = pd[i] + math.atan2(g.imag, g.real) / (2.0 * math.pi * freq[i])
        return _replace(e, amplitude_db=amp, phase_delay_s=pd)

    def _front(self, x: np.ndarray) -> np.ndarray:
        if self.front_end_enabled and not self.front_end.linear:
            return self.front_end.apply(x)
        return np.asarray(x, dtype=complex)

    def _analog(
        self, x: np.ndarray, sweep: SweepSchedule, fs_hz: float, *, state: np.ndarray | None = None
    ) -> np.ndarray:
        """The analog chain ahead of the gain stage: front end, then high-pass."""
        x = self._front(x)
        if self.highpass_enabled:
            x = self.highpass.apply(x, sweep, fs_hz, state=state)
        return x

    # -- requirement evidence (WP3 Phase 4) ------------------------------------

    def _declared_metrics(self) -> dict[str, Any]:
        """INS-14 and INS-26 from the configuration, labelled as declared.

        Neither is measured by a simulated record: the transmit power is what
        the configuration says, and the Allan deviation is the oscillator part's
        (decision of 2026-10-28, "score with evidence").  INS-26 is one number
        scored against a threshold written at 0.05 s and a goal written at
        1.15 s, so the composite is the Allan deviation at the interval of the
        highest level met: at 1.15 s when it meets the goal, otherwise at 0.05 s
        (held just above the goal, so that a part that meets the goal at 0.05 s
        and not at 1.15 s scores threshold, not goal).
        """
        from tss.l2_instrument import oscillator as _osc

        s_t = float(np.asarray(self.oscillator.sigma_y(_osc.INS26_THRESHOLD_INTERVAL_S)))
        s_g = float(np.asarray(self.oscillator.sigma_y(_osc.INS26_GOAL_INTERVAL_S)))
        if s_t > _osc.INS26_ALLAN_THRESHOLD:
            comp = s_t
        elif s_g <= _osc.INS26_ALLAN_GOAL:
            comp = s_g
        else:
            comp = max(s_t, float(np.nextafter(_osc.INS26_ALLAN_GOAL, np.inf)))
        am = getattr(self.impairments, "am_noise_dbc_hz", None)
        return {
            **(
                {"transmit_am_noise_dbc_hz": float(am),
                 "transmit_am_noise_dbc_hz_basis": "declared: the configured AM noise allocation"}
                if am is not None else {}
            ),
            "transmit_power_w": float(self.tx_power_w),
            "transmit_power_w_basis": "declared: the configured transmit power",
            "allan_deviation_composite": comp,
            "allan_deviation_composite_basis": (
                "declared: the configured oscillator part, sigma_y at 0.05 s (threshold) "
                "and 1.15 s (goal)"
            ),
            "allan_deviation_at_0p05s": s_t,
            "allan_deviation_at_1p15s": s_g,
        }

    def _leakage_metrics(
        self,
        leak: np.ndarray,
        sweep: SweepSchedule,
        fs_hz: float,
        t_sys: np.ndarray,
        clip_level_w: float,
        *,
        uncancelled: np.ndarray | None = None,
        canceller_factor: np.ndarray | None = None,
    ) -> tuple[dict[str, Any], dict[str, Any] | None]:
        """INS-11, INS-23 and INS-24 from the leakage of this record.

        The residual is the leakage alone through the analog chain: the front
        end at the leakage's own level (it dominates the composite, so it sets
        the compression) and the high-pass, started settled when the
        transmitter runs between sweeps.  It carries everything the transmitter
        put on the leakage that the reference does not take off again.

        INS-24 (decision G5a) is the margin of that residual below the weakest
        echo INS-10 admits, in each step's echo band; the margin below the
        free-space echo from R_max and the margin behind an ideal canceller of
        ``canceller_bound_db`` are reported beside it.  INS-23 is the least
        isolation of the leakage model over the sweep.  INS-11 is the configured
        dynamic range, verified by the record: it is reduced by any overload of
        the digitiser by the residual and by any step whose high-pass rejection
        falls short of the noise rule (decision G5b), so a range that the
        record does not support is not reported.
        """
        from tss.l2_instrument import leakage as _lk
        from tss.l2_instrument.reference_echo import reference_levels

        def chain(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
            x = self._front(x)
            if not self.highpass_enabled:
                return x, x
            st = self.highpass.steady_state(x[0], sweep, fs_hz) if self.leakage_primed else None
            return x, self.highpass.apply(x, sweep, fs_hz, state=st)

        leak_in, res = chain(leak)
        stepped = sweep_law.is_stepped(sweep)
        if stepped:
            f_eval = np.asarray(sweep_law.step_centres_hz(sweep), dtype=float)
        else:
            f_eval = np.linspace(float(sweep.f_start_hz), float(sweep.f_stop_hz), 256)

        out: dict[str, Any] = {}
        per_step: dict[str, Any] | None = None
        if stepped:
            levels = reference_levels(self, sweep)
            resid = _lk.dechirped_residual(res, sweep, fs_hz, levels=levels)
            canc = None
            if self.canceller_bound_db is not None:
                base = leak if uncancelled is None else uncancelled
                _, res_c = chain(base * 10.0 ** (-self.canceller_bound_db / 20.0))
                canc = _lk.dechirped_residual(res_c, sweep, fs_hz, levels=levels)
            sc = _lk.score_ins23_ins24(
                f_eval, self.leakage, resid, levels=levels, canceller_residual=canc
            )
            per_step = {
                "f_hz": np.asarray(levels["f_hz"], dtype=float).tolist(),
                "residual_level_dbw": np.asarray(resid["level_dbw"]).tolist(),
                "residual_pedestal_dbw": np.asarray(resid["pedestal_dbw"]).tolist(),
                "residual_line_dbw": np.asarray(resid["line_dbw"]).tolist(),
                "weakest_echo_dbw": np.asarray(levels["weakest_echo_dbw"]).tolist(),
                "echo_rmax_dbw": np.asarray(levels["echo_rmax_dbw"]).tolist(),
                "ins24_margin_db": np.asarray(sc.pop("ins24_per_step_margin_db")).tolist(),
                "ins24_margin_db_rmax": np.asarray(sc.pop("ins24_per_step_margin_db_rmax")).tolist(),
                "isolation_db": np.asarray(_lk.isolation_profile_db(f_eval, self.leakage)).tolist(),
            }
            if canc is not None:
                per_step["residual_level_dbw_canceller"] = np.asarray(canc["level_dbw"]).tolist()
            # INS-29 (WP3 Phase 5): the noise the leakage brings, against the
            # system noise in the same cell.
            over = np.asarray(resid["pedestal_dbw"]) - np.asarray(levels["noise_cell_dbw"], dtype=float)
            per_step["leakage_noise_over_system_noise_db"] = over.tolist()
            if np.any(np.isfinite(over)):
                out["leakage_noise_over_system_noise_db"] = float(np.nanmax(over))
                out["leakage_noise_over_system_noise_freq_hz"] = float(
                    np.asarray(levels["f_hz"])[int(np.nanargmax(over))]
                )
        else:
            sc = _lk.score_ins23_ins24(f_eval, self.leakage)
            out["ins24_not_scored_reason"] = "INS-24 is scored per step and needs a stepped sweep"

        out["isolation_db_min"] = sc["isolation_db_min"]
        out["isolation_db_min_freq_hz"] = sc["isolation_db_min_freq_hz"]
        for key, name in (
            ("ins24_margin_db", "leakage_residual_margin_db"),
            ("ins24_worst_freq_hz", "leakage_residual_margin_freq_hz"),
            ("ins24_margin_db_rmax", "leakage_residual_margin_db_rmax"),
            ("ins24_steps_failing", "leakage_residual_steps_failing"),
            ("ins24_steps_scored", "leakage_residual_steps_scored"),
            ("ins24_margin_db_canceller", "leakage_residual_margin_db_canceller"),
            ("ins24_steps_failing_canceller", "leakage_residual_steps_failing_canceller"),
        ):
            if sc.get(key) is not None:
                out[name] = sc[key]
        if self.canceller_bound_db is not None and stepped:
            out["leakage_canceller_bound_db"] = self.canceller_bound_db
        if self.canceller is not None:
            out["rf_canceller_nominal_depth_db"] = float(self.canceller.nominal_depth_db())
            if canceller_factor is not None and stepped:
                # INS-31: the depth the canceller achieved at its worst step,
                # the carrier it leaves averaged over each dwell.
                dwell = float(sweep.step_dwell_s)
                n_st = sweep_law.step_count(sweep)
                idx = np.clip((np.arange(canceller_factor.size) / float(fs_hz) / dwell).astype(int), 0, n_st - 1)
                g2 = np.bincount(idx, weights=np.abs(canceller_factor) ** 2, minlength=n_st)
                cnt = np.bincount(idx, minlength=n_st)
                depth = -10.0 * np.log10(np.maximum(g2[cnt > 0] / cnt[cnt > 0], 1e-30))
                # Rounded to a micro-decibel, so that an ideal canceller at a
                # threshold scores at it rather than a rounding error below.
                out["rf_canceller_min_depth_db"] = round(float(np.min(depth)), 6)
                out["rf_canceller_min_depth_db_basis"] = (
                    "measured in the record: the carrier left per dwell; the continuity part of "
                    "INS-31 is not scored here"
                )

        # INS-11: the configured range, verified by the record.
        dr = float(self.receiver.instantaneous_dynamic_range_db)
        nfs_t = K_BOLTZ * np.asarray(t_sys, dtype=float) * float(fs_hz)
        shortfall = -np.inf
        worst_f = float("nan")
        for s, e, _fc in self.highpass.segments(sweep, 0.0, res.size, fs_hz):
            if e - s < 8:
                continue
            tail = slice(s + int(0.75 * (e - s)), e)
            lin = float(np.mean(np.abs(leak_in[tail]) ** 2))
            lout = max(float(np.mean(np.abs(res[tail]) ** 2)), 1e-300)
            nfs = float(np.median(nfs_t[s:e]))
            need = 10.0 * math.log10(lin / nfs) - dr + _INS11_HEADROOM_DB
            got = 10.0 * math.log10(lin / lout)
            if need - got > shortfall:
                shortfall = need - got
                # Either sweep law (code review F2, 2026-11-08): sweep_law knows
                # only the stepped one, and a uniform sweep raised here.
                worst_f = float(sweep_frequency_hz(sweep, (s + e) / 2.0 / float(fs_hz)))
        clip_in = float(clip_level_w) / float(undb(self.receiver.gain_db))
        over = 10.0 * math.log10(max(float(np.max(np.abs(res) ** 2)), 1e-300) / clip_in)
        out["dynamic_range_db_at_digitiser"] = dr - max(0.0, float(shortfall), over)
        out["dynamic_range_db_at_digitiser_basis"] = (
            "configured, verified by the record: residual leakage against the clip "
            "level and the high-pass rejection against the noise rule at every step"
        )
        out["ins11_configured_db"] = dr
        out["ins11_rejection_margin_db"] = float(-shortfall)
        out["ins11_rejection_margin_freq_hz"] = worst_f
        out["ins11_residual_peak_over_clip_db"] = over
        return out, per_step

    # -- manifest ------------------------------------------------------------

    def source_label(self) -> str:
        name = self.configuration_name or "baseline"
        return (
            f"l2/baseline({name}, Pt={self.tx_power_w:g} W, "
            f"L={self.antenna.length_m:g} m, NF={self.receiver.noise_figure_db:g} dB)"
        )

    def describe(self) -> Mapping[str, Any]:
        """JSON-serialisable identity and settings, for the run manifest."""
        return {
            "layer": "l2",
            "name": getattr(self, "name", type(self).__name__),
            "class": type(self).__name__,
            "module": type(self).__module__,
            "configuration": self.configuration_name,
            "tx_power_w": self.tx_power_w,
            "tx_chain_efficiency_db": self.tx_chain_efficiency_db,
            "polarization_loss_db": self.polarization_loss_db,
            "extra_loss_db": self.extra_loss_db,
            "sample_rate_hz": self.sample_rate_hz,
            "design_range_m": self.design_range_m,
            "configuration_notes": list(self.configuration_notes),
            "max_samples": self.max_samples,
            "sky_model": self.sky_model,
            **({"sky_edge_k": self.sky_edge_k} if self.sky_edge_k is not None else {}),
            **({"sky_reference": self.sky_reference} if self.sky_reference is not None else {}),
            **({"sky_offset_db": self.sky_offset_db} if self.sky_offset_db is not None else {}),
            "quantise": self.quantise,
            "in_dwell_dispersion": self.in_dwell_dispersion,
            # both change the samples (code review M-02)
            "thermal_noise": self.thermal_noise,
            "fading": None if self.fading is None else (
                dict(self.fading.describe()) if hasattr(self.fading, "describe") else repr(self.fading)),
            "efficiency_source": (
                "configuration radiation_efficiency_db"
                if self.stated_efficiency_db is not None
                else "ShortDipole physical model"
            ),
            "stated_efficiency_db": self.stated_efficiency_db,
            "antenna": dict(self.antenna.describe()),
            "receiver": dict(self.receiver.describe()),
            "oscillator": dict(self.oscillator.describe()),
            "isolation": dict(self.isolation),
            "transmit_impairments": dict(self.impairments.describe()),
            "resources": dict(self.resources),
            "leakage_modelled": bool(self.leakage_enabled),
            "leakage_primed": bool(self.leakage_primed),
            "canceller_bound_db": self.canceller_bound_db,
            "rf_canceller": None if self.canceller is None else dict(self.canceller.describe()),
            "leakage": None if self.leakage is None else dict(self.leakage.describe()),
            "front_end": {"enabled": self.front_end_enabled, **dict(self.front_end.describe())},
            "leakage_highpass": {"enabled": self.highpass_enabled, **dict(self.highpass.describe())},
            "matching_network_loss": (
                "carried in the antenna radiation efficiency only (decision of "
                "2026-10-17); tx_chain_efficiency_db excludes it"
            ),
        }
