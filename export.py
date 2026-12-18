"""Export a local, pupil-only field guide from the pinned pypillometry catalog."""

import hashlib
import json
import os
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

import h5py
import numpy as np
import pandas as pd
import pypillometry as pp

OUT = Path("_site/data")
EYES = ("left", "right")


def save_script(name, target, value):
    # A classic script also works when the visitor opens index.html via file://.
    payload = json.dumps(value, allow_nan=False, separators=(",", ":"))
    (OUT / f"{name}.js").write_text(f"{target} = {payload};\n")


def digest(path, algorithm="sha256"):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, algorithm).hexdigest()


def samples(d):
    if d.info["eyelink_info"]["ps_units"] != "PUPIL_AREA":
        raise ValueError("Expected EyeLink pupil area")
    result = {"time_ms": d.tx}
    for eye in EYES:
        key = f"{eye}_pupil"
        result[f"pupil_{eye}"] = d.data[key]
        result[f"valid_{eye}"] = (~d.data.mask[key] & np.isfinite(d.data[key])).astype("u1")
    return pd.DataFrame(result)


def columns(data):
    return {key: values.tolist() if key == "time" else
            json.loads(pd.Series(values).to_json(orient="values", double_precision=6))
            for key, values in data.items()}


def overview(frame, bins=950):
    """Summarize valid data only. Keep gaps and the paired L/R ratio explicit."""
    size = int(np.ceil(len(frame) / bins))
    series = {eye: frame[f"pupil_{eye}"].where(frame[f"valid_{eye}"] == 1) for eye in EYES}
    series["ratio"] = series["left"] / series["right"]
    groups = np.arange(len(frame)) // size
    summary = {"time": frame.time_ms.groupby(groups).mean()}
    for key, values in series.items():
        grouped = values.groupby(groups)
        summary[key] = grouped.median()
        if key != "ratio":
            summary[key + "Min"] = grouped.min()
            summary[key + "Max"] = grouped.max()
    return columns(summary)


def write_recording(subject, frame, info, source_hash):
    path = OUT / f"{subject}.h5"
    with h5py.File(path, "w") as file:
        file.attrs.update(recording=subject, source_sha256=source_hash,
                          pupil_measure="EyeLink area (arbitrary units)",
                          time_origin="source recording, milliseconds",
                          validity="1 = observed and unmasked", **info)
        group = file.create_group("samples")
        for column in frame:
            group.create_dataset(column, data=frame[column], chunks=True, compression="gzip")
    save_script(subject, f"window.traces['{subject}']", overview(frame))
    return dict(info, id=subject, start=frame.time_ms.iloc[0], end=frame.time_ms.iloc[-1],
                file=path.name, bytes=path.stat().st_size, sha256=digest(path),
                source_sha256=source_hash, samples=len(frame))


def corrections(d, key):
    if key == "comb":
        cleaned = (d | pp.gaze.mask_offscreen(variables=["x", "y", "pupil"], margin=8 * pp.u.ms)
                   | pp.pupil.mask_comb(width=15 * pp.u.ms, depth="3%", margin=2 * pp.u.ms))
        return {"masked": cleaned}
    if key in ("blinks", "slow_reopening"):
        detected = d | pp.pupil.blinks_detect()
        result = {"standard": detected | pp.pupil.blinks_interpolate()}
        if key == "slow_reopening":
            result["kink"] = (detected | pp.pupil.blinks_extend_kink(seed=1)
                              | pp.pupil.blinks_interpolate(method="kalman"))
        return result
    return {}


def write_specimen(frame, subject, key, number, window, corrected):
    start, end = window
    code = f"PZ{subject.split('_')[-1]}{number:02}"
    pad = 0 if key == "eye_ratio_drift" else 300
    first, last = frame.time_ms.searchsorted([start - pad, end + pad])
    part = frame.iloc[first:last]
    # A half-open window may end just beyond the last sample center.
    stop = frame.time_ms.iloc[-1] + frame.time_ms.diff().iloc[-1]
    if not len(part) or start < 0 or end > stop:
        raise ValueError(f"Window outside {subject}: {window}")
    path = OUT / f"{code}.csv"
    part.to_csv(path, index=False)
    display = {"time": part.time_ms}
    for eye in EYES:
        display[eye] = part[f"pupil_{eye}"].where(part[f"valid_{eye}"] == 1)
        for method, result in corrected.items():
            signal = f"{eye}_pupil"
            values = result.data[signal][first:last]
            mask = result.data.mask[signal][first:last]
            display[f"{method}_{eye}"] = np.where(mask, np.nan, values)
    display["ratio"] = display["left"] / display["right"]
    trace = columns(display)
    save_script(code, f"window.traces['{code}']", trace)
    # The second slow-reopening notebook uses three fast recoveries as controls.
    control = subject == "eyelink_09" and number in (1, 4, 5)
    return dict(id=code, recording=subject, signature=key, start=start, end=end,
                control=control, pad=pad, file=path.name, bytes=path.stat().st_size,
                sha256=digest(path), samples=len(part), missing=bool(part.valid_left.eq(0).any()
                or part.valid_right.eq(0).any()))


def main():
    pp.logging_set_level("ERROR")
    OUT.mkdir(parents=True, exist_ok=True)
    dataset = pp.datasets.ArtifactRecordings()
    catalog = dict(source=dataset.source, url=dataset.url, title=dataset.title,
                   revision=os.environ["ZOO_REVISION"], recordings={}, specimens=[])
    for key, artifact in pp.datasets.zoo.ARTIFACTS.items():
        for example in artifact.examples:
            subject = example.subject
            print(f"Exporting {subject} ({key})", flush=True)
            d = dataset.load(subject)
            filename = subject + ".h5"
            original = Path(dataset.local_path(filename))
            algorithm, expected = dataset.manifest[filename]["hash"].split(":")
            if digest(original, algorithm) != expected:
                raise ValueError(f"Figshare manifest mismatch for {subject}")
            frame = samples(d)
            info = dataset.recordings_info[subject]
            if not frame.time_ms.is_monotonic_increasing or d.fs != info["sampling_rate"]:
                raise ValueError(f"Check time base of {subject}")
            catalog["recordings"][subject] = write_recording(subject, frame, info, digest(original))
            corrected = corrections(d, key)
            for i, window in enumerate(example.windows, 1):
                entry = write_specimen(frame, subject, key, i, window, corrected)
                catalog["specimens"].append(entry)
    (OUT / "catalog.json").write_text(json.dumps(catalog, indent=2, allow_nan=False))
    bundle = OUT / "pupil-zoo.zip"
    with ZipFile(bundle, "w", compression=ZIP_DEFLATED) as archive:
        archive.write(OUT / "catalog.json", "catalog.json")
        for entry in [*catalog["recordings"].values(), *catalog["specimens"]]:
            archive.write(OUT / entry["file"], entry["file"])
    catalog["bundle"] = dict(file=bundle.name, bytes=bundle.stat().st_size)
    save_script("catalog", "window.catalog", catalog)


if __name__ == "__main__":
    main()
