import contextlib
import io
import json
import sqlite3
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

from agentflow_eval import main, read
from afe_usage import adapt, estimate, from_response, money

BASE = "examples/baseline.json"
NEXT = "examples/candidate.json"


class Usage(unittest.TestCase):
    def test_three_responses(self):
        for provider, field, data in [
            ("openai-chat", "usage", dict(prompt_tokens=2, completion_tokens=3, total_tokens=5)),
            ("anthropic", "usage", dict(input_tokens=2, output_tokens=3)),
            ("gemini", "usageMetadata", dict(promptTokenCount=2, candidatesTokenCount=3))]:
            self.assertEqual(adapt(from_response(provider, {field:data})), (2,3))

    def test_nested_batch(self):
        item = dict(provider="anthropic", response={"usage":dict(input_tokens=1, output_tokens=0)})
        self.assertEqual(estimate([item], (money("0.000001"), money("0")))[2], Decimal("1e-12"))

    def test_complex_billing(self):
        for extra in [dict(cache_read_input_tokens=7), dict(total_tokens=9)]:
            with self.assertRaises(ValueError):
                from_response("anthropic", {"usage":dict(input_tokens=1,output_tokens=1,**extra)})

    def test_bad_values(self):
        for value in [True,-1,1.2,"5",None]:
            with self.assertRaises(ValueError):
                adapt(dict(input_tokens=value, output_tokens=1))

    def test_bad_prices(self):
        for price in ["-1","1e9","NaN","inf","1.1234567",True]:
            with self.assertRaises(ValueError):
                money(price)


class Batch(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.db = str(Path(folder.name)/"runs.db")
        self.path = Path(folder.name)/"suite.json"

    def call(self, *cmd, status=0):
        with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(main([*cmd,"--db",self.db,"--json"]),status,err.getvalue())
        return json.loads(out.getvalue()) if status != 2 else None

    def custom(self, spec, *flags, status=0):
        self.path.write_text(json.dumps(spec), encoding="utf-8")
        return self.call("batch",str(self.path),*flags,status=status)

    def test_equal_budget(self):
        self.assertEqual(self.call("batch",BASE,"--max-usd","0.0012")["usd"],"0.0012")

    def test_regression(self):
        self.call("batch",BASE)
        r = self.call("batch",NEXT,"--baseline","1","--max-usd","0.002",status=1)
        self.assertEqual(r["changes"],[dict(id="booking",change="regressed")])
        self.assertEqual(r["gates"],["unexpected_findings","over_budget"])
        self.assertEqual(Decimal(r["delta_usd"]), Decimal("0.001"))

    def test_recovery(self):
        self.call("batch",NEXT,status=1)
        self.assertEqual(self.call("batch",BASE,"--baseline","1")["changes"][0]["change"],"fixed")

    def test_db_privacy(self):
        self.call("batch",BASE)
        with contextlib.closing(sqlite3.connect(self.db)) as db:
            summary = db.execute("select summary from afe_runs").fetchone()[0]
            self.assertNotIn("Payment received",summary)
            self.assertNotIn('"events"',summary)

    def test_history(self):
        self.call("batch",BASE)
        self.call("batch",NEXT,status=1)
        self.assertEqual([r["passed"] for r in self.call("history")],[False,True])

    def test_unknown_cost(self):
        spec = read(BASE)
        spec["cases"][0]["usage"] = None
        self.assertIsNone(self.custom(spec)["usd"])
        self.assertEqual(self.custom(spec,"--max-usd","1",status=1)["gates"],["unknown_cost"])

    def test_baseline_contract(self):
        self.call("batch",BASE)
        spec = read(BASE)
        spec["cases"].pop()
        self.custom(spec,"--baseline","1",status=2)
        self.assertEqual(len(self.call("history")),1)

    def test_duplicate_id(self):
        spec = read(BASE)
        spec["cases"].append(spec["cases"][0])
        self.custom(spec,status=2)

    def test_no_baseline(self):
        self.call("batch",BASE,"--baseline","9",status=2)

    def test_reordered(self):
        self.call("batch",BASE)
        spec = read(BASE)
        spec["cases"].reverse()
        self.assertEqual(self.custom(spec,"--baseline","1")["changes"],[])

    def test_multiplicity(self):
        spec = read(BASE)
        spec["cases"][1]["expect"] *= 2
        self.assertFalse(self.custom(spec,status=1)["passed"])

    def test_empty(self):
        spec = read(BASE)
        spec["cases"] = []
        self.custom(spec,status=2)
