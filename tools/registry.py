"""Shared, declarative source registry for the web build and downloader."""
import hashlib
from pathlib import Path
import re
from urllib.parse import urlsplit

import yaml

ROOT = Path(__file__).resolve().parents[1]


def metadata(path):
    with path.open("rb") as stream:
        sha256 = hashlib.file_digest(stream, "sha256").hexdigest()
    return dict(file=path.name, bytes=path.stat().st_size, sha256=sha256)


def record(path):
    text = path.read_text().strip()
    if not text.startswith("---\n"):
        raise ValueError(f"Missing front matter in {path}")
    header, body = (text[4:] + "\n").split("\n---\n", 1)
    fields = yaml.safe_load(header)
    expected = path.parent.name if path.name == "index.md" else path.stem
    if fields["id"] != expected or not re.fullmatch("[A-Za-z0-9_-]+", expected):
        raise ValueError(f"Invalid or inconsistent ID in {path}")
    return fields, body.strip()


def write_record(path, fields, body=""):
    """Write front matter and body in the form record() reads."""
    path.parent.mkdir(parents=True, exist_ok=True)
    header = yaml.safe_dump(fields, sort_keys=False, allow_unicode=True, width=90)
    path.write_text(f"---\n{header}---\n" + (f"\n{body}\n" if body else ""))


def entries(base, pattern):
    for path in sorted(base.glob(pattern)):
        fields, body = record(path)
        yield path, fields, body


def https_url(url):
    parts = urlsplit(url)
    if parts.scheme != "https" or not parts.hostname or parts.username is not None:
        raise ValueError("Use a public HTTPS URL without credentials")
    return url


def manifest(path):
    data = yaml.safe_load(path.read_text())
    if data["provider"] not in ("figshare", "https") or not data.get("version"):
        raise ValueError(f"Expected versioned Figshare or HTTPS source in {path}")
    for name, file in data["files"].items():
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]*", name):
            raise ValueError(f"Invalid filename in {path}")
        if not re.fullmatch("[a-f0-9]{64}", file["sha256"]) or file["bytes"] <= 0:
            raise ValueError(f"Invalid size or SHA-256 for {name}")
        if data["provider"] == "figshare":
            if not all(isinstance(v, int) and v > 0 for v in (data["article"], file["file_id"])):
                raise ValueError(f"Invalid Figshare IDs for {name}")
            file["url"] = f"https://ndownloader.figshare.com/files/{file['file_id']}"
        file["url"] = https_url(file["url"])
        file["file"] = name
    return data


def datasets(collection):
    for path, ds, description in entries(collection, "datasets/*/index.md"):
        if ds["access"] != "public" or ds["ownership"] not in ("zoo", "third-party") or not ds["license"]:
            raise ValueError(f"Expected a public dataset with credit and reuse terms in {path}")
        https_url(ds["url"])
        ds.update(description=description, source=manifest(path.parent / "manifest.yaml"))
        yield path.parent, ds
