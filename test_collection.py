"""Exercise the file-based collection without a download cache, credentials or Quarto."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from jsonschema import ValidationError
from PIL import Image
import yaml

from export import ROOT, compile_collection
from tools.registry import record, write_record


class TestSources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "output"
        self.collection = self.root / "collection"
        shutil.copytree(ROOT / "collection/animals", self.collection / "animals")

    def specimen(self, sid, *, figure=False, trace=False, animal="blink", source=None, window=None):
        folder = self.collection / "specimens" / sid
        folder.mkdir(parents=True)
        labels = [{"id": animal, "role": "example"}] if animal else []
        fields = dict(id=sid, animals=labels)
        if figure:
            (folder / "views").mkdir()
            Image.new("RGB", (2, 2)).save(folder / "views/test.png")
            fields["views"] = [dict(file="views/test.png", alt="Test figure", caption="Example",
                                   license="Test only", credit="Test", software="Lab viewer")]
        if trace:
            fields.update(measure="Diameter (mm)", license="Test only")
            (folder / "samples.csv").write_text(
                "time_ms,pupil_left,valid_left\n0,3.2,1\n1,,0\n2,3.1,1\n")
        if source:
            fields.pop("license", None)
            fields["source"] = source
        if window:
            fields["window_ms"] = window
        (folder / "index.md").write_text("---\n" + yaml.safe_dump(fields) + "---\n\nObservation\n")
        return folder

    def test_trace_with_featured_figure(self):
        self.specimen("B-222", trace=True, figure=True)
        result = compile_collection(self.root, self.out)
        self.assertEqual([s["id"] for s in result["specimens"]], ["B-222"])
        item = result["specimens"][0]
        self.assertEqual(item["kind"], "trace")
        self.assertEqual(item["eyes"], ["left"])
        self.assertEqual(item["views"][0]["software"], "Lab viewer")
        self.assertTrue(item["missing"])
        with ZipFile(self.out / "pupil-zoo.zip") as z:
            self.assertEqual(set(z.namelist()), {"catalog.json", "B-222.csv", "B-222-view-1.png"})

    def test_image_only_mystery(self):
        self.specimen("B-111", figure=True, animal=None)
        item = compile_collection(self.root, self.out)["specimens"][0]
        self.assertIsNone(item["signature"])
        self.assertEqual(item["kind"], "image")
        self.assertNotIn("file", item)
        self.assertFalse((self.out / "B-111.js").exists())

    def test_reject_unknown_animal(self):
        self.specimen("B-111", trace=True, animal="unknown")
        with self.assertRaisesRegex(ValueError, "Unknown animal"):
            compile_collection(self.root, self.out)

    def test_reject_empty_specimen(self):
        self.specimen("B-111")
        with self.assertRaisesRegex(ValueError, "CSV snippet, or an image"):
            compile_collection(self.root, self.out)

    def test_extra_channels_and_events(self):
        folder = self.specimen("B-111", trace=True)
        (folder / "samples.csv").write_text("time_ms,pupil_left,valid_left,gaze_x_left\n"
                                            "0,3.2,1,512\n1,,0,\n2,3.1,1,530\n")
        index = folder / "index.md"
        index.write_text(index.read_text().replace("id: B-111", """id: B-111
