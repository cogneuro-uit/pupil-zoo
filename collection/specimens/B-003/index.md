---
id: B-003
animals:
- id: blink
  role: example
eye: both
source:
  recording: artifact-recordings/eyelink_01
  window_ms:
  - 111200.0
  - 111540.0
  context_ms: 300
aliases:
- PZ0103
overlays:
  standard:
    label: Cubic interpolation
    description: Blinks detected and bridged by cubic interpolation with the default settings
      of pypillometry.
    link: https://ihrke.github.io/pypillometry/
---
