# How to open a Pupil Zoo recording

Every recording published by the Pupil Zoo uses the same simple HDF5
layout, whatever tracker produced it. The same few lines of code therefore
open any of them. The examples use **eyelink_02.h5** from the
[first Pupil Zoo dataset](https://doi.org/10.6084/m9.figshare.35397454).
Download it and put it in the folder where you run your code. For another
recording, change the file name and the time window. You only need one of
the three languages.

## What is in the file?

Think of an HDF5 file as a folder of columns. The folder called
`samples` contains columns of the same length. The first value of each
column belongs to the first sample, and so on.

- **time_ms** gives the time in milliseconds relative to the start of
  the recording. Divide by 1,000 to get seconds.
- **pupil_left** and **pupil_right** give the pupil size of each eye.
  A recording of one eye only has the column for that eye.
- **valid_left** and **valid_right** tell you which values to use. A 1
  means use the sample. A 0 means leave a gap, even if the pupil column
  still contains a number.

Some recordings contain further columns in `samples`, such as gaze position
(`gaze_x_left`, `gaze_y_left` and so on) or luminance. Each has the same
length as `time_ms` and names its unit in a `unit` attribute. A recording
can also have a group `events`, with `time_ms` and `label` for markers such
as stimulus onsets, and a group `setup` with values that describe the
recording setup, such as the screen resolution or the camera position.
Each setup value names its unit in a `unit` attribute.

Trackers measure pupil size differently. Some report an area in their own
units, others a diameter in millimeters. The file says which in its
**pupil_measure** attribute. Further attributes name the `tracker`, the
`sampling_rate` in samples per second and give a short `description`.
Always check the measure before comparing numbers between recordings.

Each example prints the measure, reads the left eye, masks invalid
samples and plots the interval from 2.69 to 4.10 seconds. Look for a
sharp fall, a gap and a slower rise. This is specimen **SB-001**, a slow
blink. The selected window includes a little extra time on each side so
you can see the surrounding signal.

## Python

Install the two packages once from a terminal with
`python -m pip install h5py matplotlib`. Run this in Python.

```python
import h5py
import matplotlib.pyplot as plt

with h5py.File("eyelink_02.h5", "r") as file:
    measure = file.attrs["pupil_measure"]
    samples = file["samples"]
    seconds = samples["time_ms"][:] / 1000
    pupil = samples["pupil_left"][:].astype(float)
    valid = samples["valid_left"][:]

print(measure)
pupil[valid == 0] = float("nan")
window = (seconds >= 2.69) & (seconds < 4.10)
plt.plot(seconds[window], pupil[window])
plt.xlabel("Time (s)")
plt.ylabel("Left pupil: " + measure)
plt.show()
```

## MATLAB

Use the built-in `h5read` function. Set the Current Folder to the folder
containing the file.

```matlab
file = 'eyelink_02.h5';
measure = h5readatt(file, '/', 'pupil_measure');
seconds = double(h5read(file, '/samples/time_ms')) / 1000;
pupil = double(h5read(file, '/samples/pupil_left'));
valid = h5read(file, '/samples/valid_left');

disp(measure)
pupil(valid == 0) = NaN;
window = seconds >= 2.69 & seconds < 4.10;
plot(seconds(window), pupil(window))
xlabel('Time (s)')
ylabel(['Left pupil: ' measure])
```

## R

Install the reader once with `install.packages("hdf5r")`. Run this in R.

```r
file <- hdf5r::H5File$new("eyelink_02.h5", mode = "r")
measure <- hdf5r::h5attr(file, "pupil_measure")
seconds <- file[["samples/time_ms"]][] / 1000
pupil <- file[["samples/pupil_left"]][]
valid <- file[["samples/valid_left"]][]
file$close_all()

print(measure)
pupil[valid == 0] <- NA_real_
window <- seconds >= 2.69 & seconds < 4.10
plot(seconds[window], pupil[window], type = "l",
     xlab = "Time (s)", ylab = paste("Left pupil:", measure))
```

## Try another example

For the right eye change both `pupil_left` and `valid_left` to their
right-eye equivalents. To see the entire recording, plot all of the times
and values without selecting a window. The Pupil Zoo website lists every
recording with the time windows of its specimens.

## Credit

The website and the archive page of each recording name its authors,
license and DOI. Please cite the recordings you used.
