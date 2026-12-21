"""Download public originals by specimen or recording ID."""
import argparse
from pathlib import Path
import sys
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

if __package__:
    from .registry import ROOT, archive_file, entries, metadata, https_url, recordings
else:
    from registry import ROOT, archive_file, entries, metadata, https_url, recordings


def targets(collection, query):
    """Files by cache folder and name. A specimen selects the recording it was cut from."""
    files = {r["id"]: r for _, r in recordings(collection)}
    if query is None:
        return {(rid, r["file"]): r for rid, r in files.items()}
    for _, specimen, _ in entries(collection, "specimens/*/index.md"):
        if query in [specimen["id"], *specimen.get("aliases", [])]:
            source = specimen.get("source")
            if not source:
                raise ValueError(f"{query} has no parent recording")
            if "external" in source:
                return {(specimen["id"], source["external"]["file"]): archive_file(source["external"])}
            query = source["recording"]
            break
    if query not in files:
        raise ValueError(f"Unknown specimen or recording: {query}")
    return {(query, files[query]["file"]): files[query]}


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
    if "download" not in info:
        raise ValueError(f"No direct download for {path.name}. Get it from {info['url']}")
    download(info["download"], path, info["bytes"], lambda temp: matches(temp, info))
    return "downloaded and verified"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("id", nargs="?", help="e.g. SB-001 or eyelink_02")
    parser.add_argument("--all", action="store_true", help="Fetch every registered recording")
    parser.add_argument("--status", action="store_true", help="Only check the local cache")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/recordings")
    args = parser.parse_args()
    if (args.id and args.all) or not (args.id or args.all or args.status):
        parser.error("Choose an ID, --all or --status")
    try:
        for (folder, name), info in targets(ROOT / "collection", args.id).items():
            path = args.cache / folder / name
            print(f"{path} ({info['bytes']:,} B)", flush=True)
            print(" ", fetch(path, info, args.status), flush=True)
    except (ValueError, OSError, KeyError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
