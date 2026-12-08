# Time Travel Paradox Detection and Timeline Optimization

A Python 3 Design and Analysis of Algorithms project. Historical events form a directed graph; proposed time-travel actions can introduce cycles or invalidate their own causal prerequisites.

## Run

```sh
python timeline.py examples/simple_cycle.json
python optimizer.py examples/simple_cycle.json --output repaired.json
python timeline.py repaired.json
python -m unittest discover -v
python benchmark.py
```

Validation reports a contradiction witness or a consistent timeline. Exit code `0` means consistent, `1` means a contradiction, and `2` means invalid input. Use `--all` to report successive witnesses and count the affected input's events and detected paradoxes. The diagnostic scan temporarily skips the action reported in each witness to expose the next one. Its count describes that scan.

Optimization returns minimum total cost, candidate configurations examined, and up to three equally optimal repaired timelines. Each solution includes a complete timeline, the action IDs kept and removed, and any paid changes. Use `--max-solutions` to set the limit and `--output` to write the first solution as a standalone JSON file.

## Input model

- events: unique string id and numeric timestamp.
- dependencies: pairs [u, v] meaning v requires u.
- `actions` accepts a unique `id`, `from`, `to`, an optional positive removal `cost` that defaults to 1, and optional `requires` and `invalidates` lists of event IDs.
- Each action can have a `repair_options` array. An option specifies `kind` (`change` or `delay`), a positive `cost`, and overrides for one or more of `from`, `to`, `requires`, or `invalidates`. A delay must use a later departure event. The optimizer chooses at most one option per action. Removing a proposed action prevents it from being executed.

The [change and delay example](examples/repair_options.json) has two equally optimal answers at cost 1. Run `python optimizer.py examples/repair_options.json` to see both.

Historical dependencies must respect chronology. Travel edges may point backward in time. Invalidations propagate through historical dependencies. Every retained action requires its endpoints and explicit prerequisites to survive.

## Algorithms

Iterative DFS detects cycles and returns witnesses. A worklist propagates invalidations. For removal-only inputs, A* uses the cheapest way to break a witnessed conflict as a lower bound and solves independent components separately. For inputs with explicit changes or delays, exhaustive enumeration compares all permitted action configurations. Historical dependencies are immutable.

See [ANALYSIS.md](ANALYSIS.md) for correctness arguments, complexity bounds and assumptions. The benchmark script compares A* and exhaustive enumeration on matching workloads and reports median elapsed time, peak traced Python memory, witness counts, and candidate counts. GitHub Actions runs regression tests on pushes and pull requests.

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

Run `python app.py` on a desktop with Tkinter (included in standard Windows Python installations). Edit or load a timeline JSON, then click Detect paradox or Optimize timeline. Save custom scenarios as JSON or click Export repair after optimizing to save the first solution. The application uses the same engine as the CLI. Desktop repair accepts up to 18 actions and caps searches involving explicit options at 16,384 configurations. The command line supports larger searches, whose cost can grow exponentially.

The optimizer uses full-graph cycle witnesses and causal provenance to prune both cycle and invalidation conflicts. Removal cost comparisons use exact rational arithmetic on the parsed decimal values. See [RESULTS.md](RESULTS.md) for recorded experimental results and [DEFENSE.md](DEFENSE.md) for the live demonstration and oral defense guide.
