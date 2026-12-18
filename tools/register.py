"""Create or update a dataset from the latest public version of a Figshare item.

    python -m tools.register artifact-recordings 35397454

Run it again after publishing new files on the same item. New files are
downloaded into the cache once to record their SHA-256. Pass --third-party
for an item the zoo does not own.
"""
import argparse
import hashlib
import html
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

import yaml

from tools.fetch import download
from tools.registry import ROOT, metadata, record, write_record

API = "https://api.figshare.com/v3/items/"


def md5(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "md5").hexdigest()


def text(description):
    """Plain paragraphs from Figshare's HTML description."""
    paragraphs = re.split(r"</p>\s*<p>|<br\s*/?>", description)
    return "\n\n".join(html.unescape(re.sub("<[^>]+>", "", p)).strip() for p in paragraphs)


def register(dataset, article, collection, cache, third_party=False):
    with urlopen(API + str(article), timeout=30) as response:
        item = json.load(response)
    if not item["is_public"] or item["id"] != article:
        raise ValueError(f"Figshare item {article} is not public")
    folder = collection / "datasets" / dataset
    path = folder / "manifest.yaml"
    old = yaml.safe_load(path.read_text())["files"] if path.exists() else {}
    files = {}
    for f in sorted(item["files"], key=lambda f: f["name"]):
        name, entry = f["name"], dict(file_id=f["id"], bytes=f["size"])
        known = old.get(name, {})
        if known.get("file_id") == f["id"] and known.get("bytes") == f["size"]:
            entry["sha256"] = known["sha256"]
        else:
            target = cache / dataset / name
            download(f["download_url"], target, f["size"],
                     lambda temp: temp.stat().st_size == f["size"] and md5(temp) == f["computed_md5"])
            entry["sha256"] = metadata(target)["sha256"]
            print("downloaded", target)
        files[name] = entry
    manifest = dict(provider="figshare", article=article, version=item["version"], files=files)
    folder.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(manifest, sort_keys=False))

    index = folder / "index.md"
    fields, body = record(index) if index.exists() else (
        dict(id=dataset, ownership="third-party" if third_party else "zoo"),
        text(item["fields"]["description"]))
    # The DOI without a version suffix always resolves to the latest version.
    doi = re.sub(r"\.v\d+$", "", item["doi"])
    meta = item["fields"]
    fields.update(title=meta["title"], url=f"https://doi.org/{doi}", doi=doi,
                  license=meta["licence"]["name"], access="public",
                  authors=[a.get("full_name") or f"{a['first_name']} {a['last_name']}"
                           for a in meta["authors"]])
    write_record(index, fields, body)
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset", help="Dataset ID, e.g. artifact-recordings")
    parser.add_argument("article", type=int, help="Figshare item ID")
    parser.add_argument("--third-party", action="store_true")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/recordings")
    args = parser.parse_args()
    if not re.fullmatch("[a-z][a-z0-9-]*", args.dataset):
        parser.error("Use a lowercase dataset ID")
    try:
        result = register(args.dataset, args.article, ROOT / "collection", args.cache,
                          args.third_party)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))
    print(f"{args.dataset}: Figshare {args.article} version {result['version']}, "
          f"{len(result['files'])} files")


if __name__ == "__main__":
    main()
