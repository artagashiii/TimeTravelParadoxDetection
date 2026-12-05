# Algorithm analysis

Let V be the number of historical events, E the number of historical dependency edges, K the number of proposed actions, and R the total number of explicit prerequisite and invalidation references.

## Validation

Iterative DFS uses an active stack and a finished set. An edge to an active vertex witnesses a directed cycle. Each vertex and edge is processed at most once per DFS, giving O(V+E+K) time and space for one traversal.

Historical chronology is checked in O(E). Invalidation propagates along historical dependencies using a worklist; each invalidated vertex enters the worklist once. This costs O(V+E+R+K). Sorting a reported conflict and invalidated events adds at most O(V log V).

The validator checks the historical graph and repeats DFS after each action insertion. Its worst-case time is O((K+1)(V+E+K)+R+V log V), and auxiliary space is O(V+E+K+R).

The optimizer uses full-graph witness mode, which performs at most two DFS traversals rather than one per inserted action. Its validation time is O(V+E+K+R+V log V), including sorted diagnostics.

## Exact weighted repair

A search state is a subset of removed actions. Its cost is the sum of their positive removal costs. A priority queue processes states in nondecreasing cost order. A visited set prevents duplicate subsets.

If a retained graph contains a cycle, every valid repair must remove at least one optional edge belonging to that cycle. Branching on all retained actions whose endpoints match a witnessed cycle therefore preserves at least one path to every optimal repair. For invalidation conflicts, reverse traversal identifies historical ancestors of failed prerequisites. Any repair must remove the affected action or at least one action invalidating those ancestors. Branching on this set is complete; unrelated removals cannot resolve the witnessed conflict. Reverse traversal and provenance collection add O(V+E+R+K) time and space, within the existing bounds.

For any optimal repair, every proper subset has strictly smaller cost. Until that repair is reached, an inconsistent subset has a child contained in the repair; a consistent proper subset would contradict optimality. Thus the first consistent state popped has globally minimum cost. Continuing through states of equal cost enumerates optimal alternatives up to the requested limit. Costs are compared internally as exact fractions constructed from their decimal string representations. Nonintegral output costs are converted to floats for JSON serialization.

There are at most 2^K distinct states. Each expansion validates one candidate and may generate K children. Constructing, sorting, hashing and costing each child tuple costs O(K log(K+1)); heap operations add O(K) comparisons of constant-size priority keys. A conservative time bound is O(2^K * (V+E+K+R+V log V+K^2 log(K+1))). Space is O(K*2^K+V+E+K+R). These bounds count arithmetic operations; exact rational arithmetic additionally depends on the bit lengths of costs. Pruning improves many instances but does not guarantee polynomial time.

The cycle-only special case includes minimum weighted feedback arc set when all graph edges are optional actions, so the general repair problem is NP-hard.

## Model assumptions

Historical dependencies are immutable AND prerequisites. Actions can be removed but not rescheduled or redirected. Invalidation is propagated through historical edges, not through optional travel edges. Every retained action requires both endpoint events and any explicit prerequisites to survive. Directed causal cycles are forbidden by the chosen consistency model, even if a different fictional model might permit stable causal loops.

## Reproduction

Run python -m unittest discover -v and python benchmark.py from the repository root. Benchmark timings depend on hardware; the script reports median wall-clock times over five runs. No timing measurements are asserted in this document.
