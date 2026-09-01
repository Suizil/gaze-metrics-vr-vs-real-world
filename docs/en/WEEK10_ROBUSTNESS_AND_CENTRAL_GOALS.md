# Week 10: Robustness and the Two Central Dissertation Goals

## Plain-language conclusion

Week 10 asks whether the Week 9 AR/F2F directions survive reasonable analysis choices. Eight metrics were tested across the frozen 90-deg/s detector, the 60-deg/s sensitivity detector, full versus common 210-second recording scope, RQA radii of 1/2/3 degrees, exclusion of the fragmented F2F P2 recording, and exclusion of the high-velocity F2F P3 recording.

The result is deliberately selective:

- **Most defensible current descriptive difference:** F2F recordings have shorter median fixation durations than AR recordings.
- **Direction stable but measurement limited:** F2F has a higher detected saccade rate per valid minute.
- **Direction stable but hardware limited:** F2F has lower restricted peak velocity, a lower restricted main-sequence slope, and higher RQA recurrence.
- **Not robust enough for a condition direction:** fixation dispersion, saccade amplitude and direction entropy change direction under at least one predefined check.

These are overall-recording tendencies in eight independent recordings. They are not population effects, task-phase-matched results or causal effects of AR versus face-to-face interaction.

## The two central goals

### Goal 1: Pipeline and method selection

**What was done:** A reproducible pipeline now covers cross-device schema harmonisation, 50 Hz alignment, explicit missingness, angular preparation, interval-aware I-VT, participant-level event and main-sequence metrics, primary RQA recurrence, signal-quality diagnostics and Week 10 robustness checks.

**Why:** A cross-device difference is only interpretable when preprocessing, detector parameters, metric definitions and quality restrictions are explicit and repeatable.

**What it means:** The first central goal is methodologically supported. The pipeline and method-selection logic are implemented, tested and linked to compact outputs. This does not mean every resulting metric is valid for behavioural comparison.

### Goal 2: How region-free gaze behaviour differs between F2F and AR

**What was done:** The eight participant-level condition directions were tested across detector, duration, RQA-radius and quality-exclusion specifications.

**Why:** A behavioural statement should not depend on one convenient detector threshold, one radius or one poor-quality recording.

**What it means:** The most defensible current answer is that the F2F recordings show shorter fixation durations. They also show more detected saccades per valid minute, while angular and scanpath measures show stable but hardware-limited directions. Three spatial/directional metrics are too specification-sensitive to support a condition tendency.

## Supervisor answers and Week 10 actions

| Topic | Supervisor answer | Week 10 action | Dissertation meaning |
|---|---|---|---|
| Task-stage timestamps | Not available; a few recordings could be annotated manually | Do not invent phases; use the common first 210 seconds as a duration sensitivity only | Overall-recording comparison, not task-phase comparison |
| F2F recording calibration | Not available; ask the manufacturer once requirements are specific | Flag absolute angular metrics and prepare focused manufacturer questions | F2F angles remain a specification-based approximation |
| AR axes | Unity coordinate system | Confirm +x right, +y up and +z forward; no numeric reprocessing required | Existing +y/+z conversion is now supported by acquisition information |
| Session notes | Not available | Use objective coverage, fragmentation and high-velocity diagnostics | Quality problems can be measured, but their recording-specific causes cannot be assigned |

