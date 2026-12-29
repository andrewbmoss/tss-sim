# wp7_p3_diag_route_two_900km_10m_truth

Stage `route10_truth`, finished 2026-12-28 23:07:04 (0.10 h).  Started 2026-12-28 23:01:13.

Command:

```
tss study wp5_route_two --out results/wp7_p3_diag_route_two_900km_10m_truth --strict --set wp5_route_two.configuration="wp7_a1_900km_10m" --set wp5_route_two.seeds=[1] --set wp5_route_two.truth_trace=true --set wp5_route_two.workers=18 --set wp5_route_two.checkpoint="results/wp7_p3_diag_route_two_900km_10m_truth/checkpoint.pkl"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-diag
python scripts/wp7_p3_run.py --stages route10_truth
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
