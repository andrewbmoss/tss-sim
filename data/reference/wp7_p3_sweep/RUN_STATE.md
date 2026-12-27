# wp7_p3_sweep

Stage `sweep`, finished 2026-12-26 22:59:56 (4.57 h).  Started 2026-12-26 18:25:33.

Command:

```
tss study trade_space --out results/wp7_p3_sweep --strict --set trade_space.mode="full" --set trade_space.full.workers=18
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7p2
python scripts/wp7_p3_run.py --stages sweep
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
