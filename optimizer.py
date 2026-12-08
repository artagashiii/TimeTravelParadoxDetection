"""Exact minimum-cost repair by removing optional time-travel actions."""
import heapq
import itertools
import math
from fractions import Fraction
from timeline import analyze


def removal_cost(value):
    if (isinstance(value, bool) or not isinstance(value, (int, float))
            or (isinstance(value, float) and not math.isfinite(value)) or value <= 0):
        raise ValueError("Repair costs must be finite and positive")
    return Fraction(str(value))


def configuration_search(data, choices, max_solutions):
    """Use exhaustive search as a baseline and for configured action replacements."""
    best = None
    solutions = []
    examined = 0
    for configuration in itertools.product(*choices):
        kept = [action for _, action, _ in configuration if action is not None]
        examined += 1
        if not analyze(dict(data, actions=kept), first_action=False)["consistent"]:
            continue
        cost = sum(price for price, _, _ in configuration)
        if best is None or cost < best:
            best, solutions = cost, []
        if cost == best and len(solutions) < max_solutions:
            solutions.append({
                "removed": [edit["action"] for _, action, edit in configuration if action is None],
                "kept": [action["id"] for action in kept],
                "changes": [edit for _, action, edit in configuration if action is not None and edit],
                "timeline": dict(data, actions=kept),
            })
    return {"feasible": True, "minimum_cost": best, "solutions": solutions,
            "states_examined": examined}


def optimize(data, max_solutions=3, *, decompose=True, exhaustive=False):
    """Return up to max_solutions equally optimal repaired timelines."""
    if max_solutions < 1:
        raise ValueError("max_solutions must be positive")
    analyze(data, first_action=False)
    events = {event["id"]: event["timestamp"] for event in data["events"]}
    costs, choices, effective_actions = [], [], []
    has_replacements = False
    for action in data["actions"]:
        action_id = action["id"]
        cost = removal_cost(action.get("cost", 1))
        costs.append(cost)
        options = action.get("repair_options", [])
        if not isinstance(options, list):
            raise ValueError(f"repair_options for {action_id!r} must be an array")
        original = dict(action)
        original.pop("repair_options", None)
        effective_actions.append(original)
        variants = [(0, original, None), (cost, None, {"action": action_id})]
        for option in options:
            if not isinstance(option, dict) or option.get("kind") not in ("change", "delay"):
                raise ValueError(f"Repair options for {action_id!r} require kind 'change' or 'delay'")
            fields = option.keys() - {"kind", "cost"}
            if fields - {"from", "to", "requires", "invalidates"}:
                raise ValueError(f"Unknown repair option field for {action_id!r}")
            replacement = dict(original, **{field: option[field] for field in fields})
            if replacement == original:
                raise ValueError(f"Repair option for {action_id!r} must change the action")
            analyze({"events": data["events"], "dependencies": [], "actions": [replacement]},
                    first_action=False)
            if option["kind"] == "delay" and events[replacement["from"]] <= events[original["from"]]:
                raise ValueError(f"A delay for {action_id!r} requires a later departure event")
            price = removal_cost(option["cost"])
            variant = (price, replacement, {"action": action_id, "kind": option["kind"],
                                             "cost": option["cost"]})
            for index, (other_price, other, _) in enumerate(variants):
                if replacement == other:
                    if price < other_price:
                        variants[index] = variant
                    break
            else:
                variants.append(variant)
        choices.append(variants)
        has_replacements |= len(variants) > 2

    base = analyze(dict(data, actions=[]))
    if not base["consistent"]:
        return {"feasible": False, "reason": base, "solutions": [], "states_examined": 0}

    if exhaustive or has_replacements:
        result = configuration_search(data, choices, max_solutions)
    else:
        result = search_removals(data, costs, max_solutions, decompose)
        for solution in result["solutions"]:
            kept_ids = set(solution["kept"])
            solution["changes"] = []
            solution["timeline"] = dict(data, actions=[
                action for action in effective_actions if action["id"] in kept_ids
            ])

    minimum = result["minimum_cost"]
    result["minimum_cost"] = int(minimum) if minimum.denominator == 1 else float(minimum)
    result["configuration_count"] = math.prod(len(variants) for variants in choices)
    return result


def search_removals(data, costs, max_solutions, decompose):
    actions = data["actions"]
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
            by_id = {a["id"]: c for a, c in zip(actions, costs)}
            parts = [search_removals(group, [by_id[a["id"]] for a in group["actions"]],
                                     max_solutions, decompose=False)
                     for group in groups.values()]
            # Combine only the requested number of optimal alternatives.
            combined = [set()]
            for part in parts:
                combined = list(itertools.islice(
                    (old | set(sol["removed"]) for old in combined for sol in part["solutions"]),
                    max_solutions))
            best = sum((by_id[a] for a in combined[0]), Fraction(0))
            return {"feasible": True,
                    "minimum_cost": best,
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
    return {"feasible": bool(solutions), "minimum_cost": best,
            "solutions": solutions, "states_examined": examined}


if __name__ == "__main__":
    import argparse
    import json
    from pathlib import Path
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--max-solutions", type=int, default=3)
    parser.add_argument("--output", type=Path, help="Write the first optimal timeline as JSON")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = optimize(data, args.max_solutions)
        if args.output and result["feasible"]:
            if args.output.resolve() == args.input.resolve():
                raise ValueError("Choose a different path for the repaired timeline")
            args.output.write_text(json.dumps(result["solutions"][0]["timeline"], indent=2) + "\n",
                                   encoding="utf-8")
    except (OSError, ValueError, KeyError, TypeError, OverflowError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
