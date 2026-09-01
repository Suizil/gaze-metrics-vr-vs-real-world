from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "derived_data" / "week10"
COMPACT = ROOT / "results"


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise AssertionError(f"Missing Week 10 output: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    specifications = read_csv(OUTPUT / "robustness_specifications.csv")
    results = read_csv(OUTPUT / "metric_robustness_results.csv")
    summary = read_csv(OUTPUT / "metric_robustness_summary.csv")
    supervisor = read_csv(OUTPUT / "supervisor_answers.csv")
    manufacturer = read_csv(OUTPUT / "manufacturer_questions.csv")
    goals = read_csv(OUTPUT / "central_goal_findings.csv")
    success = read_csv(OUTPUT / "success_criteria.csv")

    if len(specifications) != 8 or len({row["specification_id"] for row in specifications}) != 8:
        raise AssertionError("Expected eight unique Week 10 specifications")
    if {float(row["rqa_radius_deg"]) for row in specifications} != {1.0, 2.0, 3.0}:
        raise AssertionError("RQA radius plan must contain 1, 2 and 3 degrees")
    if {row["excluded_participant_units"] for row in specifications if row["excluded_participant_units"]} != {
        "F2F_P2",
        "F2F_P3",
    }:
        raise AssertionError("Quality exclusions do not match the predeclared recordings")

    if len(results) != 50:
        raise AssertionError(f"Expected 50 metric/specification results, found {len(results)}")
    primary = [row for row in results if row["specification_id"] == "primary_90_full_r2"]
    if len(primary) != 8 or any(int(row["ar_n"]) != 4 or int(row["f2f_n"]) != 4 for row in primary):
        raise AssertionError("Primary analysis must contain eight 4-vs-4 participant-level contrasts")
    excluded = [row for row in results if row["excluded_participant_units"]]
    if len(excluded) != 16 or any(int(row["ar_n"]) != 4 or int(row["f2f_n"]) != 3 for row in excluded):
        raise AssertionError("Quality-exclusion analyses must remain participant-level 4-vs-3 diagnostics")
    if any("no_population_or_task_phase_inference" not in row["inference_status"] for row in results):
        raise AssertionError("A robustness row exceeds the approved inference boundary")
    if any("p_value" in name.lower() for name in results[0]):
        raise AssertionError("Week 10 must not introduce underpowered primary p-values")

    metric_counts = {
        metric: sum(row["metric_id"] == metric for row in results)
        for metric in {row["metric_id"] for row in results}
    }
    if metric_counts.get("rqa_recurrence_median_pct") != 8:
        raise AssertionError("Recurrence should be tested in all eight specifications")
    if any(count != 6 for metric, count in metric_counts.items() if metric != "rqa_recurrence_median_pct"):
        raise AssertionError("Every non-RQA metric should have six predefined checks")

    if len(summary) != 8 or len({row["metric_id"] for row in summary}) != 8:
        raise AssertionError("Week 10 robustness summary must cover all eight metrics")
    by_metric = {row["metric_id"]: row for row in summary}
    if by_metric["fixation_duration_median_ms"]["robustness_classification"] != "most_defensible_descriptive_difference":
        raise AssertionError("Fixation duration should be the most defensible current descriptive difference")
    for metric in (
        "fixation_dispersion_median_deg",
        "saccade_amplitude_median_deg",
        "saccade_direction_entropy_normalized",
    ):
        if by_metric[metric]["robustness_classification"] != "unstable_across_week10_checks":
            raise AssertionError(f"Expected an unstable classification for {metric}")
    if by_metric["rqa_recurrence_median_pct"]["rqa_radius_direction_stable"] != "true":
        raise AssertionError("Primary recurrence direction should survive 1/2/3-degree checks")
    if by_metric["rqa_recurrence_median_pct"]["robustness_classification"] != "direction_stable_but_hardware_limited":
        raise AssertionError("Recurrence must retain its quality/calibration limitation")

    if len(supervisor) != 4 or {row["question_id"] for row in supervisor} != {"Q1", "Q2", "Q3", "Q4"}:
        raise AssertionError("All four supervisor answers must be operationalised")
    unity = next(row for row in supervisor if row["question_id"] == "Q3")
    if "+x right, +y up and +z forward" not in unity["week10_action"]:
        raise AssertionError("Unity coordinate confirmation is missing")
    if len(manufacturer) != 4 or sum(row["priority"] == "1-essential" for row in manufacturer) != 2:
        raise AssertionError("Manufacturer request must identify two essential questions")
    if len(goals) != 2 or {row["goal_id"] for row in goals} != {"G1", "G2"}:
        raise AssertionError("Both central dissertation goals must be answered")
    if len(success) != 6 or any(row["status"] != "pass" for row in success):
        raise AssertionError("All six Week 10 success criteria should pass")

    with (OUTPUT / "week10_decisions.json").open("r", encoding="utf-8") as handle:
        decisions = json.load(handle)
    if decisions["task_annotations"]["available"] is not False:
        raise AssertionError("Task annotations must remain unavailable")
    if decisions["task_annotations"]["needed_for_phase_matched_or_multimatch_claims"] is not True:
        raise AssertionError("Task annotation purpose is not explicit")
    if decisions["ar_coordinates"]["system"] != "unity_left_handed_x_right_y_up_z_forward":
        raise AssertionError("AR Unity coordinate system is not frozen")
    if decisions["f2f_calibration"]["recording_specific_metadata_available"] is not False:
        raise AssertionError("F2F calibration availability is incorrect")
    if decisions["session_notes"]["available"] is not False:
        raise AssertionError("Session-note availability is incorrect")

    with (OUTPUT / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest["robustness_result_count"] != 50 or manifest["metric_summary_count"] != 8:
        raise AssertionError("Manifest output counts are incorrect")
    if manifest["success_criteria_passed"] != manifest["success_criteria_total"]:
        raise AssertionError("Manifest success criteria are incomplete")
    if manifest["config"]["week7_event_path"] != "derived_data/week7/ivt_events.csv":
        raise AssertionError("Manifest input paths are not portable")
    if manifest["config"]["week4_config_path"] != "config/week4_config_v2.json":
        raise AssertionError("Week 4 coordinate evidence path is not portable")

    compact_names = (
        "robustness_specifications.csv",
        "metric_robustness_results.csv",
        "metric_robustness_summary.csv",
        "supervisor_answers.csv",
        "manufacturer_questions.csv",
        "central_goal_findings.csv",
        "success_criteria.csv",
    )
    for name in compact_names:
        if sha256(OUTPUT / name) != sha256(COMPACT / f"week10_{name}"):
            raise AssertionError(f"Compact output mismatch: {name}")

    counts = manifest["classification_counts"]
    print(
        "Validated Week 10 outputs: 8 specifications, 50 metric results, "
        "8 summaries, four supervisor answers, and 6/6 success criteria."
    )
    print(f"Robustness classifications: {counts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
