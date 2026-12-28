import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from afe_pilot import PAIRS, RULES, suite
from tools.build_site import build
from turnsentry import evaluate, main, read


class Pilot(unittest.TestCase):
    def test_unique(self):
        self.assertEqual(len({item["id"] for item in suite()["cases"]}),12)

    def test_controls(self):
        for case in suite()["cases"][1::2]:
            self.assertEqual(evaluate(case["events"],RULES),[])

    def test_violations(self):
        for pair,case in zip(PAIRS,suite()["cases"][::2]):
            actual=evaluate(case["events"],RULES)
            self.assertEqual([item["code"] for item in actual],[pair[1]])
            self.assertEqual(actual[0]["row"],len(case["events"]))

    def test_no_shared_state(self):
        suite()["cases"][0]["events"].clear()
        self.assertEqual(len(suite()["cases"][0]["events"]),3)

    def test_site(self):
        self.assertEqual(build(),Path("site/index.html").read_text(encoding="utf-8"))

    def test_offline(self):
        self.assertNotIn("<script src=",build())
        self.assertNotIn("fetch(",build())

    def test_first_run(self):
        with tempfile.TemporaryDirectory() as root,contextlib.redirect_stdout(io.StringIO()):
            folder=Path(root)/"my pilot"
            self.assertEqual(main(["pilot",str(folder)]),0)
            self.assertEqual(read(folder/"pilot.json"),suite())
            self.assertIn("12 / 12",(folder/"results.html").read_text(encoding="utf-8"))

    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as root,contextlib.redirect_stderr(io.StringIO()):
            path=Path(root)/"pilot.json"
            path.write_text("keep")
            self.assertEqual(main(["pilot",root]),2)
            self.assertEqual(path.read_text(),"keep")

    def test_readme_exercise(self):
        log=suite()["cases"][1]["events"]
        log[1]["ok"]=True
        self.assertEqual(evaluate(log,RULES)[0]["code"],"duplicate_success")
