# Pupil Zoo recordings

These files belong to the Pupil Zoo, a visual field guide to artifacts in
pupillometry data. The Pupil Zoo website,
<https://cogneuro-uit.github.io/pupil-zoo/>, shows each recording with its
specimens and explains how to open the files in Python, MATLAB and R.

Each `.h5` file is a zoo HDF5 recording. The group `samples` holds
`time_ms` and, for each recorded eye, `pupil_<eye>` and `valid_<eye>`.
Use only samples where `valid_<eye>` is 1. The file attribute
`pupil_measure` gives the units, and further attributes name the tracker,
the sampling rate and a short description.

Please cite this item with the authors, license and DOI shown on this page.
