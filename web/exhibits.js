// Editorial content belongs to the guide. Measurements and acquisition notes
// come from the pinned source catalog.
const exhibits = {
  slow_reopening: {
    title: "Gap with a slow recovery", alias: "Slow reopening", preview: "PZ0201",
    eye: "left", related: "blinks", methods: ["standard", "kink"],
    description: "The tracker reports a pupil again, but the measured area takes another few hundred milliseconds to climb back. Look just to the right of the gap.",
    cause: "The lid may still cover part of the pupil as it opens. A synchronized eye video could distinguish lid movement from difficulty reacquiring the pupil.",
    method: "Compare standard interpolation with a longer mask. The kink detector extends individual blinks when the slope changes sharply at the join. A smoother line alone cannot tell us which estimate is closer to the true pupil size.",
    settings: "Both methods start with blinks_detect(). Standard uses blinks_interpolate() with the default cubic method. Kink + Kalman uses blinks_extend_kink(seed=1) then blinks_interpolate(method='kalman').",
    note: "In recording 09, compare windows 2, 3 and 6 with the other three blinks. The same eyes can recover at different speeds."
  },
  comb: {
    title: "Repeated narrow dips", alias: "Comb pattern", preview: "PZ0301",
    eye: "right", related: "blinks", methods: ["masked"],
    description: "A burst of narrow drops and gaps makes a row of teeth in the right pupil trace. Zoom in to see individual teeth, then compare the other eye.",
    cause: "The original recording also shows off-screen gaze during many of the drops. That points to intermittent tracking loss. The pupil trace alone cannot establish the cause.",
    method: "Mask samples around off-screen gaze and dips far below the recent local maximum. Inspect the remaining gaps before deciding whether to interpolate.",
    settings: "The masked line shows retained samples after gaze.mask_offscreen(margin=8 ms) and pupil.mask_comb(width=15 ms, depth='3%', margin=2 ms). Hide the measured line to see what remains.",
    note: "A low-pass filter can turn a series of tiny dips into one convincing long dip. Inspect the individual samples first."
  },
  eye_ratio_drift: {
    title: "Drifting left–right ratio", alias: "Binocular drift", preview: "PZ0501",
    eye: "ratio", related: "slow_reopening", methods: [],
    description: "The two pupils can rise and fall together while the ratio of their measured areas changes. A ratio above 1 means the left pupil measures larger. Below 1, the right measures larger.",
    cause: "Head angle, uneven lighting and lid position are possible explanations. Check head position, illumination and eye video if available. The source recordings leave this mystery open.",
    method: "Inspect both eyes separately before merging them. A locally adjusted offset can help combine the signals, but may obscure a real difference. Keep the individual channels for sensitivity checks.",
    note: "Recording 05 reverses gradually. In 06 the larger eye switches twice within about a minute. The complete timelines tell a story that a single short excerpt misses."
  },
  blinks: {
    title: "A gap with steep edges", alias: "Isolated blinks", preview: "PZ0101",
    eye: "both", related: "slow_reopening", methods: ["standard"],
    description: "Both eyes briefly disappear. Just before and after the gap, the measured pupil area drops sharply.",
    cause: "An eyelid crossing the pupil can shrink the visible area before tracking stops. Simultaneous gaps support a blink interpretation. Check a blink channel or eye video when available.",
    method: "Inspect the samples at both edges before interpolating. Bridging only missing samples can leave the low measurements on either side in the signal.",
    settings: "Standard uses pupil.blinks_detect() followed by pupil.blinks_interpolate() with the default cubic interpolation. The fitted values are estimates.",
    note: "The highlighted interval is the curator’s viewing window. The actual loss of tracking is shorter."
  }
};

const recordingNames = {
  eyelink_01: "Isolated blinks",
  eyelink_02: "Frequent slow recoveries",
  eyelink_03: "Comb bursts in the right eye",
  eyelink_04: "A widening difference",
  eyelink_05: "The larger pupil changes sides",
  eyelink_06: "Two quick reversals",
  eyelink_09: "Fast and slow recoveries"
};
