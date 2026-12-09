# 64-Maze Blitz local benchmarks

All Python commands used `~/workspace/python313/python/bin/python3.13`, which reports Python 3.13.18. The kit pins the grader to 3.13.17. Generated batches reproduce the published workload shapes with a fixed seed. Each generated answer comes from the independent plain BFS oracle.

The fresh-process benchmark gives each input to `main.run()` in a separate child with a private input and output directory. It reports the median child CPU time over 20 runs, the median of 20 interleaved `pass` controls, their difference, and the longest observed wall time. Every timed output is checked byte for byte. Negative net values are possible when startup variation exceeds solve time.

```sh
py="$HOME/workspace/python313/python/bin/python3.13"
"$py" -B tools/gen.py work/gen
"$py" -B tools/bench.py --candidate 0 1200 smaller --reps 20 -- ../kit/*-kit/examples/input/*.in work/gen/*.in
"$py" -B tools/bench.py --sweep --reps 7 -- ../kit/*-kit/examples/input/p1-practice.in work/gen/*.in
"$py" -B tools/bench.py --candidate 600 4800 alternate --reps 20 -- ../kit/*-kit/examples/input/*.in work/gen/*.in
"$py" -B tools/bench.py --candidate 300 4800 alternate --reps 20 -- ../kit/*-kit/examples/input/*.in work/gen/*.in
```

## Cell-only baseline

```text
case entry_cpu_ms null_cpu_ms net_cpu_ms max_wall_ms
ex1-brief 23.4545 19.1380 4.3165 32.578527
ex2-edges 23.3825 18.4860 4.8965 33.434612
p1-practice 44.2955 19.1425 25.1530 64.769103
01-small 26.9050 18.4435 8.4615 65.093200
02-random 37.3500 18.9400 18.4100 65.045208
03-mixed 34.9650 19.0550 15.9100 64.637525
04-dense 33.7500 18.1280 15.6220 64.787681
05-mixed 38.2895 18.7920 19.4975 64.723114
06-rooms 44.9010 18.6480 26.2530 64.573971
07-open 52.4975 18.9220 33.5755 65.966579
08-pockets 27.6100 18.3820 9.2280 32.463745
09-caves 40.7025 18.4080 22.2945 64.713710
10-corridors 53.0545 18.6820 34.3725 64.768993
11-perfect-braided 44.5675 18.5235 26.0440 65.626279
12-braided 25.1695 18.6305 6.5390 64.494201
sum_net_cpu_ms 270.5735
```

## Synthetic batch sizes

| Batch | Mazes | Cells |
|---|---:|---:|
| 01-small | 64 | 24,668 |
| 02-random | 64 | 122,674 |
| 03-mixed | 64 | 80,985 |
| 04-dense | 37 | 230,865 |
| 05-mixed | 31 | 136,591 |
| 06-rooms | 29 | 203,925 |
| 07-open | 19 | 189,385 |
| 08-pockets | 26 | 198,062 |
| 09-caves | 19 | 131,539 |
| 10-corridors | 39 | 166,828 |
| 11-perfect-braided | 31 | 246,177 |
| 12-braided | 1 | 14,400 |

## Budget sweep

The sweep measures the total CPU time of `main.run()` across the 12 synthetic batches and `p1-practice` in one warm interpreter. It reports the median and range of seven totals. The full 13-test suite passed with each configuration. `B` has no effect on the cell-only and unbounded configurations, so each mode was measured once at those endpoints.

```text
A B frontier sum_cpu_ms min_cpu_ms max_cpu_ms tests
0 1200 smaller 203.619180 194.805727 210.758719 13/13
150 300 smaller 143.762316 136.203437 150.873197 13/13
150 300 alternate 137.896173 132.797437 140.099059 13/13
150 1200 smaller 159.427399 147.544136 168.812471 13/13
150 1200 alternate 145.957595 142.751056 154.208342 13/13
150 4800 smaller 182.220520 180.021433 192.233729 13/13
150 4800 alternate 183.260117 175.728616 205.503396 13/13
300 300 smaller 138.012068 131.858649 144.228695 13/13
300 300 alternate 128.597465 123.921483 165.058186 13/13
300 1200 smaller 136.483026 132.429224 140.174494 13/13
300 1200 alternate 127.308381 125.071837 135.989032 13/13
300 4800 smaller 138.892017 136.487852 147.264756 13/13
300 4800 alternate 130.387800 126.539118 137.615055 13/13
600 300 smaller 143.677895 139.585077 148.178987 13/13
600 300 alternate 133.320422 128.358385 141.493901 13/13
600 1200 smaller 141.777458 138.880561 142.974141 13/13
600 1200 alternate 131.399588 129.631408 136.273047 13/13
600 4800 smaller 138.153149 134.779848 140.395202 13/13
600 4800 alternate 124.553920 121.160472 129.624315 13/13
1200 300 smaller 161.973832 156.202652 173.023515 13/13
1200 300 alternate 142.851405 139.161216 150.800340 13/13
1200 1200 smaller 158.737314 155.922645 165.594960 13/13
1200 1200 alternate 143.856957 141.095571 150.346518 13/13
1200 4800 smaller 147.836166 139.196282 162.588635 13/13
1200 4800 alternate 134.949493 132.031848 142.979914 13/13
inf 1200 smaller 168.762204 163.524227 206.893922 13/13
inf 1200 alternate 151.805569 141.440860 159.291677 13/13
```

