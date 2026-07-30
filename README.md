# Cross-Condition Gaze Metrics Pipeline

This repository contains a reproducible Python pipeline for a 12-week graduation project comparing region-free gaze metrics between an Augmented Reality condition and a Face-to-Face real-world condition.

The recordings were collected with different eye-tracking systems and expose gaze in different formats. The project therefore treats time alignment, coordinate conversion, event detection, and signal quality as explicit methodological stages rather than assuming that device outputs are directly comparable.

## Current Status

Work is complete through Week 6:

- Dataset audit for participants P2-P5 in both conditions.
- Literature-guided selection of I-VT, I-DT, fixation, saccade, main-sequence, and scanpath metrics.
- Common data schema and reproducible pipeline design.
- Vectorised Week 4 cleaning, quality auditing, and conservative 50 Hz rate matching.
- Week 5 angular-coordinate preparation, gap segmentation, I-VT/I-DT prototypes, and threshold sensitivity analysis.
- Week 6 detector validation against Dikablis device labels, speed-tail diagnostics, and segment-aware median-3 sensitivity analysis.

No final behavioural conclusion has been drawn. Raw I-VT at 90 degrees per second is the leading provisional candidate, but parameters remain unfrozen pending supervisor review because the Dikablis labels are not manual ground truth and smoothing affects F2F much more than AR.

## Repository Contents

```text
config/                       Pipeline configuration files
docs/en/                      English project notes, decisions, and roadmap
gaze_pipeline/                Week 4-6 pipeline implementations
results/                      Compact, versioned result summaries only
scripts/                      Output-validation and document helper scripts
tests/                        Unit tests for loading, cleaning, resampling, and events
run_week4_v2.py               Authoritative Week 4 entry point
run_week5.py                  Week 5 entry point
run_week6.py                  Week 6 validation entry point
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

Run all tests:

```powershell
python -m pytest -q -p no:cacheprovider
```

Validate generated outputs:

```powershell
python scripts/validate_week4_outputs.py
python scripts/validate_week5_outputs.py
python scripts/validate_week6_outputs.py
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
- Leading Week 6 I-VT candidate: raw angular data at 90 degrees per second; not yet frozen.
- Median-3 smoothing: retained as a sensitivity transform, not accepted as default processing.
- Week 5-6 outputs are method diagnostics, not evidence of a condition effect.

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

## Planned Work

- Week 7: compute core fixation and saccade metrics.
- Week 8: add selected scanpath metrics.
- Week 9: run paired statistical comparisons and quality-covariate models.
- Week 10: conduct robustness and sensitivity analyses.
- Week 11: prepare figures, methods, and results chapters.
- Week 12: final verification, limitations, and submission package.

See [Project Progress](docs/en/PROJECT_PROGRESS.md) and [Method Decisions](docs/en/METHOD_DECISIONS.md) for more detail.
