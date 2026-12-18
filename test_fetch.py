"""Registry and downloader checks without network access."""
import hashlib
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

from tools.fetch import ROOT, fetch, targets
from tools.registry import manifest


class FetchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "input.h5"
        self.info = dict(bytes=3, sha256=hashlib.sha256(b"abc").hexdigest(),
                         url="https://example.org/input.h5")

    def test_resolve_recording_and_aliases(self):
        registry = ROOT / "collection"
        result = targets(registry, "SB-001")
        self.assertEqual(result, targets(registry, "eyelink_02"))
        self.assertEqual(result, targets(registry, "PZ0201"))
        self.assertEqual(list(result), [("artifact-recordings", "eyelink_02.h5")])
        self.assertEqual(len(targets(registry, "artifact-recordings")), 10)
        with self.assertRaisesRegex(ValueError, "Unknown"):
            targets(registry, "ERD-99999")

    def test_other_archive(self):
        path = self.root / "manifest.yaml"
        data = dict(provider="https", version="2026", files={"input.h5": self.info})
        path.write_text(yaml.safe_dump(data))
        self.assertEqual(manifest(path)["files"]["input.h5"]["url"], self.info["url"])
        data["files"]["../outside"] = self.info
        path.write_text(yaml.safe_dump(data))
        with self.assertRaisesRegex(ValueError, "filename"):
            manifest(path)

    @patch("tools.fetch.urlopen")
    def test_status_and_verified_cache_do_not_use_network(self, open_url):
        self.assertEqual(fetch(self.file, self.info, True), "missing")
        self.file.write_bytes(b"abc")
        self.assertEqual(fetch(self.file, self.info), "verified")
        open_url.assert_not_called()

    @patch("tools.fetch.urlopen")
    def test_corrupt_download_preserves_prior_file(self, open_url):
        self.file.write_bytes(b"old")
        response = BytesIO(b"bad")
        response.geturl = lambda: self.info["url"]
        open_url.return_value = response
        with self.assertRaisesRegex(ValueError, "mismatch"):
            fetch(self.file, self.info)
        self.assertEqual(self.file.read_bytes(), b"old")
        self.assertEqual(list(self.root.iterdir()), [self.file])
