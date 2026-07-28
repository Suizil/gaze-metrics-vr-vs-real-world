"""Read-only consistency checks for Week 5 derived outputs."""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "derived_data" / "week5"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def main() -> int:
    quality = read_rows(OUTPUT / "angular_quality_summary.csv")
    sensitivity = read_rows(OUTPUT / "detector_sensitivity.csv")
    primary = read_rows(OUTPUT / "primary_detector_summary.csv")
    segments = read_rows(OUTPUT / "segments_summary.csv")
    ivt_events = read_rows(OUTPUT / "events_ivt_primary.csv")
    idt_events = read_rows(OUTPUT / "events_idt_primary.csv")

    if len(quality) != 8:
        raise AssertionError(f"Expected 8 quality rows, found {len(quality)}")
    if len(sensitivity) != 48:
        raise AssertionError(f"Expected 48 sensitivity rows, found {len(sensitivity)}")
    if len(primary) != 16:
        raise AssertionError(f"Expected 16 primary summary rows, found {len(primary)}")

    quality_keys = {(row["condition"], row["participant_id"]) for row in quality}
    if len(quality_keys) != 8:
        raise AssertionError("Quality rows do not contain 8 unique condition-participant recordings")

    for row in quality:
        stem = f"{row['condition']}_{row['participant_id']}"
        angular = read_rows(OUTPUT / "angular_samples" / f"{stem}_angular.csv")
        if len(angular) != int(row["source_grid_rows"]):
            raise AssertionError(f"Angular row count mismatch for {stem}")
        valid = [sample for sample in angular if sample["analysis_gaze_valid"] == "true"]
        if len(valid) != int(row["angular_valid_rows"]):
            raise AssertionError(f"Angular valid count mismatch for {stem}")
        for sample in valid:
            if not sample["gaze_azimuth_deg"] or not sample["gaze_elevation_deg"]:
                raise AssertionError(f"Valid angular sample lacks coordinates for {stem}")
            if not sample["segment_id"]:
                raise AssertionError(f"Valid angular sample lacks a segment for {stem}")

    segment_keys = {
        (row["condition"], row["participant_id"], row["segment_id"])
        for row in segments
    }
    for event in ivt_events + idt_events:
        key = (event["condition"], event["participant_id"], event["segment_id"])
        if key not in segment_keys:
            raise AssertionError(f"Event references an unknown segment: {event['event_id']}")
        if float(event["duration_ms"]) <= 0:
            raise AssertionError(f"Event has non-positive duration: {event['event_id']}")
        if event["detector"] == "I-VT" and event["event_type"] not in {"fixation", "saccade"}:
            raise AssertionError(f"Unexpected I-VT event type: {event['event_type']}")
        if event["detector"] == "I-DT" and event["event_type"] != "fixation":
            raise AssertionError("I-DT primary output should contain fixation events only")

    with (OUTPUT / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest["recording_count"] != 8:
        raise AssertionError("Manifest recording count is not 8")
    if manifest["event_counts"]["ivt_primary"] != len(ivt_events):
        raise AssertionError("Manifest I-VT event count mismatch")
    if manifest["event_counts"]["idt_primary"] != len(idt_events):
        raise AssertionError("Manifest I-DT event count mismatch")
    if not math.isclose(float(manifest["config"]["target_hz"]), 50.0):
        raise AssertionError("Manifest target rate is not 50 Hz")

    print("Validated 8 angular files, 48 sensitivity rows, 16 primary summaries, and all event references.")
    print(f"Primary events: I-VT={len(ivt_events)}, I-DT={len(idt_events)}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
