# How to open a Pupil Zoo recording

Start with **eyelink_02.h5**. Download it from the Pupil Zoo dataset and
put it in the folder where you run your code. To see a slow blink, try
the example below for your language. You only need one of the three.

## What is in the file?

Think of an HDF5 file as a folder of columns. The folder called
`samples` contains five columns of the same length. The first value of
each column belongs to the first sample, and so on.

- **time_ms** gives the time in milliseconds relative to the start of
  the recording. Divide by 1,000 to get seconds.
- **pupil_left** and **pupil_right** give the area of each pupil in the
  tracker's own units. These numbers are areas, not diameters in millimeters.
- **valid_left** and **valid_right** tell you which values to use. A 1
  means use the sample. A 0 means leave a gap, even if the area column
  still contains a number.

Each example reads the left eye, masks invalid samples and plots the
interval from 2.69 to 4.10 seconds. Look for a sharp fall, a gap and a
slower rise. This is specimen **SB-001**. The selected window includes
a little extra time on each side so you can see the surrounding signal.

## Python

Install the two packages once from a terminal with
`python -m pip install h5py matplotlib`. Run this in Python.

```python
import h5py
import matplotlib.pyplot as plt

with h5py.File("eyelink_02.h5", "r") as file:
    samples = file["samples"]
    seconds = samples["time_ms"][:] / 1000
    area = samples["pupil_left"][:].astype(float)
    valid = samples["valid_left"][:]

area[valid == 0] = float("nan")
window = (seconds >= 2.69) & (seconds < 4.10)
plt.plot(seconds[window], area[window])
plt.xlabel("Time (s)")
plt.ylabel("Left pupil area (tracker units)")
plt.show()
```

## MATLAB

Use the built-in `h5read` function. Set the Current Folder to the folder
containing the file.

```matlab
file = 'eyelink_02.h5';
seconds = double(h5read(file, '/samples/time_ms')) / 1000;
area = double(h5read(file, '/samples/pupil_left'));
valid = h5read(file, '/samples/valid_left');

area(valid == 0) = NaN;
window = seconds >= 2.69 & seconds < 4.10;
plot(seconds(window), area(window))
xlabel('Time (s)')
ylabel('Left pupil area (tracker units)')
```

## R

Install the reader once with `install.packages("hdf5r")`. Run this in R.

```r
file <- hdf5r::H5File$new("eyelink_02.h5", mode = "r")
seconds <- file[["samples/time_ms"]][] / 1000
area <- file[["samples/pupil_left"]][]
valid <- file[["samples/valid_left"]][]
file$close_all()

area[valid == 0] <- NA_real_
window <- seconds >= 2.69 & seconds < 4.10
plot(seconds[window], area[window], type = "l",
     xlab = "Time (s)", ylab = "Left pupil area (tracker units)")
```

## Try another example

For the right eye change both `pupil_left` and `valid_left` to their
right-eye equivalents. To see a comb, open **eyelink_03.h5** and look at
the right eye from 163.49 to 165.05 seconds. To see the entire recording,
plot all of the times and areas without selecting a window.

## About these recordings

The seven files contain binocular EyeLink measurements. Files 01, 02,
03 and 09 are excerpts at 1,000 samples per second. Files 04, 05 and 06
were downsampled to 100 samples per second and include masked samples.
File 04 covers a complete session. Files 05 and 06 are excerpts. File
numbers are recording labels. They do not indicate a participant count.

The accompanying **windows.csv** lists 27 observations. Start times are
included and end times are excluded. Times and extra context are in
milliseconds on the recording clock. Subtract the context from the start
and add it to the end to reproduce the view. These are inspection windows,
not precise annotations of eyelid movements. Some ordinary blinks are
included for comparison with slow blinks. **SHA256SUMS** lists checksums
for verifying the downloaded files.

Please credit Matthias Mittner and cite the Pupil Zoo dataset on Figshare
when reusing these recordings. The license is Creative Commons Attribution
4.0 International (CC BY 4.0).
