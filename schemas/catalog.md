# Pupil Zoo catalog v3

A client reads `data/catalog.json` relative to the website, or `catalog.json`
at the root of the downloaded collection ZIP. Resolve file names relative to
the manifest. Both representations use the same UTF-8 JSON. Check
`schema_version` before reading. Version 3 clients can ignore additional fields.

| Field | Meaning |
|---|---|
| `animals` | Dictionary keyed by permanent ID, with title, subtitle, aliases and the article as markdown in `description`. `resources` maps resource IDs to title, description, kind, optional language and author, and `url`. Files in the repository also have `file`, `raw` and, for notebooks, `viewer`. |
| `repository` | URL of the zoo's source repository. |
| `datasets` | Citation, ownership, license and source manifest with version and file locations. |
| `recordings` | Dictionary keyed by recording ID. Includes dataset ID, file `format` (`zoo-hdf5` or a third-party format), measurement units, processing notes, sampling rate in Hz and remote file details. |
| `specimens` | Array of observations with stable `id`, `animals`, `kind`, `recording` (nullable), `views` and `results`. |

Version 3 replaces method results with contributed overlays. Version 2
separated local specimens from remote recordings. Resolve recording assets
via their absolute `url`. Only the specimen assets are in the ZIP.
Animal-specific accession numbers such as `SB-001` replace the original
identifiers. Accept entries from `aliases` when resolving existing links.

Use `animals[].id` and `animals[].role` for label queries. The first positive
label is also available as `signature`. Comparisons may be positive for one
animal and negative for another. Never parse meaning from specimen numbers.

- A `trace` specimen includes a CSV asset, available eyes and measurement
  units. For a parent recording, extract timestamps in the half-open interval
  `[start - pad, end + pad)` milliseconds on that recording’s clock. Standalone
  snippets use their first and last sample centers as display bounds.
- An `image` specimen has one or more views and no numerical asset. It must
  be excluded from numerical benchmarks. Figures can also accompany traces.
- Each recording, trace, figure or overlay has `file`, `bytes` and `sha256`.
  A specimen’s `overlays` dictionary is keyed by overlay name and includes
  `label`, `description` and optionally `contributor` and `link`.
  A `link` is always an absolute URL. Resource links are resolved.
- A specimen’s `channels` dictionary maps extra CSV columns to `label` and
  `unit`. `events` lists markers with `time_ms` and `label`.
  Validate hashes before using assets. Preserve the validity flags.
- The browser’s JavaScript previews are for display. Read the canonical
  CSV or HDF5 assets for analysis. See the [column layout](../collection/specimens/README.md).
