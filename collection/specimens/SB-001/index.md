---
id: SB-001
animals:
- id: slow-blink
  role: example
eye: both
source:
  recording: artifact-recordings/eyelink_02
  window_ms:
  - 2990.0
  - 3800.0
  context_ms: 300
featured: true
aliases:
- PZ0201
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
