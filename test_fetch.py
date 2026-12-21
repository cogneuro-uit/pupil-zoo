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
from tools.registry import manifest, record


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
        files = manifest(registry / "datasets/artifact-recordings/manifest.yaml")["files"]
        self.assertEqual(len(targets(registry, "artifact-recordings")), len(files))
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
            return register("zoo", 7, self.root / "collection", self.root / "cache")

    def test_register_and_update(self):
        first = self.run_register(self.item(1, [1]))
        fields, body = record(self.root / "collection/datasets/zoo/index.md")
        self.assertEqual((fields["doi"], fields["authors"], fields["ownership"]),
                         ("10.1/x.7", ["A B"], "zoo"))
        self.assertEqual(body, "One\n\nTwo & three")
        (self.root / "cache/zoo/r1.h5").unlink()
        second = self.run_register(self.item(2, [1, 2]))
        self.assertEqual(second["version"], 2)
        self.assertEqual(second["files"]["r1.h5"], first["files"]["r1.h5"])
        self.assertFalse((self.root / "cache/zoo/r1.h5").exists())
        self.assertEqual(second["files"]["r2.h5"]["sha256"],
                         hashlib.sha256(b"defg").hexdigest())

    def test_reject_corrupt_download(self):
        with self.assertRaisesRegex(ValueError, "mismatch"):
            self.run_register(self.item(1, [1], md5="0" * 32))
        self.assertFalse((self.root / "collection/datasets/zoo/manifest.yaml").exists())
