# Cross-Condition Gaze Metrics Pipeline

This repository contains a reproducible Python pipeline for a 12-week graduation project comparing region-free gaze metrics between an Augmented Reality condition and a Face-to-Face real-world condition.

The recordings were collected with different eye-tracking systems and expose gaze in different formats. The project therefore treats time alignment, coordinate conversion, event detection, and signal quality as explicit methodological stages rather than assuming that device outputs are directly comparable.

## Current Status

Work is complete through Week 8:

- Dataset audit for participants P2-P5 in both conditions.
- Literature-guided selection of I-VT, I-DT, fixation, saccade, main-sequence, and scanpath metrics.
- Common data schema and reproducible pipeline design.
- Vectorised Week 4 cleaning, quality auditing, and conservative 50 Hz rate matching.
- Week 5 angular-coordinate preparation, gap segmentation, I-VT/I-DT prototypes, and threshold sensitivity analysis.
- Week 6 detector validation against Dikablis device labels, speed-tail diagnostics, and segment-aware median-3 sensitivity analysis.
- Week 7 interval-aware fixation/saccade metrics and participant-level main-sequence diagnostics.
- Week 8 supervisor-approved detector freeze, physiological velocity review, human-eye RQA, and standard MultiMatch evaluation.

No final behavioural conclusion has been drawn. Raw I-VT at 90 degrees per second is frozen as the primary detector, with raw 60 degrees per second retained as sensitivity output. AR and F2F P2-P5 are independent participants and must not be paired by ID. Week 8 selects RQA as the primary scanpath-structure method and retains MultiMatch as exploratory output pending genuine task-phase and spatial alignment.

## Repository Contents

```text
config/                       Pipeline configuration files
docs/en/                      English project notes, decisions, and roadmap
gaze_pipeline/                Week 4-8 pipeline implementations
results/                      Compact, versioned result summaries only
scripts/                      Output-validation and document helper scripts
tests/                        Unit tests for loading, cleaning, resampling, and events
run_week4_v2.py               Authoritative Week 4 entry point
run_week5.py                  Week 5 entry point
run_week6.py                  Week 6 validation entry point
run_week7.py                  Week 7 core-metric entry point
run_week8.py                  Week 8 scanpath-method entry point
requirements.txt              Python dependencies
```

Raw recordings, videos, Chinese working documents, and large sample-level derived CSV files are intentionally excluded from version control.

## Environment Setup

Python 3.12 is used for the current implementation.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Expected Private Data Layout

The repository expects the untracked raw dataset to use this structure:

```text
Sui Li Demo Data/
  Augmented Reality/
    P2.json ... P5.json
  Face-to-Face/
    P2/ ... P5/
      *_CsvData.txt
      *.mp4
```

The raw-data directory is read-only from the pipeline's perspective.

## Running the Pipeline

Run the authoritative vectorised Week 4 pipeline:

```powershell
python run_week4_v2.py --config config/week4_config_v2.json
```

Run Week 5 angular preparation and event-detector prototypes:

```powershell
python run_week5.py --config config/week5_config.json
```

Run Week 6 detector validation and smoothing sensitivity analysis:

```powershell
python run_week6.py --config config/week6_config.json
```

Run Week 7 interval-aware core metrics and main-sequence diagnostics:

```powershell
python run_week7.py --config config/week7_config.json
```

Run Week 8 scanpath-method evaluation and high-velocity review:

```powershell
python run_week8.py --config config/week8_config.json
```

Run all tests:

```powershell
python -m pytest -q -p no:cacheprovider
```

Validate generated outputs:

```powershell
python scripts/validate_week4_outputs.py
python scripts/validate_week5_outputs.py
python scripts/validate_week6_outputs.py
python scripts/validate_week7_outputs.py
python scripts/validate_week8_outputs.py
```

## Current Technical Decisions

