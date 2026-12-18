---
id: B-008
animals:
- id: blink
  role: example
- id: slow-blink
  role: comparison
eye: both
source:
  recording: artifact-recordings/eyelink_09
  window_ms:
  - 293660.0
  - 294420.0
  context_ms: 300
aliases:
- PZ0905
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
