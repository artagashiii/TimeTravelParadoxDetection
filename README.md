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

## Visual demonstration

```sh
python visualize.py examples/simple_cycle.json --output before.dot
python visualize.py examples/simple_cycle.json --repair --output after.dot
dot -Tsvg before.dot -o before.svg
dot -Tsvg after.dot -o after.svg
```

Graphviz is optional and only needed to render DOT files. Red edges highlight a cycle, blue dashed edges represent retained travel actions, and gray dotted edges represent removed actions. The repaired diagram retains removed edges as annotations, not active dependencies. Non-cycle invalidations are reported by the validator but not highlighted in these diagrams.

Benchmark measurements are uploaded as the benchmark-results artifact in GitHub Actions.

## Interactive desktop application

Run `python app.py` on a desktop with Tkinter (included in standard Windows Python installations). Edit or load a timeline JSON, then click Detect paradox or Optimize timeline. Save custom scenarios as JSON. The application uses the same engine as the CLI. Desktop exact repair is capped at 18 actions to limit UI blocking; the CLI has no such cap and may require exponential resources.

The optimizer uses full-graph cycle witnesses and causal provenance to prune both cycle and invalidation conflicts. Removal cost comparisons use exact rational arithmetic on the parsed decimal values. See [RESULTS.md](RESULTS.md) for recorded experimental results and [DEFENSE.md](DEFENSE.md) for the live demonstration and oral defense guide.
