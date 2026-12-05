# Experimental results

Source: [GitHub Actions run 47429906655](https://github.com/artagashiii/TimeTravelParadoxDetection/actions/runs/47429906655), December 4, 2026, commit 52bbab169770c0d513d058efe115d69703dfae48. Ubuntu hosted runner, CPython 3.12.16. Median of five executions per scenario. All nine unit tests passed.

## DFS validation

| Events | Median ms |
|---:|---:|
| 100 | 0.0509 |
| 1000 | 0.5367 |
| 10000 | 6.7646 |
| 50000 | 60.2119 |

## Exact repair

| Actions | Possible subsets | Examined states | Median ms |
|---:|---:|---:|---:|
| 2 | 4 | 3 | 0.031 |
| 4 | 16 | 5 | 0.0582 |
| 8 | 256 | 9 | 0.1432 |
| 12 | 4096 | 13 | 0.270 |
| 16 | 65536 | 17 | 0.4072 |

The 16-action case examines 17 of 65536 possible subsets, a 99.974% reduction relative to enumerating the entire subset space. This is not a measured speedup against the previous optimizer. The benchmark consists of chain graphs and individually forced action removals; it is favorable to pruning and does not establish general polynomial complexity. Timings vary by hardware and load. Dense graphs, overlapping cycles and invalidation-heavy instances deserve additional experiments.

## Expanded experiments — full-graph witness and exact rational costs

Source: [CI run 47546111561](https://github.com/artagashiii/TimeTravelParadoxDetection/actions/runs/47546111561), commit d4d4da42464eb16862c5e65e3b2fd5178582c1c8. All 14 tests passed, including 100 seeded randomized comparisons of minimum cost against exhaustive subset enumeration.

| Events | Median validation ms |
|---:|---:|
| 100 | 0.0834 |
| 1000 | 0.8325 |
| 10000 | 9.4734 |
| 50000 | 71.8607 |

| Actions | Forced-removal states | Forced-removal ms | Branching states | Branching ms |
|---:|---:|---:|---:|---:|
| 4 | 5 | 0.105 | 6 | 0.1057 |
| 8 | 9 | 0.2502 | 18 | 0.4934 |
| 12 | 13 | 0.465 | 66 | 2.3803 |
| 16 | 17 | 0.7393 | 258 | 11.8793 |

The branching family has independent two-edge cycles with both edges optional. Each cycle has two equally optimal repairs, so the number of optimal solutions grows exponentially. The optimizer returns at most three by default. The full-graph witness mode eliminates repeated DFS per retained candidate, but rational arithmetic introduces overhead. The two CI runs are not a controlled speed comparison; no measured speedup is claimed.
