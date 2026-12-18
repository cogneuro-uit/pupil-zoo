---
id: C-003
animals:
- id: comb
  role: example
eye: right
source:
  recording: artifact-recordings/eyelink_03
  window_ms:
  - 176860.0
  - 178110.0
  context_ms: 300
aliases:
- PZ0303
overlays:
  masked:
    label: After masking
    description: Samples left after masking off-screen gaze (8 ms margin) and comb dips (15
      ms wide, 3 % deep, 2 ms margin) in pypillometry. Hide the measured trace to see what remains.
    link: https://ihrke.github.io/pypillometry/
channels:
  gaze_x_right:
    label: Gaze x (right)
    unit: px (screen 1920 × 1200)
  gaze_y_right:
    label: Gaze y (right)
    unit: px (screen 1920 × 1200)
---
