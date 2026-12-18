---
id: B-002
animals:
- id: blink
  role: example
eye: both
source:
  recording: artifact-recordings/eyelink_01
  window_ms:
  - 96070.0
  - 96400.0
  context_ms: 300
aliases:
- PZ0102
overlays:
  standard:
    label: Cubic interpolation
    description: Blinks detected and bridged by cubic interpolation with the default settings
      of pypillometry.
    link: https://ihrke.github.io/pypillometry/
---
