import unittest
from timeline import analyze
from optimizer import optimize


class ParadoxTests(unittest.TestCase):
    def test_grandfather(self):
        data = {"events": [{"id": e, "timestamp": i} for i, e in
                enumerate(["grandfather", "parent", "traveler", "target"])],
                "dependencies": [["grandfather", "parent"], ["parent", "traveler"]],
                "actions": [{"id": "change", "from": "traveler", "to": "target",
                             "invalidates": ["grandfather"], "cost": 3}]}
        result = analyze(data)
        self.assertEqual(result["kind"], "invalidated_prerequisite")
        self.assertIn("traveler", result["events"])
        self.assertEqual(optimize(data)["minimum_cost"], 3)

    def test_unrelated_invalidation(self):
        data = {"events": [{"id": e, "timestamp": i} for i, e in
                enumerate(["A", "B", "C"])], "dependencies": [],
                "actions": [{"id": "x", "from": "A", "to": "B",
                             "invalidates": ["C"]}]}
        self.assertTrue(analyze(data)["consistent"])

    def test_unknown_prerequisite(self):
        data = {"events": [{"id": "A", "timestamp": 0}], "dependencies": [],
                "actions": [{"id": "x", "from": "A", "to": "A",
                             "requires": ["missing"]}]}
        with self.assertRaises(ValueError):
            analyze(data)


if __name__ == "__main__":
    unittest.main()