Unity documents a left-handed coordinate system with +x right, +y up and +z forward ([Unity documentation](https://docs.unity3d.com/6000.0/Documentation/Manual/QuaternionAndEulerRotationsInUnity.html)). The existing AR conversion already used +y vertical and +z forward, so the confirmation changes its status rather than its numbers.

## Why task annotations would be needed

Task annotations are **not required** to test whether the pipeline runs, whether detector choices are stable, or whether overall-recording participant summaries differ descriptively.

They would be required for a stronger claim that AR and F2F differ during the **same conversational phase**, or for interpreting cross-condition MultiMatch similarity. The current 30-second windows and common 210-second interval align elapsed time, not task content. Because no annotations exist, Week 10 does not spend time creating an unsupported phase model. A later manual video annotation is justified only if the dissertation adds phase-specific claims.

## Predefined robustness specifications

| Check | Purpose |
|---|---|
| Raw I-VT 90 deg/s, full recording, RQA 2 degrees | Frozen reference |
| Raw I-VT 60 deg/s | Detector sensitivity |
| First 210 seconds at 90 deg/s | Equal-duration sensitivity |
| First 210 seconds at 60 deg/s | Combined duration and detector sensitivity |
| RQA radius 1 degree | Stricter spatial return |
| RQA radius 3 degrees | Broader spatial return |
| Exclude F2F P2 | Sensitivity to the most fragmented recording |
| Exclude F2F P3 | Sensitivity to the largest above-700-deg/s ratio |

The quality exclusions are diagnostics, not silent data cleaning. Each is reported separately and the raw primary analysis remains available.

## Metric-level findings

| Metric | Primary AR median | Primary F2F median | Primary direction | Direction agreement | Week 10 classification |
|---|---:|---:|---|---:|---|
| Fixation duration | 330 ms | 220 ms | F2F lower | 6/6 | Most defensible descriptive difference |
| Fixation dispersion | 0.721 deg | 0.844 deg | F2F higher | 4/6 | Unstable |
| Saccade amplitude | 5.169 deg | 6.148 deg | F2F higher | 3/6 | Unstable |
| Saccade rate per valid minute | 165.63 | 286.67 | F2F higher | 6/6 | Stable, measurement limited |
| Direction entropy | 0.972 | 0.934 | F2F lower | 5/6 | Unstable |
| Restricted peak velocity | 214.75 deg/s | 161.20 deg/s | F2F lower | 6/6 | Stable, hardware limited |
| Restricted main-sequence slope | 0.790 | 0.468 | F2F lower | 6/6 | Stable, hardware limited |
| RQA recurrence | 5.41% | 11.59% | F2F higher | 8/8 | Stable, hardware limited |

At 60 deg/s and within the common 210-second scope, fixation dispersion and saccade amplitude reverse direction. Removing F2F P3 also reverses direction entropy. These metrics should not be used as headline condition findings.

## Interpretation of the stable metrics

### Fixation duration

**What:** F2F median fixation duration is lower in the primary analysis, and the direction survives every threshold, duration and quality-exclusion check.

**Why it matters:** Duration is a direct temporal measure and depends less on absolute angular scale than dispersion, amplitude or velocity.

**Meaning:** Shorter detected F2F fixations are the strongest current overall-recording tendency. The result still depends on event detection and does not establish a population or task-specific effect.

### Saccade rate

**What:** F2F has a higher detected saccade rate per valid minute under all six checks.

**Why it matters:** It may indicate more frequent gaze shifts, but fragmentation can split events and the detector remains angular.

**Meaning:** Report as a qualified descriptive tendency, alongside coverage and fragmentation, not as an unconfounded behavioural difference.

### Peak velocity and main sequence

**What:** F2F has lower restricted peak velocity and a lower main-sequence slope under all checks.

**Why it matters:** Stable main-sequence degradation is informative about cross-device signal behaviour as well as possible oculomotor differences.

**Meaning:** These are useful hardware/signal-quality diagnostics. Absolute F2F angular velocity remains dependent on camera projection, calibration and 50 Hz sampling.

### RQA recurrence

**What:** F2F has higher recurrence under both detector thresholds, all three radii and both targeted quality exclusions.

**Why it matters:** The direction is parameter-stable and recurrence remains the primary RQA metric.

**Meaning:** It is a stable scanpath tendency in the current processing, but Week 9 showed strong associations with fragmentation and extreme-velocity quality. It remains hardware limited rather than a clean behavioural conclusion.

## Exact manufacturer information now needed

The current Dikablis fallback uses the official 1920x1080 scene-camera resolution and 116/60-degree field of view ([Ergoneers Dikablis Glasses 3 guide](https://ergoneers.com/faq-downloads/manuals/Dikablis-Glasses-3/QS-Guide-DG3_Cable-and-Wireless.pdf)). To improve absolute angular claims, the manufacturer request should ask:

1. Whether exported Gaze X/Y coordinates reference the raw distorted scene frame or a rectified frame.
2. Whether an intrinsic matrix, distortion coefficients or official pixel-to-ray mapping is available for 1920x1080 exports.
3. Whether D-Lab stores per-recording calibration/validation accuracy and precision metadata.
4. Which algorithm, coordinate units and thresholds produce exported fixation/saccade labels.

The first two are essential for absolute angular magnitude and RQA-radius claims. The other two improve quality interpretation and detector validation.

## Dissertation-ready claim boundary

The dissertation can currently state:

> In these recordings, F2F showed consistently shorter detected fixation durations and a consistently higher detected saccade rate than AR across detector, duration and targeted quality-exclusion checks. Lower F2F peak velocity and main-sequence slope, and higher RQA recurrence, were also directionally stable but remained limited by cross-device calibration and signal-quality differences. Fixation dispersion, saccade amplitude and direction entropy were not robust to analysis specification.

It must immediately add that the groups contain four independent recordings each, task phases are not aligned, F2F angles use a manufacturer-specification approximation, and session-specific explanations are unavailable.

## Reproducible implementation

- Entry point: `run_week10.py`
- Analysis module: `gaze_pipeline/week10_robustness.py`
- Configuration: `config/week10_config.json`
- Validator: `scripts/validate_week10_outputs.py`
- Tests: `tests/test_week10_robustness.py`
- Compact outputs: `results/week10_*`
- Full generated outputs: `derived_data/week10/`

## Week 11 hand-off

Week 11 should turn the two central goals into dissertation Methods, Results and Limitations sections. Figures should prioritise participant points and specification consistency, not sample/event counts or significance stars.
