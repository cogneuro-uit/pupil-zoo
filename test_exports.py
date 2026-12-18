"""Integration checks on a finished, local Pupil Zoo build."""

import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

import h5py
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
        if "artifact-recordings" not in self.catalog["datasets"]:
            self.skipTest("Private seed data unavailable")
        seed = [s for s in self.specimens if s.get("source", {}).get("recording","").startswith("artifact-recordings/")]
        self.assertEqual(len({s["recording"] for s in seed}), 7)
        self.assertEqual(len({s["id"] for s in seed}), 27)
        self.assertEqual({s["id"] for s in seed if s["control"]},
                         {"PZ0901", "PZ0904", "PZ0905"})
        for s in seed:
            if s["control"]:
                self.assertEqual(s["signature"], "blink")
                self.assertIn({"id":"slow-blink","role":"comparison"}, s["animals"])

    def test_bundle(self):
        with ZipFile(DATA / "pupil-zoo.zip") as bundle:
            self.assertEqual(json.loads(bundle.read("catalog.json")), self.catalog)
            files = list(self.recordings.values())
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
        for key, recording in self.recordings.items():
            with h5py.File(DATA / recording["file"]) as file:
                self.assertEqual(set(file), {"samples"})
                samples = file["samples"]
                self.assertIn("time_ms", samples)
                time = samples["time_ms"][:]
                self.assertTrue((np.diff(time) > 0).all())
                self.assertEqual(len(time), recording["samples"])
                for s in self.specimens:
                    if s["recording"] != key:
                        continue
                    with self.subTest(specimen=s["id"]):
                        first, last = np.searchsorted(time, [s["start"] - s["pad"],
                                                             s["end"] + s["pad"]])
                        csv = np.genfromtxt(DATA / s["file"], names=True, delimiter=",")
                        self.assertEqual(len(csv), s["samples"])
                        for name in samples:
                            np.testing.assert_array_equal(samples[name][first:last], csv[name])
                        script = (DATA / (s["id"] + ".js")).read_text()
                        plot = json.loads(script.split(" = ", 1)[1].strip().rstrip(";"))
                        np.testing.assert_array_equal(plot["time"], csv["time_ms"])
                        for eye in s["eyes"]:
                            observed = np.asarray(plot[eye], dtype=float)
                            expected = np.where(csv["valid_" + eye], csv["pupil_" + eye], np.nan)
                            np.testing.assert_allclose(observed, expected, atol=1e-6)


if __name__ == "__main__":
    unittest.main()
