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
