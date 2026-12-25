# wp2_p1_iri3d_lateral

WP2 P1 follow-up: why the analytic lateral offset and PHaRLAP differ on the 3-D IRI grid

Status: **implemented**.  Work packages: WP2, WP6.  Claims: C2.  Requirements: SCI-07, SCI-09.

The analytic lateral offset has no horizontal gradient in it.  PHaRLAP on the 3-D IRI grid adds one.  The distances are on the ground, positive toward magnetic north; the spacecraft is at 500 km, 21 March 2026 12 UT, R12 105.  24 rays (three latitudes, O and X, four sounding levels each).

### The disagreement is the gradient term

* Reproduction: the same trace as the pinned `wp6_p4_lateral` run, to 0.000 m at most.
* Through the uniform ionosphere the analytic offset is within 10 % of PHaRLAP's in 24 of 24 rays (6 of 6 case-and-mode rows); through the 3-D IRI grid in 3 of 24 (0 of 6 rows).
* The shift is the 3-D reflection point less the uniform one for the same ray.  The analytic offset plus the shift is PHaRLAP's 3-D reflection point to 280 m at most, which is by construction the difference between the analytic offset and the uniform trace.  So the whole of the disagreement is the shift.

### It is not the toolkit

* Ray tracer at `tol = 1e-10`, steps 0.001 to 1 km, against the toolkit's `1e-8`, 0.01 to 5 km: the reflection point moves by 14 m at most for the O wave and 36 m for the X wave.
* IRI grid at half the horizontal node spacing (0.125 deg): 11 m at most for O and 37 m for X.

### It is IRI's gradient at the origin, to first order

* Replacing the grid by the uniform profile times `exp(G y + G' x)`, with IRI's gradient up the origin column: the shift is reproduced to 1.2 % at most (median 0.2 %).
* Halving that gradient gives 0.492 to 0.528 of the shift and doubling it 1.830 to 2.293 times the shift, so the shift is linear in the gradient to a few percent when it is halved and shows a second-order term when it is doubled, most at 15 deg N and the deepest level.
* Independent estimate, no magnetic field, first order in the gradient (`first_order_shift_m`, nothing of the ray tracer): 1.10 to 1.17 of PHaRLAP's field-free shift in the north direction and 1.10 to 1.18 in the east, in 12 of 12 cases, with the cutoff height within 0.08 km of PHaRLAP's field-free reflection height.  It is high by 10 to 17 % throughout, and the cause was not isolated (the second-order terms it leaves out and a gradient from one node each way are the candidates).  It has no magnetic field, so it is a check of PHaRLAP's response to a gradient and not a model of the X wave.

### How large it is

| Latitude | Mode | Shift / offset | Shift (km) | Offset (km) | IRI gradient (% per 100 km) | Isodensity tilt (deg) | Gradient for a 10 % shift (% per 100 km) | Within 10 % |
|---|---|---|---|---|---|---|---|---|
| 15 deg N | O | 0.03 to 0.24 | 0.1 to 1.8 | 2.2 to 7.5 | 6.8 to 7.9 | 5.4 to 9.5 | 3.3 to 19.9 | 2 of 4 |
| 15 deg N | X | 0.89 to 1.83 | 1.8 to 11.8 | 2.0 to 6.4 | 6.8 to 7.9 | 5.4 to 9.3 | 0.4 to 0.8 | 0 of 4 |
| 45 deg N | O | 0.07 to 0.24 | 1.2 to 4.9 | 16.0 to 20.7 | -2.8 to -2.5 | 2.2 to 3.4 | 1.2 to 3.5 | 1 of 4 |
| 45 deg N | X | 0.17 to 0.48 | 0.8 to 4.3 | 5.1 to 9.0 | -2.8 to -2.5 | 2.2 to 3.5 | 0.6 to 1.5 | 0 of 4 |
| 70 deg N | O | 0.12 to 0.34 | 1.8 to 6.4 | 14.9 to 18.6 | -1.9 to -1.8 | 1.7 to 2.5 | 0.6 to 1.4 | 0 of 4 |
| 70 deg N | X | 0.27 to 0.71 | 0.7 to 3.5 | 2.5 to 5.0 | -1.9 to -1.8 | 1.7 to 2.6 | 0.3 to 0.7 | 0 of 4 |

The gradient is the north-south logarithmic gradient of electron density at the reflection height, IRI's, from a central difference over one node each way (28 km).  The isodensity tilt is the slope of the surfaces of constant electron density that gradient implies at that height.  IRI is a monthly median model, so its gradients are climatological and not the gradients of any one pass.

---

Run 2026-12-25T22:16:05+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp2_p1_iri3d_lateral` from the same commit and the same configuration reproduces it.
