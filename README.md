# Pupil Zoo

A standalone field guide to pupillometry artifacts. Meet the [Blink](collection/animals/blink/index.md),
[Slow blink](collection/animals/slow-blink/index.md), [Comb](collection/animals/comb/index.md)
and [Drift](collection/animals/drift/index.md).

## Open the zoo

Open `_site/index.html` in a browser after building. Everything needed for
browsing, plotting and downloads is inside that folder. A specimen with samples
opens on the interactive trace. A contributor can include their own figure
alongside it, or submit a picture alone.

## Build from local files

Use Python 3.11 or newer and Quarto. Install the build dependencies once,
then build offline from the repository root.

```sh
python -m pip install -r requirements.txt
./build.sh
python -m unittest -v
```

- `./build.sh` renders the local collection into `_site/`. Keep it private.
- `./build.sh --public` builds a separate `_public/` using the reviewed records
  in `collection/`. It skips the private collection even on a keeper’s machine.
- `./build.sh --web-only` refreshes the interface using a previous local catalog.
  Run a full build whenever measurements or editorial content change.

The build reads local files only. No sibling checkout, Figshare token or
pypillometry installation is required. The original method results are saved
as separate CSVs. Their descriptions retain the software revision and settings.

## Where to work

| Location | Contents |
|---|---|
| [collection/animals](collection/animals) | Stable animal IDs, common names, aliases, field marks and interpretations |
| [collection/specimens](collection/specimens) | Reviewed observations with optional CSV, contributor figures and saved results |
| [collection/datasets](collection/datasets) | Dataset citations and recording metadata |
| [collection/methods](collection/methods) | Provenance and settings for saved comparisons |
| `data/private/` | Local collection records with the same layout, excluded from Git |
| `data/recordings/<dataset>/` | Local, checksum-verified HDF5 files, excluded from Git |
| [web](web) | Quarto page, plots, navigation and artwork |
| [schemas](schemas) | Specimen validation and the catalog contract for external clients |

The seven inherited recordings, 27 windows and their method outputs are
private. Back up **both** parts of `data/` with the checkout to retain them.
A fresh clone contains the field guide and any cleared contributions. It
does not contain private samples. A clean public build can therefore have
animal descriptions before any specimens are released.

See [Contributing](CONTRIBUTING.md) and the [catalog contract](schemas/catalog.md).
