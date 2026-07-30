# Week 6: Detector Validation and Parameter Decision

## Scope

Week 6 tests the Week 5 event-detection prototype without performing an AR-versus-F2F behavioural comparison. The work evaluates velocity distributions, I-VT thresholds, I-DT dispersion thresholds, a three-sample median sensitivity transform, and agreement with Dikablis device-generated labels.

The raw recordings and previous derived outputs remain unchanged. New outputs are written to `derived_data/week6`.

## Implementation

- Added `gaze_pipeline/week6_validation.py` and `run_week6.py`.
- Added `config/week6_config.json` with explicit candidate parameters.
- Evaluated I-VT velocity thresholds of 30, 60, and 90 deg/s.
- Evaluated I-DT dispersion thresholds of 1.0, 1.5, and 2.0 degrees.
- Compared raw angular samples with a segment-aware median-3 transform.
- Recomputed angular speed after smoothing; smoothing never crosses an invalid-data segment boundary.
- Combined left/right Dikablis fixation and saccade flags conservatively. Conflicting or unlabelled samples were excluded from agreement metrics.
- Added five focused unit tests and a read-only output validator.

## Main Results

All four F2F recordings provided usable device labels, but coverage differed: 78.3% for P2 and 90.5%-92.8% for P3-P5. The reference remains an automated device output, not manual ground truth.

Among the I-VT candidates, raw data with a 90 deg/s threshold produced the strongest participant-level balanced-accuracy result: macro balanced accuracy 0.895, minimum participant balanced accuracy 0.806, pooled accuracy 0.893, and pooled Cohen's kappa 0.472. Agreement varied by participant, especially for the minority saccade class.

Median-3 smoothing had a much larger effect on F2F than AR. It reduced p99 angular speed by 12.8%-43.2% for F2F, compared with 1.0%-2.8% for AR. At the 60 deg/s prototype threshold, F2F saccade event counts changed by -8.9% to -37.4%, while AR changes remained between -1.2% and -2.9%. This is useful evidence of hardware-sensitive high-frequency behaviour, but it does not prove that every removed spike is noise.

I-DT fixation overlap increased with larger dispersion thresholds and median-3 smoothing. The result was not stable enough to select an I-DT threshold: for example, P4 fixation recall ranged from 0.020 at raw 1.0 degrees to 0.523 at median-3 2.0 degrees.

## Decision

Detector parameters are **not frozen** at the end of Week 6. Raw I-VT at 90 deg/s is the leading provisional candidate because it best matches the available device labels without introducing a condition-dependent smoothing transform. It should be reviewed with the supervisor before becoming the primary analysis setting.

No Week 6 result is interpreted as an AR-versus-F2F behavioural difference. The F2F angular coordinates remain based on the Week 5 specification-based FOV approximation rather than recording-specific calibration.

## Supervisor Update

1. A reproducible validation stage now runs on all P2-P5 AR and F2F recordings.
2. Device-label agreement favours raw I-VT at 90 deg/s, but kappa is moderate and labels are not ground truth.
3. Median-3 smoothing changes F2F speed tails and event counts much more than AR, so adopting it could bias the comparison.
4. The proposed decision is to keep raw 90 deg/s as a provisional candidate and delay parameter freezing until supervisor review.

Questions for the meeting:

- Is the conservative use of Dikablis labels acceptable as a sanity check only?
- Should raw I-VT at 90 deg/s be fixed as the primary detector, with 60 deg/s and median-3 reported as sensitivity analyses?
- Is a small manually annotated validation subset required before parameter freezing?

## Reproduction

```powershell
E:\python\python.exe run_week6.py --config config\week6_config.json
E:\python\python.exe scripts\validate_week6_outputs.py
E:\python\python.exe -m pytest -q -p no:cacheprovider
```

Generated outputs are written to `derived_data/week6`. Compact versioned results are in `results`, and the concise decision table is `docs/en/week6_validation_parameters.csv`.
