---
id: C-005
animals:
- id: comb
  role: example
eye: right
source:
  recording: artifact-recordings/eyelink_03
  window_ms:
  - 306630.0
  - 307400.0
  context_ms: 300
aliases:
- PZ0305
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
