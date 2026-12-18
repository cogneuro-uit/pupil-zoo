"""Integration checks on a finished, local Pupil Zoo build."""

import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

from export import overview, read_recording
from tools.fetch import matches
import numpy as np

DATA = Path(__file__).parent / "_site" / "data"


@unittest.skipUnless((DATA / "catalog.json").exists(), "Local build unavailable")
class TestCollection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = json.loads((DATA / "catalog.json").read_text())
        cls.recordings = cls.catalog["recordings"]
        cls.specimens = cls.catalog["specimens"]

    def test_catalog(self):
        seed = [s for s in self.specimens if s.get("source", {}).get("recording","").startswith("artifact-recordings/")]
        self.assertEqual(len({s["recording"] for s in seed}), 7)
        self.assertEqual(len({s["id"] for s in seed}), 27)
        self.assertEqual({s["id"] for s in seed if s["control"]},
                         {"B-006", "B-007", "B-008"})
        for s in seed:
            if s["control"]:
                self.assertEqual(s["signature"], "blink")
                self.assertIn({"id":"slow-blink","role":"comparison"}, s["animals"])

    def test_bundle(self):
        with ZipFile(DATA / "pupil-zoo.zip") as bundle:
            self.assertEqual(json.loads(bundle.read("catalog.json")), self.catalog)
            self.assertFalse(any(name.endswith(".h5") for name in bundle.namelist()))
            files = []
            for s in self.specimens:
                if s["kind"] == "trace":
                    files.append(s)
                files.extend(s["views"])
                files.extend(s["results"].values())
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
            file = DATA.parents[1] / "data/recordings" / r["dataset"] / r["file"]
            if not file.exists() or file.suffix != ".h5":
                continue
            count += 1
            self.assertTrue(matches(file, r))
            frame = read_recording(file)
            self.assertEqual(len(frame), r["samples"])
            self.assertEqual(overview(frame), read_plot(key))
            for s in self.specimens:
                if s["recording"] != key:
                    continue
                with self.subTest(specimen=s["id"]):
                    first, last = frame.time_ms.searchsorted([s["start"] - s["pad"],
                                                             s["end"] + s["pad"]])
                    csv = np.genfromtxt(DATA / s["file"], names=True, delimiter=",")
                    for name in frame:
                        np.testing.assert_array_equal(frame[name].iloc[first:last], csv[name])
        if not count:
            self.skipTest("Run python tools/fetch.py --all to check the cached recordings")


def read_plot(key):
    script = (DATA / (key + ".js")).read_text()
    return json.loads(script.split(" = ", 1)[1].strip().rstrip(";"))


if __name__ == "__main__":
    unittest.main()
