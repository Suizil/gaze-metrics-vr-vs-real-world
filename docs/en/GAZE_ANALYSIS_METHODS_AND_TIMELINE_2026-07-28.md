# Gaze Analysis Methods and Timeline

**Project:** Region-free comparison of gaze behaviour in Augmented Reality (AR) and Face-to-Face (F2F) interaction
**Progress date:** 28 July 2026
**Current stage:** Week 5 completed; Week 6 not yet started

> Status key: **Applied** means that the method has entered the code or real-data workflow and produced outputs. **Prototype / validation pending** means that the method has run, but its parameters or reference frame have not been frozen. **Planned** means that the method has not yet been executed. Week 5 event counts are detector diagnostics and must not be interpreted as evidence of an AR–F2F behavioural difference.

## 1. Methods Applied in Weeks 1–5

| Week | Method | Current implementation or parameters | Status | Purpose / output |
|---|---|---|---|---|
| Week 1 | Dataset and schema audit | Inventoried the P2–P5 AR JSON recordings, F2F TSV exports, and associated videos; checked time, gaze, validity, pupil, and device-event fields | Applied | Identified cross-device differences, the distinct P2 F2F schema, and non-equivalent coordinate formats |
| Week 1 | Descriptive signal-quality inspection | Estimated sampling intervals, valid-data availability, and field availability | Applied | Established a quality-control baseline without bringing cleaning into Week 1 |
| Week 2 | Literature-guided method shortlisting | Selected I-VT and I-DT as the first detector candidates; organised fixation, saccade, main-sequence, and scanpath measures into tiers | Applied to method design | Established a unified-detector strategy instead of directly comparing device-specific algorithms |
| Week 3 | Canonical schema and provenance | Unified participant, condition, source, time, validity, raw gaze, angular gaze, pupil, and processing-provenance fields | Applied to pipeline design | Made both device streams traceable and reproducible |
| Week 4 | Validity masks and quality auditing | AR: valid overall status plus finite, non-zero `gazeForward`; F2F: finite X and Y, with `(0,0)` configurable as invalid; retained `cleaning_flags` | Applied | Preserved missingness and abnormality reasons instead of silently removing time |
| Week 4 | Relative-timeline reconstruction | AR: `frameNumber / nominal rate`; F2F: relative UTC milliseconds with `rec_time` as fallback | Applied | Produced inputs for a common time base |
| Week 4 | Conservative 50 Hz nearest-neighbour alignment | Regular 20 ms grid; nearest valid source sample within 10 ms; earlier sample wins an exact tie | Applied | Established a common time base without upsampling the approximately 50 Hz AR stream |
| Week 4 | No-interpolation missing-data rule | No interpolation, smoothing, or filling across gaps; unmatched grid points remain explicitly invalid | Applied | Avoided creating gaze trajectories or events that were not observed |
| Week 4 | Cross-condition quality comparison | Used valid coverage on the common 50 Hz grid rather than the raw-row proportion in the mixed F2F export | Applied | Provided a comparable denominator for AR and F2F signal quality |
| Week 5 | Common angular reference frame | AR: `gazeForward` to azimuth/elevation under a provisional `+z forward, +y up` convention; F2F: 1920×1080, 116°×60°, rectilinear pinhole approximation | Prototype / confirmation pending | Mapped both conditions to common angular units; the F2F mapping is not recording-specific calibration |
| Week 5 | F2F scene-frame bounds check | Rejected coordinates outside the 1920×1080 scene frame for angular analysis without rewriting Week 4 outputs | Applied | Prevented out-of-frame coordinates from being treated as scene gaze points |
| Week 5 | Gap segmentation | Began a new segment after any invalid 50 Hz grid point; maximum within-segment gap set to 30 ms; segments below 100 ms retained but too short for the current fixation window | Applied | Prevented fixations or saccades from crossing missing intervals |
| Week 5 | Great-circle angular distance and velocity | Used the same spherical angular-distance calculation for both conditions, then divided by the inter-sample interval | Applied | Shared basis for I-VT, saccade amplitude, and velocity measures |
| Week 5 | I-VT velocity-threshold detector | Sensitivity thresholds of 30/60/90°/s; 60°/s is only the diagnostic centre value; minimum fixation 100 ms and minimum saccade 20 ms | Prototype / validation pending | Produced provisional fixation/saccade events and supports future amplitude, peak-velocity, and main-sequence analysis |
| Week 5 | I-DT dispersion-threshold detector | Sensitivity thresholds of 1.0/1.5/2.0°; 1.5° is only the diagnostic centre value; minimum fixation 100 ms | Prototype / validation pending | Fixation-duration and dispersion sensitivity method |
| Week 5 | Parameter-sensitivity analysis | Six candidate parameter settings across eight recordings, producing 48 recording-by-parameter summaries | Applied | Quantified detector dependence on thresholds and signal quality; no final configuration has been frozen |

