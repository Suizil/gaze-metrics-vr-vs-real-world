# Method Decisions and Open Risks

## Fixed Reproducibility Rules

- Raw recordings are read-only and excluded from version control.
- Derived sample-level data is written to `derived_data` and excluded from version control.
- Every output retains participant, condition, source, and processing provenance.
- Missing gaze is represented explicitly; the pipeline does not silently remove time from a recording.
- Gaze interpolation is disabled in the current pipeline.
- Device-generated Dikablis event labels are reserved for sanity checking rather than primary cross-condition analysis.

## Authoritative Week 4 Baseline

`week4_pipeline_v2.py` and `derived_data/week4_v2` supersede the earlier standard-library Week 4 output.

The v2 pipeline adds vectorised processing and audit fields:

- `source_gaze_valid`
- `time_valid`
- `cleaning_flags`
- `gaze_vector_norm`
- `left_pupil_valid`
- `right_pupil_valid`

Abnormal AR vector norms are currently flagged but not rejected. Pupil validity does not invalidate otherwise valid gaze coordinates.

## Common Time Base

- Target rate: 50 Hz.
- AR time: frame number divided by a recording-specific estimated nominal rate.
- F2F time: UTC milliseconds relative to the first row, with recording time as fallback.
- Rate matching: nearest valid sample within 10 ms.
- Interpolation: disabled.

The 50 Hz rate is a conservative choice that avoids upsampling the approximately 50 Hz AR signal.

## Common Angular Representation

AR uses the Week 4 v2 azimuth/elevation derived from `gazeForward`, currently assuming `+z` is forward and `+y` is up.

F2F uses a rectilinear pinhole approximation with:

- Resolution: 1920 x 1080, verified from every local video track.
- Horizontal FOV: 116 degrees.
- Vertical FOV: 60 degrees.
- Y direction: image-down is converted to negative elevation.

Device source: [Ergoneers Dikablis Glasses 3 Quick Start Guide](https://ergoneers.com/faq-downloads/manuals/Dikablis-Glasses-3/QS-Guide-DG3_Cable-and-Wireless.pdf).

This is a specification-based approximation rather than recording-specific calibration. It is suitable for method prototyping and sensitivity analysis but must be disclosed as a limitation.

## Validity and Segmentation

- Week 4 validity remains the first gate.
- F2F coordinates outside the verified scene frame are rejected for Week 5 angular analysis.
- A valid run is split after any invalid 50 Hz grid sample.
- The configured maximum within-segment gap is 30 ms.
- Segments shorter than 100 ms remain documented but are too short for the current fixation window.

## Detector Candidates

### I-VT

- Sensitivity thresholds: 30, 60, and 90 degrees per second.
- Leading Week 6 candidate: raw angular data at 90 degrees per second.
- Parameter status: not frozen pending supervisor review.
- Minimum fixation duration: 100 ms.
- Minimum saccade duration: 20 ms.
- Strength: directly supports saccade amplitude, peak velocity, and main-sequence analysis.
- Risk: sample-to-sample velocity is sensitive to noise, tracking jumps, and 50 Hz temporal resolution.

### I-DT

- Sensitivity thresholds: 1.0, 1.5, and 2.0 degrees.
- Provisional central output: 1.5 degrees.
- Minimum fixation duration: 100 ms.
- Strength: interpretable fixation duration and dispersion.
- Risk: current F2F results, particularly P2 and P4, are strongly threshold-dependent.

### Smoothing

- Candidate sensitivity transform: three-sample median within each valid segment.
- The transform never crosses an invalid sample or segment boundary, and angular speed is recomputed afterward.
- It is not accepted as default processing because it reduces F2F p99 speed by 12.8%-43.2% but AR p99 speed by only 1.0%-2.8%.
- The unequal effect may reflect hardware noise, the specification-based F2F angular conversion, real signal differences, or a combination of these factors.

### Device-Label Validation

- Left/right Dikablis fixation and saccade flags are combined conservatively.
- Binocular disagreements, within-eye conflicts, and unlabelled samples are excluded.
- Device labels are used as a sanity-check reference only, not as manual ground truth.
- Raw I-VT at 90 degrees per second currently gives the strongest participant-level balanced accuracy, but the moderate pooled kappa and class imbalance prevent automatic parameter freezing.

## Current Interpretation Boundary

Week 5 event tables and Week 6 validation tables are detector diagnostics. They must not be used to claim that one condition has more fixations, more saccades, faster saccades, or different visual behaviour.

A behavioural comparison requires:

- confirmation of participant pairing and comparable task phases;
- stronger validation of the shared angular representation;
- a documented event-parameter choice;
- inspection of extreme velocities and tracking jumps;
- signal-quality covariates and sensitivity analyses.

## Open Risks

1. The AR coordinate axis convention has not been independently confirmed.
2. F2F uses device specifications rather than recording-specific calibration.
3. F2F P2 and P5 lose substantial angular coverage after frame-bound checks.
4. F2F P2 is severely fragmented.
5. Detector output varies across plausible thresholds.
6. The available sampling rates are too low for reliable microsaccade analysis.
7. Participant pairing and task-phase alignment still require supervisor confirmation.
