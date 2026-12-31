# A proposal for SCI-28 (for Andrew; not set anywhere)

Written 31 December 2026.  **SCI-28 stays TBD in Rev H, the SRM, `srm_catalog.yaml` and `requirements.yaml`.**  This note proposes a
form and a candidate value so that Andrew can decide at Open Item 14.  Nothing here has been entered in a requirement file.

## What SCI-28 says

"Deliver a valid profile from a stated fraction of ionograms in the natural interference environment, by band segment and by
region."  Threshold and goal are TBD, set by Open Item 14.  The basis names plasma resonances, quasi-thermal noise peaking at
f_N, noise bands below f_UH up to +80 dB, auroral kilometric radiation (AKR), solar bursts and ground transmitters, and says the
fraction needed is set by what the constellation science needs, which only ray-path modelling of the constellation can say.
INS-10 (10 dB SNR) holds "in the fraction of sweeps SCI-28 requires, outside declared interference intervals".

## Supply side: what P3 supports (lower bounds on the loss)

Only AKR-like emission is quantified (`wp12_akr_availability`, from Parrot, Nemec and Santolik 2022).  Quasi-thermal noise,
noise bands below f_UH, solar bursts and ground transmitters are not.  Every value is a lower bound on the loss (coverage
limit at 65 degrees geomagnetic latitude, visual detection, solar minimum), so these are upper bounds on availability.

| Quantity | O1 (80 degrees), 900 km | O1, 1400 km | O2 (30 degrees) |
|---|---|---|---|
| Share of the orbit's soundings with an AKR-like event above the floor, 0.33 to 0.6 MHz (1 to 4 min per event) | 0.04 to 0.16 % | 0.04 to 0.14 % | 0 (none below about 55 degrees invariant latitude; at most 5.2e-5 per crossing at 95 %) |
| The same, 0.33 to 1.04 MHz | 0.05 to 0.19 % | 0.04 to 0.17 % | 0 |
| The same, inside the auroral zone only (invariant latitude 55 degrees and above, 10.5 min per crossing at 900 km, 12.1 at 1400 km), 0.33 to 0.6 MHz | 0.10 to 0.39 % (computed with the module, not in the pin) | 0.09 to 0.34 % | not entered |

Night crossings carry 1.6 times the average rate (3.5 % against 2.19 % of crossings) and day crossings 0.4 times.  The
per-segment shares are from the Parrot histogram of the frequency of maximum intensity: 47 % of events peak at 0.33 to
0.6 MHz, 8 % at 0.6 to 1.04 MHz and 45 % below 0.33 MHz (outside the band).  The echo is lost in every event for the 5, 10 and
20 m dipoles at the working central floor, and for the 40 m dipole in all events but the weakest.

**So AKR alone removes under 0.2 % of an orbit's ionograms in 0.33 to 1.04 MHz at 900 to 1400 km (0.27 % if events that peak down to 0.2 MHz are counted) and under 0.5 % of those inside the auroral zone.**  It
is not the driver of SCI-28.  What drives it is unquantified: the plasma-frequency band (WP7's SCI-05 share at threshold is
0.842 for the 5 m dipole and 0.979 for the 20 m dipole at 900 km, O1, solar minimum, 1 W, `wp7_p3_sweep`), the quasi-thermal noise at f_N and the noise bands below f_UH.

## Demand side: what the constellation needs (open)

The demand side is Open Item 14: how many valid ionograms per unit time and region the constellation science and the oblique
links (MIS-06, 129 of a possible 273 raypaths in Chartier 2022) need.  No number for it exists yet.  What the dissertation can
state today is the supply side above and the WP7 shares of scenes that start.

## Proposal

1. **Form.**  Keep SCI-28 as written, and make it a table of the fraction of ionograms that deliver a valid profile (SCI-05 and
   SCI-07 at threshold) with three regions (auroral zone at or above 55 degrees invariant latitude; mid-latitude; equatorial) and
   three band segments (0.33 to 0.6, 0.6 to 1.04 and above 1.04 MHz), scored in simulation for the natural interference that
   exists as a model.
2. **Candidate value.**  Threshold 95 %, goal 99 %, in every cell of that table except the auroral zone below 1.04 MHz, where the
   threshold is 90 %.  The reasoning: AKR removes at most 0.4 % in the auroral zone and nothing elsewhere, so 95 % leaves 4.6
   percentage points for the sources that are not yet quantified; the 90 % in the auroral zone allows for the 0.4 % of AKR
   plus the noise bands the lower bounds miss.  **This number is a judgement, not a result.**  It rests on AKR alone and on the
   absence of a demand side.  If Andrew prefers, leave the threshold TBD and state the supply numbers above as the
   evidence.
3. **What would turn the candidate into a result:** (a) a model of the quasi-thermal noise and the noise bands for the loss
   share outside AKR (the ISIS-1 noise-band census of `wp12-p4-isis-feasibility.md` would supply an occurrence of intense bands at the right altitude, not a loss share by itself); (b) the
   Open Item 14 ray-path demand; (c) DEMETER or e-POP event counts with an instrument-sensitivity check, which need an account
   with CNES or the University of Calgary and were not made.

## Where it would be set if accepted

`config/requirements/requirements.yaml` (SCI-28 from `tbd` to a threshold), Rev H of the requirements document, the SRM
workbook and `srm_catalog.yaml` (by `scripts/import_srm.py`, never by hand), following `docs/requirements-traceability.md`.
