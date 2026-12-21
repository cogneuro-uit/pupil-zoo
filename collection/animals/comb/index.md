---
id: comb
title: Comb
subtitle: A burst of narrow, repeated dips
aliases:
- combs
- comb pattern
- comb artifact
eye: right
related: blink
prefix: C
resources:
  comb-pypillometry:
    title: Masking off-screen gaze and comb teeth
    description: Masking of off-screen gaze and of the comb's teeth in a recording with gaze, and
      simulated comb artifacts, in pypillometry.
    kind: notebook
    language: Python
    author: Matthias Mittner
    file: resources/mask-offscreen-and-comb.ipynb
---

A burst of narrow drops and gaps makes a row of teeth in the right pupil trace. Zoom in to see individual teeth, then compare the other eye.

## Possible origins

Coincident off-screen gaze can point to intermittent tracking loss. The pupil trace alone cannot establish the cause.

## Lookalikes

A [blink](#animal/blink) produces one wide gap with steep flanks. A comb produces many narrow ones in quick succession, often in one eye only.

## Approaches

Mask samples around off-screen gaze and dips far below the recent local maximum. Inspect the remaining gaps before deciding whether to interpolate.

The [comb notebook](resource:comb-pypillometry) masks off-screen gaze and the teeth in `eyelink_03` with pypillometry.

## Keeper’s notes

A low-pass filter can turn a series of tiny dips into one convincing long dip. Inspect the individual samples first.
