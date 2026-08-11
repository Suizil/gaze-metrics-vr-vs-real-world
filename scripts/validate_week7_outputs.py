"""Read-only consistency checks for Week 7 core-metric outputs."""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "derived_data" / "week7"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    events = read_rows(OUTPUT / "ivt_events.csv")
    summaries = read_rows(OUTPUT / "recording_metric_summary.csv")
    main_sequence = read_rows(OUTPUT / "main_sequence_summary.csv")

    if len(summaries) != 16:
        raise AssertionError(f"Expected 16 recording summaries, found {len(summaries)}")
    if len(main_sequence) != 32:
        raise AssertionError(f"Expected 32 main-sequence rows, found {len(main_sequence)}")
    if not events:
        raise AssertionError("Week 7 event table is empty")

    event_ids = [row["event_id"] for row in events]
    if len(set(event_ids)) != len(event_ids):
        raise AssertionError("Week 7 event IDs are not unique")

    expected_recordings = {(condition, f"P{number}") for condition in ("AR", "F2F") for number in range(2, 6)}
    summary_recordings = {(row["condition"], row["participant_id"]) for row in summaries}
    if summary_recordings != expected_recordings:
        raise AssertionError("Week 7 summaries do not cover all eight recordings")

    expected_settings = {("candidate_primary", "90.0"), ("sensitivity", "60.0")}
    for recording in expected_recordings:
        settings = {
            (row["analysis_role"], row["velocity_threshold_deg_s"])
            for row in summaries
            if (row["condition"], row["participant_id"]) == recording
        }
        if settings != expected_settings:
            raise AssertionError(f"Unexpected Week 7 settings for {recording}: {settings}")

    event_counts: Counter[tuple[str, str, str, str, str]] = Counter()
    for row in events:
        threshold = float(row["velocity_threshold_deg_s"])
        duration = float(row["duration_ms"])
        if int(row["sample_count"]) != int(row["interval_count"]) + 1:
            raise AssertionError(f"Sample/interval count mismatch: {row['event_id']}")
        if row["parameter_status"] != "provisional_pending_supervisor_approval":
            raise AssertionError(f"Parameter status was overstated: {row['event_id']}")
        if row["event_type"] == "fixation":
            if duration < 100.0 - 1e-9:
                raise AssertionError(f"Short fixation retained: {row['event_id']}")
            if not row["fixation_dispersion_rms_deg"]:
                raise AssertionError(f"Fixation lacks spherical dispersion: {row['event_id']}")
            if row["saccade_peak_velocity_deg_s"]:
                raise AssertionError(f"Saccade velocity leaked into fixation: {row['event_id']}")
        elif row["event_type"] == "saccade":
            if duration < 20.0 - 1e-9:
                raise AssertionError(f"Short saccade retained: {row['event_id']}")
            if float(row["saccade_peak_velocity_deg_s"]) < threshold - 1e-9:
                raise AssertionError(f"Saccade peak is below its I-VT threshold: {row['event_id']}")
            if row["fixation_dispersion_rms_deg"]:
                raise AssertionError(f"Fixation dispersion populated for saccade: {row['event_id']}")
        else:
            raise AssertionError(f"Unknown event type: {row['event_type']}")
        event_counts[
            (
                row["condition"],
                row["participant_id"],
                row["analysis_role"],
                row["velocity_threshold_deg_s"],
                row["event_type"],
            )
        ] += 1

    summaries_by_key: dict[tuple[str, str, str, str], dict[str, str]] = {}
    for row in summaries:
        key = (row["condition"], row["participant_id"], row["analysis_role"], row["velocity_threshold_deg_s"])
        summaries_by_key[key] = row
        if int(row["fixation_count"]) != event_counts[key + ("fixation",)]:
            raise AssertionError(f"Fixation count mismatch for {key}")
        if int(row["saccade_count"]) != event_counts[key + ("saccade",)]:
            raise AssertionError(f"Saccade count mismatch for {key}")
        for field in (
            "angular_valid_ratio",
            "classified_duration_ratio",
            "saccade_peak_velocity_above_limit_ratio",
            "saccade_path_efficiency_mean",
            "saccade_direction_entropy_normalized",
            "saccade_direction_resultant_length",
        ):
            if row[field] and not 0.0 <= float(row[field]) <= 1.0:
                raise AssertionError(f"Metric outside [0, 1]: {field}={row[field]}")

    main_keys = set()
    for row in main_sequence:
        key = (row["condition"], row["participant_id"], row["analysis_role"], row["velocity_threshold_deg_s"])
        full_key = key + (row["fit_scope"],)
        if full_key in main_keys:
            raise AssertionError(f"Duplicate main-sequence row: {full_key}")
        main_keys.add(full_key)
        input_count = int(row["input_saccade_count"])
        included_count = int(row["included_saccade_count"])
        excluded_count = int(row["excluded_saccade_count"])
        if input_count != included_count + excluded_count:
            raise AssertionError(f"Main-sequence count partition mismatch: {full_key}")
        if input_count != int(summaries_by_key[key]["saccade_count"]):
            raise AssertionError(f"Main-sequence input count mismatch: {full_key}")
        if row["fit_status"] == "diagnostic_fit" and not row["peak_vs_amplitude_log10_r_squared"]:
            raise AssertionError(f"Completed fit lacks R-squared: {full_key}")

    with (OUTPUT / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest["recording_count"] != 8:
        raise AssertionError("Manifest recording count is not 8")
    if manifest["event_count"] != len(events):
        raise AssertionError("Manifest event count mismatch")
    if manifest["summary_row_count"] != len(summaries):
        raise AssertionError("Manifest summary count mismatch")
    if manifest["main_sequence_row_count"] != len(main_sequence):
        raise AssertionError("Manifest main-sequence count mismatch")
    for field in ("angular_input_root", "output_root"):
        if Path(manifest["config"][field]).is_absolute():
            raise AssertionError(f"Manifest path must be repository-relative: {field}")

    print(
        f"Validated {len(events)} interval-aware events, 16 recording summaries, "
        "and 32 participant-level main-sequence diagnostics."
    )
    print("Week 7 remains descriptive and parameters remain provisional.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