## 2. Planned Methods and Timeline for Weeks 6–12

| Week | Planned methods | Expected deliverable | Condition before progression |
|---|---|---|---|
| Week 6 | Use Dikablis fixation/saccade fields as a sanity check; inspect angular-speed distributions, extreme jumps, and threshold agreement; introduce a transparent smoothing rule only if justified | Detector-validation report, candidate-parameter comparison, and a defensible primary configuration | Confirm the F2F angular approximation, AR axis convention, and P2 handling strategy |
| Week 7 | Compute fixation-duration distributions and dispersion; compute saccade amplitude, duration, and peak velocity; produce a main-sequence diagnostic | Participant-by-condition core event metrics and diagnostic figures | Detector configuration is sufficiently stable and fully documented |
| Week 8 | Compute fixation-centroid scanpath length, step distributions, and directional bias; add entropy or recurrence only if the core pipeline is stable | Region-free scanpath metrics and figures | Core events and the coordinate framework are stable |
| Week 9 | After confirming the paired/unpaired design, run participant-level comparisons with distribution-appropriate models and include coverage, fragmentation, or related quality covariates | First condition-comparison and quality-control models | Participant pairing and task-phase comparability are confirmed |
| Week 10 | Repeat analyses across detector thresholds; compare results with and without P2; compare angular metrics with restricted metrics that do not require angular calibration | Threshold, leave-one-participant-out, and calibration-dependence sensitivity report | Interpret only effects that remain stable under reasonable specifications |
| Week 11 | Generate reproducible method diagrams, quality tables, and metric figures; draft Methods, Results, and Limitations | Dissertation figures, tables, and chapter drafts | Every reported value is backed by scripted output |
| Week 12 | Rerun from a clean environment; cross-check every dissertation value; distinguish behavioural evidence from hardware or signal artefacts | Final verification record, submission package, and supervisor handover | End-to-end reproducibility and complete limitations reporting |

## 3. Methods Currently Deferred

- **Microsaccades:** the available sampling rate of approximately 50–59 Hz is insufficient for reliable analysis, so microsaccades are outside the current plan.
- **Smooth pursuit, AOI transitions, and semantic scanpath similarity:** deferred because the project does not yet have a stable task-region or semantic-annotation basis.
- **A fixed smoothing method:** no smoothing was used in Week 5. Week 6 will first inspect speed distributions, jumps, and detector agreement before deciding whether smoothing is necessary.

## 4. Current Interpretation Boundary

1. The F2F angular conversion uses device specifications rather than recording-specific calibration and must be reported as an approximation.
2. The AR `gazeForward` axis convention still requires independent confirmation.
3. F2F P2 is highly fragmented, and P2/P5 lose substantial in-frame angular coverage. Later models therefore require signal-quality covariates and include/exclude sensitivity analysis.
4. Week 5 I-VT/I-DT event counts are method diagnostics, not condition effects.

## 5. Main Project Sources

- `README.md`
- `config/week4_config_v2.json`
- `config/week5_config.json`
- `docs/en/PROJECT_PROGRESS.md`
- `docs/en/METHOD_DECISIONS.md`
- `docs/week5_event_detection_and_sensitivity.md`
- `docs/en/week5_detector_parameters.csv`
