# Literature and Book Reading Inventory and Timeline

**Status date: 18 August 2026**

## Classification Rules

- **Read** is used only when the project documentation explicitly records that a paper was reviewed and a methodological note was produced from it.
- **Consulted** means that only the chapters or topics directly relevant to the project were examined; it does not mean that the entire book was read.
- **Planned** sources are new recommendations mapped to the existing Week 6–12 roadmap. These titles had not previously been recorded in the project and must not be counted as completed reading.
- The *Ergoneers Dikablis Glasses 3 Quick Start Guide* is a technical device document and is not included in the paper/book count.

## Summary

| Category | Count | Interpretation |
|---|---:|---|
| Papers read | 1 | A methodological note on event detection has been completed |
| Books consulted | 1 | Selected topics were consulted; a full-book reading is not confirmed |
| Core papers planned | 8 | Directly linked to Week 6–11 deliverables |
| Optional papers planned | 5 | To be read only if time allows or a methodological decision requires them |
| Technical documents | 1 | Dikablis device specifications; not counted as an academic source |

If the complete plan is finished, the inventory will contain **14 papers and 1 book**. At present, the confirmed completed reading is **1 paper and 1 selectively consulted book**.

## 1. Existing Reading Record

### R01 — Paper read

Salvucci, D. D., & Goldberg, J. H. (2000). *Identifying Fixations and Saccades in Eye-Tracking Protocols*. ETRA '00. <https://doi.org/10.1145/355017.355028>

- **Use in the project:** Provides the foundational classification of I-VT, I-DT and other eye-movement event-detection approaches.
- **Resulting methodological position:** AR and F2F data should be processed with a common detector. I-VT more directly supports saccade velocity, amplitude and main-sequence analysis, whereas I-DT more directly supports fixation duration and dispersion.
- **Evidence of completion:** A dedicated reading note is included in `docs/week2_literature_and_metrics.md`, and the weekly progress record explicitly lists the paper as reviewed.

### R02 — Book consulted, not read in full

Holmqvist, K., et al. (2015). *Eye Tracking: A Comprehensive Guide to Methods and Measures*. Oxford University Press. ISBN 9780198738596.

- **Topics consulted:** Definitions of fixations, saccades and scanpaths; common eye-movement measures; accuracy, precision, data loss and sampling rate; and limits on cross-device interpretation.
- **Use in the project:** Supports treating signal quality as a covariate or interpretive condition and prioritising measures that are explainable and relatively robust across devices.
- **Completion boundary:** The original note explicitly recommends consulting selected topics rather than reading the full book. It should therefore not be recorded as “completed in full”.

### Technical material excluded from the academic count

- *Ergoneers Dikablis Glasses 3 Quick Start Guide*: used to verify a 1920 × 1080 field camera, 116° horizontal field of view and 60° vertical field of view. This is a device document, not an academic paper.

## Week 8 Targeted Consultation Record

The following sources were selectively consulted for the implemented Week 8 decisions. They are not recorded as full-paper reads.

1. Anderson, N. C., et al. (2013). *Recurrence quantification analysis of eye movements*. <https://doi.org/10.3758/s13428-012-0299-5>
   - **Scope consulted:** Human eye-movement application, fixation-distance recurrence definition, recurrence/determinism/laminarity/CORM interpretation, line length and radius-selection sections.
   - **Implementation use:** Supports human RQA, the 2-degree primary recurrence radius, 1-/3-degree sensitivity, and shuffled-order comparison.
2. Dewhurst, R., et al. (2012). *It depends on how you look at it: Scanpath comparison in multiple dimensions with MultiMatch*. <https://doi.org/10.3758/s13428-012-0212-2>
   - **Scope consulted:** Multi-dimensional scanpath comparison concept and the five similarity dimensions.
   - **Implementation use:** Supports vector, direction, length, position and duration outputs.
3. Wagner, A. S., et al. (2019). *multimatch-gaze: The MultiMatch algorithm for gaze path comparison in Python*. <https://doi.org/10.21105/joss.01525>
   - **Scope consulted:** Software paper, API and standard implementation documentation.
   - **Implementation use:** Supports using `multimatch-gaze 0.1.3` rather than creating a local approximation of MultiMatch.

