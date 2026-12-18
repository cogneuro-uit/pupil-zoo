"""Exercise the file-based collection without private data, credentials or Quarto."""

import json
from pathlib import Path
import shutil
import tempfile
import unittest
from zipfile import ZipFile

from PIL import Image
import yaml

from export import ROOT, compile_collection


class TestSources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.out = self.root / "output"
        self.collection = self.root / "collection"
        shutil.copytree(ROOT / "collection/animals", self.collection / "animals")

    def specimen(self, sid, *, private=False, figure=False, trace=False, animal="blink"):
        base = self.root / "data/private" if private else self.collection
        folder = base / "specimens" / sid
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

    def test_public_build_excludes_local_files(self):
        self.specimen("PZ1111", private=True, trace=True)
        self.specimen("PZ2222", trace=True, figure=True)
        result = compile_collection(self.root, self.out, public=True)
        self.assertEqual([s["id"] for s in result["specimens"]], ["PZ2222"])
        item = result["specimens"][0]
        self.assertEqual(item["kind"], "trace")
        self.assertEqual(item["eyes"], ["left"])
        self.assertEqual(item["views"][0]["software"], "Lab viewer")
        self.assertTrue(item["missing"])
        with ZipFile(self.out / "pupil-zoo.zip") as z:
            self.assertEqual(set(z.namelist()), {"catalog.json", "PZ2222.csv", "PZ2222-view-1.png"})

    def test_image_only_mystery(self):
        self.specimen("PZ1111", figure=True, animal=None)
        item = compile_collection(self.root, self.out)["specimens"][0]
        self.assertIsNone(item["signature"])
        self.assertEqual(item["kind"], "image")
        self.assertNotIn("file", item)
        self.assertFalse((self.out / "PZ1111.js").exists())

    def test_reject_unknown_animal(self):
        self.specimen("PZ1111", trace=True, animal="unknown")
        with self.assertRaisesRegex(ValueError, "Unknown animal"):
            compile_collection(self.root, self.out)

    def test_reject_empty_specimen(self):
        self.specimen("PZ1111")
        with self.assertRaisesRegex(ValueError, "recording, CSV or image"):
            compile_collection(self.root, self.out)

    def test_reject_duplicate_id(self):
        self.specimen("PZ1111", trace=True)
        self.specimen("PZ1111", figure=True, private=True)
        with self.assertRaisesRegex(ValueError, "Duplicate ID"):
            compile_collection(self.root, self.out)

    def test_checked_in_catalog(self):
        compile_collection(ROOT, self.out, public=True)
        catalog = json.loads((self.out / "catalog.json").read_text())
        self.assertEqual(catalog["schema_version"], 1)
        self.assertEqual(catalog["animals"]["blink"]["title"], "Blink")
        self.assertEqual(catalog["animals"]["slow-blink"]["title"], "Slow blink")
        for dataset in catalog["datasets"].values():
            self.assertEqual(dataset["access"], "public")
