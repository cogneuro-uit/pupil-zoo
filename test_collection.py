"""Exercise the file-based collection without a download cache, credentials or Quarto."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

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

    def specimen(self, sid, *, figure=False, trace=False, animal="blink"):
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

    def test_overlay_must_be_declared(self):
        folder = self.specimen("B-111", trace=True)
        (folder / "overlays").mkdir()
        (folder / "overlays/smooth.csv").write_text(
            "time_ms,pupil_left\n0,3.2\n1,3.15\n2,3.1\n")
        with self.assertRaisesRegex(ValueError, "declare each"):
            compile_collection(self.root, self.out)
        index = folder / "index.md"
        index.write_text(index.read_text().replace("id: B-111", """id: B-111
overlays:
  smooth: {label: Linear, description: Straight line across the gap.}"""))
        item = compile_collection(self.root, self.out / "second")["specimens"][0]
        self.assertEqual(item["overlays"]["smooth"]["label"], "Linear")
        self.assertEqual(item["overlays"]["smooth"]["file"], "B-111-smooth.csv")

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

    def test_reject_format_without_reader(self):
        shutil.copytree(ROOT / "collection/datasets", self.collection / "datasets")
        path = self.collection / "datasets/artifact-recordings/recordings/eyelink_02.yaml"
        path.write_text(path.read_text().replace("format: zoo-hdf5", "format: edf"))
        with self.assertRaisesRegex(ValueError, "Unknown format"):
            compile_collection(self.root, self.out)

    def test_checked_in_catalog(self):
        compile_collection(ROOT, self.out)
        catalog = json.loads((self.out / "catalog.json").read_text())
        self.assertEqual(catalog["schema_version"], 3)
        self.assertEqual(catalog["animals"]["blink"]["title"], "Blink")
        self.assertEqual(catalog["animals"]["slow-blink"]["title"], "Slow blink")
        self.assertEqual(catalog["animals"]["eye-ratio-drift"]["prefix"], "ERD")
        self.assertNotIn("drift", catalog["animals"])
        self.assertFalse(list(self.out.glob("*.h5")))
        for dataset in catalog["datasets"].values():
            self.assertEqual(dataset["access"], "public")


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

    def test_overlay_link(self):
        folder = self.collection / "specimens" / "C-111"
        write_record(folder / "index.md", {"id": "C-111", "animals": [{"id": "comb", "role": "example"}],
                                           "measure": "Area", "license": "Test only",
                                           "overlays": {"masked": {"label": "Masked", "description": "Masked",
                                                                   "link": "resource:comb-masking"}}})
        (folder / "samples.csv").write_text("time_ms,pupil_left,valid_left\n0,3.2,1\n1,3.1,1\n")
        (folder / "overlays").mkdir()
        (folder / "overlays/masked.csv").write_text("time_ms,pupil_left\n0,3.2\n1,3.1\n")
        item = compile_collection(self.root, self.out)["specimens"][0]
        self.assertIn("/blob/main/", item["overlays"]["masked"]["link"])
        index = folder / "index.md"
        index.write_text(index.read_text().replace("resource:comb-masking", "resource:nothing"))
        shutil.rmtree(self.out)
        with self.assertRaisesRegex(ValueError, "Unknown resource"):
            compile_collection(self.root, self.out)
