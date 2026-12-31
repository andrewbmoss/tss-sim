"""Layer: L2
WP: WP12
Claims: C1
Status: implemented
Requirements: INS-01a, INS-01b, SCI-20

The named WP12 sky levels at the band edge, with their provenance.  Off by default: nothing here changes the chain
unless a campaign or a caller asks for it by name.

The reference noise (:func:`tss.l2_instrument.linkbudget.sky_temperature`, ``"franklin"``) is a measurement above
0.6 MHz and a power-law continuation below it, which gives 4.37e7 K at the band edge, 0.33 MHz.  WP12 replaced the
open question with a bracket (P1), then measured the quiet floor (P2, Wind/WAVES RAD1), then measured how often
intermittent emission exceeds it (P3).  This module names the levels so that a run can say which one it used:

``BaselineInstrument(sky_reference="wp12_working_central")``, or in a campaign ``tiers: {l2: {name: baseline,
sky_reference: wp12_working_central}}``.  The name resolves to ``sky_edge_k`` and nothing else, so the curve is the one
of ``sky_edge_k`` (a straight line in log-log from the Franklin value at 0.6 MHz down to the level at 0.33 MHz).  The
default, no name, is the model as it was.  Giving both a name and ``sky_edge_k`` is an error.

THE ADOPTED RANGE AND THE DEFAULT
---------------------------------
``wp12_working_*`` is the sky range at the band edge that Andrew adopted on 31 December 2026 (phase P5 of WP12), taken
from the Wind/WAVES result: 1.1e7 to 3.3e7 K at 0.33 MHz, most likely 1.45e7 K.  **His decision leaves the L2 default
model alone**: a name is used only where a campaign or a caller asks for it, and the default curve is still the Franklin
and MacLean power law continued below 0.6 MHz.  The old bracket (``p1_*``) is kept beside it so that every table can show
both.  The ``working`` in the names is the name the levels had before the decision, and it is kept so that pins and
manifests that cite them still resolve.

WHAT EACH LEVEL IS
------------------
=======================  =========  ========================================================================
name                     edge, K    source
=======================  =========  ========================================================================
``wp12_working_low``     1.10e7     Wind/WAVES era A, 1 sigma low end of the budget (P2)
``wp12_working_central`` 1.45e7     Wind/WAVES era A, the physical (lowest-kernel) floor, rounded (P2)
``wp12_working_high``    3.30e7     the upper end taken with the Wind 1 sigma budget and Cane polar (P2)
``p1_low``               1.00e7     P1 bracket, a little below half of Cane polar
``p1_high``              4.00e7     P1 bracket, the Cane/Franklin end
``wind_era_a_lowest``    1.43e7     measured, lowest kernel product (``wp12_wind_sky_floor``)
``wind_era_a_highest``   3.21e7     measured, highest kernel product (``wp12_wind_sky_floor``)
``cane_polar``           2.57e7     Cane (1979) and Dulk et al. (2001) at 0.33 MHz, polar direction
``novaco_brown``         1.20e7     Novaco and Brown (1978), as Hillan et al. (2010) Eq. 15
``fm_extrapolation_low`` 2.0e7      Franklin and MacLean (1969) p. 900, their extrapolation to 0.1-0.6 MHz, low end
``fm_extrapolation_high`` 3.0e7     the same, high end
=======================  =========  ========================================================================

CAVEATS THAT TRAVEL WITH THE WORKING LEVELS
-------------------------------------------
* The Wind result is **era A only**: before 4 August 2000, while the X antenna was whole.  After the two losses of
  length (4 August 2000, 25 September 2002) the floor below 0.5 MHz is not the sky: it is 0.32 of the pre-break power
  above a flat 9.2e-16 V^2/Hz, so eras B and C give upper limits only.  Era A at 0.28 to 0.43 MHz rests on 6 to 11 days.
* The 1 sigma terms are ours: Hillan et al.'s G_R1 +/- 0.18 has no stated confidence level and is taken as 1 sigma.
* Era A is a solar-minimum to rising-activity sample, the sky is not expected to change with the Sun below 1 MHz, but the
  free-free absorption in the local interstellar medium sets the curve and is a model (Cane, Dulk).
* The sky seen by a sounder at 900 to 1400 km is the sky above the local plasma frequency only; below it the galactic
  background does not reach the satellite.  The band edge is where the sounder starts.
* **The intermittent term is separate.**  :mod:`tss.l2_instrument.natural_interference` carries the AKR-like emission
  as an availability (probability and share of soundings), never as a level here.  It does not enter ``sky_edge_k``.

WHAT A DEFAULT CHANGE WOULD MOVE is listed in ``docs/wp12-p5-noise-model.md``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

__all__ = [
    "SkyLevel",
    "LEVELS",
    "WORKING_BRACKET_K",
    "OLD_BRACKET_K",
    "CAVEATS",
    "edge_k",
    "describe",
    "names",
]


@dataclass(frozen=True)
class SkyLevel:
    """One named brightness temperature at 0.33 MHz."""

    name: str
    edge_k: float
    kind: str          #: ``"adopted"`` (the adopted range), ``"measured"``, ``"model"``, ``"published"`` or ``"previous"`` (P1)
    source: str


#: The working bracket at 0.33 MHz, K: low, central (the most likely), high.  Adopted by Andrew on 31 December 2026.
WORKING_BRACKET_K = (1.1e7, 1.45e7, 3.3e7)
#: The P1 bracket at 0.33 MHz, K.
OLD_BRACKET_K = (1.0e7, 4.0e7)

LEVELS: dict[str, SkyLevel] = {s.name: s for s in (
    SkyLevel("wp12_working_low", 1.1e7, "adopted",
             "Wind/WAVES RAD1 era A, 1 sigma low end of the P2 budget (wp12_wind_sky_floor, RESUME WP12 P2)"),
    SkyLevel("wp12_working_central", 1.45e7, "adopted",
             "Wind/WAVES RAD1 era A, physical lowest-kernel floor 1.43e7 K rounded (wp12_wind_sky_floor)"),
    SkyLevel("wp12_working_high", 3.3e7, "adopted",
             "upper end of the narrowed bracket: the highest-kernel floor 3.21e7 K rounded (wp12_wind_sky_floor)"),
    SkyLevel("p1_low", 1.0e7, "previous", "WP12 P1 bracket (sky_noise_bracket), WP12_sky_noise_recommendation.md section 3"),
    SkyLevel("p1_high", 4.0e7, "previous", "WP12 P1 bracket (sky_noise_bracket): Cane polar and Franklin continued"),
    SkyLevel("wind_era_a_lowest", 1.43e7, "measured", "wp12_wind_sky_floor, era A, 0.33 MHz, lowest kernel product (9 days)"),
    SkyLevel("wind_era_a_highest", 3.21e7, "measured", "wp12_wind_sky_floor, era A, 0.33 MHz, highest kernel product (9 days)"),
    SkyLevel("cane_polar", 2.57e7, "model", "Cane (1979), Dulk et al. (2001), polar, tss.l2_instrument.noise.cane_dulk_temperature_k"),
    SkyLevel("novaco_brown", 1.2e7, "model", "Novaco and Brown (1978) via Hillan et al. (2010) Eq. 15, wp12_wind_sky_floor"),
    SkyLevel("fm_extrapolation_low", 2.0e7, "published",
             "Franklin and MacLean (1969), Proc. IEEE 57, p. 900: their extrapolation, not a measurement, for 0.1 to 0.6 MHz"),
    SkyLevel("fm_extrapolation_high", 3.0e7, "published",
             "Franklin and MacLean (1969), Proc. IEEE 57, p. 900: their extrapolation, not a measurement, for 0.1 to 0.6 MHz"),
)}

#: Statements that must accompany any use of a ``wp12_working_*`` level.
CAVEATS: tuple[str, ...] = (
    "The range was adopted by Andrew on 31 December 2026 as the band-edge sky range; the L2 default model is unchanged.",
    "The Wind/WAVES floor is era A only (before 4 August 2000); eras B and C below 0.5 MHz are upper limits.",
    "Era A at 0.28 to 0.43 MHz rests on 6 to 11 days; the 1 sigma terms are the study's own.",
    "The intermittent AKR-like emission is an availability term (natural_interference), not a level.",
    "The sky is only seen above the local plasma frequency.",
)


def names() -> tuple[str, ...]:
    """Every name :func:`edge_k` accepts."""
    return tuple(LEVELS)


def edge_k(name: str) -> float:
    """The brightness temperature at 0.33 MHz of a named level, K."""
    try:
        return LEVELS[name].edge_k
    except KeyError:
        raise ValueError(f"unknown sky reference {name!r}; choose one of {sorted(LEVELS)}") from None


def describe(name: str) -> dict[str, Any]:
    """The record of a named level for a manifest: the name, level, kind, source and, for a working level, the caveats."""
    edge_k(name)   # raises for an unknown name
    lv = LEVELS[name]
    out: dict[str, Any] = {"sky_reference": lv.name, "sky_edge_k": lv.edge_k, "kind": lv.kind, "source": lv.source}
    if lv.kind == "adopted":
        out["caveats"] = list(CAVEATS)
    return out
