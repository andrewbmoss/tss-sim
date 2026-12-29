# wp7_p3_c3_route_two_900km_5m_rule

Stage `route5_rule`, finished 2026-12-27 12:59:20 (0.67 h).  Started 2026-12-27 12:19:04.

Command:

```
tss study wp5_route_two --out results/wp7_p3_c3_route_two_900km_5m_rule --strict --set wp5_route_two.configuration="wp7_a1_900km_5m" --set wp5_route_two.seeds=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10] --set wp5_route_two.workers=14 --set wp5_route_two.checkpoint="results/wp7_p3_c3_route_two_900km_5m_rule/checkpoint.pkl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-diag
python scripts/wp7_p3_run.py --stages route5_rule
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
