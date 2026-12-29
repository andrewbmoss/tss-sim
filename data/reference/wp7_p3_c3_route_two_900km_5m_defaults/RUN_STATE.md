# wp7_p3_c3_route_two_900km_5m_defaults

Stage `route5_defaults`, finished 2026-12-29 09:04:51 (0.60 h).  Started 2026-12-29 08:29:05.

Command:

```
tss study wp5_route_two --out results/wp7_p3_c3_route_two_900km_5m_defaults --strict --set wp5_route_two.configuration="wp7_a1_900km_5m" --set wp5_route_two.seeds=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10] --set wp5_route_two.workers=18 --set wp5_route_two.checkpoint="results/wp7_p3_c3_route_two_900km_5m_defaults/checkpoint.pkl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-defaults
python scripts/wp7_p3_run.py --stages route5_defaults
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
