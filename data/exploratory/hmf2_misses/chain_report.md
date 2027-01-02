# cusp_end, chain test

## pinned: 789 scenes (miss = |hmF2 error| over 50 km on the stored row)

| altitude km | | scenes | hmF2 RMS km (95 % bootstrap) | median abs km | over 50 km | over 100 km | foF2 RMS % |
|---|---|---|---|---|---|---|---|
| 500 | before | 399 | 26.4 (21.0 to 32.1) | 3.69 | 21 | 6 | 6.81 |
| 500 | after | 399 | 17.5 (13.6 to 21.6) | 3.53 | 5 | 3 | 5.25 |
| 700 | before | 390 | 61.3 (49.9 to 71.2) | 7.87 | 53 | 29 | 17.12 |
| 700 | after | 390 | 29.6 (24.4 to 35.6) | 6.06 | 28 | 7 | 8.12 |
| both | before | 789 | 47.2 (40.6 to 54.2) | 5.00 | 74 | 35 | 13.02 |
| both | after | 789 | 24.3 (20.7 to 28.1) | 4.46 | 33 | 10 | 6.84 |

Scenes fixed and harmed:

* misses over 50 km brought under 50 km: 41 of 74; under 20 km: 41
* misses over 100 km brought under 50 km: 25 of 35
* misses made worse by over 10 km in absolute error: 0
* good scenes (715): unchanged (within 1 km) 690, better by over 10 km 9, worse by over 10 km 7, by over 20 km 4, by over 50 km 0, turned into a miss (over 50 km) 0
* good scenes worse by over 10 km: median worsening 23 km, largest 46 km
* scenes with no peak estimate after the change: 0 (before: 0)

By half (tuning half A = even index, held-out half B = odd index):

| half | misses | fixed under 50 km | good | worse by over 10 km | RMS before | RMS after |
|---|---|---|---|---|---|---|
| A | 37 | 22 | 359 | 1 | 46.8 | 22.5 |
| B | 37 | 19 | 356 | 6 | 47.6 | 26.0 |

The peak flag (combined rule, 10 % budget), before the change on the old tracker and after it on the new one (flag computed in the chain):

| altitude km | tracker | flagged | misses caught | good thrown away | hmF2 RMS of kept km | share kept |
|---|---|---|---|---|---|---|
| 500 | old | 11.4 % | 95.4 % of 21 | 6.5 % | 12.0 | 88.6 % |
| 500 | new | 7.1 % | 80.2 % of 5 | 6.1 % | 12.2 | 92.9 % |
| 700 | old | 24.9 % | 96.1 % of 53 | 13.6 % | 16.3 | 75.1 % |
| 700 | new | 20.3 % | 92.7 % of 28 | 14.7 % | 15.7 | 79.7 % |
| both | old | 18.1 % | 95.9 % of 74 | 9.9 % | 14.2 | 81.9 % |
| both | new | 13.7 % | 90.8 % of 33 | 10.3 % | 13.9 | 86.3 % |

## fresh: 1579 scenes (miss = |hmF2 error| over 50 km on the stored row)

| altitude km | | scenes | hmF2 RMS km (95 % bootstrap) | median abs km | over 50 km | over 100 km | foF2 RMS % |
|---|---|---|---|---|---|---|---|
| 500 | before | 796 | 23.9 (19.3 to 28.5) | 3.76 | 28 | 10 | 5.95 |
| 500 | after | 796 | 17.4 (14.7 to 20.0) | 3.76 | 14 | 4 | 4.93 |
| 700 | before | 783 | 66.4 (58.9 to 73.5) | 7.87 | 109 | 60 | 17.44 |
| 700 | after | 783 | 27.8 (23.6 to 32.8) | 5.66 | 48 | 5 | 6.42 |
| both | before | 1579 | 49.8 (44.4 to 54.7) | 4.86 | 137 | 70 | 13.02 |
| both | after | 1579 | 23.2 (20.4 to 26.2) | 4.47 | 62 | 9 | 5.72 |

Scenes fixed and harmed:

* misses over 50 km brought under 50 km: 80 of 137; under 20 km: 78
* misses over 100 km brought under 50 km: 60 of 70
* misses made worse by over 10 km in absolute error: 0
* good scenes (1442): unchanged (within 1 km) 1368, better by over 10 km 20, worse by over 10 km 21, by over 20 km 16, by over 50 km 4, turned into a miss (over 50 km) 5
* good scenes worse by over 10 km: median worsening 31 km, largest 79 km
* scenes with no peak estimate after the change: 0 (before: 0)

By half (tuning half A = even index, held-out half B = odd index):

| half | misses | fixed under 50 km | good | worse by over 10 km | RMS before | RMS after |
|---|---|---|---|---|---|---|
| A | 59 | 31 | 729 | 11 | 46.4 | 23.1 |
| B | 78 | 49 | 713 | 10 | 53.0 | 23.3 |

The peak flag (combined rule, 10 % budget), before the change on the old tracker and after it on the new one (flag computed in the chain):

| altitude km | tracker | flagged | misses caught | good thrown away | hmF2 RMS of kept km | share kept |
|---|---|---|---|---|---|---|
| 500 | old | 7.6 % | 100.0 % of 28 | 4.3 % | 11.1 | 92.4 % |
| 500 | new | 5.8 % | 100.0 % of 14 | 4.2 % | 11.3 | 94.2 % |
| 700 | old | 25.4 % | 96.3 % of 109 | 14.0 % | 16.1 | 74.6 % |
| 700 | new | 20.3 % | 91.6 % of 48 | 15.7 % | 15.6 | 79.7 % |
| both | old | 16.5 % | 97.0 % of 137 | 8.8 % | 13.5 | 83.5 % |
| both | new | 13.0 % | 93.4 % of 62 | 9.8 % | 13.4 | 87.0 % |
