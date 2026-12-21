"""Shared, declarative source registry for the web build and downloader."""
import hashlib
import json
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


def archive_file(file):
    """Check the links of a file in a public archive (archive-file.json)."""
    for key in ("url", "download"):
        if key in file:
            https_url(file[key])
    return file


def recordings(collection):
    """Registered recordings, one YAML file each."""
    for path in sorted((collection / "recordings").glob("*.yaml")):
        r = yaml.safe_load(path.read_text())
        if r.get("id") != path.stem:
            raise ValueError(f"Invalid or inconsistent recording ID in {path}")
        yield path, archive_file(r)


def validator(name):
    """A validator for schemas/<name>.json that resolves references between the schemas."""
    from jsonschema import Draft202012Validator
    from referencing import Registry, Resource

    schemas = {path.name: json.loads(path.read_text()) for path in (ROOT / "schemas").glob("*.json")}
    registry = Registry().with_resources(
        (key, Resource.from_contents(schema)) for key, schema in schemas.items())
    return Draft202012Validator(schemas[f"{name}.json"], registry=registry)
