# Public dataset registry

Use one folder per dataset. See [the first Pupil Zoo release](artifact-recordings/)
for a complete example. Only include public sources with permission to share
the excerpts and previews. Keep large files in a research archive.

## Dataset record

In `example-study/index.md`, add front matter and then describe the source.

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

Use `ownership: zoo` for recordings curated and deposited by the zoo.
Keep the original citation and file format for third-party sources.

## Source manifest

Add `manifest.yaml`. Pin the release and record the size and SHA-256 of
each file. For Figshare use its numeric file IDs. For example, the manifest
entry for the slow blink recording is as follows.

```yaml
provider: figshare
article: 35397454
version: 1
files:
  eyelink_02.h5:
    file_id: 72773314
    bytes: 1205221
    sha256: 59d09d92ebd0cd6c75022e8dfee3810ecbbd9ed5b8fbeb93ed06e027e1f50aa9
```

For another archive use `provider: https`, omit `article` and replace
`file_id` with `url` pointing to the direct public HTTPS download. Use
simple filenames without directory separators. Dataset downloads include
all listed files, including readmes. A specimen download retrieves only
the source file referenced by its parent.

## Recording and overview

Add one YAML file per recording under `recordings/`. Use a unique lowercase
ID for the filename and the `id` field. The `file` must match a manifest key.
See [eyelink_02.yaml](artifact-recordings/recordings/eyelink_02.yaml).
Include the first and last sample times in milliseconds, rate in Hz, units,
eye channels and prior processing. Mark a complete session as `session`
and a partial recording as `excerpt`.

Name the file `format`. Zoo releases use `zoo-hdf5`, described in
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

## Publish a zoo release

Zoo-owned datasets are released as zoo HDF5 files with a generated README.
It combines the general reading guide with a table of the recordings, the
specimen windows and the citation from `index.md` and `manifest.yaml`. Set
the new `version` and DOI there first. Then assemble the release from the
verified cache.

```sh
python tools/fetch.py artifact-recordings
python -m tools.release artifact-recordings release/
```

Upload the contents of `release/`. After publishing, record the new file
IDs, sizes and checksums in `manifest.yaml`.
