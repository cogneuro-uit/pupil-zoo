---
id: SB-004
animals:
- id: slow-blink
  role: example
eye: both
source:
  recording: artifact-recordings/eyelink_02
  window_ms:
  - 42270.0
  - 43070.0
  context_ms: 300
aliases:
- PZ0204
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
