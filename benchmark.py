"""Run reproducible benchmarks: python benchmark.py."""
import json
from time import perf_counter
from statistics import median
from timeline import analyze
from optimizer import optimize


def measure(fn, data, repeats=5):
    times = []
    for _ in range(repeats):
        start = perf_counter()
        result = fn(data)
        times.append(perf_counter() - start)
    return {"median_ms": round(median(times) * 1000, 4),
            "states_examined": result.get("states_examined")}


def chain(n):
    return {"events": [{"id": str(i), "timestamp": i} for i in range(n)],
            "dependencies": [[str(i), str(i+1)] for i in range(n-1)],
            "actions": []}


def repair_case(k):
    data = chain(k+2)
    data["actions"] = [{"id": str(i), "from": str(i+1), "to": str(i),
                        "cost": 1} for i in range(k)]
    return data


if __name__ == "__main__":
    rows = []
    for n in (100, 1000, 10000, 50000):
        rows.append({"algorithm": "DFS validation", "events": n,
                     **measure(analyze, chain(n))})
    for k in (2, 4, 8, 12, 16):
        rows.append({"algorithm": "exact repair", "actions": k,
                     **measure(optimize, repair_case(k))})
    print(json.dumps(rows, indent=2))
