"""Exact minimum-cost repair by removing optional time-travel actions."""
import heapq
import itertools
import math
from fractions import Fraction
from timeline import analyze


def optimize(data, max_solutions=3, *, decompose=True):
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
    # Weak components of all causal edges AND action references are independent.
    # Union every event touched by an action, including invalidation references.
    if decompose:
        parent = {e["id"]: e["id"] for e in data["events"]}
        size = dict.fromkeys(parent, 1)

        def root(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            a, b = root(a), root(b)
            if a == b:
                return
            if size[a] < size[b]:
                a, b = b, a
            parent[b] = a
            size[a] += size[b]

        for u, v in data["dependencies"]:
            union(u, v)
        for a in actions:
            for v in [a["to"], *a.get("requires", []), *a.get("invalidates", [])]:
                union(a["from"], v)
        groups = {}
        for a in actions:
            groups.setdefault(root(a["from"]), {"events": [], "dependencies": [], "actions": []})["actions"].append(a)
        if len(groups) > 1:
            for e in data["events"]:
                group = groups.get(root(e["id"]))
                if group is not None:
                    group["events"].append(e)
            for u, v in data["dependencies"]:
                group = groups.get(root(u))
                if group is not None:
                    group["dependencies"].append([u, v])
            parts = [optimize(g, max_solutions, decompose=False) for g in groups.values()]
            by_id = {a["id"]: c for a, c in zip(actions, costs)}
            # Combine only the requested number of optimal alternatives.
            combined = [set()]
            for part in parts:
                combined = list(itertools.islice(
                    (old | set(sol["removed"]) for old in combined for sol in part["solutions"]),
                    max_solutions))
            best = sum((by_id[a] for a in combined[0]), Fraction(0))
            return {"feasible": True,
                    "minimum_cost": int(best) if best.denominator == 1 else float(best),
                    "solutions": [{"removed": [a["id"] for a in actions if a["id"] in removed],
                                   "kept": [a["id"] for a in actions if a["id"] not in removed]}
                                  for removed in combined],
                    "states_examined": sum(p["states_examined"] for p in parts)}
    serial = itertools.count()
    queue = [(0, 0, next(serial), (), None)]
    best = None
    solutions = []
    examined = 1
    seen = {()}
    def conflict_choices(result, excluded):
        if result["kind"] == "travel_cycle":
            edges = set(zip(result["cycle"], result["cycle"][1:]))
            return [i for i, a in enumerate(actions) if i not in excluded
                    and (a["from"], a["to"]) in edges]
        if result["kind"] == "invalidated_prerequisite":
            # One invalidating action and its victim already form a conflict:
            # at least one of this pair must be removed in every repair.
            by_id = {a["id"]: i for i, a in enumerate(actions)}
            victim = by_id[result["action"]]
            cause = by_id[result["causing_actions"][0]]
            return sorted({victim, cause})
        return [i for i in range(len(actions)) if i not in excluded]

    while queue:
        bound, negative_cost, _, removed, cached = heapq.heappop(queue)
        cost = -negative_cost
        if best is not None and bound > best:
            break
        excluded = set(removed)
        kept = [a for i, a in enumerate(actions) if i not in excluded]
        candidate = dict(data, actions=kept)
        result = cached if cached is not None else analyze(candidate, first_action=False)
        if result["consistent"]:
            best = cost
            solutions.append({"removed": [actions[i]["id"] for i in removed],
                              "kept": [a["id"] for a in kept]})
            if len(solutions) >= max_solutions:
                break
            continue
        choices = conflict_choices(result, excluded)
        for i in choices:
            child = tuple(sorted((*removed, i)))
            if child not in seen:
                seen.add(child)
                child_cost = cost + costs[i]
                child_excluded = excluded | {i}
                child_data = dict(data, actions=[a for j, a in enumerate(actions)
                                                 if j not in child_excluded])
                diagnosis = analyze(child_data, first_action=False)
                examined += 1
                # A witnessed conflict must lose at least its cheapest member.
                # This lower bound never overestimates remaining repair cost.
                remaining = (0 if diagnosis["consistent"] else
                             min(costs[j] for j in conflict_choices(diagnosis, child_excluded)))
                if best is not None and child_cost + remaining > best:
                    continue
                heapq.heappush(queue, (child_cost + remaining, -child_cost,
                                       next(serial), child, diagnosis))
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
