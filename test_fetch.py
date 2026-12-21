"""Registry and downloader checks without network access."""
import hashlib
import json
from io import BytesIO
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import yaml

from tools.fetch import ROOT, fetch, targets
from tools.register import register
from tools.registry import write_record


class FetchTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.file = self.root / "input.h5"
        self.info = dict(bytes=3, sha256=hashlib.sha256(b"abc").hexdigest(),
                         url="https://example.org/study", download="https://example.org/input.h5")

    def test_resolve_recording_and_aliases(self):
        registry = ROOT / "collection"
        result = targets(registry, "SB-001")
        self.assertEqual(result, targets(registry, "eyelink_02"))
        self.assertEqual(result, targets(registry, "PZ0201"))
        self.assertEqual(list(result), [("eyelink_02", "eyelink_02.h5")])
        self.assertEqual(len(targets(registry, None)), len(list((registry / "recordings").glob("*.yaml"))))
        with self.assertRaisesRegex(ValueError, "Unknown"):
            targets(registry, "ERD-99999")

    def test_resolve_external_recording(self):
        source = dict(external=dict(self.info, file="rec.h5", format="zoo-hdf5", license="CC0"),
                      window_ms=[0, 1])
        write_record(self.root / "collection/specimens/B-111/index.md",
                     dict(id="B-111", animals=[], source=source))
        self.assertEqual(targets(self.root / "collection", "B-111"),
                         {("B-111", "rec.h5"): source["external"]})

    def test_without_direct_download(self):
        del self.info["download"]
        with self.assertRaisesRegex(ValueError, "example.org/study"):
            fetch(self.file, self.info)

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
        response.geturl = lambda: self.info["download"]
        open_url.return_value = response
        with self.assertRaisesRegex(ValueError, "mismatch"):
            fetch(self.file, self.info)
        self.assertEqual(self.file.read_bytes(), b"old")
        self.assertEqual(list(self.root.iterdir()), [self.file])


class RegisterTests(unittest.TestCase):
    """Register a Figshare item, then update it after a new file was published."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.content = {1: b"abc", 2: b"defg"}

    def item(self, version, ids, md5=None):
        files = [dict(id=i, name=f"r{i}.h5", size=len(self.content[i]),
                      computed_md5=md5 or hashlib.md5(self.content[i]).hexdigest(),
                      download_url=f"https://example.org/files/{i}") for i in ids]
        fields = dict(title="Zoo", description="<p>One</p><p>Two &amp; three</p>",
                      licence=dict(name="CC BY 4.0"),
                      authors=[dict(full_name=None, first_name="A", last_name="B")])
        return dict(id=7, is_public=True, version=version, doi="10.1/x.7.v%d" % version,
                    files=files, fields=fields)

    def run_register(self, item):
        def respond(url, timeout):
            body = (json.dumps(item).encode() if "/items/" in url
                    else self.content[int(url.rsplit("/", 1)[1])])
            response = BytesIO(body)
            response.geturl = lambda: url
            return response
        with patch("tools.register.urlopen", respond), patch("tools.fetch.urlopen", respond):
            return register(7, self.root / "collection", self.root / "cache")

    def test_register_and_update(self):
        recordings = self.root / "collection/recordings"
        version, updated = self.run_register(self.item(1, [1]))
        self.assertEqual((version, updated), (1, ["r1"]))
        first = yaml.safe_load((recordings / "r1.yaml").read_text())
        self.assertEqual((first["url"], first["authors"], first["format"]),
                         ("https://doi.org/10.1/x.7", ["A B"], "zoo-hdf5"))
        first["tracker"] = "Curated by hand"
        (recordings / "r1.yaml").write_text(yaml.safe_dump(first, sort_keys=False))
        (self.root / "cache/r1/r1.h5").unlink()
        version, updated = self.run_register(self.item(2, [1, 2]))
        self.assertEqual((version, updated), (2, ["r1", "r2"]))
        self.assertEqual(yaml.safe_load((recordings / "r1.yaml").read_text()), first)
        self.assertFalse((self.root / "cache/r1/r1.h5").exists())
        self.assertEqual(yaml.safe_load((recordings / "r2.yaml").read_text())["sha256"],
                         hashlib.sha256(b"defg").hexdigest())

    def test_reject_corrupt_download(self):
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.run_register(self.item(1, [1], md5="0" * 32))
        self.assertFalse((self.root / "collection/recordings/r1.yaml").exists())
