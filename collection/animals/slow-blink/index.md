---
id: slow-blink
title: Slow blink
subtitle: Blink with a slow reopening
aliases:
- slow blinks
- slow reopening
- prolonged blink offset
eye: left
related: blink
prefix: SB
resources:
  slow-blink-pypillometry:
    title: Extending blinks over a slow reopening
    description: Standard interpolation, adaptive margins and the kink heuristic with Kalman
      interpolation, and simulated slow reopenings, in pypillometry.
    kind: notebook
    language: Python
    author: Matthias Mittner
    file: resources/extend-and-interpolate.ipynb
---

The closing flank is steep, as in an ordinary blink. The opening flank extends for hundreds of milliseconds after the tracker starts measuring the pupil again.

## Possible origins

The lid may still cover part of the pupil as it opens. A synchronized eye video could distinguish lid movement from difficulty reacquiring the pupil.

## Lookalikes

An ordinary [blink](#animal/blink) recovers within a few samples. Compare the opening flank of several blinks in the same recording before deciding.

## Approaches

Compare standard interpolation with a longer mask. The kink detector extends individual blinks when the slope changes sharply at the join. A smoother line alone cannot tell us which estimate is closer to the true pupil size. The [slow-blink notebook](resource:slow-blink-pypillometry) compares these approaches with pypillometry.

## Keeper’s notes

Compare fast and slow blinks from the same recording. An interpolation margin that suits one blink can leave a dip after another.