channels:
  gaze_x_left: {label: Gaze x (left), unit: px}"""))
        (folder / "events.csv").write_text("time_ms,label\n1,Stimulus\n")
        item = compile_collection(self.root, self.out)["specimens"][0]
        self.assertEqual(item["channels"]["gaze_x_left"]["unit"], "px")
        self.assertEqual(item["events"], [{"time_ms": 1.0, "label": "Stimulus"}])
        self.assertIn("gaze_x_left", (self.out / "B-111.csv").read_text().splitlines()[0])
        self.assertIn('"channel_gaze_x_left":[512.0,null,530.0]', (self.out / "B-111.js").read_text())

    def test_reject_undeclared_channel(self):
        folder = self.specimen("B-111", trace=True)
        (folder / "samples.csv").write_text("time_ms,pupil_left,valid_left,gaze_x_left\n"
                                            "0,3.2,1,512\n1,3.1,1,530\n")
        with self.assertRaisesRegex(ValueError, "invalid sample columns"):
            compile_collection(self.root, self.out)

    def test_reject_event_outside_samples(self):
        folder = self.specimen("B-111", trace=True)
        (folder / "events.csv").write_text("time_ms,label\n9,Late\n")
        with self.assertRaisesRegex(ValueError, "events.csv"):
            compile_collection(self.root, self.out)

    def test_reject_duplicate_id(self):
        self.specimen("B-111", trace=True)
        other = self.specimen("B-333", figure=True) / "index.md"
        other.write_text(other.read_text().replace("id: B-333", "id: B-333\naliases: [B-111]"))
        with self.assertRaisesRegex(ValueError, "Duplicate ID"):
            compile_collection(self.root, self.out)

    def test_standalone_window(self):
        # Samples at 0, 1 and 2 ms, so the last one ends at 3 ms.
        for i, (window, expected) in enumerate([
                (None, (0.0, 2.0, 0)), ([0.5, 1.0], (0.5, 1.0, 2.0)), ([1.5, 3.0], (1.5, 3.0, 1.5)),
                ([0.0, 3.0], (0.0, 3.0, 0.0))]):
            with self.subTest(window=window):
                folder = self.specimen("B-111", trace=True, window=window)
                item = compile_collection(self.root, self.out / str(i))["specimens"][0]
                self.assertEqual((item["start"], item["end"], item["pad"]), expected)
                self.assertEqual((item["samples"], item["duration_ms"]), (3, 3.0))
                shutil.rmtree(folder)

    def test_duration_with_uneven_samples(self):
        folder = self.specimen("B-111", trace=True)
        (folder / "samples.csv").write_text("time_ms,pupil_left,valid_left\n10,3,1\n14,3,1\n18,3,1\n40,3,1\n")
        item = compile_collection(self.root, self.out)["specimens"][0]
        self.assertEqual(item["duration_ms"], 34.0)

    def test_reject_standalone_window_outside_samples(self):
        for i, window in enumerate([[-0.5, 1.0], [1.0, 3.5], [1.0, 1.0], [2.0, 1.0]]):
            with self.subTest(window=window):
                folder = self.specimen("B-111", trace=True, window=window)
                with self.assertRaisesRegex(ValueError, "outside source bounds"):
                    compile_collection(self.root, self.out / str(i))
                shutil.rmtree(folder)

    def test_reject_window_beside_source(self):
        self.specimen("B-111", trace=True, source=self.external(), window=[1.0, 2.0])
        with self.assertRaises(ValidationError):
            compile_collection(self.root, self.out)

    def test_reject_window_without_samples(self):
        self.specimen("B-111", figure=True, window=[1.0, 2.0])
        with self.assertRaisesRegex(ValueError, "CSV snippet, or an image"):
            compile_collection(self.root, self.out)

    def external(self, **changes):
        source = dict(external=dict(url="https://doi.org/10.1/x", download="https://example.org/rec.h5",
                                    file="rec.h5", bytes=10, sha256="0" * 64, format="zoo-hdf5",
                                    license="CC-BY-4.0"),
                      window_ms=[1.0, 2.0], context_ms=1.0)
        source.update(changes)
        return source

    def test_external_recording(self):
        self.specimen("B-111", trace=True, source=self.external())
        item = compile_collection(self.root, self.out)["specimens"][0]
        self.assertEqual((item["start"], item["end"], item["pad"]), (1.0, 2.0, 1.0))
        self.assertEqual(item["duration_ms"], 3.0)
        self.assertEqual((item["recording"], item["license"]), (None, "CC-BY-4.0"))
        self.assertEqual(item["source"]["external"]["file"], "rec.h5")

    def test_reject_recording_and_external(self):
        self.specimen("B-111", trace=True, source=self.external(recording="eyelink_02"))
        with self.assertRaises(ValidationError):
            compile_collection(self.root, self.out)

    def test_reject_external_without_license_or_window(self):
        source = self.external()
        del source["external"]["license"]
        self.specimen("B-111", trace=True, source=source)
        self.specimen("B-222", trace=True, source={k: v for k, v in self.external().items() if k != "window_ms"})
        for sid in ("B-111", "B-222"):
            with self.subTest(sid), self.assertRaises(ValidationError):
                compile_collection(self.root, self.out / sid)
            shutil.rmtree(self.collection / "specimens" / sid)

    def test_reject_external_outside_window(self):
        self.specimen("B-111", trace=True, source=self.external(window_ms=[1.5, 2.0], context_ms=0.0))
        with self.assertRaisesRegex(ValueError, "outside source bounds"):
            compile_collection(self.root, self.out)

    def test_reject_format_without_reader(self):
        shutil.copytree(ROOT / "collection/recordings", self.collection / "recordings")
        path = self.collection / "recordings/eyelink_02.yaml"
        path.write_text(path.read_text().replace("format: zoo-hdf5", "format: edf"))
        with self.assertRaisesRegex(ValueError, "Unknown format"):
            compile_collection(self.root, self.out)

    def test_checked_in_catalog(self):
        compile_collection(ROOT, self.out)
        catalog = json.loads((self.out / "catalog.json").read_text())
        self.assertEqual(catalog["schema_version"], 4)
        self.assertEqual(catalog["animals"]["blink"]["title"], "Blink")
        self.assertEqual(catalog["animals"]["slow-blink"]["title"], "Slow blink")
        self.assertEqual(catalog["animals"]["eye-ratio-drift"]["prefix"], "ERD")
        self.assertNotIn("drift", catalog["animals"])
        self.assertFalse(list(self.out.glob("*.h5")))
        for r in catalog["recordings"].values():
            self.assertTrue(r["license"] and r["authors"] and r["download"].startswith("https://"))


class TestResources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "output"
        self.collection = self.root / "collection"
        shutil.copytree(ROOT / "collection/animals", self.collection / "animals")
        self.notebook = self.declare("comb", "comb-masking", file="resources/masking.ipynb")

    def declare(self, animal, key, **target):
        index = self.collection / "animals" / animal / "index.md"
        fields, body = record(index)
        fields.setdefault("resources", {})[key] = dict(
            title="Masking", description="Masks the teeth.", kind="notebook", language="Python", **target)
        write_record(index, fields, body.strip())
        if "file" in target:
            path = index.parent / target["file"]
            path.parent.mkdir(exist_ok=True)
            path.write_text("{}")
            return path

    def test_links(self):
        resource = compile_collection(self.root, self.out)["animals"]["comb"]["resources"]["comb-masking"]
        source = "blob/main/collection/animals/comb/resources/masking.ipynb"
        self.assertEqual(resource["url"], "https://github.com/cogneuro-uit/pupil-zoo/" + source)
        self.assertEqual(resource["viewer"], "https://nbviewer.org/github/cogneuro-uit/pupil-zoo/" + source)
        self.assertTrue(resource["raw"].endswith("raw/main/collection/animals/comb/resources/masking.ipynb"))

    def test_external_url(self):
        self.declare("blink", "blink-paper", url="https://example.org/paper")
        resource = compile_collection(self.root, self.out)["animals"]["blink"]["resources"]["blink-paper"]
        self.assertEqual(resource["url"], "https://example.org/paper")
        self.assertNotIn("raw", resource)

    def test_file_must_be_declared(self):
        (self.notebook.parent / "extra.m").write_text("disp(1)")
        with self.assertRaisesRegex(ValueError, "Declare each file"):
            compile_collection(self.root, self.out)

    def test_file_must_exist(self):
        self.notebook.unlink()
        with self.assertRaisesRegex(ValueError, "Missing resource file"):
            compile_collection(self.root, self.out)

    def test_ids_are_unique(self):
        self.declare("blink", "comb-masking", url="https://example.org/paper")
        with self.assertRaisesRegex(ValueError, "Duplicate resource"):
            compile_collection(self.root, self.out)
