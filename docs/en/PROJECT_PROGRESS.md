# Project Progress and Roadmap

## Research Question

The project asks whether region-free gaze behaviour differs between an Augmented Reality condition and a Face-to-Face real-world condition, while distinguishing behavioural differences from hardware-induced differences in sampling, validity, coordinate representation, noise, and data loss.

Participants P2-P5 appear in both conditions, but the supervisor confirmed that the AR and F2F labels refer to different people. The design is therefore unpaired. Task-phase equivalence is not available and cannot be inferred from shared participant labels or ordinal time alone.

## Week 1: Project and Dataset Audit

Completed:

- Identified four AR JSON recordings and four F2F tab-separated exports, with two F2F videos per participant.
- Documented useful time, gaze, validity, pupil, event-label, and context fields.
- Estimated AR sampling at approximately 50 Hz and the valid F2F gaze stream at approximately 58.82 Hz.
- Identified the large device and participant differences in apparent gaze availability.
- Recorded that F2F P2 has 66 columns with marker coordinates, whereas P3-P5 have 26 columns.

Important correction from later work: the initial F2F raw-row gaze percentage is not directly comparable with AR frame validity because the Dikablis export mixes several data streams.

## Week 2: Literature and Metric Selection

Completed:

- Reviewed Salvucci and Goldberg's event-identification taxonomy and the eye-tracking measurement guidance from Holmqvist et al.
- Selected I-VT and I-DT as the first detector candidates.
- Selected fixation duration, fixation dispersion, saccade amplitude, peak velocity, and the saccade main sequence as core metrics.
- Selected scanpath length, step distribution, directional bias, entropy, and recurrence as possible extensions.
- Deferred microsaccades because the available 50-59 Hz data is not suitable for reliable microsaccade analysis.

## Week 3: Common Schema and Pipeline Design

Completed:

- Defined a canonical sample schema with participant, condition, provenance, time, validity, raw coordinates, angular coordinates, pupil fields, and contextual fields.
- Chose camera- or head-centred azimuth/elevation as the preferred common spatial representation.
- Defined separate sample, event, metric, and quality-control outputs.
- Recorded camera calibration, AR axis convention, zero-coordinate semantics, and participant pairing as explicit unresolved decisions.

## Week 4: Vectorised Cleaning and Rate Matching

The authoritative implementation is `gaze_pipeline/week4_pipeline_v2.py`; outputs are written to the untracked `derived_data/week4_v2` directory.

Completed:

- Implemented pandas/NumPy loaders for both source formats.
- Added source-level and final-validity fields rather than silently deleting invalid samples.
- Added cleaning flags for missing coordinates, zero pairs, pupil validity, time validity, out-of-bounds coordinates, and abnormal AR gaze-vector norms.
- Established relative timelines from AR frame number and F2F UTC milliseconds.
- Resampled to a regular 50 Hz grid using nearest-neighbour matching within 10 ms.
- Kept interpolation disabled.
- Generated canonical samples, resampled samples, a quality summary, and a run manifest.

Key outcome:

- AR 50 Hz coverage: 84.25%-93.83%.
- F2F 50 Hz coverage before scene-frame bounds are applied: 60.69%-90.80%.

## Week 5: Angular Preparation and Event Prototypes

Completed:

- Verified that all eight local F2F MP4 tracks are 1920 x 1080.
- Used the official Dikablis Glasses 3 field-camera specification of 116 degrees horizontal and 60 degrees vertical as an explicitly provisional pinhole approximation.
- Converted in-frame F2F pixels to camera-centred azimuth/elevation.
- Retained Week 4 v2 AR azimuth/elevation with its provisional axis convention.
- Excluded out-of-frame F2F coordinates from angular analysis without changing Week 4 outputs.
- Split valid samples into contiguous segments so event detection never crosses a missing sample.
- Implemented a shared great-circle angular-distance calculation.
- Implemented I-VT and I-DT detector prototypes.
- Evaluated I-VT at 30, 60, and 90 degrees per second.
- Evaluated I-DT at 1.0, 1.5, and 2.0 degrees.
- Generated 48 recording-by-parameter sensitivity summaries.

Key outcome:

- F2F angular coverage is 45.70% for P2, 79.67% for P3, 88.36% for P4, and 67.87% for P5.
- P2 is highly fragmented: 1,339 segments with a 20 ms median duration.
- Detector outputs are materially parameter-sensitive, especially for F2F P2, P4, and P5.
- No Week 5 event count should be interpreted as a behavioural condition difference.

