# wp7_p3_sweep_defaults

Stage `sweep_defaults`, finished 2026-12-30 05:32:39 (4.22 h).  Started 2026-12-30 01:19:12.

Command:

```
tss study trade_space --out results/wp7_p3_sweep_defaults --strict --set trade_space.mode="full" --set trade_space.full.workers=18 --set trade_space.full.scene_dir="data/reference/wp7_p3_sweep/scene_sets"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-defaults
python scripts/wp7_p3_run.py --stages sweep_defaults
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
