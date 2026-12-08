"""Validate causal dependencies in a proposed timeline."""

import argparse
import json
import math
from pathlib import Path


def find_cycle(graph):
    """Return a cycle witness using iterative depth-first search."""
    finished = set()
    for root in graph:
        if root in finished:
            continue
        stack = [(root, iter(graph[root]))]
        active = {root: 0}
        while stack:
            event, neighbors = stack[-1]
            neighbor = next(neighbors, None)
            if neighbor is None:
                finished.add(event)
                del active[event]
                stack.pop()
            elif neighbor in active:
                return [node for node, _ in stack[active[neighbor]:]] + [neighbor]
            elif neighbor not in finished:
                active[neighbor] = len(stack)
                stack.append((neighbor, iter(graph[neighbor])))
    return None


def analyze(data, *, first_action=True):
    """Check historical chronology and find the first action that closes a cycle."""
    timestamps = {}
    for event in data["events"]:
        event_id = event["id"]
        if not isinstance(event_id, str) or event_id in timestamps:
            raise ValueError("Event IDs must be unique strings")
        timestamp = event["timestamp"]
        if isinstance(timestamp, bool) or not isinstance(timestamp, (int, float)) or (isinstance(timestamp, float) and not math.isfinite(timestamp)):
            raise ValueError("Timestamps must be finite numbers")
        timestamps[event_id] = timestamp

    graph = {event: [] for event in timestamps}
    for source, destination in data["dependencies"]:
        if source not in graph or destination not in graph:
            raise ValueError(f"Unknown event in dependency {source!r} → {destination!r}")
        graph[source].append(destination)

    actions = data["actions"]
    action_ids = set()
    for action in actions:
        action_id = action["id"]
        if not isinstance(action_id, str) or action_id in action_ids:
            raise ValueError("Action IDs must be unique strings")
        action_ids.add(action_id)
        if action["from"] not in graph or action["to"] not in graph:
            raise ValueError(f"Unknown event in action {action_id!r}")

    for action in actions:
        for field in ("requires", "invalidates"):
            refs = action.get(field, [])
            if not isinstance(refs, list) or any(not isinstance(e, str) or e not in graph for e in refs):
                raise ValueError(f"Invalid {field} in action {action['id']!r}")

    cycle = find_cycle(graph)
    if cycle:
        return {"consistent": False, "kind": "historical_cycle", "cycle": cycle}

    for source, destinations in graph.items():
        for destination in destinations:
            if timestamps[source] > timestamps[destination]:
                return {
                    "consistent": False,
                    "kind": "chronology",
                    "dependency": [source, destination],
                }

    # An action may invalidate events, including its own prerequisites.
    invalidated = set()
    for action in actions:
        invalidated.update(action.get("invalidates", []))
    # Propagate invalidation through historical causal dependencies.
    pending = list(invalidated)
    while pending:
        for child in graph[pending.pop()]:
            if child not in invalidated:
                invalidated.add(child)
                pending.append(child)
    for action in actions:
        required = {action["from"], action["to"], *action.get("requires", [])}
        conflict = sorted(required & invalidated)
        if conflict:
            # Trace backwards from the failed prerequisites to their causes.
            reverse = {event: [] for event in graph}
            for source, children in graph.items():
                for child in children:
                    reverse[child].append(source)
            ancestors = set(conflict)
            work = list(conflict)
            while work:
                for parent in reverse[work.pop()]:
                    if parent not in ancestors:
                        ancestors.add(parent)
                        work.append(parent)
            causes = [a["id"] for a in actions
                      if ancestors.intersection(a.get("invalidates", []))]
            return {"consistent": False, "kind": "invalidated_prerequisite",
                    "action": action["id"], "events": conflict,
                    "causing_actions": causes,
                    "invalidated": sorted(invalidated)}

    # Optimization only needs one witness in the full retained graph.
    if not first_action:
        for action in actions:
            graph[action["from"]].append(action["to"])
        cycle = find_cycle(graph)
        return {"consistent": False, "kind": "travel_cycle", "cycle": cycle} if cycle else {"consistent": True}

    for action in actions:
        source, destination = action["from"], action["to"]
        graph[source].append(destination)
        cycle = find_cycle(graph)
        if cycle:
            return {
                "consistent": False,
                "kind": "travel_cycle",
                "action": action["id"],
                "dependency": [source, destination],
                "cycle": cycle,
            }

    return {"consistent": True}


def diagnose(data):
    """Report successive witnesses by temporarily skipping each reported action."""
    active = data["actions"]
    witnesses = []
    while True:
        result = analyze(dict(data, actions=active))
        if result["consistent"]:
            break
        witnesses.append(result)
        if "action" not in result:
            break
        active = [action for action in active if action["id"] != result["action"]]
    return {"consistent": not witnesses, "events_analyzed": len(data["events"]),
            "paradoxes_detected": len(witnesses), "paradoxes": witnesses}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="Path to a timeline JSON file")
    parser.add_argument("--all", action="store_true", help="Report successive paradox witnesses")
    args = parser.parse_args()
    try:
        data = json.loads(args.input.read_text(encoding="utf-8"))
        result = diagnose(data) if args.all else analyze(data)
    except (OSError, ValueError, KeyError, TypeError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return 0 if result["consistent"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