## 2. Future Reading Timeline

### Week 6: Detector Validation — 28 July to 3 August 2026

**Purpose:** Establish why detector comparison, parameter sweeps and careful validation in dynamic environments are necessary.

1. **Core P01** — Andersson, R., et al. (2017). *One algorithm to rule them all? An evaluation and discussion of ten eye movement event-detection algorithms*. *Behavior Research Methods, 49*(2), 616–637. <https://doi.org/10.3758/s13428-016-0738-9>
   - **Reading focus:** How detector choice changes event durations; sample-level versus event-level evaluation; reduced performance for dynamic stimuli.
   - **Linked task:** Dikablis-label sanity checks, agreement across thresholds and justification of the primary detector.
2. **Core P02** — Nejad, A., Ghiani, A., Cornelissen, F. W., et al. (2026). *Detecting gaze shifts of moving observers in dynamic environments*. *Behavior Research Methods, 58*, 131. <https://doi.org/10.3758/s13428-026-02972-8>
   - **Reading focus:** I-VT, I-DT and parameter sweeps for moving observers and dynamic scenes; sample-level and event-level evaluation.
   - **Linked task:** Dynamic-noise risks in the project's naturalistic F2F interaction condition.
3. **Optional P03** — Nyström, M., & Holmqvist, K. (2010). *An adaptive algorithm for fixation, saccade, and glissade detection in eyetracking data*. *Behavior Research Methods, 42*(1), 188–204. <https://doi.org/10.3758/BRM.42.1.188>
   - **Read if:** A fixed I-VT threshold cannot explain between-participant differences in noise. Focus on adaptive thresholds and glissade handling.

### Week 7: Core Metrics and Data Quality — 4 to 10 August 2026

**Purpose:** Freeze the definitions of the core measures and report data-quality measures separately from behavioural measures.

1. **Core P04** — Niehorster, D. C., Nyström, M., Hessels, R. S., et al. (2026). *The fundamentals of eye tracking, Part 7: Determining data quality*. *Behavior Research Methods, 58*, 183. <https://doi.org/10.3758/s13428-026-03039-4>
   - **Reading focus:** Operationalisation and reporting of accuracy, precision and data loss; which measures can be inferred from the existing recordings and which require dedicated validation data.
   - **Linked task:** Avoid presenting device specifications or common-grid coverage as recording-specific accuracy.
2. **Core P05** — Bahill, A. T., Clark, M. R., & Stark, L. (1975). *The main sequence, a tool for studying human eye movements*. *Mathematical Biosciences, 24*(3–4), 191–204. <https://doi.org/10.1016/0025-5564(75)90075-9>
   - **Reading focus:** Relationships among saccade amplitude, duration and peak velocity, and appropriate interpretation of main-sequence plots.
   - **Linked task:** The first main-sequence diagnostic in Week 7.
3. **Optional P06** — Holmqvist, K., Nyström, M., & Mulvey, F. (2012). *Eye tracker data quality: What it is and how to measure it*. ETRA '12, 45–52. <https://doi.org/10.1145/2168556.2168563>
   - **Read if:** The dissertation needs the classic definitions of accuracy, precision and data quality, or a historical comparison with the 2026 guidance.

### Week 8: Scanpath Metrics — 11 to 17 August 2026

**Purpose:** Complete region-free scanpath length, step distribution and directional bias before deciding whether to add entropy or recurrence.

1. **Core P07** — Niehorster, D. C., Nyström, M., Hessels, R. S., et al. (2025). *The fundamentals of eye tracking part 4: Tools for conducting an eye tracking study*. *Behavior Research Methods, 57*, 46. <https://doi.org/10.3758/s13428-024-02529-7>
   - **Reading focus:** Tools for scanpath, entropy and recurrence analysis after fixation classification, including their conditions of use.
   - **Linked task:** Select reproducible measures without introducing unnecessary AOI or semantic processing.
