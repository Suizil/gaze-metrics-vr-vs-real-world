# Week 1 Project Understanding and Data Notes

## Project understanding

This project compares region-free gaze metrics between recordings collected in an Augmented Reality / VR-mediated condition and a Face-to-Face real-world condition. The main research question is whether gaze behaviour differs across the two conditions, while avoiding the mistake of treating hardware or data-quality differences as behavioural effects.

The first week is only for understanding the project and the available data. It does not include data cleaning, resampling, coordinate conversion, event detection, or statistical comparison.

The important technical challenge is that the two conditions come from different systems. The Augmented Reality data is stored as Varjo-style JSON with gaze direction vectors and validity status. The Face-to-Face data is stored as Dikablis tab-separated text with 2D scene-camera gaze coordinates, pupil measures, built-in fixation/saccade labels, and paired videos. Later stages will need a common sampling rate and reference frame, but this week only identifies those needs.

## Dataset inventory

The demo data folder contains two condition folders:

- `Augmented Reality`: four JSON files, one each for P2, P3, P4, and P5.
- `Face-to-Face`: four participant folders, P2-P5. Each contains one `CsvData.txt` file and two `.mp4` videos.

The participant IDs overlap across both conditions, which suggests the data may support paired comparisons, but this should be confirmed with the supervisor before treating them as matched observations.

## Augmented Reality data

The AR files contain frame-level records. The most useful fields are:

- `time`: timestamp-like value for each frame.
- `frameNumber`: sequential frame number.
- `varjoEyetrackingData.gazeForward`: 3D gaze direction vector.
- `varjoEyetrackingData.gazeOrigin`: 3D gaze origin.
- `varjoEyetrackingData.status`: overall gaze validity, mainly `Valid` or `Invalid`.
- `leftStatus` and `rightStatus`: per-eye tracking state, including `Tracked`, `Compensated`, `Visible`, and `Invalid`.
- Pupil/iris/eye-openness fields, such as `leftPupilSize`, `rightPupilSize`, `leftEyeOpenness`, `rightEyeOpenness`, and iris diameter fields.
- Interaction/context fields: `avatarVisible`, `avatarIsTalking`, `segmentName`.

Initial observations:

| Participant | Frames | Duration (s) | Approx. Hz | Valid gaze |
|---|---:|---:|---:|---:|
| P2 | 12,301 | 246 | 50.00 | 84.25% |
| P3 | 13,755 | 275 | 50.02 | 92.32% |
| P4 | 13,719 | 274 | 50.07 | 93.81% |
| P5 | 12,933 | 258 | 50.13 | 92.74% |

The AR data appears relatively consistent across participants. It also includes contextual information about the avatar and body segment names, which may help interpret gaze behaviour later if the project needs context-aware analysis. For the core region-free comparison, the most important AR signal is still the gaze direction vector plus the validity status.

## Face-to-Face data

The Face-to-Face data uses tab-separated text files exported from Dikablis. The most useful fields are:

- `rec_time`: recording-relative time.
- `UTC`: millisecond timestamp-like value.
- `Dikablis Glasses 3_Field Data_Scene Cam_Original_Gaze_Gaze X`.
- `Dikablis Glasses 3_Field Data_Scene Cam_Original_Gaze_Gaze Y`.
- Left and right pupil position/area/height/width fields.
- Built-in left/right fixation columns.
- Built-in left/right saccade columns, including duration and angle.

Initial observations:

| Participant | Rows | Columns | Duration (s) | Valid gaze rows | Valid gaze |
|---|---:|---:|---:|---:|---:|
| P2 | 30,568 | 66 | 232.85 | 8,151 | 26.67% |
| P3 | 27,585 | 26 | 250.91 | 12,309 | 44.62% |
| P4 | 22,455 | 26 | 249.52 | 13,500 | 60.12% |
| P5 | 15,898 | 26 | 264.95 | 14,083 | 88.58% |

The useful Face-to-Face gaze stream appears to be approximately 58.82Hz when considering rows with non-empty, non-zero gaze X/Y values. This is only a descriptive first-week observation, not a cleaning decision.

P2 differs from the other Face-to-Face files because it has 66 columns and includes marker-coordinate fields for Brasilia, Seoul, Zurich, and Monaco. P3-P5 have 26 columns and do not include marker-coordinate columns. This means later code should not assume every Face-to-Face file has exactly the same schema.

Each Face-to-Face participant also has two video files:

- A scene camera video.
- An original eye-tracking video, likely with eye-tracking overlay or original device output.

The exact interpretation of the two video files should be confirmed with the supervisor.

## First-week interpretation

The data appears suitable for the planned project because both conditions provide time-indexed gaze information for P2-P5. However, the two conditions expose gaze in different forms: AR provides 3D gaze direction vectors, while Face-to-Face provides 2D scene-camera gaze coordinates. This difference explains why later weeks need alignment to a common sampling rate and reference frame.

The biggest early risk is signal-quality imbalance. AR has relatively high valid-gaze percentages, while Face-to-Face validity varies strongly by participant. This should be reported as an early observation, not solved in Week 1.

Another useful observation is that Dikablis already provides fixation and saccade columns. These may be useful as reference labels or sanity checks later, but the project should confirm whether the final comparison should rely on a unified event detector applied to both conditions.

## Suggested supervisor update

I have completed an initial inspection of the demo data. The Augmented Reality condition contains one JSON file per participant for P2-P5, with frame-level Varjo eye-tracking data at about 50Hz. The most useful fields are 3D gaze direction, gaze origin, validity status, per-eye status, pupil/iris fields, and avatar/context fields.

The Face-to-Face condition contains one Dikablis text export and two videos per participant. The text files include recording time, UTC, 2D scene-camera gaze X/Y, pupil fields, and built-in fixation/saccade labels. The usable gaze stream appears to be about 58.82Hz. P2 has extra marker-coordinate columns, while P3-P5 do not.

At this stage, the main data-quality observation is that AR has relatively high valid-gaze percentages, while Face-to-Face valid gaze varies substantially across participants. I will not start cleaning yet, but this looks like an important signal-quality issue to track in later analysis.

## Questions for supervisor

1. Are P2-P5 in Augmented Reality and Face-to-Face the same participants, and should they be treated as paired observations?
2. How should the two Face-to-Face videos be interpreted: is one the plain scene-camera recording and the other the original eye-tracking video with overlay?
3. Should the later analysis use Dikablis built-in fixation/saccade labels as a reference, or should fixation/saccade events be redetected with one unified method across both AR and Face-to-Face data?
