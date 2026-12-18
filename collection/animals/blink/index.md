---
id: blink
title: Blink
subtitle: Brief pupil loss with steep flanks
aliases:
- blinks
- isolated blink
eye: both
related: slow-blink
prefix: B
resources:
  blink-pypillometry:
    title: Detecting and interpolating blinks
    description: Blink detection and interpolation in a recording with clear blinks, and simulated
      blinks, in pypillometry.
    kind: notebook
    language: Python
    author: Matthias Mittner
    file: resources/detect-and-interpolate.ipynb
---

Look for the flanks. The measured area falls sharply as the lid closes, disappears briefly and rises sharply as the eye reopens. A gap alone is insufficient to identify a blink.

## Possible origins

An eyelid crossing the pupil can shrink the visible area before tracking stops. Simultaneous gaps support a blink interpretation. Check a blink channel or eye video when available.

## Consequences

Low samples left at the edges of a bridged blink pull averages down. In a baseline window they distort every later value of the trial [@mathot2018].

## Approaches

Inspect the samples at both edges before interpolating. Bridging only missing samples can leave the low measurements on either side in the signal.

The [blink notebook](resource:blink-pypillometry) detects and interpolates the blinks of `eyelink_01` with pypillometry.

Published preprocessing guidelines describe how to mark samples around blinks and bridge the gaps [@kret2019; @mathot2018]. Residual blink distortions in a baseline period bias divisive baseline correction more strongly than subtractive correction [@mathot2018].

## Keeper’s notes

The highlighted interval is the curator’s viewing window. The actual loss of tracking is shorter.
