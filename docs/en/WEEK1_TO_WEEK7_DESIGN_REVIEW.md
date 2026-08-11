# Weeks 1-7: Design Rationale and Codebase Guide

## Research logic

The project is not a direct comparison of two vendor tables. It builds an auditable chain from device-specific recordings to common time and angular representations, common event rules, region-free metrics, quality-aware statistics, and finally a behavioural interpretation.

```text
raw device outputs -> canonical samples -> 50 Hz grid -> angular coordinates
-> valid segments -> detector validation -> core metrics -> scanpaths
-> participant-level quality-aware inference -> robustness -> dissertation claim
```

Every downstream claim inherits upstream assumptions. A saccade-amplitude difference, for example, cannot be behavioural evidence while F2F angles rely on an unvalidated specification-based conversion.

## Weekly decisions

### Week 1: dataset audit

The audit identified the AR JSON and F2F tabular/video structures, useful fields, sampling characteristics, and apparent validity differences. Cleaning was deliberately postponed until field semantics were understood. Raw F2F row presence was not treated as comparable with AR frame validity because the F2F export mixes streams.

### Week 2: literature and metric candidates

I-VT and I-DT were selected as interpretable detector prototypes. Fixation duration/dispersion, saccade amplitude/peak velocity and main sequence became the core metrics. Scanpath length, direction, entropy, similarity and recurrence were shortlisted. Microsaccades were excluded because 50-59 Hz data cannot support reliable detection.

### Week 3: canonical schema

Sample, event, metric and quality outputs were separated. Provenance and raw fields were retained rather than erased. Azimuth/elevation was chosen as the common spatial candidate because AR `gazeForward` vectors and F2F scene pixels are not physically comparable in their source forms.

### Week 4: 50 Hz baseline

The vectorised v2 pipeline uses a 50 Hz grid, nearest valid source sample within 10 ms, and no interpolation. Fifty hertz is constrained by the approximately 50 Hz AR source and avoids artificial AR upsampling. Missingness remains explicit because interpolation across blinks or tracking loss could create synthetic events.

### Week 5: angular frame and detector prototype

AR vectors were mapped under a provisional axis convention. F2F pixels were mapped using verified 1920x1080 video dimensions and the official 116x60-degree FOV as a pinhole approximation, explicitly not recording calibration. Events never cross invalid samples or gaps. I-VT 30/60/90 deg/s and I-DT 1.0/1.5/2.0 degrees were diagnostic candidates.

Week 7 later identified that the Week 5 event geometry included the boundary sample's previous-interval velocity. Week 5 event-count sensitivity remains valid for its prototype purpose, but its event-level peak-velocity field is not reused for Week 7 main-sequence metrics.

### Week 6: detector validation

Dikablis automatic labels were combined conservatively and treated as a sanity-check reference, not ground truth. Raw 90 deg/s led label agreement, but parameters stayed provisional. Median-3 was not adopted by default because it changed F2F speed tails and event counts much more than AR.

### Week 7: core metrics

Interval-aware I-VT now supports spherical fixation dispersion, saccade amplitude/duration/peak velocity/rate/direction entropy/path efficiency, and participant-level main-sequence diagnostics. Raw 90 deg/s is marked `candidate_primary`; raw 60 deg/s is `sensitivity`. No condition inference is performed.

## Why these metrics

- Distribution summaries use means, medians and quantiles because gaze-event variables are skewed.
- Spherical RMS fixation dispersion preserves angular meaning and handles azimuth wrap.
- Saccade amplitude, velocity and rate are scientifically interpretable and expose signal artefacts.
- Main sequence is biologically grounded and doubles as a quality diagnostic.
- Direction entropy is AOI-free but remains exploratory because axes and bin edges matter.

## Why other metrics are staged

- **RQA:** strong Week 8 candidate for AOI-free refixation and temporal structure; needs an angular recurrence-radius sensitivity analysis.
- **MultiMatch:** rich scanpath similarity candidate; needs comparable task phases and spatial interpretation.
- **ScanMatch:** established but requires spatial discretisation, effectively introducing regions.
- **Convex hull:** sensitive to outliers and lacks a stable world/stimulus frame here.
- **Vergence:** not comparable because F2F lacks equivalent per-eye 3D origins/directions.
- **Microsaccades:** excluded because the sampling rate is inadequate.

The selection follows evidence and data capability rather than novelty alone. Detector studies show that algorithm choice materially changes measured event properties, especially in dynamic viewing ([Andersson et al., 2017](https://doi.org/10.3758/s13428-016-0738-9)). Main sequence comes from [Bahill et al. (1975)](https://doi.org/10.1016/0025-5564(75)90075-9). Week 8 candidates are grounded in [MultiMatch](https://doi.org/10.3758/s13428-012-0212-2) and eye-movement [RQA](https://doi.org/10.3758/s13428-012-0299-5).

## Code map

| Stage | Entry point | Main implementation | Validation |
|---|---|---|---|
| Week 4 | `run_week4_v2.py` | `gaze_pipeline/week4_pipeline_v2.py` | `scripts/validate_week4_outputs.py` |
| Week 5 | `run_week5.py` | `gaze_pipeline/week5_events.py` | `scripts/validate_week5_outputs.py` |
| Week 6 | `run_week6.py` | `gaze_pipeline/week6_validation.py` | `scripts/validate_week6_outputs.py` |
| Week 7 | `run_week7.py` | `gaze_pipeline/week7_metrics.py` | `scripts/validate_week7_outputs.py` |

Week 7's critical functions are `group_valid_segments`, `detect_ivt_interval_events`, `fixation_geometry`, `saccade_geometry`, `direction_distribution_metrics`, `fit_main_sequence`, and `recording_metric_summary`.

## Interpretation boundary

Formal behavioural comparison remains blocked by provisional detector settings, specification-based F2F angles, provisional AR axes, unconfirmed task-phase pairing, and participant-specific quality problems. Week 7 metrics are therefore descriptive diagnostics suitable for method selection and supervisor review, not condition-effect claims.
