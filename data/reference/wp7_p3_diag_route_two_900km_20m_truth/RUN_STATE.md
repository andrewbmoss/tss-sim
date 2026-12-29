# wp7_p3_diag_route_two_900km_20m_truth

Stage `route20_truth`, finished 2026-12-28 23:12:55 (0.10 h).  Started 2026-12-28 23:07:04.

Command:

```
tss study wp5_route_two --out results/wp7_p3_diag_route_two_900km_20m_truth --strict --set wp5_route_two.configuration="wp7_a1_900km_20m" --set wp5_route_two.seeds=[1] --set wp5_route_two.truth_trace=true --set wp5_route_two.workers=18 --set wp5_route_two.checkpoint="results/wp7_p3_diag_route_two_900km_20m_truth/checkpoint.pkl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-diag
python scripts/wp7_p3_run.py --stages route20_truth
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
