# Specimen records

Each specimen has a folder named after its permanent ID. For example,
`PZ1234/index.md` could describe a figure-only sighting as follows.

```yaml
---
id: PZ1234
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

Choose one source. Both options support figures.

- Add `samples.csv` beside `index.md` and include `measure` and `license` in
  the front matter. For example, `measure: Pupil diameter (mm)`. Include
  `tracker`, `sampling_rate` in Hz and `contributor` when known.
- Reference a recording with the following front matter. Omit `window_ms`
  for its entire time span. Individual windows on the same recording share
  that recording ID.

```yaml
source:
  recording: example-study/session_01
  window_ms: [1200, 2100]
  context_ms: 300
```

Use `time_ms,pupil_left,valid_left,pupil_right,valid_right` as CSV columns.
Omit the two columns of an unrecorded eye. Use strictly increasing times.
A validity flag of 1 indicates a measured unmasked value. Use 0 for missing
or masked samples. A blank pupil cell always needs a 0 flag.

Optional `results/<method>.csv` files contain `time_ms` and the corresponding
pupil columns at exactly the same timestamps including context. Leave rejected
samples blank. Document the method in `collection/methods/<method>.md`.
The [input schema](../../schemas/specimen.json) defines the front matter.
