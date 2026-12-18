"""Compile the local Pupil Zoo collection, including an offline file:// edition."""

import argparse
import html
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

from tools.registry import ROOT, datasets, entries, metadata

EYES = ("left", "right")
SPECIMEN = Draft202012Validator(json.loads((ROOT / "schemas/specimen.json").read_text()))
ANIMAL = Draft202012Validator(json.loads((ROOT / "schemas/animal.json").read_text()))
# Resource files are shown by GitHub, from the published branch.
REPOSITORY = "https://github.com/cogneuro-uit/pupil-zoo"


def save_script(path, target, value):
    payload = json.dumps(value, allow_nan=False, separators=(",", ":"))
    path.write_text(f"{target} = {payload};\n")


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


def check_frame(frame, name, channels=()):
    """Pupil and validity per eye, plus exactly the declared extra channels."""
    time = frame.time_ms.to_numpy()
    if len(time) < 2 or not np.isfinite(time).all() or not (np.diff(time) > 0).all():
        raise ValueError(f"{name}: expected strictly increasing timestamps")
    eyes = [eye for eye in EYES if f"pupil_{eye}" in frame]
    expected = {"time_ms", *(f"{prefix}_{e}" for e in eyes for prefix in ("pupil", "valid"))}
    if not eyes or expected & set(channels) or set(frame) != expected | set(channels):
        raise ValueError(f"{name}: invalid sample columns")
    if any(not pd.api.types.is_numeric_dtype(frame[c]) for c in channels):
        raise ValueError(f"{name}: extra channels must be numeric")
    for eye in eyes:
        valid = frame[f"valid_{eye}"]
        if not valid.isin([0, 1]).all() or not np.isfinite(frame[f"pupil_{eye}"][valid == 1]).all():
            raise ValueError(f"{name}: inconsistent {eye} validity")
    return eyes


def load_recordings(collection, out, catalog):
    """Load curated previews. Builds never require the recording cache."""
    for folder, ds in datasets(collection):
        catalog["datasets"][ds["id"]] = ds
        for path in sorted(folder.glob("recordings/*.yaml")):
            r = yaml.safe_load(path.read_text())
            rid = r["id"]
            if (not re.fullmatch("[a-z][a-z0-9_-]*", rid) or rid == "catalog"
                    or rid in catalog["recordings"] or rid != path.stem):
                raise ValueError(f"Invalid or duplicate recording ID in {path}")
            if r.get("format") not in READERS:
                raise ValueError(f"Unknown format in {path}. Known: {sorted(READERS)}")
            asset = ds["source"]["files"][r["file"]]
            preview = json.loads(path.with_suffix(".json").read_text())
            times = np.asarray(preview["time"])
            if (not len(times) or not np.all(np.diff(times) > 0)
                    or times[0] < r["start"] or times[-1] > r["end"]
                    or not all(len(v) == len(times) for v in preview.values())
                    or not set(r["eyes"]).issubset(preview)):
                raise ValueError(f"Invalid timeline for {rid}")
            save_script(out / f"{rid}.js", f"window.traces['{rid}']", preview)
            r.update(asset, dataset=ds["id"])
            catalog["recordings"][rid] = r


def read_zoo_hdf5(file):
    with h5py.File(file) as h5:
        return pd.DataFrame({name: values[:] for name, values in h5["samples"].items()})


# One reader per source format, returning the zoo sample columns. Add a reader
# here before registering recordings in a new format.
READERS = {"zoo-hdf5": read_zoo_hdf5}


def read_recording(file, format, channels=()):
    """Read an already verified original as zoo sample columns for curation and tests."""
    frame = READERS[format](file)
    check_frame(frame, file.name, channels)
    return frame


def read_events(path, frame, name):
    """Optional markers such as stimulus onsets, within the time span of the samples."""
    events = read_csv(path)
    if (list(events) != ["time_ms", "label"] or events.label.isna().any()
            or not events.time_ms.between(frame.time_ms.iloc[0], frame.time_ms.iloc[-1]).all()):
        raise ValueError(f"{name}: events.csv needs time_ms and label within the samples")
    return [dict(time_ms=float(t), label=str(label)) for t, label in events.itertuples(index=False)]


def excerpt(frame, start, end, pad=0):
    """Samples in the half-open window [start - pad, end + pad) of a recording."""
    return frame[frame.time_ms.between(start - pad, end + pad, inclusive="left")]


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


