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

Store a small timeline under the same name with a `.json` extension.
From the repository root, this Python example generates the timeline
after `python tools/fetch.py eyelink_02`.

```python
import json
from pathlib import Path
from export import overview, read_recording

recording = Path("data/recordings/artifact-recordings/eyelink_02.h5")
preview = overview(read_recording(recording))
Path("eyelink_02.json").write_text(json.dumps(preview, separators=(",", ":")) + "\n")
```

Move the result beside the YAML. For a third-party format, read the
measurements in its own software and prepare an equivalent preview.
Provide the samples in recording time, using the same columns as the
[specimen CSV](../specimens/README.md). Use the median per eye with min/max
ranges in up to 950 bins and the median of paired left/right ratios when
available. Add at least one specimen per recording.
