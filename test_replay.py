import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from afe_demo import RULES, simulate
from afe_report import render
from agentflow_eval import evaluate, main, read


class Replay(unittest.TestCase):
    def test_fixture_matches_simulator(self):
        self.assertEqual(read("examples/demo.json"), simulate("all"))
        self.assertEqual(read("examples/demo-rules.json"), RULES)

    def test_report_snapshot(self):
        events = simulate("all")
        self.assertEqual(render(events, evaluate(events, RULES)),
                         Path("reports/demo.html").read_text(encoding="utf-8"))

    def test_clean(self):
        for name in ("booking", "approved"):
            self.assertEqual(evaluate(simulate(name), RULES), [])

    def test_full_run(self):
        self.assertEqual([i["row"] for i in evaluate(simulate("all"), RULES)],
                         [6, 10, 12, 15])

    def test_cross_reference(self):
        events = simulate("retries")
        events[-1]["ref"] = "another"
        self.assertEqual(evaluate(events, RULES), [])

    def test_handoff_failed(self):
        events = simulate("handoff")
        events[0]["ok"] = False
        self.assertEqual(evaluate(events, RULES), [])

    def test_handoff_blocks(self):
        self.assertEqual(evaluate(simulate("handoff"), RULES)[0]["previous"], "handoff")

    def test_invalid_config(self):
        for policy in [{"per_ref_limit": True}, {"blocked_after": ["typo"]}]:
            with self.assertRaises(ValueError):
                evaluate(simulate("booking"), {"pay":policy, "book":{}})

    def test_dialogue_type(self):
        events = simulate("booking")
        events[0]["agent"] = 42
        with self.assertRaises(ValueError):
            evaluate(events, RULES)

    def test_escape(self):
        events = simulate("booking")
        events[0]["user"] = "<script>alert(1)</script>"
        self.assertIn("&lt;script&gt;alert(1)", render(events, []))
        self.assertNotIn("<script>alert", render(events, []))

    def test_roundtrip(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stdout(io.StringIO()):
            path = str(Path(folder)/"events.json")
            self.assertEqual(main(["simulate","booking","--save",path]), 0)
            with redirect_stdout(io.StringIO()) as out:
                self.assertEqual(main(["replay",path,"--rules","examples/demo-rules.json","--json"]),0)
                self.assertEqual(json.loads(out.getvalue())["events"], simulate("booking"))

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder, redirect_stderr(io.StringIO()):
            path = Path(folder)/"test.html"
            path.write_text("original")
            self.assertEqual(main(["simulate","booking","--html",str(path)]), 2)
            self.assertEqual(path.read_text(), "original")

    def test_json_failure(self):
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main(["simulate","refund","--json"]), 1)
            self.assertEqual(json.loads(out.getvalue())["issues"][0]["required"], "approve")