## Week 6: Detector Validation and Parameter Decision

Completed:

- Added a reproducible validation stage covering all eight recordings.
- Combined left/right Dikablis fixation and saccade fields with a conservative binocular policy.
- Excluded conflicting and unlabelled device samples from agreement calculations.
- Compared raw and segment-aware median-3 angular samples.
- Recomputed angular speed after smoothing and summarised extreme-speed tails.
- Compared I-VT agreement at 30, 60, and 90 degrees per second.
- Compared I-DT fixation overlap at 1.0, 1.5, and 2.0 degrees.
- Added five focused unit tests and a read-only output validator.

Key outcome:

- Usable F2F device-label coverage ranges from 78.3% for P2 to 92.8% for P4.
- Raw I-VT at 90 degrees per second is the leading candidate, with participant-macro balanced accuracy 0.895 and pooled Cohen's kappa 0.472.
- Median-3 reduces F2F p99 speed by 12.8%-43.2% but AR p99 speed by only 1.0%-2.8%.
- F2F saccade event counts at 60 degrees per second change by -8.9% to -37.4% after median-3, so smoothing is not accepted as default processing.
- Detector parameters remain unfrozen pending supervisor review.
- No result is interpreted as an AR-versus-F2F behavioural difference.

Supervisor decisions required:

- Whether the official-specification F2F angular approximation is acceptable when recording-specific calibration is unavailable.
- Whether the current AR `+z forward, +y up` convention is correct.
- Whether I-VT should remain the primary candidate and I-DT the fixation sensitivity method.
- Whether raw I-VT at 90 degrees per second should become the primary setting, with 60 degrees per second and median-3 retained as sensitivity analyses.
- Whether a small manually annotated subset is needed before parameter freezing.
- Whether P2 should remain in the primary model with quality covariates and a leave-one-participant-out sensitivity analysis.

## Week 7: Core Metrics and Main Sequence

Completed:

- Implemented interval-aware I-VT events so velocity is assigned to its actual sample interval.
- Prevented previous-interval velocity from leaking into the following event's peak velocity.
- Computed fixation duration distributions and spherical RMS/p95/max dispersion.
- Computed saccade amplitude, duration, rate, peak velocity, direction entropy, circular concentration and path efficiency.
- Produced participant-level peak-amplitude and duration-amplitude main-sequence diagnostics.
- Retained raw 90 degrees per second as `candidate_primary` and raw 60 degrees per second as `sensitivity`.
- Added six focused unit tests and a read-only Week 7 output validator.

Key outcome:

- The pipeline produced 18,899 events across two thresholds, 16 recording summaries and 32 main-sequence rows.
- Quality-restricted main-sequence R-squared ranges from 0.812 to 0.896 for AR and 0.147 to 0.639 for F2F.
- At 90 degrees per second, the proportion of saccade candidates above the 1000 degrees-per-second quality flag is 0.14%-4.26% for AR and 7.45%-68.71% for F2F.
- Moving from 60 to 90 degrees per second changes F2F saccade counts by -8.8% to -47.7% and median amplitude by +25.2% to +97.2%.
- These results strengthen the signal-quality concern and do not establish a condition effect.

Supervisor decisions received after Week 7:

- Freeze raw I-VT at 90 degrees per second and retain raw 60 degrees per second as sensitivity.
- Treat extremely high velocities as physiologically questionable rather than normal human saccades.
- Treat AR and F2F P2-P5 as different people and do not pair IDs across conditions.
- Implement both RQA and MultiMatch, then select based on performance and methodological fit.

## Week 8: Scanpath Method Evaluation and Design Freeze

Completed:

- Recorded raw I-VT 90 degrees per second as the frozen primary detector and 60 degrees per second as sensitivity.
- Replaced the Week 7 1000-degrees-per-second diagnostic limit with a physiological review flag above 700 degrees per second.
- Generated a deterministic 16-event F2F high-velocity review packet with sample traces and video timestamps.
- Manually reviewed the numerical traces without deleting raw events.
- Recomputed all-event and 700-degrees-per-second quality-restricted participant-level main sequences.
- Implemented fixation-distance RQA with 2-degree primary and 1-/3-degree sensitivity radii.
- Added shuffled-order baselines for RQA determinism, laminarity and CORM.
- Implemented the five standard MultiMatch dimensions using `multimatch-gaze 0.1.3`.
- Evaluated both methods on the seven complete 30-second windows shared by every recording without labelling them as task phases.
- Added seven focused Week 8 tests and a read-only output validator.

