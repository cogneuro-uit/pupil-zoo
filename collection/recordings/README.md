# Recordings

A recording is one file in a public research archive, with the details
the zoo needs to show its timeline and cut specimens from it. Use one YAML
file per recording and a small timeline beside it, both named after a unique
lowercase ID. See [eyelink_02.yaml](eyelink_02.yaml) for a complete example.
Only register public files with permission to share the excerpts and previews.
Keep the files themselves in the archive. Visitors download them from there.

To use a single file from someone else's archive, reference it from the
specimen instead (see [specimens](../specimens/README.md#add-samples)).
Register it here only when the zoo should show the whole recording.

## Archive details

Each recording names its file in the archive, following
[archive-file.json](../../schemas/archive-file.json).

```yaml
file: eyelink_02.h5
format: zoo-hdf5
url: https://doi.org/10.6084/m9.figshare.35397454   # citable landing page
download: https://ndownloader.figshare.com/files/72773314   # direct download
bytes: 1205221
sha256: 59d09d92ebd0cd6c75022e8dfee3810ecbbd9ed5b8fbeb93ed06e027e1f50aa9
license: CC BY 4.0
authors: [Matthias Mittner]
```

Zoo recordings live on Figshare. Upload the zoo HDF5 files together with
[the fixed README](../../docs/deposit-README.md) and publish the item. Then
link the recordings to its latest public version.

```sh
python -m tools.register 35397454
```

This writes the archive details of every recording whose file is in the
item. A new `.h5` file gets a recording stub named after it. New files are
downloaded into the cache once to record their SHA-256. To add recordings
later, upload them to the same item, publish it again and rerun the command.
For another archive, write the archive details by hand. Use a direct public
HTTPS download and record its size and SHA-256.

## Curated details

Add a description, the tracker, the first and last sample times in
milliseconds, rate in Hz, measure, eye channels and prior processing. Mark
a complete session as `session` and a partial recording as `excerpt`.

Declare additional sample columns under `channels` as for
[specimens](../specimens/README.md#other-signals-and-events). In a zoo
HDF5 file, give each of them a `unit` attribute. Name gaze columns
`gaze_x_<eye>` and `gaze_y_<eye>`. Put markers in an `events` group with
`time_ms` and `label`, and describe the setup in a `setup` group, one value
per HDF5 dataset with a `unit` attribute (a list for mixed units), for example
`screen_resolution` in px or `physical_screen_size` in mm. Name the file `format`.
Zoo releases use `zoo-hdf5`, described in
[How to open a recording](../../docs/recordings.md). Third-party files keep
their original format. Each format needs a reader in `READERS` in
[export.py](../../export.py) that returns the columns of the
[specimen CSV](../specimens/README.md) in recording time. The build rejects
formats without a reader. The tests use the reader to compare every
preview and excerpt with the cached original.

## Timeline and excerpts

Store a small timeline under the same name with a `.json` extension, and
cut specimen excerpts from the same samples. From the repository root, this
Python example prepares both after `python tools/fetch.py eyelink_02`.

```python
import json
from pathlib import Path
from export import excerpt, overview, read_recording

frame = read_recording(Path("data/recordings/eyelink_02/eyelink_02.h5"), "zoo-hdf5")
preview = overview(frame)
Path("eyelink_02.json").write_text(json.dumps(preview, separators=(",", ":")) + "\n")
excerpt(frame, 2990, 3800, pad=300).to_csv("samples.csv", index=False)
```

Move the timeline beside the YAML and the excerpt into its specimen folder.
Add at least one specimen per recording.
