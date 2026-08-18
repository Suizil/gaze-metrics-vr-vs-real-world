# Project Trackers: Weeks 1-7

The `Meeting Agenda` section is intentionally left blank on every tracker.

## Week 1 - Initial Supervisor Meeting

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope defined and documented |
| Problem Analysis | On track | Initial data and device risks mapped |
| Research Insight | Not started | Literature review begins in Week 2 |
| Research Contribution | Not started | No contribution claim at this stage |
| Design and Implementation | Not started | Planned for later weeks |
| Evaluation | Not started | No method evaluation yet |
| Reflection | On track | Week 1 findings recorded |
| Dissertation | On track | Project notes started |

### Completed Activities This week

- Defined the region-free AR versus Face-to-Face gaze comparison and high-level research aim.
- Inventoried 8 recordings for P2-P5 and identified the core Varjo and Dikablis fields.
- Documented the main cross-device comparability and data-quality risks without changing raw data.

### Upcoming Activities - Next week

- Review literature on gaze-event detection and region-free metrics.
- Prioritise core, extended and deferred measures.
- Select candidate detectors that can be applied consistently to both conditions.

### Issues, Risks and Concerns

- AR provides 3D gaze directions, while F2F provides 2D scene-camera pixels; they cannot yet be compared directly.
- F2F files differ in schema and valid-gaze availability, and key calibration metadata is still missing.

## Week 2 - Literature Review and Metric Selection

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope remains stable |
| Problem Analysis | Completed | Main methodological risks defined |
| Research Insight | On track | Literature and metric framework established |
| Research Contribution | Not started | No original result claimed |
| Design and Implementation | Not started | Technical design starts in Week 3 |
| Evaluation | Not started | No detector evaluation yet |
| Reflection | On track | Method choices and limitations recorded |
| Dissertation | On track | Literature notes documented |

### Completed Activities This week

- Reviewed Salvucci and Goldberg (2000) and Holmqvist et al. (2015).
- Organised core, extended and deferred gaze metrics for the project.
- Selected I-VT and I-DT as initial candidates and chose a unified detector strategy for both conditions.

### Upcoming Activities - Next week

- Define a canonical sample schema and AR/F2F field mappings.
- Plan time alignment, common reference-frame handling and provenance fields.
- Specify the samples, events, metrics and quality outputs.

### Issues, Risks and Concerns

- The formal literature base is still limited and will need expansion later.
- Camera calibration/FOV, AR axis definitions, paired design and task synchronisation remain unconfirmed.

## Week 3 - Common Schema and Pipeline Design

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope remains stable |
| Problem Analysis | Completed | Cross-device constraints defined |
| Research Insight | On track | Common analysis framework designed |
| Research Contribution | Not started | No behavioural conclusion yet |
| Design and Implementation | On track | Implementation-ready blueprint completed |
| Evaluation | Not started | Starts after implementation |
| Reflection | On track | Decisions and assumptions logged |
| Dissertation | On track | Methods notes documented |

### Completed Activities This week

- Designed the canonical sample schema and explicit AR/F2F field mappings.
- Proposed azimuth/elevation as the preferred common representation and 50 Hz as a candidate common rate.
- Planned samples, events, metrics and quality outputs with provenance and read-only raw data.

### Upcoming Activities - Next week

- Implement read-only loaders for all 8 recordings.
- Audit validity, sampling intervals and data gaps.
- Generate canonical and 50 Hz nearest-neighbour outputs without interpolation.

### Issues, Risks and Concerns

- F2F camera parameters and the AR coordinate convention remain provisional.
- The meaning of F2F `(0,0)` gaze values and cross-condition task synchronisation are not yet confirmed.

