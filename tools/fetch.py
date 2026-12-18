"""Download public originals by specimen, recording or dataset ID."""
import argparse
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import yaml

if __package__:
    from .registry import ROOT, datasets, entries, metadata, https_url
else:
    from registry import ROOT, datasets, entries, metadata, https_url


def targets(collection, query):
    """A dataset selects every asset, a specimen selects only its parent."""
    selected = {}
    recordings = {}
    for folder, ds in datasets(collection):
        files = ds["source"]["files"]
        if query is None or query == ds["id"]:
            selected.update({(ds["id"], name): f for name, f in files.items()})
        for path in sorted(folder.glob("recordings/*.yaml")):
            r = yaml.safe_load(path.read_text())
            if path.stem != r["id"] or r["id"] in recordings:
                raise ValueError(f"Invalid or duplicate recording ID in {path}")
            recordings[r["id"]] = (ds["id"], files[r["file"]])
    if selected:
        return selected
    for _, specimen, _ in entries(collection, "specimens/*/index.md"):
        if query in [specimen["id"], *specimen.get("aliases", [])]:
            if "source" not in specimen:
                raise ValueError(f"{query} has no parent recording")
            dataset, query = specimen["source"]["recording"].split("/")
            if recordings[query][0] != dataset:
                raise ValueError(f"Unknown recording in {dataset}")
            break
    if query not in recordings:
        raise ValueError(f"Unknown specimen, recording or dataset: {query}")
    dataset, asset = recordings[query]
    return {(dataset, asset["file"]): asset}


def matches(path, info):
    return (path.is_file() and path.stat().st_size == info["bytes"]
            and metadata(path)["sha256"] == info["sha256"])


def download(url, path, size, check):
    """Stream to a temporary file beside path and move it there only if check(temp) holds."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
        temp = Path(stream.name)
    try:
        with urlopen(https_url(url), timeout=90) as response, temp.open("wb") as stream:
            https_url(response.geturl())
            while chunk := response.read(1024 * 1024):
                stream.write(chunk)
                if stream.tell() > size:
                    raise ValueError(f"Unexpected size for {path.name}")
        if not check(temp):
            raise ValueError(f"Size or checksum mismatch for {path.name}")
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def fetch(path, info, status=False):
    if matches(path, info):
        return "verified"
    if status:
        return "mismatch" if path.exists() else "missing"
    download(info["url"], path, info["bytes"], lambda temp: matches(temp, info))
    return "downloaded and verified"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", nargs="?", help="e.g. SB-001, eyelink_02, artifact-recordings")
    parser.add_argument("--all", action="store_true", help="Fetch every registered source file")
    parser.add_argument("--status", action="store_true", help="Only check the local cache")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/recordings")
    args = parser.parse_args()
    if (args.id and args.all) or not (args.id or args.all or args.status):
        parser.error("Choose an ID, --all or --status")
    try:
        for (dataset, name), info in targets(ROOT / "collection", args.id).items():
            path = args.cache / dataset / name
            print(f"{path} ({info['bytes']:,} B)", flush=True)
            print(" ", fetch(path, info, args.status), flush=True)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
