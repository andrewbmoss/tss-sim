# wp7_p3_c3_walls_900km_10m_defaults

Stage `walls10_defaults`, finished 2026-12-29 23:33:03 (0.42 h).  Started 2026-12-29 23:08:03.

Command:

```
tss study wp5_route_two_walls --out results/wp7_p3_c3_walls_900km_10m_defaults --strict --set wp5_route_two_walls.configuration="wp7_a1_900km_10m" --set wp5_route_two_walls.profiles=["eq_evening_max"] --set wp5_route_two_walls.seeds=40 --set wp5_route_two_walls.headline_seeds=40 --set wp5_route_two_walls.processes=18 --set wp5_route_two_walls.checkpoint="results/wp7_p3_c3_walls_900km_10m_defaults/checkpoint.jsonl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-defaults
python scripts/wp7_p3_run.py --stages walls10_defaults
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
