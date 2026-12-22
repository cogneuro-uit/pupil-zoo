"""Integration checks on a finished, local Pupil Zoo build."""

import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from export import excerpt, overview, read_recording
from tools.fetch import matches
from tools.registry import ROOT, record
import numpy as np

COLLECTION = ROOT / "collection"
DATA = ROOT / "_site" / "data"


@unittest.skipUnless((DATA / "catalog.json").exists(), "Local build unavailable")
class TestCollection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((DATA / "catalog.json").read_text())
        cls.recordings = cls.catalog["recordings"]
        cls.specimens = cls.catalog["specimens"]

    def test_catalog(self):
        # Every specimen and recording of the collection, with its labels and source.
        self.assertEqual(set(self.recordings), {path.stem for path in COLLECTION.glob("recordings/*.yaml")})
        folders = {path.name: record(path / "index.md")[0]
                   for path in COLLECTION.glob("specimens/*") if path.is_dir()}
        self.assertEqual(sorted(s["id"] for s in self.specimens), sorted(folders))
        for s in self.specimens:
            with self.subTest(specimen=s["id"]):
                fields = folders[s["id"]]
                roles = {role: [a["id"] for a in fields["animals"] if a["role"] == role]
                         for role in ("example", "comparison")}
                self.assertEqual(s["animals"], fields["animals"])
                self.assertEqual(s["signature"], roles["example"][0] if roles["example"] else None)
                self.assertEqual(s["control"], bool(roles["comparison"]))
                self.assertEqual(s["recording"], fields.get("source", {}).get("recording"))

    def test_bundle(self):
        with ZipFile(DATA / "pupil-zoo.zip") as bundle:
            self.assertEqual(json.loads(bundle.read("catalog.json")), self.catalog)
            self.assertFalse(any(name.endswith(".h5") for name in bundle.namelist()))
            files = []
            for s in self.specimens:
                if s["kind"] == "trace":
                    files.append(s)
                files.extend(s["views"])
            for item in files:
                with self.subTest(item=item["file"]):
                    content = (DATA / item["file"]).read_bytes()
                    self.assertEqual(len(content), item["bytes"])
                    self.assertEqual(hashlib.sha256(content).hexdigest(), item["sha256"])
                    self.assertEqual(bundle.read(item["file"]), content)

    def test_snippets(self):
        for s in self.specimens:
            if s["kind"] != "trace":
                continue
            with self.subTest(specimen=s["id"]):
                csv = np.genfromtxt(DATA / s["file"], names=True, delimiter=",")
                self.assertEqual(len(csv), s["samples"])
                plot = read_plot(s["id"])
                np.testing.assert_array_equal(plot["time"], csv["time_ms"])
                for eye in s["eyes"]:
                    observed = np.asarray(plot[eye], dtype=float)
                    expected = np.where(csv["valid_" + eye], csv["pupil_" + eye], np.nan)
                    np.testing.assert_allclose(observed, expected, atol=1e-6)

    def test_cached_recordings(self):
        count = 0
        for key, r in self.recordings.items():
            file = DATA.parents[1] / "data/recordings" / key / r["file"]
            if not file.exists():
                continue
            count += 1
            self.assertTrue(matches(file, r))
            frame = read_recording(file, r["format"], r.get("channels", {}))
            self.assertEqual(len(frame), r["samples"])
            self.assertEqual(overview(frame), read_plot(key))
            for s in self.specimens:
                if s["recording"] != key:
                    continue
                with self.subTest(specimen=s["id"]):
                    window = excerpt(frame, s["start"], s["end"], s["pad"])
                    csv = np.genfromtxt(DATA / s["file"], names=True, delimiter=",")
                    for name in frame:
                        np.testing.assert_array_equal(window[name], csv[name])
        if not count:
            self.skipTest("Run python tools/fetch.py --all to check the cached recordings")


def read_plot(key):
    script = (DATA / (key + ".js")).read_text()
    return json.loads(script.split(" = ", 1)[1].strip().rstrip(";"))


if __name__ == "__main__":
    unittest.main()
