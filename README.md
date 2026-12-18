# Pupil Zoo

A visual field guide to pupillometry artifacts, online at
<https://cogneuro-uit.github.io/pupil-zoo/>. Start with a
[Blink](collection/animals/blink/index.md), [Slow blink](collection/animals/slow-blink/index.md),
[Comb](collection/animals/comb/index.md) or [Eye-ratio drift](collection/animals/eye-ratio-drift/index.md).

The zoo's own recordings are stored in a
[Figshare dataset](https://doi.org/10.6084/m9.figshare.35397454).
See [How to open a recording](docs/recordings.md) for beginner examples
in Python, MATLAB and R.

## Open the zoo

With Python 3.11 or newer and Quarto installed, run the following from the repository root.

```sh
python -m pip install -r requirements.txt
./build.sh
```

Open `_site/index.html` in a browser. The interactive traces, correction overlays,
contributor figures and recording timelines work offline. Keep the generated
folder together. The **Specimens ZIP** contains excerpts and the catalog.
Use **Recording HDF5** for the full available time series on Figshare.

A clean clone contains everything needed to build the guide after installing
dependencies. The build works without credentials or a sibling checkout.
Use `./build.sh --web-only` to reuse generated data after interface edits.
Use `./build.sh --public` to render the same shareable collection to `_public/`.

## Download source data

Choose one of these commands. Only PyYAML and the Python standard library are
needed for the downloader.

```sh
python tools/fetch.py SB-001                # Parent of the slow blink
python tools/fetch.py eyelink_02            # Same recording by name
python tools/fetch.py artifact-recordings   # All ten files in the deposit
python tools/fetch.py --all                 # Every registered source
python tools/fetch.py --status              # Local checks only
```

Downloads go to `data/recordings/<dataset>/`, outside Git. Pass `--cache DIR`
to choose another location. The downloader verifies sizes and SHA-256
checksums, skips matching files and replaces stale files only after successful
verification. Run `python -m unittest -v` after building. With the original
files cached, the tests also compare every excerpt and timeline to its parent.

## How the collection works

| Location | Contents |
|---|---|
| [Animals](collection/animals) | Common names, prefixes, field marks and interpretations |
| [Specimens](collection/specimens) | Observations with CSV excerpts, figures and contributed overlays |
| [Datasets](collection/datasets) | Versioned manifests, citations and lightweight recording previews |
| [Catalog specification](schemas/catalog.md) | Machine-readable interface for external clients |
| [Web](web) | Quarto page, plots, navigation and artwork |

[Report a sighting or contribute a specimen](CONTRIBUTING.md).

## Data credit

Each dataset names its authors, license and DOI under "Data & sources" on the Specimens page.
The zoo's own recordings are by Matthias Mittner, licensed under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) and citable as
[DOI 10.6084/m9.figshare.35397454](https://doi.org/10.6084/m9.figshare.35397454).
Other contributions carry their own credits and reuse terms.

## License

Code: [MIT](LICENSE). Articles, specimens and documentation:
[CC BY 4.0](LICENSE-content.md), unless a contribution states its own terms.
