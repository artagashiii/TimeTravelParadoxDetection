# Algorithm analysis

Let V be the number of historical events, E the number of historical dependency edges, K the number of proposed actions, and R the total number of explicit prerequisite and invalidation references.

## Validation

Iterative DFS uses an active stack and a finished set. An edge to an active vertex witnesses a directed cycle. Each vertex and edge is processed at most once per DFS, giving O(V+E+K) time and space for one traversal.

Historical chronology is checked in O(E). Invalidation propagates along historical dependencies using a worklist; each invalidated vertex enters the worklist once. This costs O(V+E+R+K). Sorting a reported conflict and invalidated events adds at most O(V log V).

The validator checks the historical graph and repeats DFS after each action insertion. Its worst-case time is O((K+1)(V+E+K)+R+V log V), and auxiliary space is O(V+E+K+R).

The optimizer uses full-graph witness mode, which performs at most two DFS traversals rather than one per inserted action. Its validation time is O(V+E+K+R+V log V), including sorted diagnostics.

## Exact weighted repair

A search state is a subset of removed actions. Its cost is the sum of their positive removal costs. A priority queue processes states by the A* lower bound g+h, preferring larger g on ties. The heuristic h is zero for a consistent state and otherwise the minimum removal cost among members of a witnessed conflict. A visited set prevents duplicate subsets.

If a retained graph contains a cycle, every valid repair must remove at least one optional edge belonging to that cycle. Branching on all retained actions whose endpoints match a witnessed cycle therefore preserves at least one path to every optimal repair. For invalidation conflicts, reverse traversal identifies historical ancestors of failed prerequisites. Choose one action invalidating an ancestor of a failed prerequisite. Every repair must remove that cause or the affected action, so branching on this pair is complete. Reverse traversal and provenance collection add O(V+E+R+K) time and space, within the existing bounds.

For any optimal removal-only repair, every proper subset has strictly smaller cost. Until that repair is reached, an inconsistent subset has a child contained in the repair; a consistent proper subset would contradict optimality. The admissible lower bound never exceeds the cost of any completion. Thus the first consistent state popped has globally minimum cost. Continuing through states with lower bound at most that cost enumerates optimal alternatives up to the requested limit. Costs are compared internally as exact fractions constructed from their decimal string representations. Nonintegral output costs are converted to floats for JSON serialization.

There are at most 2^K distinct states. Each expansion validates one candidate and may generate K children. Constructing, sorting, hashing and costing each child tuple costs O(K log(K+1)); heap operations add O(K) comparisons of constant-size priority keys. A conservative time bound is O(2^K * (V+E+K+R+V log V+K^2 log(K+1))). Space is O(K*2^K+V+E+K+R). These bounds count arithmetic operations; exact rational arithmetic additionally depends on the bit lengths of costs. Pruning improves many instances but does not guarantee polynomial time.

The cycle-only special case includes minimum weighted feedback arc set when all graph edges are optional actions, so the general repair problem is NP-hard.

## Configured changes and delays

Each action has a finite set of choices covering its original form, prevention by removal, and user-supplied replacements. Let `P` be the product of the number of choices per action. Enumeration visits each complete configuration, validates it, and retains the cheapest valid configurations up to the requested limit. This guarantees a global minimum within the supplied choices, even when a replacement introduces a new causal conflict. Equivalent replacements for the same action are consolidated at their lowest cost.

After preparing options, enumeration takes `O(P × (V + E + K + R' + V log V))` time, where `R'` is the largest total reference count of a selected configuration. It stores the option definitions, the current candidate, and up to the requested number of optimal outputs. The benchmark's removal-only baseline uses the same enumeration with two choices per action and `P = 2^K`.

The optional diagnostic scan performs at most `K + 1` validations. Each reported action is temporarily skipped before scanning again. Its count measures the witnesses encountered by that procedure, which depends on input order.

## Model assumptions

Historical dependencies are immutable AND prerequisites. Proposed actions can be removed or replaced by explicitly specified alternatives. Invalidation is propagated through historical edges, not through optional travel edges. Every retained action requires both endpoint events and any explicit prerequisites to survive. Directed causal cycles are forbidden by the chosen consistency model, even if a different fictional model might permit stable causal loops.

## Reproduction

Run python -m unittest discover -v and python benchmark.py from the repository root. The script reports median elapsed time over five untraced runs and peak traced Python allocations from a separate run. Results depend on hardware.

## Independent components
Union-find joins historical endpoints and every event referenced by each action (including requires and invalidates). No dependency, action or invalidation can cross the resulting weak components. Consequently consistency factors across components and minimum costs add. Combining up to the requested number of local optimal alternatives suffices to produce that many global alternatives when available. Union-find preprocessing takes O((V+E+K+R) alpha(V)) amortized time. The exponential search-space bound becomes a sum of 2^Ki across independent components with Ki actions, rather than 2^K. The worst case remains exponential for one connected component. A* caches diagnostics for generated candidates, so its worst-case space bound additionally includes diagnostic storage per queued state. State counts include all evaluated search candidates, including candidates evaluated before being placed in the queue.
