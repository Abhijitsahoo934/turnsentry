import unittest
from agentflow_eval import evaluate, read, unique

rules = read("examples/rules.json")


def event(action, ref="A", ok=True):
    return dict(action=action, ref=ref, ok=ok)


class Checks(unittest.TestCase):
    def test_retry(self):
        self.assertEqual(evaluate(read("examples/pass.json"), rules), [])

    def test_failures(self):
        self.assertEqual([(x["row"], x["code"]) for x in
                          evaluate(read("examples/fail.json"), rules)],
                         [(3,"duplicate_success"), (5,"missing_prerequisite"),
                          (8,"attempt_limit")])

    def test_failed_approval(self):
        self.assertTrue(evaluate([event("approve", ok=False), event("refund")], rules))

    def test_late_payment(self):
        self.assertTrue(evaluate([event("book"), event("pay")], rules))

    def test_distinct_orders(self):
        self.assertFalse(evaluate([event(a, r) for r in "AB"
                                   for a in ["pay", "book"]], rules))

    def test_approved(self):
        self.assertFalse(evaluate([event("approve"), event("refund")], rules))

    def test_boundary(self):
        self.assertFalse(evaluate([event("lookup")]*2, rules))

    def test_invalid_logs(self):
        for log in [[], {}, [event("unknown")], [event("pay", ok=1)],
                    [event("pay", "")], [None]]:
            with self.assertRaises(ValueError):
                evaluate(log, rules)

    def test_invalid_rules(self):
        for rule in [{"once":1}, {"limit":False}, {"requires":["typo"]}, {"oncee":True}]:
            with self.assertRaises(ValueError):
                evaluate([event("pay")], {"pay":rule})

    def test_duplicate_key(self):
        with self.assertRaises(ValueError):
            unique([("x",1),("x",2)])
