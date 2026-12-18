---
id: B-007
animals:
- id: blink
  role: example
- id: slow-blink
  role: comparison
eye: both
source:
  recording: artifact-recordings/eyelink_09
  window_ms:
  - 231860.0
  - 232470.0
  context_ms: 300
aliases:
- PZ0904
overlays:
  standard:
    label: Cubic interpolation
    description: Blinks detected and bridged by cubic interpolation with the default settings
      of pypillometry.
    link: https://ihrke.github.io/pypillometry/
  kink:
    label: Kink-extended + Kalman
    description: Blink masks extended until the slope settles at the join, then bridged with
      a Kalman smoother in pypillometry.
    link: https://ihrke.github.io/pypillometry/
---

Fast recovery in this blink. Compare with windows 2, 3 and 6 in the same recording.
