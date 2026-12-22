# Pupil Zoo catalog v4

A client reads `data/catalog.json` relative to the website, or `catalog.json`
at the root of the downloaded collection ZIP. Resolve file names relative to
the manifest. Both representations use the same UTF-8 JSON. Check
`schema_version` before reading. Version 4 clients can ignore additional fields.

| Field | Meaning |
|---|---|
| `animals` | Dictionary keyed by permanent ID, with title, subtitle, aliases and the article as markdown in `description`. `resources` maps resource IDs to title, description, kind, optional language and author, and `url`. Files in the repository also have `file`, `raw` and, for notebooks, `viewer`. |
| `repository` | URL of the zoo's source repository. |
| `recordings` | Dictionary keyed by recording ID. Each is a file in a public archive: `file`, `format` (`zoo-hdf5` or a third-party format), citable landing page `url`, direct `download`, `bytes`, `sha256`, `license` and `authors`. Also includes measurement units, processing notes and sampling rate in Hz. |
| `specimens` | Array of observations with stable `id`, `animals`, `kind`, `recording` (nullable), `source` (nullable) and `views`. |

Version 4 drops datasets: each recording carries its own archive details,
and `url` is the landing page, with the file at `download`. Version 3 links
corrections as artifact resources instead of including processed traces.
Version 2 separated local specimens from remote recordings. Only the
specimen assets are in the ZIP.
Animal-specific accession numbers such as `SB-001` replace the original
identifiers. Accept entries from `aliases` when resolving existing links.

Use `animals[].id` and `animals[].role` for label queries. The first positive
label is also available as `signature`. Comparisons may be positive for one
animal and negative for another. Never parse meaning from specimen numbers.

- A `trace` specimen includes a CSV asset, available eyes and measurement
  units. For a parent recording, extract timestamps in the half-open interval
  `[start - pad, end + pad)` milliseconds on that recording’s clock.
- In a standalone snippet, `start` and `end` are the marked window
  (`window_ms`) on the snippet’s own clock, and `pad` is the larger distance
  from the window to either end of the snippet. Without a marked window they
  are the first and last sample centers and `pad` is 0. All samples in the
  CSV belong to the specimen.
- `duration_ms` is the length of the CSV asset, from the first sample to one
  median sample interval after the last.
- A specimen cut from a file outside the catalog has `recording: null` and
  the file in `source.external`, with the same archive details as a
  recording (`authors` optional). `start`, `end` and `pad` are on that
  file’s clock, and the specimen’s `license` is the file’s license.
- An `image` specimen has one or more views and no numerical asset. It must
  be excluded from numerical benchmarks. Figures can also accompany traces.
- Each recording, trace or figure has `file`, `bytes` and `sha256`.
- A specimen’s `channels` dictionary maps extra CSV columns to `label` and
  `unit`. `events` lists markers with `time_ms` and `label`.
  Validate hashes before using assets. Preserve the validity flags.
- The browser’s JavaScript previews are for display. Read the canonical
  CSV or HDF5 assets for analysis. See the [column layout](../collection/specimens/README.md).
