# Tracker choice: the baseline (13 December 2026)

The unchanged tracker on the new simulator (`rebaseline` preset, `ionogram_doppler: correct`): 60 model-profile runs
and all 7,790 ISIS-1 records, clutter on and off.  Made by `scripts/score_tracker_candidates.py` at 835435b (merged master), from a clean tree, on 18 workers, with no resumes.  Each row file holds one JSON line per run (`job`, `row`), gzipped.  The rule and the candidates are section 3.1 of the Dissertation's `Plans/WP5_rebaseline_plan.md`, written before any run.

An ISIS-1 run passes when both SCI-05 and SCI-07 pass over the measured span.  13,134 of 15,580 pass, the same count
as the pinned `wp6_default_m2_isis1` on the old simulator (39 runs gained and 39 lost, all with clutter on).  The new
simulator alone loses no pinned model-profile verdict.