Key outcome:

- All 56 primary RQA windows and 196 primary MultiMatch comparisons were computed.
- Median metric-level 90/60-degrees-per-second stability is 0.799 for RQA and 0.753 for MultiMatch.
- RQA recurrence is the most threshold-stable RQA measure (rho 0.900); MultiMatch duration is the least stable MultiMatch dimension (rho 0.523).
- MultiMatch vector and length scores are near ceiling across comparison scopes, limiting discrimination without task alignment or justified simplification.
- RQA is selected as the primary scanpath-structure method; MultiMatch remains exploratory.
- F2F proportions above 700 degrees per second are 43.69% for P2, 73.36% for P3, 11.13% for P4 and 22.78% for P5.
- Numerical review identifies 13 of 16 sampled F2F events as clear or likely artefacts; three remain unresolved or require scene-video confirmation.
- No Week 8 value is interpreted as an AR-versus-F2F behavioural effect.

## Weeks 8-12 Roadmap

### Week 9: Statistical Comparison

Completed:

- Defined seven methodological success criteria and passed all seven.
- Defined a metric-selection hierarchy that is independent of the apparent AR/F2F difference.
- Frozen recurrence rate as the supervisor-approved primary RQA metric.
- Confirmed the 2-degree primary and 1-/3-degree sensitivity radius design.
- Created eight participant-level summaries and eight unpaired descriptive metric contrasts.
- Added Hodges-Lehmann shifts, Cliff's delta and balanced leave-one-per-group direction checks.
- Added 24 signal-quality association diagnostics without fitting an underpowered adjusted model.
- Added six focused Week 9 tests and a read-only output validator.

Key outcome:

- Recurrence detector stability is 0.900 and its minimum 1/2/3-degree radius stability is 0.881, so it passes both declared project screens.
- Preliminary medians are 5.41% AR versus 11.59% F2F for recurrence, 330 ms versus 220 ms for fixation duration, and 0.790 versus 0.468 for the restricted main-sequence slope.
- These directions are not behavioural conclusions: recurrence has condition-centred quality associations of 0.810 with fragmentation and 0.952 with the above-700-degrees-per-second ratio.
- MultiMatch remains exploratory because genuine task-phase alignment is still unavailable.
- The complete rationale is documented in `docs/en/WEEK9_SUCCESS_SELECTION_AND_DESCRIPTIVE_COMPARISON.md`.

### Week 10: Robustness

Completed:

- Translated all four supervisor answers into explicit analysis actions and dissertation limits.
- Confirmed the Unity AR coordinate convention and recorded that no AR numeric rerun is required.
- Executed eight predefined detector, duration, RQA-radius and quality-exclusion specifications.
- Recomputed the seven event metrics inside the common first 210 seconds at 90 and 60 degrees per second.
- Produced 50 participant-level metric/specification results and eight robustness classifications.
- Prepared two essential and two supporting Dikablis manufacturer questions.
- Added six focused Week 10 tests and a read-only output validator.

Key outcome:

- Median fixation duration is the only current `most_defensible_descriptive_difference`: F2F is lower than AR in all six applicable specifications.
- Saccade rate is higher in F2F in all six specifications but remains measurement-limited by fragmentation and angular event detection.
- Restricted peak velocity, restricted main-sequence slope and RQA recurrence retain their primary direction under every applicable check but remain hardware-limited.
- Fixation dispersion, saccade amplitude and direction entropy reverse direction under at least one predefined check and are not retained as condition tendencies.
- Goal 1, pipeline and method selection, is methodologically supported. Goal 2 has a preliminary overall-recording answer, not a population or task-phase-matched conclusion.
- The complete rationale is documented in `docs/en/WEEK10_ROBUSTNESS_AND_CENTRAL_GOALS.md`.

### Week 11: Writing and Figures

- Finalise method diagrams, quality tables, and metric figures.
- Draft Methods, Results, and Limitations.
- Ensure every figure and table is generated by a reproducible script.

### Week 12: Final Verification

- Run the pipeline from a clean environment.
- Verify all reported values against generated summaries.
- Finalise the discussion of behavioural evidence versus hardware artefacts.
- Prepare the submission and supervisor handover package.
