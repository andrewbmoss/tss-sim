# wp7_p3_sweep_defaults2

The whole WP7 P3 sweep again on the tracker defaults of 29 December 2026 **plus `ring_partner`** (on by default since 30 December 2026): 64 crossed cells, 14 slice cells and the
16 Chapman cells, 8,760 chain runs, 0 failed, 3.95 h on 18 workers.  Strict at commit 383a3a7 of `claude/wp7-5m-start-1798639736`, clean tree, 30 December 2026 (11:29 to
15:27 Denver).  Stage `sweep_defaults2` of `scripts/wp7_p3_run.py`.  The scenes and seeds are those of `wp7_p3_sweep` (its 16 stored scene sets were read, `full.scene_dir`).
`wp7_p3_sweep` and `wp7_p3_sweep_defaults` are unchanged.  Raw IRI profiles and `cells_done` are not kept.  `cells_vs_sweep_defaults.csv` lists the 9 of 78 cells whose row differs
from `wp7_p3_sweep_defaults` (old and new value of every changed column).

## Why this rerun

The defaults of 29 December cost the 5 m antenna (`wp7_p3_sweep_defaults`: 92 of the 132 worse runs, wrong starts 41 to 73, mostly starts above 1.1 times the true f_N in the
900 km O1 min low-power slice cells).  Cause (ablation of the 92 worse 5 m runs and 92 matched unchanged ones, each switch turned back alone, one setting at a time):

| setting | wrong starts of the 92 worse runs | median SCI-07 (km) | SCI-07 within 20 km | SCI-05 within 0.15 |
|---|---|---|---|---|
| defaults of 29 December | 35 | 41.4 | 34 | 44 |
| all four start rules off (the stored sweep) | 8 | 8.6 | 55 | 60 |
| `ring_zero` off | 12 | 9.0 | 54 | 60 |
| `start_agree` off | 35 | 41.4 | 34 | 44 |
| `ox_gap` off | 35 | 40.9 | 34 | 45 |
| `start_support_floor` on | 36 | 43.2 | 33 | 42 |
| **`ring_partner` (this pin)** | 21 | 13.4 | 49 | 56 |
| `ring_zero` window 32 km, fraction 0.06 (not kept) | 12 | 9.0 | 54 | 60 |

The 92 matched control runs (unchanged between the sweeps) have 2 wrong starts under every setting.  Mechanism: at 5 m and low power the f_N resonance first clears the 6 dB cut
at 22 to 30 km, outside the 22 km window of `ring_zero`, while the upper-hybrid ring (f_UH^2 = f_N^2 + f_H^2) still rings from zero.  `ring_zero` drops f_N, the pair test fails
and the start reads f_UH as f_N (1.16 to 1.27 times too high) or falls to the trace floor (1.5 times or more).  `ring_partner` lets a weak f_N column that satisfies the pair
test with a ringing upper hybrid serve as its partner.  The wider window recovers more of the 92 runs but moves the 10, 20 and 40 m cells the wrong way (40 m: 5 runs worse
in 335, 20 m: 10 worse, 3 better), so it was not kept.  Held-out scenes for `ring_partner` (scenes not used to find it): 40 m 335 runs 0 worse, 1 better, wrong starts stay 35;
20 m 212 runs unchanged; 10 m 74 runs 1 worse; 450 unchanged controls untouched; 5 m runs that got better 51, 6 worse with the pass counts unchanged.

## Against `wp7_p3_sweep_defaults`

**No cell changes its closing label** (crossed cells that close at threshold: 42 of 64 in both; by antenna 5 m 9, 10 m 12, 20 m 11, 40 m 10).  SCI-05 and SCI-07 verdicts (fail,
threshold, goal): 2 move up and none down, all in one cell: 500 km 5 m O2 min goes back from threshold to goal on both (one run, index 42, whose start had gone 2.8 per cent
above the true value).  Shares: SCI-05 up in 7 cells and SCI-07 in 8, down in none.  All of them are 5 m cells (9 cells differ in any column):

| cell | SCI-05 share at threshold | SCI-07 share at threshold |
|---|---|---|
| 1400 km 5 m O1 max | 0.947 (unchanged) | 0.828 to 0.855 |
| 500 km 5 m O2 min | 0.990 to 1.000 | 0.990 to 1.000 |
| 1400 km 5 m O2 min | 0.829 (unchanged) | 0.829 (unchanged) |
| 900 km 5 m O2 max | 0.979 to 0.989 | 0.979 to 0.989 |
| 1400 km 5 m O2 max | 0.976 to 1.000 | 0.894 to 0.929 |
| 900 km 5 m O1 min p0.1w | 0.352 to 0.368 | 0.321 to 0.337 |
| 900 km 5 m O1 min p0.25w | 0.559 to 0.618 | 0.487 to 0.535 |
| 900 km 5 m O1 min p0.5w | 0.741 to 0.752 | 0.707 to 0.730 |
| 900 km 5 m O1 min d13.4ms | 0.722 to 0.733 | 0.666 to 0.677 |

(1400 km 5 m O2 min changes only the median columns.  The goal shares move with them; they are in `cells_vs_sweep_defaults.csv`.)

Runs (the 7,800 outside the Chapman cells, matched by cell and index): 60 changed, 39 better and 7 worse (1 km of SCI-07 or 0.01 of SCI-05).  Starts outside 0.8 to 1.1 of the
true saturation frequency: 154 to 140.  SCI-05 within 0.15: 7,074 to 7,086; SCI-07 within 20 km: 6,764 to 6,779.

| antenna | changed | worse | better | wrong starts | SCI-05 ok | SCI-07 ok |
|---|---|---|---|---|---|---|
| 5 m | 58 | 6 | 38 | 73 to 59 | 1780 to 1792 | 1718 to 1733 |
| 10 m | 1 | 1 | 0 | 14 to 14 | 1516 to 1516 | 1460 to 1460 |
| 20 m | 0 | 0 | 0 | 32 to 32 | 2234 to 2234 | 2129 to 2129 |
| 40 m | 1 | 0 | 1 | 35 to 35 | 1544 to 1544 | 1457 to 1457 |

## Against `wp7_p3_sweep` (the stored sweep, start rules off)

Crossed cells closing at threshold 32 to 42 of 64 (as for `wp7_p3_sweep_defaults`); 10 cells change their closing label, all from not closing to closing.  SCI-05 and SCI-07
verdicts of the 78 cells: **40 move up and none moves down** (`wp7_p3_sweep_defaults` had 40 up and 2 down).  Runs: 708 changed, 482 better, 96 worse; wrong starts 399 to 140; SCI-05 within
0.15 6,801 to 7,086; SCI-07 within 20 km 6,496 to 6,779.  By antenna (changed, worse, better, wrong starts old to new, SCI-05 ok, SCI-07 ok): 5 m 157, 56, 45, 41 to 59, 1794 to 1792, 1738 to 1733;
10 m 60, 16, 32, 25 to 14, 1504 to 1516, 1448 to 1460; 20 m 183, 13, 123, 65 to 32, 2198 to 2234, 2088 to 2129; 40 m 308, 11, 282, 268 to 35, 1305 to 1544, 1222 to 1457.  At 5 m the defaults
now lose 2 runs of SCI-05 and 5 of SCI-07 against the stored sweep (the defaults of 29 December lost 14 and 20), and 59 wrong starts remain against 41: the runs where the
upper hybrid also fails the ring test.

The 5 m route-two coverage cost of the defaults is **not** the start: see `wp7_p3_c3_route_two_900km_5m_defaults2` (it is `ox_gap`).
