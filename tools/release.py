"""Assemble the files of a zoo-owned dataset release for upload to an archive.

The README joins the general reading guide with a section generated from the
dataset record, its recordings and its specimens. Recordings come from the
verified download cache. Run from the repository root:

    python -m tools.release artifact-recordings OUTDIR
"""
import argparse
import csv
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile

from export import compile_collection
from tools.fetch import matches
from tools.registry import ROOT, datasets

ARCHIVES = {"figshare": "Figshare", "https": "Online archive"}


def duration(ms):
    return f"{ms / 60000:.1f} min" if ms >= 60000 else f"{ms / 1000:.1f} s"


def contents(ds, recordings):
    rows = ["| File | Tracker | Eyes | Samples/s | Length | Measure | Description |",
            "|---|---|---|---|---|---|---|"]
    for r in recordings:
        scope = "whole session" if r["scope"] == "session" else "excerpt"
        rows.append(f"| {r['file']} | {r['tracker']} | {', '.join(r['eyes'])} "
                    f"| {r['sampling_rate']:g} | {duration(r['end'] - r['start'])} ({scope}) "
                    f"| {r['measure']} | {r['description']} |")
    source = ds["source"]
    citation = (f"{', '.join(ds['authors'])}. *{ds['title']}*. "
                f"{ARCHIVES[source['provider']]}, version {source['version']}.")
    if ds.get("doi"):
        citation += f" [DOI {ds['doi']}](https://doi.org/{ds['doi']})."
    return f"""## About this release

{ds['description']}

{chr(10).join(rows)}

The accompanying **windows.csv** lists the specimens shown in the Pupil Zoo.
Start times are included and end times are excluded. Times and extra
context are in milliseconds on the recording clock. Subtract the context
from the start and add it to the end to reproduce the view. These are
inspection windows, not precise annotations of events. A name under
`comparison_for` marks a lookalike included for comparison with that
pattern. **SHA256SUMS** lists checksums for verifying the downloaded files.

## Citation

{citation}
License: {ds['license']}. Please cite this release when reusing the recordings.
"""


def windows(path, catalog, rids):
    names = {k: a["title"] for k, a in catalog["animals"].items()}
    with path.open("w", newline="") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(["specimen", "animal", "file", "start_ms", "end_ms", "context_ms",
                      "eye", "comparison_for"])
        chosen = [s for s in catalog["specimens"] if s["recording"] in rids]
        for s in sorted(chosen, key=lambda s: (s["recording"], s["start"])):
            compared = [names[a["id"]] for a in s["animals"] if a["role"] == "comparison"]
            out.writerow([s["id"], names.get(s["signature"], "Unidentified"),
                          catalog["recordings"][s["recording"]]["file"], s["start"], s["end"],
                          s["pad"], s.get("eye", ""), "; ".join(compared)])


def release(dataset, out, cache):
    with tempfile.TemporaryDirectory() as tmp:
        catalog = compile_collection(ROOT, Path(tmp))
    ds = next((ds for _, ds in datasets(ROOT / "collection") if ds["id"] == dataset), None)
    if ds is None or ds["ownership"] != "zoo":
        raise ValueError(f"{dataset} is not a zoo-owned dataset")
    recordings = [r for r in catalog["recordings"].values() if r["dataset"] == dataset]
    if any(r["format"] != "zoo-hdf5" for r in recordings):
        raise ValueError("Zoo releases contain zoo HDF5 recordings only")
    out.mkdir(parents=True, exist_ok=False)
    for r in recordings:
        source = cache / dataset / r["file"]
        if not matches(source, r):
            raise ValueError(f"Run python tools/fetch.py {r['id']} to verify {source}")
        shutil.copyfile(source, out / r["file"])
    guide = (ROOT / "docs/recordings.md").read_text().rstrip()
    (out / "README.md").write_text(guide + "\n\n" + contents(ds, recordings))
    windows(out / "windows.csv", catalog, {r["id"] for r in recordings})
    with (out / "SHA256SUMS").open("w") as sums:
        for path in sorted(out.iterdir()):
            if path.name != "SHA256SUMS":
                digest = hashlib.sha256(path.read_bytes()).hexdigest()
                sums.write(f"{digest}  {path.name}\n")
    return sorted(p.name for p in out.iterdir())


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("dataset")
    parser.add_argument("out", type=Path, help="New folder for the release files")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/recordings")
    args = parser.parse_args()
    try:
        for name in release(args.dataset, args.out, args.cache):
            print(args.out / name)
    except (ValueError, OSError) as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