2. **Optional P08** — Le Meur, O., & Baccino, T. (2013). *Methods for comparing scanpaths and saliency maps: Strengths and weaknesses*. *Behavior Research Methods, 45*(1), 251–266. <https://doi.org/10.3758/s13428-012-0226-9>
   - **Read if:** Week 8 expands from simple region-free summaries to scanpath similarity or saliency-map comparison.

### Week 9: Statistical Comparison — 18 to 24 August 2026

**Purpose:** Confirm the experimental unit, pairing and independence assumptions before statistical comparison. Large numbers of gaze samples must not be treated as large numbers of independent participants.

1. **Core P09** — Lazic, S. E. (2010). *The problem of pseudoreplication in neuroscientific studies: Is it affecting your analysis?* *BMC Neuroscience, 11*, 5. <https://doi.org/10.1186/1471-2202-11-5>
   - **Reading focus:** Pseudoreplication in repeated, nested and temporally correlated measurements.
   - **Linked task:** Establish participants as the main independent units; sample or event counts are not substitutes for the participant sample size.
2. **Optional/conditional P10** — Luke, S. G. (2017). *Evaluating significance in linear mixed-effects models in R*. *Behavior Research Methods, 49*(4), 1494–1502. <https://doi.org/10.3758/s13428-016-0809-y>
   - **Read if:** The supervisor confirms a paired or repeated-measures design and the participant sample is sufficient for the proposed model.
   - **Current limitation:** The demo dataset contains only P2–P5. A large number of samples or events does not justify a complex inferential model. Without additional participants, the analysis should prioritise descriptive, participant-level and sensitivity results.

### Week 10: Robustness — 25 to 31 August 2026

**Purpose:** Explain how detector thresholds, data loss and noise affect the results.

1. **Core P11** — Blignaut, P. (2009). *Fixation identification: The optimum threshold for a dispersion algorithm*. *Attention, Perception, & Psychophysics, 71*(4), 881–895. <https://doi.org/10.3758/APP.71.4.881>
   - **Reading focus:** Effects of the I-DT dispersion metric and threshold on fixation count, position, size and duration.
   - **Linked task:** Explain the 1.0°, 1.5° and 2.0° sensitivity results systematically instead of selecting only the most favourable setting.
2. **Optional P12** — Hessels, R. S., Niehorster, D. C., Kemner, C., et al. (2017). *Noise-robust fixation detection in eye movement data: Identification by two-means clustering (I2MC)*. *Behavior Research Methods, 49*, 1802–1823. <https://doi.org/10.3758/s13428-016-0822-1>
   - **Read if:** Fixed thresholds and transparent smoothing remain insufficient for the noise or data loss in F2F P2, P3 or P5. Use I2MC as a robustness comparison rather than silently replacing the primary pipeline.

### Week 11: Writing and Reporting — 1 to 7 September 2026

1. **Core P13** — Carter, B. T., & Luke, S. G. (2020). *Best practices in eye tracking research*. *International Journal of Psychophysiology, 155*, 49–62. <https://doi.org/10.1016/j.ijpsycho.2020.05.010>
   - **Reading focus:** Methodological transparency, data quality, measure selection, threats to validity and minimum reporting content.
   - **Linked task:** Final checks of the Methods, Results and Limitations sections and all figure captions.

### Week 12: Final Verification — 8 to 14 September 2026

- Do not add any new mandatory reading.
- Recheck the passages from R01, R02 and P01–P13 that are actually used to support dissertation claims.
- Verify every in-text citation, reference-list entry, DOI and figure/table method description.
- Do not add an optional paper to the final reference list merely to increase the count if it was not actually read or cited in the dissertation.

## 3. Recommended Reading-Note Template

Record only the following five items after completing each source:

1. Completion date and reading scope: full paper, selected chapter, or only the Methods and Limitations sections.
2. The central question addressed by the source.
3. Methods or definitions that can be used directly in this project.
4. Assumptions, equipment, sampling rates or task settings that differ from this project.
5. Final use: Methods, Results, Discussion, Limitations or background only.

The item-level, machine-maintainable version is available in `docs/en/literature_reading_inventory_2026-07-28.csv`.
