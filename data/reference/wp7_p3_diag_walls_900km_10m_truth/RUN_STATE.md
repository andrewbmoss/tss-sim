# wp7_p3_diag_walls_900km_10m_truth

Stage `walls10_truth`, finished 2026-12-27 11:51:19 (0.11 h).  Started 2026-12-27 11:44:41.

Command:

```
tss study wp5_route_two_walls --out results/wp7_p3_diag_walls_900km_10m_truth --strict --set wp5_route_two_walls.configuration="wp7_a1_900km_10m" --set wp5_route_two_walls.profiles=["eq_evening_max"] --set wp5_route_two_walls.seeds=40 --set wp5_route_two_walls.headline_seeds=40 --set wp5_route_two_walls.noise=false --set wp5_route_two_walls.reading="truth" --set wp5_route_two_walls.processes=14 --set wp5_route_two_walls.checkpoint="results/wp7_p3_diag_walls_900km_10m_truth/checkpoint.jsonl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-diag
python scripts/wp7_p3_run.py --stages walls10_truth
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
