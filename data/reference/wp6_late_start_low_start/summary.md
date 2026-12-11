# wp6_late_start

WP6 follow-on tracker step 1: why the late-start runs lose their first echoes (no tracker change)

Status: **implemented**.  Work packages: WP6.  Claims: C2.  Requirements: SCI-05, SCI-07.

Truth O echoes under the first retrieved level, by the cause for which the chain did not use them (module docstring), and the runs by their most common cause.

| Set | Runs | f1/f0 median | f1/f0 >= 1.2 | Echoes lost, median per run | SCI-05 span fails | f_N start method (final) |
|---|---|---|---|---|---|---|
| exposed | 23 | 1.35 | 17 | 6 | 17 | resonance_pair 11, resonance 7, lowest_o_offset 4, trace_floor 1 |
| exposed_off | 23 | 1.05 | 10 | 0 | 18 | lowest_o_offset 15, trace_floor 7, trace_start 1 |
| control | 23 | 1.05 | 0 | 1 | 3 | resonance 12, resonance_pair 7, trace_floor 3, trace_start 1 |
| control_off | 23 | 1.02 | 2 | 0 | 6 | lowest_o_offset 10, trace_floor 8, trace_start 5 |

### Echoes lost, by cause

| Cause | exposed | exposed_off | control | control_off |
|---|---|---|---|---|
| trimmed | 2 | 0 | 0 | 0 |
| streak | 36 | 0 | 12 | 0 |
| weak | 83 | 84 | 0 | 1 |
| region | 17 | 0 | 0 | 0 |
| taken_by_x | 1 | 0 | 0 | 0 |
| fall | 19 | 27 | 0 | 19 |
| steep_rise | 1 | 0 | 0 | 0 |
| gap | 1 | 2 | 0 | 0 |
| outscored | 3 | 1 | 0 | 0 |
| beyond_range | 1 | 1 | 0 | 0 |
| all | 164 | 115 | 12 | 20 |

### Runs by most common cause

| Cause | exposed | exposed_off | control | control_off |
|---|---|---|---|---|
| streak | 7 | 0 | 12 | 0 |
| weak | 11 | 9 | 0 | 0 |
| region | 1 | 0 | 0 | 0 |
| fall | 1 | 2 | 0 | 2 |
| none | 3 | 12 | 11 | 21 |

### Runs by cause of the lowest lost echo

| Cause | exposed | exposed_off | control | control_off |
|---|---|---|---|---|
| trimmed | 1 | 0 | 0 | 0 |
| streak | 11 | 0 | 12 | 0 |
| weak | 7 | 10 | 0 | 0 |
| region | 1 | 0 | 0 | 0 |
| fall | 0 | 0 | 0 | 2 |
| gap | 0 | 1 | 0 | 0 |
| none | 3 | 12 | 11 | 21 |

92 runs, 311 lost echoes.

Tracker settings: {"preset": "low_start"}.

---

Run 2026-12-11T06:59:05+00:00.  Provenance is in `manifest.json` next to this file.  Rerunning `tss study wp6_late_start` from the same commit and the same configuration reproduces it.
