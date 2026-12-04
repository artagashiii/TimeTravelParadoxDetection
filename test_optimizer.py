import unittest
from optimizer import optimize


def scenario(actions):
    return {"events": [{"id": "A", "timestamp": 0},
                       {"id": "B", "timestamp": 1},
                       {"id": "C", "timestamp": 2}],
            "dependencies": [["A", "B"]], "actions": actions}


class OptimizerTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(optimize(scenario([]))["minimum_cost"], 0)

    def test_single_paradox(self):
        data = scenario([{"id": "x", "from": "B", "to": "A", "cost": 4}])
        self.assertEqual(optimize(data)["minimum_cost"], 4)

    def test_weighted_choice(self):
        data = scenario([{"id": "x", "from": "B", "to": "C", "cost": 5},
                         {"id": "y", "from": "C", "to": "A", "cost": 2}])
        result = optimize(data)
        self.assertEqual(result["minimum_cost"], 2)
        self.assertEqual(result["solutions"][0]["removed"], ["y"])

    def test_equal_alternatives(self):
        data = scenario([{"id": "x", "from": "B", "to": "C"},
                         {"id": "y", "from": "C", "to": "A"}])
        self.assertEqual(len(optimize(data)["solutions"]), 2)

    def test_immutable_conflict(self):
        data = scenario([])
        data["dependencies"].append(["B", "A"])
        self.assertFalse(optimize(data)["feasible"])

    def test_invalid_cost(self):
        with self.assertRaises(ValueError):
            optimize(scenario([{"id": "x", "from": "B", "to": "A", "cost": -1}]))


if __name__ == "__main__":
    unittest.main()