## Week 4 - Data Loading, Quality Audit and 50 Hz Alignment

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope remains stable |
| Problem Analysis | Completed | Data-quality risks quantified |
| Research Insight | On track | Quality interpretation refined |
| Research Contribution | Not started | No behavioural result claimed |
| Design and Implementation | On track | Loaders and alignment implemented |
| Evaluation | On track | Outputs independently checked |
| Reflection | On track | Quality findings documented |
| Dissertation | On track | Reproducible methods notes written |

### Completed Activities This week

- Implemented read-only AR JSON and F2F TSV loaders for all 8 recordings.
- Produced canonical tables and 50 Hz nearest-neighbour alignment with no interpolation.
- Audited coverage and gaps, then independently validated the vectorised v2 outputs.

### Upcoming Activities - Next week

- Build a common angular reference frame.
- Segment event sequences at invalid samples and gaps.
- Prototype common I-VT/I-DT detectors and run threshold-sensitivity checks.

### Issues, Risks and Concerns

- F2F P2 has only 60.69% valid coverage on the 50 Hz grid, and all recordings contain long gaps.
- F2F angular calibration and the AR axis definition remain approximate or unconfirmed.
- Mixed-table gaze-row ratios must not be compared directly with common-grid coverage.

## Week 5 - Angular Framework and Event Detection Prototype

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope remains stable |
| Problem Analysis | Completed | Signal and detector risks quantified |
| Research Insight | On track | Sensitivity findings documented |
| Research Contribution | Not started | Formal condition comparison has not begun |
| Design and Implementation | On track | Angular/event prototype completed |
| Evaluation | Issues | Thresholds and noise handling are not frozen |
| Reflection | On track | Interpretation boundaries recorded |
| Dissertation | On track | Week 5 methods and limitations documented |

### Completed Activities This week

- Converted both conditions to a common angular representation and labelled the F2F mapping as an approximation.
- Segmented sequences at invalid samples/gaps and ran shared I-VT and I-DT prototypes.
- Tested 6 parameter sets across 8 recordings and independently validated the outputs.

### Upcoming Activities - Next week

- Compare results with Dikablis built-in labels as a sanity check.
- Inspect velocity spikes, noise and candidate smoothing before freezing detector thresholds.
- Document the selected detector configuration and validation evidence.

### Issues, Risks and Concerns

- F2F P2/P5 have reduced angular coverage, and P2 is highly fragmented.
- Detector outputs are threshold-sensitive; F2F P3 also contains implausibly high velocity spikes.
- Current event counts are diagnostic only, not evidence of AR/F2F behavioural differences.

## Week 6 - Detector Validation and Parameter Decision

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope remains stable |
| Problem Analysis | Completed | Validation and preprocessing risks quantified |
| Research Insight | On track | Detector-validation evidence documented |
| Research Contribution | Not started | Formal condition comparison has not begun |
| Design and Implementation | On track | Reproducible validation stage completed |
| Evaluation | Issues | Detector parameters remain unfrozen |
| Reflection | On track | Parameter decision boundary recorded |
| Dissertation | On track | Week 6 methods and limitations documented |

### Completed Activities This week

- Validated I-VT/I-DT candidates and raw versus segment-aware median-3 processing across all 8 recordings.
- Found raw I-VT at 90 deg/s to be the leading device-label agreement candidate: macro balanced accuracy 0.895 and pooled Cohen's kappa 0.472.
- Passed 5 focused unit tests and the read-only Week 6 output validator.

### Upcoming Activities - Next week

- Review raw I-VT at 90 deg/s and the need for a manually annotated subset with the supervisor.
- Freeze the primary detector only after supervisor approval.
- Then compute core fixation/saccade metrics and the first main-sequence diagnostic.

### Issues, Risks and Concerns

- Dikablis automated labels are a sanity-check reference rather than manual ground truth; pooled kappa is only moderate.
- Median-3 reduces F2F p99 speed by 12.8%-43.2%, compared with 1.0%-2.8% for AR, so adopting it by default could create asymmetric preprocessing.
- Parameters remain unfrozen, F2F angles remain specification-based approximations, and no AR/F2F behavioural comparison has started.

