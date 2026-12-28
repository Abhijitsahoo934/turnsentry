from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile
from tools.release import export, metadata, safe, wheel, VERSION


class Release(unittest.TestCase):
    def test_export(self):
        with TemporaryDirectory() as root:
            dest = Path(root)/"site"
            export(dest)
            self.assertEqual(list(dest.iterdir()),[dest/"index.html"])
            self.assertIn(VERSION,(dest/"index.html").read_text(encoding="utf-8"))

    def test_no_overwrite(self):
        with TemporaryDirectory() as root:
            self.assertRaises(FileExistsError, export, Path(root))

    def test_paths(self):
        for name in ("../test", "/root", "a/../b", "a\\b", "C:/tmp", "a//b"):
            self.assertRaises(ValueError,safe,name)

    def test_bad_metadata(self):
        self.assertRaises(ValueError,metadata,b"Name: other\nVersion: 1\n")

    def test_extra_file(self):
        with TemporaryDirectory() as root:
            p=Path(root)/"bad.whl"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("client.db","example")
            self.assertRaises(ValueError,wheel,p)

    def test_template(self):
        self.assertEqual(len(Path("docs/feedback-template.csv").read_text().splitlines()),1)
