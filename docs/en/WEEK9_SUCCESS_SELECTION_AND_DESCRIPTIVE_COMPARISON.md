# Week 9: Success Criteria, Metric Selection and Participant-Level Comparison

## Week 9 purpose

Week 9 converts the Week 8 method evaluation into a defensible statistical design. It defines what counts as project success, explains how metrics are selected, records the supervisor-approved RQA decisions, and produces the first participant-level AR/F2F descriptive comparison.

The purpose is not to find a statistically significant condition difference. With four independent recordings per condition, success means producing reproducible and interpretable evidence while representing uncertainty and signal-quality limitations honestly.

## Supervisor decisions now frozen

- **Primary RQA metric:** recurrence rate. It had the highest Week 8 detector-threshold stability among the four RQA measures and has the most direct interpretation: the percentage of fixation pairs that return within the specified angular radius.
- **RQA radius design:** 2 degrees is the primary radius; 1 and 3 degrees are mandatory sensitivity settings.
- **Status:** both decisions were approved by the supervisor on 25 August 2026.

Determinism, laminarity and centre of recurrence mass (CORM) remain supporting RQA measures. They describe repeated sequences, repeated dwell structure and whether recurrence occurs earlier or later in the scanpath, respectively, but they are not the headline outcome.

## Success criteria

Success criteria define whether the Week 9 analysis is methodologically complete. They do not reward a large AR/F2F difference.

| Criterion | Operational requirement | Observed | Status |
|---|---:|---:|---|
| Independent units | One summary for each condition-by-participant recording | 8/8 | Pass |
| Balanced descriptive groups | Four independent units in each condition | AR 4; F2F 4 | Pass |
| Metric completeness | All selected metrics available for all units | 100% | Pass |
| Recurrence detector stability | Spearman rho at least 0.80 for 90 vs 60 deg/s | 0.900 | Pass |
| Recurrence radius stability | Minimum pairwise rho at least 0.80 across 1/2/3 degrees | 0.881 | Pass |
| Quality diagnostics | Eight outcomes checked against three quality descriptors | 24/24 | Pass |
| Interpretation boundary | All contrasts remain descriptive, unpaired and participant-level | 8/8 contrasts | Pass |

The 0.80 stability values are transparent project screening thresholds, not universal psychometric standards. Their role is to prevent a metric from being promoted when its ordering changes substantially under a plausible analysis setting.

## Selection criteria

Metrics are assessed in the following order:

1. **Scientific relevance:** the measure addresses fixation, saccade, main-sequence or scanpath structure in the research question.
2. **Region-free definition:** the measure does not require AOIs that are unavailable or incomparable across devices.
3. **Valid analysis unit:** the measure can be summarised once per independent participant recording without inventing AR/F2F participant pairs or treating windows as participants.
4. **Completeness:** all eight participant units have a value.
5. **Parameter stability:** participant ordering is checked across raw I-VT 90 and 60 deg/s. RQA also requires radius sensitivity.
6. **Interpretability:** a supervisor and reader can connect the value to an eye-movement property.
7. **Signal-quality sensitivity:** large condition-centred associations with coverage, fragmentation or implausibly high velocity trigger a limitation flag.
8. **Redundancy and scope:** a metric is supporting or exploratory when it adds complexity without a clear primary role.

This hierarchy separates method choice from the size of the observed condition difference. A metric is not selected simply because it makes AR and F2F look different.

## Why recurrence is the primary RQA metric

| RQA metric | 90/60 detector rho | Minimum radius-pair rho | Interpretability | Week 9 role |
|---|---:|---:|---|---|
| Recurrence | 0.900 | 0.881 | High | Primary, supervisor approved |
| Determinism | 0.744 | 0.710 | Medium | Supporting |
| Laminarity | 0.767 | 0.786 | Medium | Supporting |
| CORM | 0.831 | 0.310 | Lower | Supporting/exploratory |

Recurrence is the only RQA metric that passes both declared stability screens and retains a direct spatial-return interpretation. The radius result also supports the approved design: 2 degrees provides the central estimate, while 1 and 3 degrees expose whether conclusions depend on a narrower or broader definition of return.

## Statistical design

- AR P2-P5 and F2F P2-P5 are independent groups. Identical labels do not identify the same people.
- The independent unit is the condition-by-participant recording, so the descriptive sample size is 4 AR and 4 F2F.
- Seven 30-second RQA windows are collapsed to the participant median before condition comparison.
- Condition summaries use medians, interquartile ranges and ranges.
- Unpaired effect descriptions include the F2F-minus-AR median difference, Hodges-Lehmann shift and Cliff's delta.
- A balanced leave-one-participant-per-group analysis reports whether the direction survives all 16 possible 3-vs-3 omissions.
- No primary p-values or population-level claims are reported at this demo-sample stage.

This design follows the pseudoreplication principle that repeated or nested observations do not increase the number of independent experimental units ([Lazic, 2010](https://doi.org/10.1186/1471-2202-11-5)).

## Preliminary descriptive results

| Metric | AR median | F2F median | Hodges-Lehmann F2F-AR shift | Cliff's delta | Direction agreement |
|---|---:|---:|---:|---:|---:|
| Fixation duration | 330 ms | 220 ms | -100 ms | -0.50 | 1.00 |
| Saccade rate per valid minute | 165.63 | 286.67 | +120.83 | +0.50 | 1.00 |
| Restricted peak velocity | 214.75 deg/s | 161.20 deg/s | -50.37 deg/s | -0.50 | 1.00 |
| Restricted main-sequence slope | 0.790 | 0.468 | -0.321 | -1.00 | 1.00 |
| RQA recurrence | 5.41% | 11.59% | +1.45 percentage points | +0.75 | 1.00 |

These directions are useful targets for Week 10 robustness checks, not confirmed behavioural effects. The participants are different people, task phases are not aligned, the angular reference is still provisional, and F2F quality varies strongly.

## Signal-quality assessment

The pipeline checks every outcome against valid-data ratio, valid-segment fragmentation per minute and the proportion of detected saccades above 700 deg/s. It reports pooled, within-condition and condition-centred Spearman associations.

The primary recurrence metric is parameter-stable but quality-sensitive: its condition-centred rho is 0.810 with fragmentation and 0.952 with the above-700-deg/s ratio. Saccade amplitude, fixation dispersion, direction entropy and restricted peak velocity also trigger at least one quality-review flag.

This distinction is central to the thesis:

- **Parameter robustness:** recurrence remains ordered similarly across detector thresholds and RQA radii.
- **Cross-device robustness:** recurrence may still reflect device-specific fragmentation or velocity artefacts.

Therefore recurrence is selected as the primary RQA measure, but it is not yet accepted as an unconfounded AR/F2F behavioural measure.

## Reproducible implementation

- Entry point: `run_week9.py`
- Analysis module: `gaze_pipeline/week9_statistics.py`
- Configuration: `config/week9_config.json`
- Output validator: `scripts/validate_week9_outputs.py`
- Tests: `tests/test_week9_statistics.py`
- Compact outputs: `results/week9_*`
- Full generated outputs: `derived_data/week9/`

## Week 10 hand-off

Week 10 should test whether the descriptive directions survive the mandatory 60-deg/s detector sensitivity, 1/3-degree RQA radii, exclusion or restriction of the most quality-compromised recordings, and metrics that rely less heavily on provisional angular calibration. Only findings that remain interpretable under these checks should be candidates for the final cross-condition conclusions.
