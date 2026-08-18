# Week 8: Frozen Detector, Scanpath Methods, and High-Velocity Review

## Scope

Week 8 converts the supervisor's answers into reproducible decisions and evaluates two advanced scanpath methods. It does not run an AR-versus-F2F behavioural hypothesis test.

The four confirmed decisions are:

1. Raw I-VT at 90 deg/s is frozen as the primary event detector.
2. Raw I-VT at 60 deg/s remains the sensitivity setting.
3. AR and F2F P2-P5 are different people. Participant IDs must not be paired across conditions.
4. RQA and MultiMatch should both be implemented, then selected on methodological fit and stability rather than apparent condition separation.

## Why RQA Is Valid for Human Gaze

RQA is a general recurrence method, not a bird-specific gaze method. Anderson et al. applied fixation-sequence RQA to human observers viewing natural and gaze-contingent scenes and interpreted recurrence, determinism, laminarity and centre of recurrence mass in eye-movement terms ([Anderson et al., 2013](https://doi.org/10.3758/s13428-012-0299-5)).

The implemented measures are:

- **Recurrence:** percentage of fixation pairs returning within a spatial radius.
- **Determinism:** percentage of recurrent points forming repeated fixation sequences.
- **Laminarity:** percentage of recurrent points forming horizontal or vertical runs, indicating repeated detailed inspection of an area.
- **CORM:** whether refixations occur close together or far apart in the fixation sequence.

The primary radius is 2 degrees. One and 3 degrees are retained as radius sensitivity settings. A minimum line length of two follows the human eye-movement formulation. Each observed window is also compared with 20 deterministic random orderings of the same fixation locations.

## MultiMatch Implementation

MultiMatch compares two scanpaths in five dimensions: vector shape, direction, length, position and fixation duration ([Dewhurst et al., 2012](https://doi.org/10.3758/s13428-012-0212-2)). Week 8 uses the peer-reviewed Python implementation `multimatch-gaze 0.1.3` ([Wagner et al., 2019](https://doi.org/10.21105/joss.01525)).

Fixation azimuth/elevation is translated to a shared 120 by 120 degree canvas. No scanpath simplification is applied because a defensible simplification threshold has not been established for these recordings.

## Analysis Units and Pairing Boundary

Because the AR and F2F participant labels do not identify the same people, P2 in AR is not paired with P2 in F2F. F2F also lacks labels equivalent to the AR interaction fields. The pipeline therefore uses the first seven complete ordinal 30-second windows per recording, covering the common first 210 seconds, only to test method coverage and 90/60-deg/s stability. This avoids a shorter eighth window in F2F P2.

These windows are not claimed to be task phases. MultiMatch cross-condition rows compare every independent AR participant with every independent F2F participant in the same ordinal window. They are exploratory method outputs, not paired observations.

## High-Velocity Decision

The Week 7 value of 1000 deg/s was a transparent diagnostic limit, not an accepted physiological boundary. Human saccadic peak velocity normally saturates at approximately 500-700 deg/s. Week 8 therefore uses values above 700 deg/s as physiological quality flags.

The threshold is not an automatic deletion rule. Fifty-hertz sampling cannot resolve the true peak profile of a one-interval event, and camera/head motion or coordinate artefacts may contribute to the F2F angular signal. Raw events remain auditable.

At the frozen 90-deg/s detector setting, the proportions above 700 deg/s are:

| Condition | P2 | P3 | P4 | P5 |
|---|---:|---:|---:|---:|
| AR | 9.76% | 0.70% | 8.52% | 7.56% |
| F2F | 43.69% | 73.36% | 11.13% | 22.78% |

A deterministic F2F review packet contains four events per participant: the closest event above 700 deg/s, the participant median high-velocity event, the maximum, and the longest event. It includes surrounding angular and pixel traces plus scene-video timestamps.

Manual numerical review classified 11 of 16 as clear signal artefacts, two as likely artefacts, two as unresolved single-interval boundary cases, and one as a coherent large shift that still requires video confirmation. The manual decisions are recorded separately from generated output in `docs/en/week8_high_velocity_manual_review.csv`.

## Main-Sequence Reassessment

Week 8 recomputes the diagnostic main sequence with a 700-deg/s quality restriction while retaining the all-event fit. At the frozen detector setting, the restricted peak-amplitude R-squared values are:

| Condition | P2 | P3 | P4 | P5 |
|---|---:|---:|---:|---:|
| AR | 0.857 | 0.829 | 0.881 | 0.790 |
| F2F | 0.426 | 0.305 | 0.572 | 0.627 |

The revised limit improves some F2F diagnostic fits but does not validate the F2F angle conversion or establish behavioural differences.

## Method Evaluation Results

All 56 primary RQA windows and all 196 primary MultiMatch comparisons were computable.

Threshold stability between raw I-VT 90 and 60 deg/s was measured by matching the same analysis units:

| Method | Metric | Spearman rho | Median absolute change |
|---|---|---:|---:|
| RQA | Recurrence | 0.900 | 1.096 percentage points |
| RQA | Determinism | 0.744 | 4.047 percentage points |
| RQA | Laminarity | 0.767 | 5.422 percentage points |
| RQA | CORM | 0.831 | 1.499 percentage points |
| MultiMatch | Vector | 0.800 | 0.002 |
| MultiMatch | Direction | 0.694 | 0.040 |
| MultiMatch | Length | 0.753 | 0.004 |
| MultiMatch | Position | 0.912 | 0.008 |
| MultiMatch | Duration | 0.523 | 0.060 |

The median metric-level stability is 0.799 for RQA and 0.753 for MultiMatch. MultiMatch vector and length medians are near 0.98 in every comparison scope, suggesting limited discrimination without task alignment or justified simplification.

## Selection

**RQA is selected as the primary Week 8 scanpath-structure method.** It is supported directly in human eye-movement research, works on each independent participant window, and is slightly more stable across detector thresholds.

**MultiMatch remains an exploratory secondary method.** The implementation is valid, but cross-condition position and sequence similarity cannot receive a behavioural interpretation until common task phases and the spatial reference are better established.

This selection is not based on which method creates a larger AR/F2F difference.

## Code Map

| Purpose | Location |
|---|---|
| Configuration | `config/week8_config.json` |
| Entry point | `run_week8.py` |
| RQA, MultiMatch, velocity review and selection | `gaze_pipeline/week8_scanpaths.py` |
| Focused tests | `tests/test_week8_scanpaths.py` |
| Output validation | `scripts/validate_week8_outputs.py` |
| Full generated output | `derived_data/week8/` |
| Compact versioned output | `results/week8_*` |

## Interpretation Boundary

- No participant pairing is allowed across conditions.
- Ordinal windows are not task phases.
- High-velocity events remain in the raw event table and are quality flagged.
- RQA radius and I-VT threshold sensitivity must be reported.
- MultiMatch cross-condition scores remain exploratory.
- The available sample is four independent participants per condition, so event or window counts must not be treated as independent participant replication.
