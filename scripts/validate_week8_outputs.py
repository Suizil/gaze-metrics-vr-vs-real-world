from __future__ import annotations

import csv
import importlib.metadata
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "derived_data" / "week8"
EVENTS = ROOT / "derived_data" / "week7" / "ivt_events.csv"
MANUAL_REVIEW = ROOT / "docs" / "en" / "week8_high_velocity_manual_review.csv"


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise AssertionError(f"Missing Week 8 output: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def is_true(value: str) -> bool:
    return value.strip().lower() == "true"


def assert_range(value: str, lower: float, upper: float, label: str) -> None:
    parsed = float(value)
    if not math.isfinite(parsed) or not lower <= parsed <= upper:
        raise AssertionError(f"{label} outside [{lower}, {upper}]: {value}")


def main() -> int:
    package_version = importlib.metadata.version("multimatch-gaze")
    if package_version != "0.1.3":
        raise AssertionError(f"Expected multimatch-gaze 0.1.3, found {package_version}")

    rqa = read_csv(OUTPUT / "rqa_window_metrics.csv")
    multimatch = read_csv(OUTPUT / "multimatch_window_comparisons.csv")
    velocity = read_csv(OUTPUT / "high_velocity_summary.csv")
    review = read_csv(OUTPUT / "high_velocity_review_sample.csv")
    traces = read_csv(OUTPUT / "high_velocity_review_traces.csv")
    evaluation = read_csv(OUTPUT / "method_evaluation.csv")
    rqa_summary = read_csv(OUTPUT / "rqa_summary.csv")
    multimatch_summary = read_csv(OUTPUT / "multimatch_summary.csv")
    main_sequence = read_csv(OUTPUT / "main_sequence_quality_reassessment.csv")
    events = read_csv(EVENTS)
    manual_review = read_csv(MANUAL_REVIEW)

    if len(rqa) != 336:
        raise AssertionError(f"Expected 336 RQA rows, found {len(rqa)}")
    if len(multimatch) != 392:
        raise AssertionError(f"Expected 392 MultiMatch rows, found {len(multimatch)}")
    if len(velocity) != 8 or len(review) != 16 or len(evaluation) != 9:
        raise AssertionError("Unexpected Week 8 compact table size")
    if len(rqa_summary) != 4 or len(multimatch_summary) != 6:
        raise AssertionError("Unexpected Week 8 scanpath summary size")
    if len(main_sequence) != 32:
        raise AssertionError(f"Expected 32 main-sequence reassessment rows, found {len(main_sequence)}")

    primary_rqa = [
        row
        for row in rqa
        if row["analysis_role"] == "frozen_primary" and row["radius_role"] == "primary"
    ]
    if len(primary_rqa) != 56 or not all(is_true(row["eligible"]) for row in primary_rqa):
        raise AssertionError("All 56 primary RQA windows should be eligible")
    rqa_keys = {
        (
            row["participant_id"],
            row["condition"],
            row["analysis_role"],
            row["window_index"],
            row["radius_deg"],
        )
        for row in rqa
    }
    if len(rqa_keys) != len(rqa):
        raise AssertionError("RQA rows are not unique")
    for row in rqa:
        if row["status"] != "computed" or not is_true(row["eligible"]):
            raise AssertionError("Unexpected ineligible RQA row")
        for field in ("recurrence_rate_pct", "determinism_pct", "laminarity_pct", "corm_pct"):
            assert_range(row[field], 0.0, 100.0, field)
        if row["detector_status"] != "frozen_supervisor_approved_raw_ivt_90_deg_s":
            raise AssertionError("Detector freeze status is missing from RQA output")

    primary_multimatch = [row for row in multimatch if row["analysis_role"] == "frozen_primary"]
    if len(primary_multimatch) != 196 or not all(
        row["status"] == "computed" and is_true(row["eligible"]) for row in primary_multimatch
    ):
        raise AssertionError("All 196 primary MultiMatch comparisons should be computed")
    multimatch_keys = {
        (row["comparison_key"], row["analysis_role"]) for row in multimatch
    }
    if len(multimatch_keys) != len(multimatch):
        raise AssertionError("MultiMatch comparison keys are not unique")
    for row in multimatch:
        for field in (
            "vector_similarity",
            "direction_similarity",
            "length_similarity",
            "position_similarity",
            "duration_similarity",
        ):
            assert_range(row[field], 0.0, 1.0, field)
        if row["participant_design"] != "independent_groups_not_paired_by_participant_id":
            raise AssertionError("MultiMatch output incorrectly implies paired participants")

    primary_saccades = [
        row
        for row in events
        if row["event_type"] == "saccade" and float(row["velocity_threshold_deg_s"]) == 90.0
    ]
    for summary in velocity:
        matching = [
            row
            for row in primary_saccades
            if row["participant_id"] == summary["participant_id"]
            and row["condition"] == summary["condition"]
        ]
        if int(summary["saccade_count"]) != len(matching):
            raise AssertionError("High-velocity summary does not match Week 7 event counts")
        for limit in (500, 700, 1000):
            expected = sum(float(row["saccade_peak_velocity_deg_s"]) > limit for row in matching)
            if int(summary[f"above_{limit}_deg_s_count"]) != expected:
                raise AssertionError(f"High-velocity count mismatch at {limit} deg/s")

    if {row["participant_id"] for row in review} != {"P2", "P3", "P4", "P5"}:
        raise AssertionError("Review packet must cover all F2F participants")
    for participant in ("P2", "P3", "P4", "P5"):
        if sum(row["participant_id"] == participant for row in review) != 4:
            raise AssertionError(f"Expected four review events for {participant}")
    if any(row["condition"] != "F2F" for row in review):
        raise AssertionError("High-velocity manual review packet must be F2F-only")
    if any(float(row["saccade_peak_velocity_deg_s"]) <= 700.0 for row in review):
        raise AssertionError("Review event does not exceed 700 deg/s")
    trace_ids = {row["event_id"] for row in traces}
    if trace_ids != {row["event_id"] for row in review}:
        raise AssertionError("Every selected event must have an angular sample trace")
    if len(manual_review) != 16 or {row["event_id"] for row in manual_review} != trace_ids:
        raise AssertionError("Manual numerical review must cover all 16 selected events")
    if any(row["scene_video_status"] != "pending_timestamp_review" for row in manual_review):
        raise AssertionError("Manual review must not claim unperformed scene-video confirmation")

    if {row["method"] for row in evaluation} != {"RQA", "MultiMatch"}:
        raise AssertionError("Method evaluation must include RQA and MultiMatch")
    if any(int(row["matched_units"]) == 0 for row in evaluation):
        raise AssertionError("Threshold stability requires matched units")
    for row in evaluation:
        assert_range(row["spearman_90_vs_60"], -1.0, 1.0, "stability Spearman")

    with (OUTPUT / "method_selection.json").open("r", encoding="utf-8") as handle:
        selection = json.load(handle)
    if selection["selected_primary_method"] != "RQA":
        raise AssertionError("RQA should be selected as the primary Week 8 structure method")
    if selection["secondary_exploratory_method"] != "MultiMatch":
        raise AssertionError("MultiMatch should remain an exploratory supplement")

    restricted_main_sequence = [
        row for row in main_sequence if row["fit_scope"] == "physiological_quality_restricted"
    ]
    if len(restricted_main_sequence) != 16:
        raise AssertionError("Expected one 700 deg/s restricted fit per recording and threshold")
    for row in restricted_main_sequence:
        if float(row["quality_limit_deg_s"]) != 700.0:
            raise AssertionError("Main-sequence reassessment did not use the Week 8 limit")
        if row["peak_velocity_max_deg_s"] and float(row["peak_velocity_max_deg_s"]) > 700.0:
            raise AssertionError("Restricted main-sequence fit contains a peak above 700 deg/s")

    with (OUTPUT / "supervisor_decisions.json").open("r", encoding="utf-8") as handle:
        decisions = json.load(handle)
    if decisions["detector"]["status"] != "frozen with supervisor approval":
        raise AssertionError("Supervisor detector freeze was not recorded")
    if decisions["participant_design"]["paired"] is not False:
        raise AssertionError("Participant design must be unpaired")
    if decisions["high_velocity_review"]["automatic_exclusion"] is not False:
        raise AssertionError("High-velocity events must not be silently excluded")

    with (OUTPUT / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest["config"]["week7_event_path"] != "derived_data/week7/ivt_events.csv":
        raise AssertionError("Manifest input path is not portable")
    if manifest["config"]["interpretation_status"] != "method_evaluation_no_condition_effect_inference":
        raise AssertionError("Week 8 interpretation boundary is missing")
    if manifest["high_velocity_trace_row_count"] != len(traces):
        raise AssertionError("Manifest trace count mismatch")
    if manifest["rqa_summary_row_count"] != len(rqa_summary):
        raise AssertionError("Manifest RQA summary count mismatch")
    if manifest["multimatch_summary_row_count"] != len(multimatch_summary):
        raise AssertionError("Manifest MultiMatch summary count mismatch")
    if manifest["main_sequence_reassessment_row_count"] != len(main_sequence):
        raise AssertionError("Manifest main-sequence count mismatch")

    print(
        "Validated Week 8 outputs: "
        f"{len(rqa)} RQA rows, {len(multimatch)} MultiMatch rows, "
        f"and {len(review)} high-velocity review events."
    )
    print("Detector is frozen at raw I-VT 90 deg/s; participant design remains unpaired.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
