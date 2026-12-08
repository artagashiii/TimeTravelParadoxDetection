"""Run reproducible benchmarks: python benchmark.py."""
from functools import partial
import json
from tracemalloc import get_traced_memory, start as start_tracing, stop as stop_tracing
from time import perf_counter
from statistics import median
from timeline import analyze, diagnose
from optimizer import optimize


def measure(fn, data, repeats=5):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        result = fn(data)
        times.append(perf_counter() - start)
    start_tracing()
    try:
        measured_result = fn(data)
        _, peak = get_traced_memory()
    finally:
        stop_tracing()
    assert measured_result == result
    return result, {"median_ms": round(median(times) * 1000, 4),
                    "peak_python_bytes": peak}


def repair_row(label, solver, data, counts):
    result, metrics = measure(solver, data)
    if not result["feasible"]:
        raise RuntimeError("Benchmark expected a feasible repair")
    for solution in result["solutions"]:
        if not analyze(solution["timeline"])["consistent"]:
            raise RuntimeError("Benchmark produced an inconsistent repair")
    candidates = result["states_examined"]
    configurations = result["configuration_count"]
    return {"algorithm": label, "actions": len(data["actions"]), **counts,
            **metrics, "minimum_cost": result["minimum_cost"], "states_examined": candidates,
            "solutions_returned": len(result["solutions"]), "configuration_count": configurations,
            "pruning_percent": round(100 * (configurations - candidates) / configurations, 4)}


def chain(n):
    return {"events": [{"id": str(i), "timestamp": i} for i in range(n)],
            "dependencies": [[str(i), str(i+1)] for i in range(n-1)],
            "actions": []}


def repair_case(k):
    data = chain(k+2)
    data["actions"] = [{"id": str(i), "from": str(i+1), "to": str(i),
                        "cost": 1} for i in range(k)]
    return data


def branching_case(k):
    # Each independent 2-cycle has two optional edges, either removable.
    data = chain(2*k)
    data["dependencies"] = []
    data["actions"] = []
    for i in range(k):
        a,b = str(2*i),str(2*i+1)
        data["actions"].extend([
            {"id": f"f{i}", "from": a, "to": b, "cost": 1},
            {"id": f"r{i}", "from": b, "to": a, "cost": 1}])
    return data


if __name__ == "__main__":
    rows = []
    for n in (100, 1000, 10000, 50000):
        data = chain(n)
        result, metrics = measure(analyze, data)
        if not result["consistent"]:
            raise RuntimeError("Benchmark expected a valid chain")
        rows.append({"algorithm": "DFS validation", "workload": "chain", "events_analyzed": n,
                     "paradoxes_detected": 0, **metrics})

    for workload, cases in (("forced removal", [repair_case(k) for k in (2, 4, 8, 12, 16)]),
                            ("independent cycles", [branching_case(k) for k in (2, 4, 6, 8)])):
        for data in cases:
            diagnosis = diagnose(data)
            counts = {"workload": workload, "events_analyzed": diagnosis["events_analyzed"],
                      "paradoxes_detected": diagnosis["paradoxes_detected"]}
            optimized = repair_row("A* with decomposition", optimize, data, counts)
            rows.append(optimized)
            if len(data["actions"]) <= 12:
                baseline = repair_row("exhaustive enumeration", partial(optimize, exhaustive=True),
                                      data, counts)
                if baseline["minimum_cost"] != optimized["minimum_cost"]:
                    raise RuntimeError("Benchmark solvers disagreed on the minimum cost")
                rows.append(baseline)
    print(json.dumps(rows, indent=2))
