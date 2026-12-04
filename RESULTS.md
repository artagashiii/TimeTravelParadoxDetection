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
