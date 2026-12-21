"""Link recordings to the latest public version of a Figshare item.

    python -m tools.register 35397454

Updates the archive details (landing page, download, size, SHA-256, license,
authors) of every recording whose file is in the item. A new zoo HDF5 file
gets a recording stub named after it; complete its curated fields by hand.
Run it again after publishing new files on the same item. New files are
downloaded into the cache once to record their SHA-256.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.request import urlopen

import yaml

from tools.fetch import download
from tools.registry import ROOT, metadata, recordings

API = "https://api.figshare.com/v3/items/"


def md5(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "md5").hexdigest()


def register(article, collection, cache):
    with urlopen(API + str(article), timeout=30) as response:
        item = json.load(response)
    if not item["is_public"] or item["id"] != article:
        raise ValueError(f"Figshare item {article} is not public")
    # The DOI without a version suffix always resolves to the latest version.
    doi = re.sub(r"\.v\d+$", "", item["doi"])
    meta = item["fields"]
    shared = dict(url=f"https://doi.org/{doi}", license=meta["licence"]["name"],
                  authors=[a.get("full_name") or f"{a['first_name']} {a['last_name']}"
                           for a in meta["authors"]])
    folder = collection / "recordings"
    known = {r["file"]: (path, r) for path, r in recordings(collection) if r["url"] == shared["url"]}
    updated = []
    for f in sorted(item["files"], key=lambda f: f["name"]):
        name = f["name"]
        if name in known:
            path, r = known[name]
        elif name.endswith(".h5"):
            path = folder / f"{Path(name).stem}.yaml"
            if path.exists() or not re.fullmatch("[a-z][a-z0-9_-]*", path.stem):
                raise ValueError(f"Rename {name} to a new lowercase recording ID")
            r = dict(id=path.stem, file=name, format="zoo-hdf5")
        else:
            continue
        if r.get("download") != f["download_url"] or r.get("bytes") != f["size"]:
            target = cache / r["id"] / name
            download(f["download_url"], target, f["size"],
                     lambda temp: temp.stat().st_size == f["size"] and md5(temp) == f["computed_md5"])
            r["sha256"] = metadata(target)["sha256"]
            print("downloaded", target)
        r.update(shared, download=f["download_url"], bytes=f["size"])
        folder.mkdir(parents=True, exist_ok=True)
        path.write_text(yaml.safe_dump(r, sort_keys=False, allow_unicode=True, width=90))
        updated.append(r["id"])
    return item["version"], updated


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("article", type=int, help="Figshare item ID")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/recordings")
    args = parser.parse_args()
    try:
        version, updated = register(args.article, ROOT / "collection", args.cache)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))
    print(f"Figshare {args.article} version {version}: {', '.join(updated) or 'no recordings'}")


if __name__ == "__main__":
    main()