def export_samples(folder, item, catalog, out):
    sid = item["id"]
    src = item.get("source")
    samples = folder / "samples.csv"
    if not samples.exists():
        if src or not item["views"] or item["overlays"] or item["channels"]:
            raise ValueError(f"{sid}: supply a CSV snippet, or an image without overlays")
        item["kind"] = "image"
        return
    frame = read_csv(samples)
    channels = item["channels"]
    eyes = check_frame(frame, sid, channels)
    if src:
        dataset, rid = src["recording"].split("/")
        r = catalog["recordings"][rid]
        if r["dataset"] != dataset:
            raise ValueError(f"Dataset mismatch in {sid}")
        stop = r["end"] + 1000 / r["sampling_rate"]
        start, end = src.get("window_ms", [r["start"], stop])
        pad = src.get("context_ms", 0)
        if not 0 <= start < end <= stop or not frame.time_ms.between(
                start - pad, end + pad, inclusive="left").all():
            raise ValueError(f"Window outside source bounds for {sid}")
        item.update(recording=rid, start=start, end=end, pad=pad, measure=r["measure"])
    else:
        if not item.get("measure") or not item.get("license"):
            raise ValueError(f"{sid}: specify CSV measure and license")
        item.update(start=float(frame.time_ms.iloc[0]), end=float(frame.time_ms.iloc[-1]), pad=0)
    csv = out / f"{sid}.csv"
    ordered = ["time_ms", *(f"{prefix}_{e}" for e in eyes for prefix in ("pupil", "valid")),
               *channels]
    frame.to_csv(csv, index=False, columns=ordered)
    display = {"time": frame.time_ms, **signals(frame),
               **{f"channel_{c}": frame[c] for c in channels}}
    events = folder / "events.csv"
    item["events"] = read_events(events, frame, sid) if events.exists() else []
    files = {p.stem for p in folder.glob("overlays/*.csv")}
    if files != set(item["overlays"]):
        raise ValueError(f"{sid}: declare each overlays/*.csv file in the front matter")
    for key, overlay in item["overlays"].items():
        path = folder / "overlays" / f"{key}.csv"
        result = read_csv(path)
        if not np.array_equal(result.time_ms, frame.time_ms):
            raise ValueError(f"Misaligned overlay {path}")
        for eye in eyes:
            display[f"{key}_{eye}"] = result[f"pupil_{eye}"]
        target = out / f"{sid}-{key}.csv"
        shutil.copyfile(path, target)
        overlay.update(metadata(target))
    save_script(out / f"{sid}.js", f"window.traces['{sid}']", columns(display))
    item.update(metadata(csv), kind="trace", eyes=eyes, samples=len(frame),
                missing=any(frame[f"valid_{e}"].eq(0).any() for e in eyes))


def animal_entries(collection):
    for path, animal, body in entries(collection, "animals/*/index.md"):
        ANIMAL.validate(animal)
        yield path, animal, body


def resources(collection):
    """Declared resources by ID, with the links the site shows."""
    result = {}
    for path, animal, _ in animal_entries(collection):
        folder = path.parent
        declared = animal.get("resources", {})
        files = {f.relative_to(folder).as_posix() for f in (folder / "resources").rglob("*") if f.is_file()}
        if extra := files - {r.get("file") for r in declared.values()}:
            raise ValueError(f"Declare each file in {folder / 'resources'}: {sorted(extra)}")
        for key, resource in declared.items():
            if key in result:
                raise ValueError(f"Duplicate resource {key} in {path}")
            resource = dict(resource, animal=animal["id"])
            if "file" in resource:
                if not (folder / resource["file"]).is_file():
                    raise ValueError(f"Missing resource file {folder / resource['file']}")
                source = "main/" + (folder / resource["file"]).relative_to(collection.parent).as_posix()
                resource.update(url=f"{REPOSITORY}/blob/{source}", raw=f"{REPOSITORY}/raw/{source}")
                if source.endswith(".ipynb"):
                    resource["viewer"] = f"https://nbviewer.org/github/{REPOSITORY.split('github.com/')[1]}/blob/{source}"
            result[key] = resource
    return result


def resolve(target, links):
    """The URL of a `resource:<id>` link."""
    key = target.removeprefix("resource:")
    if key not in links:
        raise ValueError(f"Unknown resource: {key}")
    return links[key]["url"]


def render(markdown, bibliography, references=True, links=None):
    """Contributed markdown as HTML with citations, MathML and resource links. Raw HTML stays text."""
    command = ["quarto", "pandoc", "-f", "markdown-raw_html", "-t", "html", "--section-divs",
               "--mathml", "--citeproc", "--bibliography", str(bibliography),
               "--fail-if-warnings", "-M", "reference-section-title=References"]
    if not references:
        command += ["-M", "suppress-bibliography=true"]
    page = subprocess.run(command, input=markdown, capture_output=True, text=True, check=True).stdout
    if re.search(r"""(href|src)=["']?\s*javascript:""", page, re.I):
        raise ValueError("Links must not run scripts")
    page = re.sub(r'href="(resource:[^"]*)"',
                  lambda m: f'href="{html.escape(resolve(m[1], links or {}))}"', page)
    # The page title is the only top-level heading.
    return page.replace('<h1 class="unnumbered">References</h1>', "<h2>References</h2>")


