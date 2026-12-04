"""Exact minimum-cost repair by removing optional time-travel actions."""
import heapq
import itertools
import math
from timeline import analyze


def optimize(data, max_solutions=3):
    """Return up to max_solutions equally optimal repairs.

    Historical events and dependencies are immutable. Action removal costs
    default to one. Costs must be finite and strictly positive.
    """
    if max_solutions < 1:
        raise ValueError("max_solutions must be positive")
    analyze(data)  # validate input before considering removals
    actions = data["actions"]
    costs = [a.get("cost", 1) for a in actions]
    if any(not isinstance(c, (int, float)) or isinstance(c, bool)
           or not math.isfinite(c) or c <= 0 for c in costs):
        raise ValueError("Removal costs must be finite and positive")
    base = analyze(dict(data, actions=[]))
    if not base["consistent"]:
        return {"feasible": False, "reason": base, "solutions": []}
    serial = itertools.count()
    queue = [(0, next(serial), ())]
    best = None
    solutions = []
    examined = 0
    while queue:
        cost, _, removed = heapq.heappop(queue)
        if best is not None and cost > best:
            break
        excluded = set(removed)
        kept = [a for i, a in enumerate(actions) if i not in excluded]
        candidate = dict(data, actions=kept)
        result = analyze(candidate)
        examined += 1
        if result["consistent"]:
            best = cost
            solutions.append({"removed": [actions[i]["id"] for i in removed],
                              "kept": [a["id"] for a in kept]})
            if len(solutions) >= max_solutions:
                break
            continue
        if best is not None:
            continue
        for i in range(removed[-1] + 1 if removed else 0, len(actions)):
            heapq.heappush(queue, (cost + costs[i], next(serial), removed + (i,)))
    return {"feasible": bool(solutions), "minimum_cost": best,
            "solutions": solutions, "states_examined": examined}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--max-solutions", type=int, default=3)
    args = parser.parse_args()
    print(json.dumps(optimize(json.loads(args.input.read_text(encoding="utf-8")),
                              args.max_solutions), indent=2))