## Week 7 - Core Metrics and Main-Sequence Diagnostics

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Scope remains stable |
| Problem Analysis | Completed | Event interval semantics corrected |
| Research Insight | On track | Core and advanced metric choices defended |
| Research Contribution | Not started | No formal condition comparison |
| Design and Implementation | On track | Week 7 metric layer completed |
| Evaluation | Issues | F2F high-velocity quality concerns remain |
| Reflection | On track | Weekly design rationale documented |
| Dissertation | On track | Terminology and code guide written |

### Completed Activities This week

- Implemented interval-aware I-VT and corrected event peak-velocity ownership.
- Computed fixation duration/dispersion and saccade amplitude/duration/rate/peak velocity/direction metrics.
- Produced participant-level all-event and quality-restricted main-sequence diagnostics.
- Ran all eight recordings at candidate-primary 90 deg/s and sensitivity 60 deg/s.
- Added six focused tests, a real-output validator, and a Week 1-7 design review.

### Upcoming Activities - Next week

- Obtain an explicit detector-freeze and task-phase decision from the supervisor.
- Prioritise angular-threshold RQA if task alignment remains uncertain.
- Add MultiMatch only after comparable phases and spatial interpretation are confirmed.

### Issues, Risks and Concerns

- F2F P3 has 68.71% of 90 deg/s saccade candidates above the 1000 deg/s quality flag.
- F2F main-sequence diagnostics are weaker and more participant-variable than AR diagnostics.
- Threshold changes materially alter F2F event counts and amplitude distributions.
- Week 7 values remain descriptive diagnostics, not evidence of a behavioural condition effect.

## Week 8 - Detector Freeze and Scanpath Method Evaluation

### Key milestone status

| Key milestone | Status | Status note |
|---|---|---|
| Project Topic & High-Level Scope | Completed | Region-free comparison scope stable |
| Problem Analysis | Completed | Unpaired design and velocity boundary recorded |
| Research Insight | On track | Human-eye RQA and MultiMatch evaluated |
| Research Contribution | Not started | No formal condition-effect claim |
| Design and Implementation | On track | Week 8 method layer completed |
| Evaluation | On track | Threshold stability and quality review reported |
| Reflection | On track | Method choice defended against alternatives |
| Dissertation | On track | Week 8 methods and limits documented |

### Completed Activities This week

- Froze raw I-VT at 90 deg/s and retained raw 60 deg/s as sensitivity.
- Recorded that AR and F2F P2-P5 are independent participants and must not be paired by ID.
- Implemented RQA with angular-radius sensitivity and shuffled-order baselines.
- Implemented standard five-dimensional MultiMatch with `multimatch-gaze 0.1.3`.
- Evaluated 56 primary RQA windows and 196 primary MultiMatch comparisons over seven complete shared windows.
- Replaced the 1000 deg/s diagnostic with a 700 deg/s physiological quality flag.
- Built and numerically reviewed a 16-event F2F high-velocity packet.
- Recomputed main-sequence diagnostics with a 700 deg/s quality restriction.
- Added seven focused tests and a complete Week 8 output validator.

### Upcoming Activities - Next week

- Define an unpaired participant-level descriptive comparison strategy.
- Decide which quality variables can be reported without overfitting eight participants.
- Seek genuine task-phase annotations before interpreting cross-condition MultiMatch scores.
- Complete scene-video checks for the 16 high-velocity review timestamps if feasible.

### Issues, Risks and Concerns

- F2F P3 has 73.36% of frozen-primary saccade candidates above 700 deg/s.
- Ordinal 30-second windows are method-evaluation units, not matched tasks.
- MultiMatch vector and length scores show near-ceiling behaviour across scopes.
- F2F angular coordinates remain specification-based rather than recording-calibrated.
- Four independent participants per condition are insufficient for event-level inferential claims.