def articles(collection):
    """Animal articles and specimen notes rendered for the browser."""
    bibliography = collection / "references.bib"
    links = resources(collection)
    result = {"animals": {}, "specimens": {}}
    for _, animal, body in animal_entries(collection):
        lead = body.split("\n## ", 1)[0]
        intro, start, sections = render(body, bibliography, links=links).partition("<section")
        result["animals"][animal["id"]] = dict(lead=render(lead, bibliography, False, links),
                                               intro=intro, body=start + sections)
    for _, specimen, body in entries(collection, "specimens/*/index.md"):
        if body:
            result["specimens"][specimen["id"]] = render(body, bibliography, links=links)
    return result


def compile_collection(root, out):
    collection = root / "collection"
    out.mkdir(parents=True, exist_ok=True)
    if any(out.iterdir()):
        raise ValueError(f"Use an empty output directory: {out}")
    if collection.is_symlink() or any(p.is_symlink() for p in collection.rglob("*")):
        raise ValueError(f"Use regular files in {collection}")
    links = resources(collection)
    animals = {a["id"]: dict(a, description=body, resources={k: r for k, r in links.items() if r["animal"] == a["id"]})
               for _, a, body in animal_entries(collection)}
    prefixes = {a["prefix"] for a in animals.values()}
    if len(prefixes) != len(animals) or "U" in prefixes:
        raise ValueError("Each animal needs a unique prefix other than U")
    catalog = dict(schema_version=3, repository=REPOSITORY, animals=animals,
                   datasets={}, recordings={}, specimens=[])
    load_recordings(collection, out, catalog)
    seen = set()
    for path, item, body in entries(collection, "specimens/*/index.md"):
        SPECIMEN.validate(item)
        for overlay in item.get("overlays", {}).values():
            if overlay.get("link", "").startswith("resource:"):
                overlay["link"] = resolve(overlay["link"], links)
        names = {item["id"], *item.get("aliases", [])}
        if seen.intersection(names) or item["id"].split("-")[0] not in prefixes | {"U"}:
            raise ValueError(f"Duplicate ID or unknown prefix at {path}")
        seen.update(names)
        for label in item["animals"]:
            if label["id"] not in animals:
                raise ValueError(f"Unknown animal in {path}")
        examples = [a["id"] for a in item["animals"] if a["role"] == "example"]
        item.update(description=body, recording=None, overlays=item.get("overlays", {}),
                    channels=item.get("channels", {}), events=[],
                    views=item.get("views", []),
                    signature=examples[0] if examples else None,
                    control=any(a["role"] == "comparison" for a in item["animals"]))
        figures(path.parent, item, out)
        export_samples(path.parent, item, catalog, out)
        catalog["specimens"].append(item)
    used = {item["recording"] for item in catalog["specimens"]}
    if unused := catalog["recordings"].keys() - used:
        raise ValueError(f"Recordings without specimens: {sorted(unused)}")
    manifest = out / "catalog.json"
    manifest.write_text(json.dumps(catalog, indent=2, allow_nan=False) + "\n")
    bundle = out / "pupil-zoo.zip"
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
        for file in sorted(out.iterdir()):
            if file.suffix in {".json", ".csv", ".png", ".jpg"}:
                archive.write(file, file.name)
    catalog["bundle"] = metadata(bundle)
    save_script(out / "catalog.js", "window.catalog", catalog)
    return catalog


def build():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", action="store_true", help="Write the same site to _public/")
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
            catalog = compile_collection(ROOT, site / "data")
            print(f"{len(catalog['specimens'])} specimens, {len(catalog['recordings'])} recordings")
        (site / "plotly.js").write_text(get_plotlyjs())
        subprocess.run(["quarto", "render", "web/index.qmd", "--quiet"], cwd=ROOT, check=True)
        for pattern in ("index.html", "*.js", "*.css", "*.svg"):
            for path in (ROOT / "web").glob(pattern):
                shutil.copyfile(path, site / path.name)
        # Embed the original vector art so each visit can animate the eyes again.
        page = site / "index.html"
        mascot = (ROOT / "web/tarsier.svg").read_text()
        page.write_text(page.read_text().replace('<section class="gate">',
                                                 '<section class="gate">' + mascot))
        guide = subprocess.check_output(
            ["quarto", "pandoc", "docs/recordings.md", "-t", "html", "--no-highlight"],
            cwd=ROOT, text=True)
        save_script(site / "reading.js", "window.readingGuide", guide)
        save_script(site / "articles.js", "window.articles", articles(ROOT / "collection"))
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
