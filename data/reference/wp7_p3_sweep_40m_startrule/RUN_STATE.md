# wp7_p3_sweep_40m_startrule

Stage `s40`, finished 2026-12-27 09:17:20 (0.75 h).  Started 2026-12-27 08:32:16.

Command:

```
tss study trade_space --out results/wp7_p3_sweep_40m_startrule --strict --set trade_space.mode="full" --set trade_space.full.workers=18 --set trade_space.full.only=["wp7_a1_500km_40m_o1_min", "wp7_a1_500km_40m_o1_max", "wp7_a1_500km_40m_o2_min", "wp7_a1_500km_40m_o2_max", "wp7_a1_700km_40m_o1_min", "wp7_a1_700km_40m_o1_max", "wp7_a1_700km_40m_o2_min", "wp7_a1_700km_40m_o2_max", "wp7_a1_900km_40m_o1_min", "wp7_a1_900km_40m_o1_max", "wp7_a1_900km_40m_o2_min", "wp7_a1_900km_40m_o2_max", "wp7_a1_1400km_40m_o1_min", "wp7_a1_1400km_40m_o1_max", "wp7_a1_1400km_40m_o2_min", "wp7_a1_1400km_40m_o2_max"] --set trade_space.full.scene_dir="data/reference/wp7_p3_sweep/scene_sets"
```

Resume after a reboot or a stopped session (same tree, same commit, clean):

```
conda activate tss
cd C:\Users\Andrew\PhD\tss-sim-wp7-startdefault
python scripts/wp7_p3_run.py --stages s40
```

A finished stage holds the file DONE and is skipped.  Finished work is kept in cells_done (sweep), checkpoint.jsonl (walls) or checkpoint.pkl (route two).
