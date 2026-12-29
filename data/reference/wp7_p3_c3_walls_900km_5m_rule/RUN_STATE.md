# wp7_p3_c3_walls_900km_5m_rule

Stage `walls5_rule`, finished 2026-12-27 12:19:04 (0.46 h).  Started 2026-12-27 11:51:19.

Command:

```
tss study wp5_route_two_walls --out results/wp7_p3_c3_walls_900km_5m_rule --strict --set wp5_route_two_walls.configuration="wp7_a1_900km_5m" --set wp5_route_two_walls.profiles=["eq_evening_max"] --set wp5_route_two_walls.seeds=40 --set wp5_route_two_walls.headline_seeds=40 --set wp5_route_two_walls.processes=14 --set wp5_route_two_walls.checkpoint="results/wp7_p3_c3_walls_900km_5m_rule/checkpoint.jsonl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-diag
python scripts/wp7_p3_run.py --stages walls5_rule
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
