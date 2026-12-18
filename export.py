"""Compile the local Pupil Zoo collection, including an offline file:// edition."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

import h5py
from jsonschema import Draft202012Validator
import numpy as np
import pandas as pd
from PIL import Image
from plotly.offline import get_plotlyjs
import yaml

ROOT = Path(__file__).resolve().parent
EYES = ("left", "right")
SPECIMEN = Draft202012Validator(json.loads((ROOT / "schemas/specimen.json").read_text()))


def save_script(path, target, value):
    payload = json.dumps(value, allow_nan=False, separators=(",", ":"))
    path.write_text(f"{target} = {payload};\n")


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


def entries(roots, pattern):
    seen = set()
    for root in roots:
        for path in sorted(root.glob(pattern)):
            fields, body = record(path)
            if fields["id"] in seen:
                raise ValueError(f"Duplicate ID at {path}")
            seen.add(fields["id"])
            yield path, fields, body


def columns(data):
    return {key: values.tolist() if key == "time" else
            json.loads(pd.Series(values).to_json(orient="values", double_precision=6))
            for key, values in data.items()}


def signals(frame):
    series = {eye: frame[f"pupil_{eye}"].where(frame[f"valid_{eye}"] == 1)
              for eye in EYES if f"pupil_{eye}" in frame}
    if len(series) == 2:
        series["ratio"] = series["left"] / series["right"].replace(0, np.nan)
    return series


def overview(frame, bins=950):
    """Keep median area, range and paired ratios for the recording timeline."""
    groups = np.arange(len(frame)) // int(np.ceil(len(frame) / bins))
    summary = {"time": frame.time_ms.groupby(groups).mean()}
    for key, values in signals(frame).items():
        grouped = values.groupby(groups)
        summary[key] = grouped.median()
        if key != "ratio":
            summary[key + "Min"] = grouped.min()
            summary[key + "Max"] = grouped.max()
    return columns(summary)


def check_frame(frame, name):
    time = frame.time_ms.to_numpy()
    if len(time) < 2 or not np.isfinite(time).all() or not (np.diff(time) > 0).all():
        raise ValueError(f"{name}: expected strictly increasing timestamps")
    eyes = [eye for eye in EYES if f"pupil_{eye}" in frame]
    expected = {"time_ms", *(f"{prefix}_{e}" for e in eyes for prefix in ("pupil", "valid"))}
    if not eyes or set(frame) != expected:
        raise ValueError(f"{name}: invalid sample columns")
    for eye in eyes:
        valid = frame[f"valid_{eye}"]
        if not valid.isin([0, 1]).all() or not np.isfinite(frame[f"pupil_{eye}"][valid == 1]).all():
            raise ValueError(f"{name}: inconsistent {eye} validity")
    return eyes


def load_recordings(roots, store, out, catalog):
    frames = {}
    for path, ds, body in entries(roots, "datasets/*/index.md"):
        if path.is_relative_to(roots[0]) and ds["access"] != "public":
            raise ValueError(f"Move private material to data/private: {path}")
        if not ds["url"].startswith("https://"):
            raise ValueError(f"Expected HTTPS dataset link in {path}")
        catalog["datasets"][ds["id"]] = dict(ds, description=body)
        for source in sorted(path.parent.glob("recordings/*.yaml")):
            r = yaml.safe_load(source.read_text())
            rid = r["id"]
            if not re.fullmatch("[a-z][a-z0-9_-]*", rid) or rid in ("catalog", *frames):
                raise ValueError(f"Invalid or duplicate recording ID in {source}")
            filename = rid + ".h5"
            if source.stem != rid or r["file"] != filename:
                raise ValueError(f"Filename mismatch for {rid}")
            file = store / ds["id"] / filename
            info = metadata(file)
            if info["sha256"] != r["sha256"]:
                raise ValueError(f"Checksum mismatch for {file}")
            with h5py.File(file) as h5:
                frame = pd.DataFrame({name: values[:] for name, values in h5["samples"].items()})
            eyes = check_frame(frame, rid)
            frames[rid] = frame
            shutil.copyfile(file, out / filename)
            save_script(out / f"{rid}.js", f"window.traces['{rid}']", overview(frame))
            r.update(info, dataset=ds["id"], eyes=eyes, start=float(frame.time_ms.iloc[0]),
                     end=float(frame.time_ms.iloc[-1]), samples=len(frame))
            catalog["recordings"][rid] = r
    return frames


def figures(folder, item, out):
    for i, view in enumerate(item["views"], 1):
        source = folder / view["file"]
        with Image.open(source) as image:
            if image.format not in ("JPEG", "PNG") or image.getexif():
                raise ValueError(f"Use a metadata-free JPEG or PNG: {source}")
            suffix = ".jpg" if image.format == "JPEG" else ".png"
        with Image.open(source) as image:
            image.verify()
        target = out / f"{item['id']}-view-{i}{suffix}"
        shutil.copyfile(source, target)
        view.update(metadata(target))


def read_csv(path):
    return pd.read_csv(path, float_precision="round_trip")


def export_samples(folder, item, frames, catalog, out):
    sid = item["id"]
    src = item.get("source")
    standalone = folder / "samples.csv"
    if src:
        if standalone.exists():
            raise ValueError(f"{sid}: choose one source of measurements")
        dataset, rid = src["recording"].split("/")
        r = catalog["recordings"][rid]
        if r["dataset"] != dataset:
            raise ValueError(f"Dataset mismatch in {sid}")
        parent = frames[rid]
        stop = r["end"] + 1000 / r["sampling_rate"]
        start, end = src.get("window_ms", [r["start"], stop])
        if not 0 <= start < end <= stop:
            raise ValueError(f"Window outside {rid}: {start}, {end}")
        pad = src.get("context_ms", 0)
        first, last = parent.time_ms.searchsorted([start - pad, end + pad])
        frame = parent.iloc[first:last]
        item.update(recording=rid, start=start, end=end, pad=pad, measure=r["measure"])
    elif standalone.exists():
        frame = read_csv(standalone)
        if not item.get("measure") or not item.get("license"):
            raise ValueError(f"{sid}: specify CSV measure and license")
        item.update(start=float(frame.time_ms.iloc[0]), end=float(frame.time_ms.iloc[-1]), pad=0)
    elif item["views"]:
        item["kind"] = "image"
        return
    else:
        raise ValueError(f"{sid}: supply a recording, CSV or image")

    eyes = check_frame(frame, sid)
    csv = out / f"{sid}.csv"
    ordered = ["time_ms", *(f"{prefix}_{e}" for e in eyes for prefix in ("pupil", "valid"))]
    frame.to_csv(csv, index=False, columns=ordered)
    display = {"time": frame.time_ms, **signals(frame)}
    for path in sorted(folder.glob("results/*.csv")):
        key = path.stem
        if key not in catalog["methods"]:
            raise ValueError(f"Unknown method {key}")
        result = read_csv(path)
        if not np.array_equal(result.time_ms, frame.time_ms):
            raise ValueError(f"Misaligned result {path}")
        for eye in eyes:
            display[f"{key}_{eye}"] = result[f"pupil_{eye}"]
        result_path = out / f"{sid}-{key}.csv"
        shutil.copyfile(path, result_path)
        item["results"][key] = metadata(result_path)
    save_script(out / f"{sid}.js", f"window.traces['{sid}']", columns(display))
    item.update(metadata(csv), kind="trace", eyes=eyes, samples=len(frame),
                missing=any(frame[f"valid_{e}"].eq(0).any() for e in eyes))


def compile_collection(root, out, public=False):
    roots = [root / "collection"]
    if not public:
        roots.append(root / "data/private")
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError(f"Use an empty output directory: {out}")
    for base in roots:
        if base.is_symlink() or any(p.is_symlink() for p in base.rglob("*")):
            raise ValueError(f"Use regular files in {base}")
    animals = {a["id"]: dict(a, description=body)
               for _, a, body in entries(roots, "animals/*/index.md")}
    methods = {m["id"]: dict(m, settings=body) for _, m, body in entries(roots, "methods/*.md")}
    catalog = dict(schema_version=1, edition="public" if public else "local", animals=animals,
                   methods=methods, datasets={}, recordings={}, specimens=[])
    frames = load_recordings(roots, root / "data/recordings", out, catalog)
    for path, item, body in entries(roots, "specimens/*/index.md"):
        SPECIMEN.validate(item)
        for label in item["animals"]:
            if label["id"] not in animals:
                raise ValueError(f"Unknown animal in {path}")
        examples = [a["id"] for a in item["animals"] if a["role"] == "example"]
        item.update(description=body, recording=None, results={}, views=item.get("views", []),
                    signature=examples[0] if examples else None,
                    control=any(a["role"] == "comparison" for a in item["animals"]))
        figures(path.parent, item, out)
        export_samples(path.parent, item, frames, catalog, out)
        if path.is_relative_to(roots[0]) and item["recording"]:
            parent = catalog["recordings"][item["recording"]]
            if catalog["datasets"][parent["dataset"]]["access"] != "public":
                raise ValueError(f"Public specimen references a private dataset: {path}")
        catalog["specimens"].append(item)
    used = {item["recording"] for item in catalog["specimens"]}
    if unused := frames.keys() - used:
        raise ValueError(f"Recordings without specimens: {sorted(unused)}")
    manifest = out / "catalog.json"
    manifest.write_text(json.dumps(catalog, indent=2, allow_nan=False) + "\n")
    bundle = out / "pupil-zoo.zip"
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
        for file in sorted(out.iterdir()):
            if file.suffix in {".json", ".csv", ".h5", ".png", ".jpg"}:
                archive.write(file, file.name)
    catalog["bundle"] = metadata(bundle)
    save_script(out / "catalog.js", "window.catalog", catalog)
    return catalog


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", action="store_true", help="Only use cleared records from collection/")
    parser.add_argument("--web-only", action="store_true", help="Reuse local generated data")
    args = parser.parse_args()
    target = ROOT / ("_public" if args.public else "_site")
    if args.web_only and args.public:
        parser.error("Public builds always regenerate the catalog")
    with tempfile.TemporaryDirectory(dir=ROOT, prefix=".zoo-build-") as tmp:
        site = Path(tmp) / "site"
        if args.web_only:
            shutil.copytree(target / "data", site / "data")
        else:
            catalog = compile_collection(ROOT, site / "data", args.public)
            print(f"{len(catalog['specimens'])} specimens, {len(catalog['recordings'])} recordings")
        (site / "plotly.js").write_text(get_plotlyjs())
        subprocess.run(["quarto", "render", "web/index.qmd", "--quiet"], cwd=ROOT, check=True)
        for pattern in ("index.html", "*.js", "*.css", "*.svg"):
            for path in (ROOT / "web").glob(pattern):
                shutil.copyfile(path, site / path.name)
        old = Path(tmp) / "old"
        if target.exists():
            if not (target / "data/catalog.js").is_file():
                raise ValueError(f"Expected a generated site in {target}")
            target.rename(old)
        try:
            site.rename(target)
        except OSError:
            if old.exists():
                old.rename(target)
            raise
    print(target / "index.html")


if __name__ == "__main__":
    build()
