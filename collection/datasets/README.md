# Datasets and recordings

Each dataset has a directory named after its ID. In `example-study/index.md`
use YAML front matter followed by a description of the data and any restrictions.

```yaml
---
id: example-study
title: Example study
source: archive identifier and version
url: https://example.org/study
access: public
license: specify the actual reuse terms
---
```

Keep private records under `data/private/datasets/` with `access: private`.
Place the corresponding recording file under
`data/recordings/example-study/session_01.h5`. The file must be present
before building. Only reference cleared files from public metadata.

In `example-study/recordings/session_01.yaml` use the following fields.

```yaml
id: session_01
title: A long session
tracker: Tracker model
sampling_rate: 100
scope: session
measure: Pupil diameter (mm)
description: Entire session, downsampled to 100 Hz.
file: session_01.h5
sha256: replace with the digest of the HDF5 file
```

Recording IDs are globally unique lowercase identifiers. Use `scope: excerpt`
for a partial recording and `scope: session` for a full session. Record any
prior processing. If converted, include `source_sha256` for the upstream file.
Each HDF5 file contains plain one-dimensional arrays under `/samples`,
one per [CSV column](../specimens/README.md). Remove any identifying attributes
before contributing. Reference each recording from at least one specimen.
