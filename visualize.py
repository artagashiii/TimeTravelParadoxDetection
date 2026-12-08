"""Generate Graphviz DOT diagrams without third-party Python dependencies."""
import argparse
import json
from pathlib import Path
from timeline import analyze
from optimizer import optimize


def diagram(data, removed=(), witness=()):
    removed = set(removed)
    edges = set(zip(witness, witness[1:]))
    quote = json.dumps
    lines = ["digraph Timeline {", "  rankdir=LR;", "  node [shape=box];"]
    for event in data["events"]:
        label = event["id"] + " (" + str(event["timestamp"]) + ")"
        lines.append(f"  {quote(event['id'])} [label={quote(label)}];")
    for u, v in data["dependencies"]:
        color = "red" if (u, v) in edges else "gray"
        lines.append(f"  {quote(u)} -> {quote(v)} [color={color}];")
    for action in data["actions"]:
        u, v = action["from"], action["to"]
        disabled = action["id"] in removed
        color = "gray" if disabled else ("red" if (u, v) in edges else "blue")
        label = action["id"] + (" (removed)" if disabled else "")
        style = "dotted" if disabled else "dashed"
        lines.append(f"  {quote(u)} -> {quote(v)} [color={color},style={style},label={quote(label)}];")
    lines.append("}")
    return "\n".join(lines) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path("timeline.dot"))
    parser.add_argument("--repair", action="store_true")
    args = parser.parse_args()
    data = json.loads(args.input.read_text(encoding="utf-8"))
    result = analyze(data)
    removed = []
    witness = result.get("cycle", [])
    if args.repair:
        repair = optimize(data)
        if not repair["feasible"]:
            parser.error("No feasible repair")
        solution = repair["solutions"][0]
        removed = solution["removed"]
        effective = {action["id"]: action for action in solution["timeline"]["actions"]}
        data = dict(data, actions=[effective.get(action["id"], action) for action in data["actions"]])
        witness = []
    args.output.write_text(diagram(data, removed, witness), encoding="utf-8")


if __name__ == "__main__":
    main()
