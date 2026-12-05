"""Exact minimum-cost repair by removing optional time-travel actions."""
import heapq
import itertools
import math
from fractions import Fraction
from timeline import analyze


def optimize(data, max_solutions=3):
    """Return up to max_solutions equally optimal repairs.

    Historical events and dependencies are immutable. Action removal costs
    default to one. Costs must be finite and strictly positive.
    """
    if max_solutions < 1:
        raise ValueError("max_solutions must be positive")
    analyze(data, first_action=False)  # validate input before considering removals
    actions = data["actions"]
    costs = [a.get("cost", 1) for a in actions]
    if any(not isinstance(c, (int, float)) or isinstance(c, bool)
           or not math.isfinite(c) or c <= 0 for c in costs):
        raise ValueError("Removal costs must be finite and positive")
    costs = [Fraction(str(c)) for c in costs]
    base = analyze(dict(data, actions=[]))
    if not base["consistent"]:
        return {"feasible": False, "reason": base, "solutions": []}
    serial = itertools.count()
    queue = [(0, next(serial), ())]
    best = None
    solutions = []
    examined = 0
    seen = {()}
    while queue:
        cost, _, removed = heapq.heappop(queue)
        if best is not None and cost > best:
            break
        excluded = set(removed)
        kept = [a for i, a in enumerate(actions) if i not in excluded]
        candidate = dict(data, actions=kept)
        result = analyze(candidate, first_action=False)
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
        # Every repair must break the witnessed cycle or invalidation conflict.
        if result["kind"] == "travel_cycle":
            edges = set(zip(result["cycle"], result["cycle"][1:]))
            choices = [i for i, a in enumerate(actions) if i not in excluded
                       and (a["from"], a["to"]) in edges]
        elif result["kind"] == "invalidated_prerequisite":
            responsible = set(result["causing_actions"]) | {result["action"]}
            choices = [i for i, a in enumerate(actions)
                       if i not in excluded and a["id"] in responsible]
        else:
            # Conservative fallback preserves completeness for other conflicts.
            choices = [i for i in range(len(actions)) if i not in excluded]
        for i in choices:
            child = tuple(sorted((*removed, i)))
            if child not in seen:
                seen.add(child)
                heapq.heappush(queue, (sum(costs[j] for j in child),
                                       next(serial), child))
    minimum = None if best is None else (int(best) if best.denominator == 1 else float(best))
    return {"feasible": bool(solutions), "minimum_cost": minimum,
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
