# Time Travel Paradox Detection and Timeline Optimization

A Python 3 Design and Analysis of Algorithms project. Historical events form a directed graph; proposed time-travel actions can introduce cycles or invalidate their own causal prerequisites.

## Run

```sh
python timeline.py examples/simple_cycle.json
python optimizer.py examples/simple_cycle.json
python -m unittest discover -v
python benchmark.py
```

Validation reports a contradiction witness or a consistent timeline. Exit codes: 0 consistent, 1 contradiction, 2 invalid input. Optimization reports minimum removal cost and up to three equally optimal alternatives by default; use --max-solutions to change the limit.

## Input model

- events: unique string id and numeric timestamp.
- dependencies: pairs [u, v] meaning v requires u.
- actions: unique id, from, to, optional positive cost (default 1), optional requires and invalidates lists of event IDs.

Historical dependencies must respect chronology. Travel edges may point backward in time. Invalidations propagate through historical dependencies. Every retained action requires its endpoints and explicit prerequisites to survive.

## Algorithms

Iterative DFS detects cycles and returns witnesses. Worklist traversal propagates invalidations. Uniform-cost search over removed-action subsets finds minimum-cost repairs; cycle witnesses prune irrelevant branches. Historical dependencies are immutable. Repairs remove actions rather than reschedule them.

See [ANALYSIS.md](ANALYSIS.md) for correctness arguments, complexity bounds and assumptions. The benchmark script reports median wall-clock times and explored states; results depend on hardware. GitHub Actions runs regression tests on pushes and pull requests.

The exact optimizer is exponential in the worst case. Directed cycles are forbidden by this project's chosen fictional consistency model.
