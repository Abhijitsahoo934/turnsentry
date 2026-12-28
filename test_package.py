from pathlib import Path
import subprocess
import sys
import unittest

from tools.release import VERSION
from turnsentry import evaluate


class Packaging(unittest.TestCase):
    def test_cli_version(self):
        out = subprocess.check_output([sys.executable, "-m", "turnsentry", "--version"], text=True)
        self.assertEqual(out.strip(), "TurnSentry " + VERSION)

    def test_description(self):
        content = Path("PACKAGE.md").read_text(encoding="utf-8")
        self.assertIn("https://abhijitsahoo934.github.io/turnsentry/", content)
        self.assertNotIn("](/", content)

    def test_example(self):
        rules = {"approve": {}, "refund": {"requires": ["approve"], "once": True}}
        events = [{"action": "refund", "ref": "order-7", "ok": True}]
        self.assertEqual(evaluate(events, rules)[0]["code"], "missing_prerequisite")
