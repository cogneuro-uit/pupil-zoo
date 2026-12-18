# Pupil Zoo

A local, visual field guide to pupillometry artifacts. Open **`_site/index.html`**
in a browser after building. The pages, plots and downloads work directly from
disk. Keep the whole `_site/` folder together.

Start with **Gap with a slow recovery** and enable the two correction overlays.
Try **Drifting left–right ratio** for a long recording, then switch from the
ratio to both eyes. **Recordings** lists each window and offers CSV excerpts,
pupil-only HDF5 files, a manifest and a combined ZIP. **Report a sighting**
creates a local Markdown draft for a future GitHub issue.

## Build locally

Run `./build.sh` in this directory. It needs Quarto, Git, tar, a Python with
Plotly installed, and a Python 3.11+ environment with the pypillometry
dependencies, including NumPy, pandas, PyYAML and h5py.

- The build reads a pinned revision of `feat/artifact-zoo` from the sibling
  `../pypillometry` Git repository. Set `PYPIL_REPO` to use another clone.
  It extracts source files into ignored local storage, leaving the checkout alone.
- The exporter defaults to `~/miniconda3/envs/pypil/bin/python` if available,
  then `python`. Set `PYPIL_PYTHON` to choose an interpreter. The web step
  uses the current `python` for the offline Plotly.js bundle.
- The pypillometry dataset loader reuses its cache and reads the Figshare
  credential from `~/.config/figshare/token` for private downloads when needed.
  Source checksums are checked against the cached dataset manifest.
- Run `./build.sh --web-only` after changes under `web/`. Run
  `python -m unittest -v` with NumPy and h5py to verify the generated exports.

## Working with the collection

Edit `web/exhibits.js` for editorial text and the featured windows. The
Quarto page provides the navigation and entrance. The app loads specimen and
recording plots on demand. The gallery and detail pages use the same records.

The source item is private. Keep `_site/` and exported files local.
Only pupil area, timestamps and validity flags enter the HDF5 sample arrays.
The source file may itself be an excerpt or a processed recording. See each
recording description and the SHA-256 hashes in `_site/data/catalog.json`.

Each CSV uses the recording time axis in milliseconds and a half-open
interval, padded on each side by the manifest's `pad` value. A validity
flag of 0 takes precedence over any stored numeric measurement. The HDF5
group `/samples` has one 1-D array per CSV column. The plots hide invalid
samples. The long overviews summarize up to 950 equal-sample-count bins,
with median paired ratios or median areas and their min–max ranges.
Method overlays use the full parent recording for context.

The two numeric pairs in a specimen ID refer to the source recording
and its one-based window number in the pinned catalog. Preserve those
mappings if the source revision or window order changes.
