# Project Trackers: Weeks 1-5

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
