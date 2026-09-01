# Dikablis Glasses 3 Information Request

The current project compares region-free gaze metrics from Ergoneers Dikablis Glasses 3 recordings with Varjo/Unity AR recordings. The Dikablis export provides scene-frame Gaze X/Y coordinates, but the available project files do not contain recording-specific camera calibration metadata.

## Essential questions

1. Are exported Gaze X/Y coordinates referenced to the raw distorted 1920x1080 scene-camera image, or to a rectified/undistorted image?
2. Can Ergoneers provide the scene-camera intrinsic matrix, lens-distortion coefficients, projection model or an official pixel-to-ray mapping for Dikablis Glasses 3 1920x1080 exports?

These details are needed to convert scene-frame pixels to defensible visual angles for fixation dispersion, saccade amplitude, peak velocity and angular-radius recurrence analysis.

## Helpful questions

3. Does D-Lab store per-recording gaze calibration or validation accuracy/precision results? If so, where are they available in the project or export files?
4. Which algorithm, coordinate units and thresholds generate the exported Dikablis fixation and saccade labels?

Until this information is available, the project will describe the existing 116/60-degree field-of-view conversion as a specification-based approximation and use the device event labels only as a sanity-check reference.
