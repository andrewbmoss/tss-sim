# wp7_p3_power_1400km

Stage `power_1400`, finished 2026-12-31 15:27:27 (0.41 h).  Started 2026-12-31 15:03:03.

Command:

```
tss study trade_space --out results/wp7_p3_power_1400km --strict --set trade_space.mode="full" --set trade_space.full.workers=18 --set trade_space.full.only=["wp7_a1_1400km_5m_o1_min", "wp7_a1_1400km_10m_o1_min", "wp7_a1_1400km_20m_o1_min"] --set trade_space.full.power_w=[2.0, 5.0, 10.0] --set trade_space.full.scene_dir="data/reference/wp7_p3_sweep/scene_sets"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-power
python scripts/wp7_p3_run.py --stages power_1400
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
