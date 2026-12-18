"""Assemble a zoo release from the verified download cache."""
import csv
import hashlib
from pathlib import Path
import tempfile
import unittest

from tools.registry import ROOT
from tools.release import release

CACHE = ROOT / "data/recordings"


@unittest.skipUnless((CACHE / "artifact-recordings").is_dir(),
                     "Run python tools/fetch.py artifact-recordings first")
class TestRelease(unittest.TestCase):
    def test_artifact_recordings(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "release"
            names = release("artifact-recordings", out, CACHE)
            self.assertEqual(len(names), 10)
            readme = (out / "README.md").read_text()
            self.assertTrue(readme.startswith((ROOT / "docs/recordings.md").read_text().rstrip()))
            self.assertEqual(readme.count("| eyelink_"), 7)
            with (out / "windows.csv").open() as stream:
                rows = list(csv.DictReader(stream))
            self.assertEqual(len(rows), 27)
            self.assertEqual({r["comparison_for"] for r in rows if r["comparison_for"]},
                             {"Slow blink"})
            for line in (out / "SHA256SUMS").read_text().splitlines():
                digest, name = line.split("  ")
                self.assertEqual(hashlib.sha256((out / name).read_bytes()).hexdigest(), digest)

    def test_refuse_existing_folder(self):
        with tempfile.TemporaryDirectory() as tmp, self.assertRaises(FileExistsError):
            release("artifact-recordings", Path(tmp), CACHE)


if __name__ == "__main__":
    unittest.main()
