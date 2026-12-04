# Oral defense guide

## Opening
We model historical events as vertices and causal prerequisites as directed edges. A proposed time-travel action adds a causal edge and may invalidate events. We detect contradictions and compute a minimum-cost subset of actions to remove.

## Live demo
1. Run python timeline.py examples/simple_cycle.json. Expect a cycle A B C D A.
2. Run python optimizer.py examples/simple_cycle.json. Expect minimum cost 3 and removal of trip-1.
3. Run python -m unittest discover -v.
4. Run python benchmark.py or show RESULTS.md.
5. Optionally render before and after DOT files using Graphviz as described in README.

## Questions
- Why a directed graph? Causal dependency has direction; adjacency lists store sparse graphs efficiently.
- Why DFS? An edge to an active vertex identifies a directed cycle and the active stack reconstructs a witness.
- Why iterative DFS? Avoid Python recursion-depth limits on long chains.
- Can a DAG still contain a paradox? Yes, an action can invalidate an event required for its own existence. Propagate invalidations through historical prerequisites.
- Why uniform-cost search? Positive removal costs ensure the cheapest consistent state popped is optimal.
- Why is pruning safe? Every repair must remove at least one optional edge on a witnessed cycle.
- Why not greedy removal? The cheapest local action may fail to resolve other cycles, so local choices need not minimize total cost.
- Is the optimizer polynomial? No. There can be exponentially many subsets. The cycle-only problem includes weighted feedback arc set.
- What do benchmarks establish? Performance on specified synthetic cases, not a universal runtime guarantee.
- What is an alternative timeline? A retained action subset satisfying the consistency model; equal-cost alternatives can be enumerated up to a limit.
- What cannot be repaired? A contradiction already present in immutable historical dependencies.
- What are the assumptions? AND prerequisites, forbidden directed cycles, positive costs, action removal only, and historical-edge invalidation propagation.

Read ANALYSIS.md for formal bounds and correctness arguments. Practice explaining the algorithms without reading code verbatim.