- Common target rate: 50 Hz.
- Rate matching: nearest valid source sample within 10 ms.
- Gaze interpolation: disabled.
- Event segmentation: split at invalid samples or gaps greater than 30 ms.
- F2F scene-camera resolution: 1920 x 1080, verified from all local MP4 tracks.
- F2F camera field of view: 116 degrees horizontal and 60 degrees vertical from the [official Dikablis Glasses 3 specification](https://ergoneers.com/faq-downloads/manuals/Dikablis-Glasses-3/QS-Guide-DG3_Cable-and-Wireless.pdf).
- F2F angular mapping: rectilinear pinhole approximation, explicitly marked as non-recording-specific calibration.
- I-VT sensitivity thresholds: 30, 60, and 90 degrees per second.
- I-DT sensitivity thresholds: 1.0, 1.5, and 2.0 degrees.
- Primary detector: raw I-VT at 90 degrees per second, frozen with supervisor approval in Week 8.
- Detector sensitivity setting: raw I-VT at 60 degrees per second.
- Median-3 smoothing: retained as a sensitivity transform, not accepted as default processing.
- Week 7 event velocity: assigned to the interval ending at the current sample; boundary-sample velocity is excluded from event peak velocity.
- Week 7 core metrics: spherical fixation dispersion; saccade amplitude, duration, rate, peak velocity, direction entropy and path efficiency; participant-level main sequence.
- Physiological high-velocity review threshold: above 700 degrees per second is quality flagged, not silently deleted.
- Participant design: AR and F2F P2-P5 are independent groups, not paired observations.
- Scanpath structure: RQA primary with 2-degree radius; 1- and 3-degree radius sensitivity.
- Scanpath similarity: MultiMatch exploratory, using `multimatch-gaze 0.1.3` without simplification.
- Week 5-8 outputs are method diagnostics, not evidence of a condition effect.

## Selected Quality Findings

After 50 Hz alignment, AR temporal coverage ranges from 84.25% to 93.83%. The optimised Week 4 F2F temporal coverage ranges from 60.69% to 90.80%.

After Week 5 removes gaze coordinates outside the verified 1920 x 1080 scene frame, F2F angular-analysis coverage is:

| Participant | Angular coverage |
|---|---:|
| P2 | 45.70% |
| P3 | 79.67% |
| P4 | 88.36% |
| P5 | 67.87% |

F2F P2 is particularly fragmented, with 1,339 valid segments and a median segment duration of 20 ms. Detector output also changes materially across candidate thresholds, so parameter selection and signal-quality covariates must be addressed before behavioural comparison.

In Week 6, raw I-VT at 90 degrees per second achieved a participant-macro balanced accuracy of 0.895 against usable Dikablis device labels. Median-3 smoothing reduced F2F p99 angular speeds by 12.8%-43.2%, compared with only 1.0%-2.8% for AR, so smoothing is not adopted by default.

In Week 7, the provisional 1000-degrees-per-second diagnostic exposed severe F2F speed tails. Week 8 replaces that value with a physiologically motivated review flag above 700 degrees per second. At the frozen 90-degrees-per-second detector, 73.36% of F2F P3 saccade candidates exceed 700 degrees per second. A 16-event numerical review found 13 clear or likely artefacts and three unresolved or coherent boundary cases requiring video confirmation.

Week 8 computed 56/56 primary RQA windows and 196/196 primary MultiMatch comparisons over the seven complete 30-second windows shared by every recording. Median metric-level 90/60-degrees-per-second stability is 0.799 for RQA and 0.753 for MultiMatch. RQA is selected as primary because it is validated for human fixation sequences and does not require invented participant pairs; MultiMatch remains exploratory.

Week 9 defines success as reproducible participant-level evidence rather than statistical significance. It creates one summary for each of the eight independent condition-by-participant recordings, reports eight unpaired descriptive contrasts, and checks every outcome against three signal-quality descriptors. Recurrence is now the supervisor-approved primary RQA metric: its Week 8 detector stability is 0.900 and its minimum participant-level rank stability across 1-, 2- and 3-degree radii is 0.881. The 2-degree primary radius with 1-/3-degree sensitivity is frozen. Recurrence nevertheless triggers strong quality-association flags, so the first AR/F2F contrasts remain preliminary method and confounding diagnostics.

Week 10 executes eight predefined robustness specifications and produces 50 participant-level metric/specification results. Fixation duration is the most defensible current descriptive difference: F2F is lower under both detector thresholds, full/common-duration scope and both targeted quality exclusions. F2F saccade rate is consistently higher but measurement-limited. Restricted peak velocity, main-sequence slope and recurrence are direction-stable but hardware-limited. Fixation dispersion, saccade amplitude and direction entropy reverse under at least one check and are not retained as condition tendencies. The AR coordinate convention is now confirmed as Unity (+x right, +y up, +z forward); F2F angular calibration remains specification-based pending focused manufacturer information.

## Planned Work

- Week 9: completed the unpaired participant-level descriptive comparison, success criteria, metric-selection rules and quality-association diagnostics.
- Week 10: completed detector, duration, RQA-radius and quality-exclusion robustness analyses and central-goal interpretation.
- Week 11: prepare figures, methods, and results chapters.
- Week 12: final verification, limitations, and submission package.

See [Week 10 Report](docs/en/WEEK10_ROBUSTNESS_AND_CENTRAL_GOALS.md), [Week 9 Report](docs/en/WEEK9_SUCCESS_SELECTION_AND_DESCRIPTIVE_COMPARISON.md), [Project Progress](docs/en/PROJECT_PROGRESS.md) and [Method Decisions](docs/en/METHOD_DECISIONS.md) for more detail.
