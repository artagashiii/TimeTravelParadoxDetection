import unittest
from timeline import analyze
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
