# wp7_p3_sky_plus2p4db_400

Stage `sky_offset_400`, finished 2026-12-31 14:35:17 (3.35 h).  Started 2026-12-31 11:14:30.

Command:

```
tss study trade_space --out results/wp7_p3_sky_plus2p4db_400 --strict --set trade_space.mode="full" --set trade_space.full.workers=18 --set trade_space.full.only=["wp7_a1_700km_5m_o1_min", "wp7_a1_700km_40m_o1_min", "wp7_a1_900km_10m_o1_min", "wp7_a1_900km_20m_o1_min", "wp7_a1_900km_40m_o1_min", "wp7_a1_700km_5m_o1_max", "wp7_a1_700km_40m_o1_max", "wp7_a1_900km_5m_o1_max", "wp7_a1_900km_40m_o1_max", "wp7_a1_700km_5m_o2_min", "wp7_a1_700km_40m_o2_min", "wp7_a1_900km_5m_o2_min", "wp7_a1_900km_10m_o2_min", "wp7_a1_900km_20m_o2_min", "wp7_a1_900km_40m_o2_min", "wp7_a1_700km_40m_o2_max", "wp7_a1_900km_5m_o2_max"] --set trade_space.full.total=400 --set trade_space.full.extend_total=100 --set trade_space.full.extends_dir="data/reference/wp7_p3_sweep/scene_sets" --set trade_space.full.sky_offset_db=2.4
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-sky
python scripts/wp7_p3_run.py --stages sky_offset_400
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
