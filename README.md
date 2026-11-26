# TimeTravelParadoxDetection
Provided a person is able to leap through time, what algorithm should be in place for a paradox to not happen?

A Python 3 command-line starter for an Algorithm Design and Analysis project.

```sh
python3 timeline.py examples/simple_cycle.json
```

The sample reports the cycle A → B → C → D → A and identifies trip-1 (D → A) as the action that closes it. Exit codes are 0 for a consistent timeline, 1 for a contradiction, and 2 for invalid input.

Each dependency [u, v] means that v requires u. Ordinary prerequisites must occur at or before the dependent event. Travel edges can point backward in time. Actions are added in input order, and the analysis returns the first contradiction. Timestamps should be numbers, and identifiers should be strings.

Iterative depth-first search returns a concrete cycle witness in O(V + E) time, using O(V) auxiliary space beyond the graph. With k actions and E counting all proposed edges, the current incremental checker takes O((k + 1)(V + E)) time in the worst case.

The example's disable_cost field is reserved for the repair stage. Prevention constraints, minimum-cost repair, and scalability benchmarks are future stages.
