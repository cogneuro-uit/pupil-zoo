# Public dataset registry

Use one folder per dataset. See [artifact-recordings](artifact-recordings/)
for a complete example. Only include public sources with permission to share
the excerpts and previews. Keep large files in a research archive. Visitors
download through the website, so the archive only needs to store the files.

## Register a Figshare item

Zoo recordings live on Figshare. Upload the zoo HDF5 files together with
[the fixed README](../../docs/deposit-README.md) and publish the item. Then
register its latest public version.

```sh
python -m tools.register artifact-recordings 35397454
```

This writes `index.md` with title, authors, license and DOI, and
`manifest.yaml` with file IDs, sizes and SHA-256 checksums. New files are
downloaded into the cache once. To add recordings later, upload them to the
same item, publish it again and rerun the command. Keep the description in
`index.md` up to date by hand. For third-party items add `--third-party`.
Items with other authors or another license need their own dataset.

## Other archives

For another archive, write both files by hand. In `example-study/index.md`,
add front matter and then describe the source.

```yaml
---
id: example-study
title: Example study
authors: [Example Author]
url: https://example.org/study
access: public
ownership: third-party
license: specify the actual reuse terms
---
```

Keep the original citation and file format for third-party sources.
Add `manifest.yaml`. Pin the release and record the size and SHA-256 of
each file with a direct public HTTPS download URL. Use simple filenames
without directory separators.

```yaml
provider: https
version: "2024-05"
files:
  sub01.edf:
    url: https://example.org/data/sub01.edf
    bytes: 1205221
    sha256: 59d09d92ebd0cd6c75022e8dfee3810ecbbd9ed5b8fbeb93ed06e027e1f50aa9
```

Dataset downloads include all listed files, including readmes. A specimen
download retrieves only the source file referenced by its parent.

## Recording and overview

Add one YAML file per recording under `recordings/`. Use a unique lowercase
ID for the filename and the `id` field. The `file` must match a manifest key.
See [eyelink_02.yaml](artifact-recordings/recordings/eyelink_02.yaml).
Include the first and last sample times in milliseconds, rate in Hz, units,
eye channels and prior processing. Mark a complete session as `session`
and a partial recording as `excerpt`.

Declare additional sample columns under `channels` as for
[specimens](../specimens/README.md#other-signals-and-events). In a zoo
HDF5 file, give each of them a `unit` attribute. Name gaze columns
`gaze_x_<eye>` and `gaze_y_<eye>`. Put markers in an `events` group with
`time_ms` and `label`, and describe the setup in a `setup` group, one value
per dataset with a `unit` attribute (a list for mixed units), for example
`screen_resolution` in px or `physical_screen_size` in mm. Name the file `format`. Zoo releases use `zoo-hdf5`, described in
[How to open a recording](../../docs/recordings.md). Third-party files keep
their original format. Each format needs a reader in `READERS` in
[export.py](../../export.py) that returns the columns of the
[specimen CSV](../specimens/README.md) in recording time. The build rejects
formats without a reader. The tests use the reader to compare every
preview and excerpt with the cached original.

Store a small timeline under the same name with a `.json` extension, and
cut specimen excerpts from the same samples. From the repository root, this
Python example prepares both after `python tools/fetch.py eyelink_02`.

```python
import json
from pathlib import Path
from export import excerpt, overview, read_recording

frame = read_recording(Path("data/recordings/artifact-recordings/eyelink_02.h5"),
                       "zoo-hdf5")
preview = overview(frame)
Path("eyelink_02.json").write_text(json.dumps(preview, separators=(",", ":")) + "\n")
excerpt(frame, 2990, 3800, pad=300).to_csv("samples.csv", index=False)
```

Move the timeline beside the YAML and the excerpt into its specimen folder.
Add at least one specimen per recording.
