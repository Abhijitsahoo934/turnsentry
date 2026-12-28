import unittest
import json
from agentflow_eval import read, label, evaluate
from afe_batch import run, compare, match_inputs
from afe_dashboard import names


class Strict(unittest.TestCase):
    def setUp(self):
        self.spec = read("examples/strict.json")
        self.drift = read("examples/drift.json")
        self.item = self.spec["cases"][0]["expect"][0]

    def check(self, spec):
        return run(spec, evaluate, label)

    def test_correct(self):
        self.assertTrue(all(c["match"] for c in self.check(self.spec)["cases"]))

    def test_wrong_action(self):
        old, new = map(self.check, [self.spec,self.drift])
        self.assertEqual(old["contract"],new["contract"])
        self.assertEqual(compare(old["cases"],new["cases"]),[{"id":"booking","change":"regressed"}])

    def test_legacy(self):
        self.drift["cases"][0]["expect"] = ["duplicate_success"]
        self.assertTrue(self.check(self.drift)["cases"][0]["match"])

    def test_row(self):
        self.item["row"]=4
        self.assertFalse(self.check(self.spec)["cases"][0]["match"])

    def test_invalid(self):
        for patch in ({"row":True},{"row":0},{"action":"missing"},{"code":"x"},{"ref":"secret"}):
            with self.assertRaises(ValueError):
                match_inputs([{**self.item,**patch}],[],self.spec["rules"],label)

    def test_mixed(self):
        with self.assertRaises(ValueError):
            match_inputs([self.item,"duplicate_success"],[],self.spec["rules"],label)

    def test_multiple(self):
        a=dict(row=2,action="book",code="missing_prerequisite",required="refund")
        b=dict(row=2,action="book",code="blocked_after",previous="refund")
        left,right=match_inputs([a,b],[b,a],self.spec["rules"],label)
        self.assertEqual(left,right)
        self.assertIn("requires refund",names(left))

    def test_multiplicity(self):
        self.spec["cases"][0]["expect"].append(self.item)
        self.assertFalse(self.check(self.spec)["cases"][0]["match"])

    def test_escape(self):
        self.assertNotIn("<script>",names([{**self.item,"action":"<script>"}]))

    def test_privacy(self):
        self.spec["cases"][0]["events"][1].update(ref="private-id",user="private-message")
        self.assertNotIn("private-",json.dumps(self.check(self.spec)))
