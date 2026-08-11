# Week 7: Core Gaze Metrics and Main-Sequence Diagnostics

## Scope and decision state

Week 7 adds participant-level, region-free fixation and saccade metrics. It does not test an AR-versus-F2F behavioural effect. Raw I-VT at 90 deg/s is labelled `candidate_primary`; raw I-VT at 60 deg/s is retained as `sensitivity`. The parameter remains provisional because the supervisor follow-up did not record an explicit freeze decision.

The implementation reads the Week 5 angular samples and writes separately to `derived_data/week7`. Earlier outputs remain unchanged.

## Important implementation correction

An angular-speed value belongs to the interval from the previous sample to the current sample. The Week 5 prototype included both event endpoints when finding peak velocity, so the first sample of a fixation could carry velocity from the preceding saccade interval. This did not change the Week 5 event-count sensitivity purpose, but it made those event-level peak-velocity fields unsuitable for Week 7 metrics.

`gaze_pipeline/week7_metrics.py` therefore implements interval-aware I-VT events:

- both endpoints are retained for duration and angular geometry;
- only intervals classified inside a saccade contribute to its peak velocity;
- fixation rows do not contain saccade velocity fields;
- the event table retains every accepted event and never deletes high-velocity events silently.

## Implemented metrics

### Fixations

- Duration distribution: mean, median, p10 and p90 in milliseconds.
- Spherical centroid: mean unit gaze vector converted back to azimuth/elevation.
- Dispersion: RMS, p95 and maximum great-circle radius around the spherical centroid.

The spherical definition is preferred to a rectangular azimuth/elevation range because it handles the azimuth wrap and retains angular meaning.

### Saccades

- Duration and rate.
- Great-circle start-to-end amplitude.
- Within-event path length and path efficiency.
- Interval-aware peak and mean velocity.
- Local tangent direction, where 0 degrees is right and 90 degrees is up.
- Eight-bin normalized direction entropy and circular resultant length.

Rate is reported per valid analysed minute and per clock recording minute. The denominator is explicit because missingness and fragmentation differ strongly by device.

### Main sequence

The classical main sequence links saccade amplitude with peak velocity and duration. Week 7 reports participant-level diagnostic fits rather than pooling thousands of events across participants:

- log10 peak velocity versus log10 amplitude: slope, intercept and R-squared;
- Spearman amplitude-peak-velocity association;
- linear duration-amplitude slope and R-squared;
- one fit using all detected saccades;
- one quality-restricted fit at or below 1000 deg/s.

The 1000 deg/s value is a transparent signal-quality flag inherited from Week 6, not a claim that every larger event is physiologically impossible. Those events remain in `ivt_events.csv`.

The main sequence was introduced as the relationship among saccade magnitude, duration and peak velocity by [Bahill, Clark and Stark (1975)](https://doi.org/10.1016/0025-5564(75)90075-9). At 50 Hz, peak velocity can sometimes be useful for saccades of at least about 5 degrees, but temporal reconstruction and filtering matter; Week 7 therefore treats it as diagnostic rather than clinical measurement ([Wierts, Janssen and Kingma, 2008](https://doi.org/10.1109/TBME.2008.925290)).

## Results from all eight recordings

The pipeline produced 18,899 events across the 90 and 60 deg/s settings, 16 recording summaries and 32 participant-level main-sequence rows.

Candidate-primary results at 90 deg/s:

| Recording | Coverage | Median fixation (ms) | Median saccade amplitude (deg) | Peaks above 1000 deg/s | Restricted main-sequence R-squared |
|---|---:|---:|---:|---:|---:|
| AR P2 | 84.25% | 320 | 5.11 | 3.38% | 0.850 |
| AR P3 | 92.33% | 340 | 4.75 | 0.14% | 0.832 |
| AR P4 | 93.83% | 260 | 6.15 | 4.26% | 0.896 |
| AR P5 | 92.74% | 360 | 5.23 | 3.15% | 0.812 |
| F2F P2 | 45.70% | 160 | 7.98 | 19.83% | 0.147 |
| F2F P3 | 79.67% | 220 | 19.12 | 68.71% | 0.348 |
| F2F P4 | 88.36% | 220 | 3.35 | 7.45% | 0.632 |
| F2F P5 | 67.87% | 440 | 4.32 | 18.47% | 0.639 |

These are descriptive diagnostics. In particular, the extreme F2F P3 amplitude and peak-velocity distribution is much more plausibly a signal/conversion warning than evidence of unusually fast natural eye movements.

Changing from 60 to 90 deg/s reduced AR saccade counts by 18.8%-22.7% and increased median amplitude by 18.9%-34.3%. For F2F, count changes ranged from -8.8% to -47.7% and median-amplitude changes from +25.2% to +97.2%. This threshold dependence is too large to hide in a single-number result.

## Metric selection beyond Week 7

Event-detector evaluations show that algorithm choice can materially change fixation and saccade properties, especially in dynamic data ([Andersson et al., 2017](https://doi.org/10.3758/s13428-016-0738-9)). The staged metric choice is therefore deliberate:

- **Implement now:** duration and dispersion distributions, amplitude, peak velocity, rate, direction entropy, path efficiency and main sequence.
- **Shortlist for Week 8:** MultiMatch and recurrence quantification analysis (RQA).
- **Defer:** convex hull and ScanMatch until a shared spatial/task frame is defensible.
- **Do not compare:** vergence/convergence because equivalent binocular 3D gaze is not available in both sources.

MultiMatch compares scanpaths across shape, direction, length, position and duration ([Dewhurst et al., 2012](https://doi.org/10.3758/s13428-012-0212-2)). RQA captures refixation and repeated temporal structure without predefined AOIs, but requires a justified spatial recurrence threshold ([Anderson et al., 2013](https://doi.org/10.3758/s13428-012-0299-5)). ScanMatch is established but requires spatial discretisation ([Cristino et al., 2010](https://doi.org/10.3758/BRM.42.3.692)). Gaze transition entropy is AOI-based in its original Markov formulation ([Krejtz et al., 2015](https://doi.org/10.1145/2834121)), so Week 7 uses AOI-free direction entropy instead.

## Supervisor update

1. The Week 7 metric layer runs on all recordings and fixes interval ownership for peak velocity.
2. Raw 90 deg/s is still a candidate, with raw 60 deg/s retained visibly as sensitivity output.
3. AR main-sequence diagnostics are comparatively coherent; F2F, especially P3, remains dominated by high-velocity quality concerns.
4. No behavioural comparison should begin until the detector setting, task pairing and F2F angular approximation are explicitly accepted.

Questions requiring a decision:

- Can raw I-VT at 90 deg/s now be frozen as the primary detector, with 60 deg/s as sensitivity?
- Should events above 1000 deg/s remain only flagged, or should a manually reviewed subset define a stronger artefact rule?
- Are comparable task phases available for P2-P5 in both conditions?
- For Week 8, should RQA be prioritised over MultiMatch given the uncertain shared spatial frame?

## Reproduction

```powershell
E:\python\python.exe run_week7.py --config config\week7_config.json
E:\python\python.exe scripts\validate_week7_outputs.py
E:\python\python.exe -m pytest -q -p no:cacheprovider
```

Compact versioned summaries are in `results/week7_*`; sample-level events remain under the ignored `derived_data/week7` directory.
