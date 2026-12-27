# Caveats on the pinned `wp7_p3_sweep`

The pinned folder is not edited (rule 3 of `CLAUDE.md`); corrections to how it reads are kept here.
Written 27 December 2026.  Numbers in the pin are unchanged.

## 1. The Chapman-cell labels are not usable

In `trade_space_chapman.csv` (and the Chapman rows of `trade_space_cells.csv`, `summary.md`) the `label` column reads
"closes at threshold where evaluated (9 of 21)".  That wording hides that SCI-05 and SCI-07 are **not scored** in the Chapman
cells: both need the coverage step of the IRI scene sets, which the Chapman path does not have, so their verdict is
`not_evaluated`.  The shares beside the labels (`sci05_share_*`, `sci07_share_*`, 0.65 at 900 km and 0.25 at 1400 km) are
shares of the six Chapman profiles against the thresholds, not verdicts; do not cite either as a closure.  Cite the IRI
cells for SCI-05 and SCI-07.

Fixed in code (`tss.l5_assessment.feasibility.cell_label`): a future run labels these cells
"closes at threshold where evaluated (9 of 21); not scored for SCI-05/SCI-07: no coverage step".  The pin is not regenerated.

## 2. What is not a defect but reads like one

* **40 m antenna worse than 20 m.**  A false low start, from the plasma-resonance and spread-F clutter that the more
  sensitive 40 m antenna detects at 0.65 to 2 MHz.  16 % of 40 m scenes (fN of 1 MHz or more) start more than 20 % below the
  true plasma frequency, against 0.1 % at 5, 10 and 20 m.  It is a start-selection weakness of the processing at high
  sensitivity, not a property of the antenna.  See the WP7 design note, section 11.
* **Dwell effect at 20 m.**  The SCI-07 rise from 13.4 to 40.2 ms at 20 m is an O/X mislabel, resolved by a one-scene check (27 December
  2026).  At 40.2 ms the trace, past a gap in the O trace at 1.04 to 1.39 MHz, follows the strong X echo instead (scene 47: from 1.39 MHz
  the measured range is 881 km where the O echo is 670 km), so the retrieval inverts an X trace as O and the lowest nine levels (224 to
  406 km) come out 37 to 76 km low; fed the true O trace at the same frequencies the same inversion gives 4.1 km RMS.  Six scenes show
  it (samples on the X echo: 6 to 8 at 40.2 ms, 0 or 1 at 13.4 ms); 18 of 100 scenes have SCI-07 above 20 km at 40.2 ms against 6 at
  13.4 ms.  At 5 m the dwell effect is SNR (INS-10 median -0.5, 2.8, 5.4 dB at 13.4, 26.8, 40.2 ms).  The 20 m dwell result belongs to
  the O/X labelling of the tracker (INS-08), not to the dwell.
