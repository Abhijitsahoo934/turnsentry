import io
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from turnsentry import main, read
from afe_dashboard import dashboard
from examples.support import audit


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.run_data = read("reports/comparison.json")

    def test_snapshot(self):
        self.assertEqual(dashboard(self.run_data), Path("reports/dashboard.html").read_text(encoding="utf-8"))

    def test_unsafe_label(self):
        self.run_data["cases"][0]["id"] = "</b><script>bad()</script>"
        self.assertNotIn("<script>bad", dashboard(self.run_data))

    def test_unknown_price(self):
        self.run_data["cases"][0]["usd"] = None
        self.assertIn("Unknown", dashboard(self.run_data))

    def test_empty_reference(self):
        html = dashboard(read("reports/baseline.json"))
        self.assertIn("No baseline",html)
        self.assertIn("6 / 6",html)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as root, redirect_stdout(io.StringIO()):
            path = Path(root)/"check.html"
            args = ["batch","examples/candidate.json","--dashboard",str(path)]
            self.assertEqual(main(args),1)
            self.assertIn("5 / 6",path.read_text(encoding="utf-8"))
            with redirect_stderr(io.StringIO()):
                self.assertEqual(main(args),2)

    def test_colliding_paths(self):
        with tempfile.TemporaryDirectory() as root, redirect_stderr(io.StringIO()):
            path = str(Path(root)/"test.db")
            self.assertEqual(main(["batch","examples/baseline.json","--db",path,"--dashboard",path]),2)
            self.assertFalse(Path(path).exists())

    def test_support(self):
        rows = [dict(ticket=t,operation=a,status="completed") for t,a in
                [("A","handoff"),("B","send_reply"),("A","send_reply")]]
        self.assertEqual([x["row"] for x in audit(rows)], [3])

    def test_private_dialogue(self):
        self.assertNotIn("Reserve a table",dashboard(self.run_data))
