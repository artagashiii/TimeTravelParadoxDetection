import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from timeline import analyze, diagnose
from optimizer import optimize
from visualize import diagram


class IntegrationTests(unittest.TestCase):
    def test_overlapping_cycles(self):
        data = {"events": [{"id": x, "timestamp": i} for i,x in enumerate("ABCD")],
                "dependencies": [["B","C"],["B","D"]],
                "actions": [{"id":"shared","from":"A","to":"B","cost":3},
                            {"id":"left","from":"C","to":"A","cost":2},
                            {"id":"right","from":"D","to":"A","cost":2}]}
        result = optimize(data)
        self.assertEqual(result["minimum_cost"], 3)
        self.assertEqual(result["solutions"][0]["removed"], ["shared"])
        self.assertIn("style=dotted", diagram(data, ["shared"]))

    def test_invalidation_provenance(self):
        data = {"events": [{"id": x, "timestamp": i} for i,x in enumerate("ABCDE")],
                "dependencies": [["A","B"]],
                "actions": [{"id":"victim","from":"B","to":"C","cost":5},
                            {"id":"cause","from":"D","to":"E","cost":2,"invalidates":["A"]}]}
        self.assertEqual(analyze(data)["causing_actions"], ["cause"])
        self.assertEqual(optimize(data)["minimum_cost"], 2)

    def test_invalid_timestamp(self):
        for value in ("1900", float("nan"), float("inf"), True):
            with self.subTest(value=value), self.assertRaises(ValueError):
                analyze({"events":[{"id":"A","timestamp":value}],
                         "dependencies":[],"actions":[]})

    def test_alternative_timelines_and_export(self):
        root = Path(__file__).parent
        example = root / "examples" / "repair_options.json"
        data = json.loads(example.read_text(encoding="utf-8"))
        result = optimize(data)
        self.assertEqual(result["minimum_cost"], 1)
        self.assertEqual({solution["changes"][0]["kind"] for solution in result["solutions"]},
                         {"change", "delay"})
        for solution in result["solutions"]:
            self.assertTrue(analyze(solution["timeline"])["consistent"])
        with TemporaryDirectory() as directory:
            output = Path(directory) / "repaired.json"
            subprocess.run([sys.executable, str(root / "optimizer.py"), str(example),
                            "--output", str(output)], capture_output=True, check=True)
            self.assertEqual(json.loads(output.read_text(encoding="utf-8")),
                             result["solutions"][0]["timeline"])

    def test_delay_must_depart_later(self):
        root = Path(__file__).parent
        data = json.loads((root / "examples" / "repair_options.json").read_text(encoding="utf-8"))
        data["actions"][0]["repair_options"][1]["from"] = "C"
        with self.assertRaisesRegex(ValueError, "later departure"):
            optimize(data)

    def test_diagnostics_and_baseline(self):
        from benchmark import branching_case
        data = branching_case(3)
        report = diagnose(data)
        self.assertEqual(report["events_analyzed"], 6)
        self.assertEqual(report["paradoxes_detected"], 3)
        self.assertTrue(all(item["kind"] == "travel_cycle" for item in report["paradoxes"]))
        optimized = optimize(data)
        baseline = optimize(data, exhaustive=True)
        self.assertEqual(baseline["states_examined"], 64)
        self.assertEqual(optimized["minimum_cost"], baseline["minimum_cost"])
        self.assertLess(optimized["states_examined"], baseline["states_examined"])

    def test_randomized_oracle(self):
        import random
        from itertools import combinations
        rng = random.Random(42)
        for case in range(100):
            names = list("ABCDE")
            data = {"events": [{"id": x, "timestamp": i} for i,x in enumerate(names)],
                    "dependencies": [[x,y] for i,x in enumerate(names)
                                     for y in names[i+1:] if rng.random()<0.25],
                    "actions": []}
            for i in range(6):
                data["actions"].append({"id": str(i), "from": rng.choice(names),
                    "to": rng.choice(names), "cost": rng.randint(1,5),
                    "invalidates": [rng.choice(names)] if rng.random()<0.2 else []})
            valid = []
            for k in range(7):
                for removed in combinations(range(6),k):
                    kept = [a for i,a in enumerate(data["actions"]) if i not in removed]
                    if analyze(dict(data,actions=kept))["consistent"]:
                        valid.append(sum(data["actions"][i]["cost"] for i in removed))
            result = optimize(data)
            self.assertEqual(result["minimum_cost"], min(valid), case)

    def test_exact_decimal_tie(self):
        data = {"events": [{"id": x, "timestamp": i} for i,x in enumerate("ABCD")],
                "dependencies": [["B","C"],["B","D"]],
                "actions": [{"id":"shared","from":"A","to":"B","cost":0.3},
                            {"id":"left","from":"C","to":"A","cost":0.1},
                            {"id":"right","from":"D","to":"A","cost":0.2}]}
        result = optimize(data)
        self.assertEqual(result["minimum_cost"], 0.3)
        self.assertEqual(len(result["solutions"]), 2)