`A=600`, `B=4800` with alternating frontiers had the lowest observed median. Its range was below both the cell-only baseline and the smaller-frontier variant at the same budget. The ranges of the closest alternating budgets overlap. In the fresh-process check this setting exceeded the 40 ms corridor gate, so it was excluded from the final selection.

## Fastest aggregate sweep candidate (rejected)

```text
case entry_cpu_ms null_cpu_ms net_cpu_ms max_wall_ms
ex1-brief 23.2965 18.3860 4.9105 33.721662
ex2-edges 23.2575 18.3275 4.9300 32.565978
p1-practice 33.7625 18.4675 15.2950 64.740040
01-small 26.0445 18.1410 7.9035 33.011877
02-random 26.2495 18.7035 7.5460 33.012499
03-mixed 30.7155 18.3665 12.3490 65.282634
04-dense 29.6085 18.5775 11.0310 64.342062
05-mixed 33.2160 18.5455 14.6705 65.300781
06-rooms 28.4740 18.2960 10.1780 64.603084
07-open 27.7010 18.2245 9.4765 65.070164
08-pockets 25.3465 18.6530 6.6935 32.908482
09-caves 27.1425 19.2840 7.8585 66.343024
10-corridors 62.5225 18.6960 43.8265 116.184916
11-perfect-braided 51.2370 18.7035 32.5335 120.759388
12-braided 25.6895 18.3080 7.3815 64.511066
sum_net_cpu_ms 196.5835
```

## Corridor gate follow-up

Fresh-process results from 20 runs per configuration on `10-corridors`. Each configuration uses alternating frontiers.

| A | B | Entry CPU ms | Null CPU ms | Net CPU ms | Max wall ms |
|---:|---:|---:|---:|---:|---:|
| 600 | 4800 | 62.1675 | 18.4005 | 43.7670 | 114.624556 |
| 300 | 1200 | 60.3745 | 18.0930 | 42.2815 | 114.325388 |
| 300 | 300 | 61.5320 | 18.4650 | 43.0670 | 115.436294 |
| 300 | 4800 | 57.9350 | 18.2705 | 39.6645 | 115.467190 |
| 150 | 300 | 57.2660 | 17.8705 | 39.3955 | 115.184486 |
| 150 | 1200 | 57.9995 | 17.7020 | 40.2975 | 115.143905 |

## Final setting

`A=300`, `B=4800` with alternating frontiers had the lowest aggregate sweep median among settings that met the corridor gate. The final run passed both CPU gates. It was byte-identical to the references on all 15 batches. A separate two-process check produced identical outputs on all 15 with the entry's committed defaults. The kit's scorer returned `{"passed":1,"score":100,"tests_passed":3,"tests_total":3}` on the public examples. The final unit suite passed 13 of 13 tests, including 400 independent oracle cross-checks for both solvers. The entry imports only `os` and the source tree is under 1 MiB.

```text
case entry_cpu_ms null_cpu_ms net_cpu_ms max_wall_ms
ex1-brief 23.6890 19.0385 4.6505 38.821122
ex2-edges 22.9425 18.6370 4.3055 32.678347
p1-practice 35.3670 18.6835 16.6835 66.496624
01-small 25.4770 17.9915 7.4855 32.754532
02-random 24.5540 17.9335 6.6205 32.328332
03-mixed 31.8675 18.2620 13.6055 65.991777
04-dense 35.7490 18.2455 17.5035 64.827451
05-mixed 35.6645 18.7155 16.9490 72.287170
06-rooms 27.2300 17.5430 9.6870 64.564396
07-open 28.0060 18.1330 9.8730 64.598798
08-pockets 24.2505 17.8545 6.3960 64.983675
09-caves 25.3090 17.7670 7.5420 64.408993
10-corridors 57.1235 18.1185 39.0050 114.459178
11-perfect-braided 49.8455 17.8955 31.9500 64.532448
12-braided 24.9350 17.7665 7.1685 32.465618
sum_net_cpu_ms 199.4250
```
