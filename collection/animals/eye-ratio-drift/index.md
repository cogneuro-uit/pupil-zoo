---
id: eye-ratio-drift
title: Eye-ratio drift
subtitle: A changing left–right pupil ratio
aliases:
- eye ratio drift
- binocular drift
- drifting eye ratio
eye: ratio
related: slow-blink
prefix: ERD
resources:
  eye-ratio-drift-pypillometry:
    title: Exploring and merging drifting eyes
    description: The difference between the eyes over time, merging with a local offset and
      a binocular model, and simulated drift, in pypillometry.
    kind: notebook
    language: Python
    author: Matthias Mittner
    file: resources/explore-and-merge.ipynb
---

The two pupils can rise and fall together while the ratio of their measured areas changes. A ratio above 1 means the left pupil measures larger. Below 1, the right measures larger.

## Possible origins

Head angle, uneven lighting and lid position are possible explanations. Check head position, illumination and eye video if available. The source recordings leave this question open.

Gaze position alone changes the measured size. The camera sees the pupil at an angle that depends on where the eye points, and the image is foreshortened. In the simplest geometric model, the measured area scales with the cosine of the angle $\theta$ between the eye-to-camera axis and the eye-to-target axis, $A_\text{measured} \approx A \cos\theta$ [@hayes2016]. Each eye views the camera from a different angle, so a shift in gaze can change the two measurements differently.

## Approaches

Inspect both eyes separately before merging them. A locally adjusted offset can help combine the signals, but may obscure a real difference. Keep the individual channels for sensitivity checks. The [eye-ratio notebook](resource:eye-ratio-drift-pypillometry) follows the difference between the eyes and compares both ways of merging them with pypillometry.

## Open questions

Why does the larger pupil switch sides? Recordings with gaze position, head position and illumination would help to separate the explanations.

## Keeper’s notes

Which eye measures larger can change over time. Compare the beginning and end of the recording and look at the entire time course.
