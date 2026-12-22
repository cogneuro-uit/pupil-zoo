# Specimen records

Each specimen has a folder named after its permanent ID. For example,
`C-123/index.md` could describe a figure-only sighting as follows.

```yaml
---
id: C-123
animals:
  - {id: comb, role: example}
eye: right
views:
  - file: views/trace.png
    software: Lab viewer
    processing: Unfiltered
    caption: The vertical axis is expanded to show the individual teeth.
    alt: Repeated narrow downward spikes in the right pupil trace.
    credit: Example contributor
    license: CC-BY-4.0
---

The burst starts just before the next trial.
```

Use the actual license and credit. Add PNG or JPEG files without embedded
metadata. Repeat entries under `views` for more pictures. The first view
represents the specimen when there are no numerical samples.

Use `animals: []` for a mystery. Each animal label has a role of `example`,
`comparison` or `uncertain`. The first example is the primary identification.
A comparison alone never counts as a positive label. Use `featured: true`
for the preferred example on an animal card. A measured trace takes precedence
over a picture on that card.

## Add samples

A figure may stand alone. Whenever samples exist, include a compact
`samples.csv` in Git. Its interactive plot is the primary view. Contributor
figures remain available in full and for side-by-side inspection.

- For standalone snippets include `measure` and `license` in
  the front matter. For example, `measure: Pupil diameter (mm)`. Include
  `tracker`, `sampling_rate` in Hz and `contributor` when known. Mark the
  artifact with `window_ms`, its start and end on the clock of the samples,
  or leave it out if the whole snippet shows the artifact. The window starts
  at the first sample or later and ends at most one sample interval (the
  median) after the last. Never combine it with `source`, which has its own.

```yaml
measure: Pupil diameter (mm)
license: CC-BY-4.0
sampling_rate: 250
window_ms: [400, 480]
```

- For an excerpt from a [registered recording](../recordings/README.md),
  add the following front matter. Include all samples in the half-open
  interval from start minus context to end plus context. Use the parent
  recording's clock. Multiple specimens can reference the same recording.
  For long effects choose representative excerpts and use the parent
  timeline to show the full time course.

```yaml
source:
  recording: session_01
  window_ms: [1200, 2100]
  context_ms: 300
```

- For an excerpt from a file in someone else's archive, reference the file
  under `source.external` instead, following
  [archive-file.json](../../schemas/archive-file.json). `window_ms` is
  required and on that file's clock. Give `measure` and, when known,
  `tracker` and `sampling_rate` as for standalone snippets. The license of
  the file is the license of the specimen, so leave out `license`. `download`
  and `description` are optional.

```yaml
source:
  external:
    url: https://doi.org/10.6084/m9.figshare.123   # citable landing page
    download: https://ndownloader.figshare.com/files/456
    file: rec.h5
    bytes: 52341234
    sha256: 59d09d92ebd0cd6c75022e8dfee3810ecbbd9ed5b8fbeb93ed06e027e1f50aa9
    format: zoo-hdf5
    license: CC-BY-4.0
    description: 1 h attention task, both eyes
  window_ms: [12300, 12900]
  context_ms: 2000
```

Use `time_ms,pupil_left,valid_left,pupil_right,valid_right` as CSV columns.
Omit the two columns of an unrecorded eye. Use strictly increasing times.
A validity flag of 1 indicates a measured unmasked value. Use 0 for missing
or masked samples. A blank pupil cell always needs a 0 flag.

## Other signals and events

Other signals help to judge where an artifact comes from: gaze position,
luminance, head distance, eyelid openness or anything else measured at the
same samples. Add them as extra columns to `samples.csv`, leaving missing
values blank, and declare each with a label and unit. Signals with the same
unit share a panel below the pupil trace.

```yaml
channels:
  gaze_x_right: {label: Gaze x (right), unit: px}
  gaze_y_right: {label: Gaze y (right), unit: px}
```

Stimulus onsets, trial markers or saccades go into `events.csv` with the
columns `time_ms,label`. They appear as dashed vertical lines.

## Corrections

Specimens show the measured signal only. Corrected or interpolated traces,
and the code that produces them, belong in an artifact's
[resources](../animals/README.md#code-and-resources).

The [input schema](../../schemas/specimen.json) defines the front matter.
