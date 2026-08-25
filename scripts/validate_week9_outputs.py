from __future__ import annotations

import csv
import hashlib
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "derived_data" / "week9"
COMPACT = ROOT / "results"


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise AssertionError(f"Missing Week 9 output: {path}")
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    values = read_csv(OUTPUT / "participant_metric_values.csv")
    summary = read_csv(OUTPUT / "participant_summary.csv")
    comparisons = read_csv(OUTPUT / "group_comparisons.csv")
    threshold = read_csv(OUTPUT / "metric_threshold_stability.csv")
    radius = read_csv(OUTPUT / "rqa_radius_stability.csv")
    quality = read_csv(OUTPUT / "quality_associations.csv")
    rqa_selection = read_csv(OUTPUT / "rqa_metric_selection.csv")
    metric_selection = read_csv(OUTPUT / "metric_selection.csv")
    success = read_csv(OUTPUT / "success_criteria.csv")

    if len(values) != 128:
        raise AssertionError(f"Expected 128 participant metric values, found {len(values)}")
    if len(summary) != 8 or len({row["participant_unit_key"] for row in summary}) != 8:
        raise AssertionError("Week 9 must contain exactly eight unique participant-condition units")
    for condition in ("AR", "F2F"):
        participants = {row["participant_id"] for row in summary if row["condition"] == condition}
        if participants != {"P2", "P3", "P4", "P5"}:
            raise AssertionError(f"Unexpected participant set for {condition}: {participants}")
    if any(row["participant_design"] != "independent_groups_not_paired_by_participant_id" for row in summary):
        raise AssertionError("Participant summaries must preserve the unpaired design")

    if len(comparisons) != 8:
        raise AssertionError(f"Expected eight descriptive metric contrasts, found {len(comparisons)}")
    if any(int(row["ar_n"]) != 4 or int(row["f2f_n"]) != 4 for row in comparisons):
        raise AssertionError("Every comparison must use four independent participant units per condition")
    if any(row["inference_status"] != "preliminary_descriptive_unpaired_no_population_inference" for row in comparisons):
        raise AssertionError("Condition contrasts exceed the approved descriptive boundary")
    if any("p_value" in field.lower() for field in comparisons[0]):
        raise AssertionError("Week 9 should not present underpowered p-values as primary evidence")
    for row in comparisons:
        value = float(row["cliffs_delta_f2f_vs_ar"])
        if not math.isfinite(value) or not -1.0 <= value <= 1.0:
            raise AssertionError("Cliff's delta is outside [-1, 1]")

    if len(threshold) != 8 or any(int(row["matched_participant_units"]) != 8 for row in threshold):
        raise AssertionError("Detector stability must cover all metrics and participant units")
    if any(row["stability_gate"] != "pass" for row in threshold):
        raise AssertionError("A selected Week 9 metric failed the declared detector-stability screen")

    if len(radius) != 12:
        raise AssertionError(f"Expected 12 RQA radius comparisons, found {len(radius)}")
    recurrence_radius = [row for row in radius if row["rqa_metric"] == "recurrence_rate_pct"]
    if len(recurrence_radius) != 3 or any(row["stability_gate"] != "pass" for row in recurrence_radius):
        raise AssertionError("Recurrence must pass all 1/2/3 degree radius comparisons")

    if len(quality) != 24:
        raise AssertionError(f"Expected 24 quality diagnostics, found {len(quality)}")
    if any(int(row["participant_units"]) != 8 for row in quality):
        raise AssertionError("Quality diagnostics must use the eight participant summaries")
    if any("n=8" not in row["interpretation"] for row in quality):
        raise AssertionError("Small-sample quality-association limitation is missing")

    if len(rqa_selection) != 4:
        raise AssertionError("Expected all four RQA metrics in the selection table")
    selected_rqa = [row for row in rqa_selection if row["project_role"] == "primary_supervisor_approved"]
    if len(selected_rqa) != 1 or selected_rqa[0]["rqa_metric"] != "recurrence_rate_pct":
        raise AssertionError("Recurrence must be the single supervisor-approved primary RQA metric")
    if selected_rqa[0]["technical_gates_pass"] != "true":
        raise AssertionError("Primary recurrence did not pass the declared technical gates")
    if len(metric_selection) != 8:
        raise AssertionError("Metric selection table must cover all eight candidate outcomes")

    if len(success) != 7 or any(row["status"] != "pass" for row in success):
        raise AssertionError("All seven Week 9 methodological success criteria should pass")
    if not any("does not require a statistically significant" in row["rationale"] for row in success):
        raise AssertionError("Success criteria must not depend on statistical significance")

    with (OUTPUT / "week9_decisions.json").open("r", encoding="utf-8") as handle:
        decisions = json.load(handle)
    if decisions["primary_rqa_metric"] != "recurrence_rate_pct":
        raise AssertionError("Week 9 decision file does not freeze recurrence")
    if decisions["rqa_radius_design"] != {
        "primary_radius_deg": 2.0,
        "sensitivity_radii_deg": [1.0, 3.0],
    }:
        raise AssertionError("Week 9 decision file has the wrong RQA radius design")

    with (OUTPUT / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest["success_criteria_passed"] != manifest["success_criteria_total"]:
        raise AssertionError("Manifest success-criterion count mismatch")
    if manifest["config"]["week8_rqa_window_path"] != "derived_data/week8/rqa_window_metrics.csv":
        raise AssertionError("Manifest input paths are not portable")

    compact_files = (
        "participant_summary.csv",
        "group_comparisons.csv",
        "metric_threshold_stability.csv",
        "rqa_radius_stability.csv",
        "quality_associations.csv",
        "rqa_metric_selection.csv",
        "metric_selection.csv",
        "success_criteria.csv",
    )
    for name in compact_files:
        compact_path = COMPACT / f"week9_{name}"
        if sha256(OUTPUT / name) != sha256(compact_path):
            raise AssertionError(f"Compact result differs from derived output: {name}")

    recurrence = next(row for row in rqa_selection if row["rqa_metric"] == "recurrence_rate_pct")
    print(
        "Validated Week 9 outputs: 8 independent participant units, "
        "8 descriptive contrasts, 24 quality diagnostics, and 7/7 success criteria."
    )
    print(
        "Recurrence is primary RQA: detector rho="
        f"{float(recurrence['detector_spearman_90_vs_60']):.3f}, "
        f"minimum radius rho={float(recurrence['minimum_radius_pair_spearman']):.3f}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
