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
- Frozen primary setting: raw angular data at 90 degrees per second.
- Retained sensitivity setting: raw angular data at 60 degrees per second.
- Parameter status: frozen with supervisor approval in Week 8.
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
- Raw I-VT at 90 degrees per second gave the strongest participant-level balanced accuracy. Week 8 records the supervisor's explicit freeze decision while retaining 60 degrees per second for sensitivity because Dikablis labels are not manual ground truth.

## Week 7 Event and Metric Semantics

- Raw I-VT at 90 degrees per second is labelled `candidate_primary`; raw 60 degrees per second is labelled `sensitivity`.
- These labels preserve the historical Week 7 output. Week 8 supersedes the parameter status: 90 degrees per second is frozen primary and 60 degrees per second is sensitivity.
- Velocity belongs to the interval ending at the current sample.
- Event geometry retains both endpoints, but event peak velocity uses only intervals classified inside that event.
- Week 5 event-count sensitivity remains a valid prototype output; Week 5 event-level peak velocity is not reused for Week 7 main-sequence analysis.
- Fixation dispersion is spherical RMS angular radius around a unit-vector centroid, with p95 and maximum radius also retained.
- Saccade amplitude is great-circle start-to-end distance; path efficiency is amplitude divided by within-event path length.
- Saccade direction uses a local tangent convention: 0 degrees right, 90 degrees up.
- Direction entropy uses eight 45-degree bins and remains exploratory.
- Main-sequence fits are computed per participant, not pooled across events as independent observations.
- Events above 1000 degrees per second remain in the historical Week 7 event table. Week 8 no longer treats 1000 degrees per second as an acceptable human quality boundary.

## Week 8 Supervisor Decisions and Scanpath Methods

- Raw I-VT 90 degrees per second is frozen as primary; raw 60 degrees per second remains sensitivity.
- AR and F2F P2-P5 are different people. Participant IDs must never be paired across conditions.
- The first seven complete 30-second windows shared by every recording are used only for method coverage and sensitivity. They are not labelled as task phases.
- Events above 700 degrees per second are physiologically questionable quality flags. The value is not an automatic deletion rule because 50 Hz sampling and scene-camera motion complicate peak-velocity interpretation.
- Main-sequence diagnostics are recomputed with a peak-velocity restriction of 700 degrees per second while all-event fits remain available.
- RQA uses fixation-distance recurrence with a 2-degree primary radius, 1- and 3-degree sensitivity radii, minimum line length two, and 20 shuffled-order baselines.
- RQA is directly supported for human fixation sequences by Anderson et al. (2013), not restricted to animal research.
- MultiMatch uses the standard `multimatch-gaze 0.1.3` implementation on a shared angular canvas with no simplification.
- RQA is selected as the primary scanpath-structure method. MultiMatch remains exploratory until shared task phases and spatial meaning are available.

## Week 9 Success and Selection Criteria

- Project success is defined by reproducibility, valid independent units, complete participant summaries, parameter-sensitivity reporting and explicit interpretation limits. It does not require a statistically significant condition difference.
- The condition-by-participant recording is the statistical unit. There are four independent units per condition; windows and events are nested observations.
- Recurrence rate is frozen as the primary RQA metric with supervisor approval. Determinism, laminarity and CORM remain supporting measures.
- The supervisor-approved RQA radius design is 2 degrees primary with mandatory 1- and 3-degree sensitivity results.
- The project screening gates are complete participant coverage, detector-threshold Spearman rho of at least 0.80 and, for RQA, radius Spearman rho of at least 0.80. These are transparent project criteria, not universal validity standards.
- Metric selection is ordered by scientific relevance, region-free definition, valid analysis unit, completeness, parameter stability, interpretability, signal-quality sensitivity and redundancy.
- Group summaries use medians, interquartile ranges and ranges. Unpaired effect descriptions use Hodges-Lehmann shifts and Cliff's delta.
- Balanced leave-one-participant-per-group direction agreement is reported as a small-sample sensitivity descriptor.
- Pooled and condition-centred quality associations are diagnostics only. With eight participant units, no complex quality-adjusted model is treated as stable.
- Recurrence passes the detector and radius screens but triggers fragmentation and high-velocity quality flags. It is the primary RQA metric, not yet an unconfounded behavioural outcome.

## Week 10 Robustness and Evidence Boundaries

- Eight predefined specifications cover raw I-VT 90/60 degrees per second, full/common-210-second scope, RQA 1/2/3-degree radii, exclusion of fragmented F2F P2 and exclusion of high-velocity F2F P3.
- The common 210-second interval is an equal-duration sensitivity analysis, not a task phase.
- Task annotations are not required for pipeline robustness or overall-recording summaries. They are required for phase-matched behavioural claims and cross-condition MultiMatch interpretation.
- The AR coordinate system is confirmed as Unity: left-handed, +x right, +y up and +z forward. Existing AR angular results do not require numeric reprocessing because the pipeline already used +y vertical and +z forward.
- Recording-specific F2F calibration remains unavailable. Absolute F2F angular dispersion, amplitude, velocity and RQA-radius results retain the `specification_based_approximation` limitation.
- Manufacturer questions now request raw-versus-rectified Gaze X/Y semantics, scene-camera intrinsics/distortion or pixel-to-ray mapping, recording-level calibration validation, and Dikablis event-label algorithm details.
- Session notes are unavailable. Quality failures are described using objective coverage, fragmentation and high-velocity diagnostics without assigning recording-specific causes.
- Fixation duration is the most defensible current descriptive condition difference.
- Saccade rate is direction-stable but measurement-limited. Restricted peak velocity, main-sequence slope and recurrence are direction-stable but hardware-limited.
- Fixation dispersion, saccade amplitude and direction entropy are not used for a condition direction because at least one predefined specification reverses their direction.
- No Week 10 classification is a population, causal or task-phase-matched inference.

## Current Interpretation Boundary

Week 5 event tables, Week 6 validation tables and Week 7 core metrics are diagnostics. They must not be used to claim that one condition has more fixations, more saccades, faster saccades, or different visual behaviour.

A behavioural comparison requires:

- an explicitly unpaired participant-level design;
- genuine comparable task-phase annotations rather than ordinal-window assumptions;
- stronger validation of the shared angular representation;
- a documented event-parameter choice;
- inspection of extreme velocities and tracking jumps;
- signal-quality covariates and sensitivity analyses.

## Open Risks

1. The AR coordinate axis convention has not been independently confirmed.
2. F2F uses device specifications rather than recording-specific calibration.
3. F2F P2 and P5 lose substantial angular coverage after frame-bound checks.
4. F2F P2 is severely fragmented.
5. Detector output varies across plausible thresholds, so 60 degrees per second remains mandatory sensitivity output.
6. The available sampling rates are too low for reliable microsaccade analysis.
7. Participant pairing is resolved as false; task-phase equivalence remains unavailable.
8. F2F P3 contains a very high proportion of candidates above the Week 8 700-degrees-per-second physiological quality flag.
9. Direction entropy depends on binning and the provisional coordinate-axis interpretation.
10. Week 9 condition contrasts use only four independent units per condition and remain preliminary descriptions.
11. The primary recurrence metric is strongly associated with F2F fragmentation and high-velocity quality indicators in the current small sample.
12. F2F angular projection requires manufacturer clarification before absolute angular magnitudes can be defended strongly.
13. Overall-recording tendencies may still reflect unequal task timing because no phase annotations or session notes are available.
