"""Week 10 robustness analysis for the two central dissertation goals.

The stage tests detector, duration, RQA-radius, and quality-exclusion
specifications. It classifies descriptive condition directions without
upgrading eight independent recordings into population-level evidence.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from gaze_pipeline.week7_metrics import direction_distribution_metrics, fit_main_sequence
from gaze_pipeline.week9_statistics import (
    CONDITIONS,
    METRIC_DEFINITIONS,
    PARTICIPANTS,
    cliffs_delta,
    hodges_lehmann_shift,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]
METRIC_IDS = tuple(definition["metric_id"] for definition in METRIC_DEFINITIONS)
PRIMARY_SPEC = "primary_90_full_r2"


CALIBRATION_DEPENDENCE = {
    "fixation_duration_median_ms": "low_timing_metric_but_detector_remains_angular",
    "fixation_dispersion_median_deg": "high_angular_scale_and_precision",
    "saccade_amplitude_median_deg": "high_angular_scale",
    "saccade_rate_per_valid_min": "moderate_detector_and_fragmentation",
    "saccade_direction_entropy_normalized": "moderate_coordinate_axis_and_anisotropic_scale",
    "restricted_peak_velocity_median_deg_s": "high_angular_scale_and_sampling",
    "main_sequence_log10_slope_restricted": "high_angular_relation_and_sampling",
    "rqa_recurrence_median_pct": "high_angular_radius_and_fragmentation",
}


SPECIFICATION_FIELDS = [
    "specification_id",
    "label",
    "velocity_threshold_deg_s",
    "recording_scope",
    "rqa_radius_deg",
    "excluded_participant_units",
    "applicable_metrics",
    "why",
]

ROBUSTNESS_RESULT_FIELDS = [
    "specification_id",
    "metric_id",
    "metric_label",
    "selection_role",
    "ar_n",
    "f2f_n",
    "ar_median",
    "f2f_median",
    "hodges_lehmann_shift_f2f_minus_ar",
    "cliffs_delta_f2f_vs_ar",
    "observed_direction",
    "same_direction_as_primary",
    "velocity_threshold_deg_s",
    "recording_scope",
    "rqa_radius_deg",
    "excluded_participant_units",
    "participant_design",
    "inference_status",
]

ROBUSTNESS_SUMMARY_FIELDS = [
    "metric_id",
    "metric_label",
    "selection_role",
    "primary_direction",
    "primary_hodges_lehmann_shift",
    "primary_cliffs_delta",
    "evaluated_specifications",
    "direction_agreement_fraction",
    "detector_60_direction_stable",
    "common_210_direction_stable",
    "common_210_at_60_direction_stable",
    "exclude_f2f_p2_direction_stable",
    "exclude_f2f_p3_direction_stable",
    "rqa_radius_direction_stable",
    "week9_quality_review_flag",
    "calibration_dependence",
    "robustness_classification",
    "claim_level",
    "what_observed",
    "why_it_matters",
    "what_it_means",
    "what_it_does_not_mean",
]

SUPERVISOR_ANSWER_FIELDS = [
    "question_id",
    "topic",
    "supervisor_answer",
    "week10_action",
    "why_needed_or_not_needed",
    "dissertation_meaning",
]

MANUFACTURER_QUESTION_FIELDS = [
    "priority",
    "question",
    "needed_for",
    "current_fallback",
]

CENTRAL_GOAL_FIELDS = [
    "goal_id",
    "goal",
    "what_was_done",
    "why",
    "what_the_evidence_means",
    "current_claim_status",
]

SUCCESS_FIELDS = [
    "criterion_id",
    "criterion",
    "required",
    "observed",
    "status",
    "meaning",
]


@dataclass(frozen=True)
class Week10Config:
    week9_participant_values_path: Path
    week9_metric_selection_path: Path
    week7_event_path: Path
    week8_rqa_window_path: Path
    week4_config_path: Path
    angular_sample_root: Path
    output_root: Path
    compact_output_root: Path
    primary_velocity_threshold_deg_s: float = 90.0
    sensitivity_velocity_threshold_deg_s: float = 60.0
    physiological_velocity_limit_deg_s: float = 700.0
    common_duration_s: float = 210.0
    primary_rqa_radius_deg: float = 2.0
    sensitivity_rqa_radii_deg: tuple[float, ...] = (1.0, 3.0)
    direction_agreement_requirement: float = 1.0
    quality_exclusion_units: tuple[str, ...] = ("F2F_P2", "F2F_P3")
    main_sequence_minimum_saccades: int = 10
    direction_bin_count: int = 8
    participant_design: str = "independent_groups_not_paired_by_participant_id"
    ar_coordinate_system: str = "unity_left_handed_x_right_y_up_z_forward"
    ar_coordinate_status: str = "confirmed_by_supervisor"
    f2f_calibration_status: str = "manufacturer_fov_specification_only_no_recording_specific_calibration"
    task_phase_status: str = "no_annotations_available_overall_recording_comparison_only"
    session_note_status: str = "not_available"
    inference_status: str = "robustness_screen_descriptive_no_population_or_task_phase_inference"

    @classmethod
    def from_json(cls, path: Path) -> "Week10Config":
        path = path.resolve()
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = path.parent

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            week9_participant_values_path=resolve(raw["week9_participant_values_path"]),
            week9_metric_selection_path=resolve(raw["week9_metric_selection_path"]),
            week7_event_path=resolve(raw["week7_event_path"]),
            week8_rqa_window_path=resolve(raw["week8_rqa_window_path"]),
            week4_config_path=resolve(raw["week4_config_path"]),
            angular_sample_root=resolve(raw["angular_sample_root"]),
            output_root=resolve(raw["output_root"]),
            compact_output_root=resolve(raw["compact_output_root"]),
            primary_velocity_threshold_deg_s=float(raw["primary_velocity_threshold_deg_s"]),
            sensitivity_velocity_threshold_deg_s=float(raw["sensitivity_velocity_threshold_deg_s"]),
            physiological_velocity_limit_deg_s=float(raw["physiological_velocity_limit_deg_s"]),
            common_duration_s=float(raw["common_duration_s"]),
            primary_rqa_radius_deg=float(raw["primary_rqa_radius_deg"]),
            sensitivity_rqa_radii_deg=tuple(float(value) for value in raw["sensitivity_rqa_radii_deg"]),
            direction_agreement_requirement=float(raw["direction_agreement_requirement"]),
            quality_exclusion_units=tuple(str(value) for value in raw["quality_exclusion_units"]),
            main_sequence_minimum_saccades=int(raw["main_sequence_minimum_saccades"]),
            direction_bin_count=int(raw["direction_bin_count"]),
            participant_design=str(raw["participant_design"]),
            ar_coordinate_system=str(raw["ar_coordinate_system"]),
            ar_coordinate_status=str(raw["ar_coordinate_status"]),
            f2f_calibration_status=str(raw["f2f_calibration_status"]),
            task_phase_status=str(raw["task_phase_status"]),
            session_note_status=str(raw["session_note_status"]),
            inference_status=str(raw["inference_status"]),
        )

    @property
    def thresholds(self) -> tuple[float, float]:
        return (self.primary_velocity_threshold_deg_s, self.sensitivity_velocity_threshold_deg_s)

    @property
    def rqa_radii(self) -> tuple[float, ...]:
        return tuple(sorted({self.primary_rqa_radius_deg, *self.sensitivity_rqa_radii_deg}))

    def validate(self) -> None:
        for path in (
            self.week9_participant_values_path,
            self.week9_metric_selection_path,
            self.week7_event_path,
            self.week8_rqa_window_path,
            self.week4_config_path,
        ):
            if not path.is_file():
                raise FileNotFoundError(f"Required Week 10 input is missing: {path}")
        if not self.angular_sample_root.is_dir():
            raise FileNotFoundError(f"Angular sample root is missing: {self.angular_sample_root}")
        if self.primary_velocity_threshold_deg_s != 90.0 or self.sensitivity_velocity_threshold_deg_s != 60.0:
            raise ValueError("Week 10 must retain the supervisor-approved 90/60 deg/s design")
        if self.primary_rqa_radius_deg != 2.0 or set(self.sensitivity_rqa_radii_deg) != {1.0, 3.0}:
            raise ValueError("Week 10 must retain the approved 2 deg primary and 1/3 deg sensitivity radii")
        if self.common_duration_s != 210.0:
            raise ValueError("The common duration must remain the seven complete 30-second windows")
        if set(self.quality_exclusion_units) != {"F2F_P2", "F2F_P3"}:
            raise ValueError("Quality exclusions must target the predeclared fragmentation and velocity cases")
        if self.ar_coordinate_system != "unity_left_handed_x_right_y_up_z_forward":
            raise ValueError("AR coordinates must record the supervisor-confirmed Unity convention")
        with self.week4_config_path.open("r", encoding="utf-8") as handle:
            week4_config = json.load(handle)
        if week4_config.get("ar_forward_axis") != "+z" or week4_config.get("ar_vertical_axis") != "+y":
            raise ValueError("Week 4 AR axes do not match the supervisor-confirmed Unity convention")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: Iterable[dict[str, Any]], fields: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _portable_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return path.name


def _rounded(value: float | None, digits: int = 6) -> float | str:
    return "" if value is None or not math.isfinite(value) else round(value, digits)


def _true(value: Any) -> bool:
    return str(value).strip().lower() == "true"


def event_midpoint_s(event: dict[str, Any]) -> float:
    return (float(event["start_time_s"]) + float(event["end_time_s"])) / 2.0


def valid_interval_duration_s(samples: Sequence[dict[str, Any]], cutoff_s: float) -> float:
    """Sum only consecutive valid intervals inside the common-duration boundary."""
    total = 0.0
    previous: dict[str, Any] | None = None
    for sample in samples:
        time_s = float(sample["target_time_s"])
        if time_s >= cutoff_s:
            break
        if not _true(sample["analysis_gaze_valid"]):
            previous = None
            continue
        if previous is not None:
            delta = time_s - float(previous["target_time_s"])
            same_segment = sample["segment_id"] and sample["segment_id"] == previous["segment_id"]
            if same_segment and 0.0 < delta <= 0.0300001:
                total += delta
        previous = sample
    return total


def _angular_file(config: Week10Config, condition: str, participant: str) -> Path:
    return config.angular_sample_root / f"{condition}_{participant}_angular.csv"


def _full_value_lookup(rows: Sequence[dict[str, str]]) -> dict[tuple[float, str, str, str], float]:
    return {
        (
            float(row["velocity_threshold_deg_s"]),
            row["condition"],
            row["participant_id"],
            row["metric_id"],
        ): float(row["value"])
        for row in rows
    }


def _rqa_value_lookup(
    rows: Sequence[dict[str, str]], config: Week10Config
) -> dict[tuple[float, float, str, str], float]:
    grouped: dict[tuple[float, float, str, str], list[float]] = {}
    for row in rows:
        threshold = float(row["velocity_threshold_deg_s"])
        radius = float(row["radius_deg"])
        if threshold not in config.thresholds or radius not in config.rqa_radii or not _true(row["eligible"]):
            continue
        key = (threshold, radius, row["condition"], row["participant_id"])
        grouped.setdefault(key, []).append(float(row["recurrence_rate_pct"]))
    return {key: statistics.median(values) for key, values in grouped.items()}


def build_common_duration_lookup(
    events: Sequence[dict[str, str]],
    rqa_lookup: dict[tuple[float, float, str, str], float],
    config: Week10Config,
) -> dict[tuple[float, str, str, str], float]:
    grouped: dict[tuple[float, str, str], list[dict[str, str]]] = {}
    for event in events:
        threshold = float(event["velocity_threshold_deg_s"])
        if threshold in config.thresholds and event_midpoint_s(event) < config.common_duration_s:
            grouped.setdefault((threshold, event["condition"], event["participant_id"]), []).append(event)

    valid_durations = {
        (condition, participant): valid_interval_duration_s(
            _read_csv(_angular_file(config, condition, participant)), config.common_duration_s
        )
        for condition in CONDITIONS
        for participant in PARTICIPANTS
    }
    lookup: dict[tuple[float, str, str, str], float] = {}
    for threshold in config.thresholds:
        for condition in CONDITIONS:
            for participant in PARTICIPANTS:
                unit_events = grouped[(threshold, condition, participant)]
                fixations = [event for event in unit_events if event["event_type"] == "fixation"]
                saccades = [event for event in unit_events if event["event_type"] == "saccade"]
                restricted = [
                    event
                    for event in saccades
                    if float(event["saccade_peak_velocity_deg_s"]) <= config.physiological_velocity_limit_deg_s
                ]
                direction = direction_distribution_metrics(
                    [
                        float(event["saccade_direction_deg"])
                        for event in saccades
                        if event["saccade_direction_deg"] != ""
                    ],
                    config.direction_bin_count,
                )
                main_sequence = fit_main_sequence(restricted, config.main_sequence_minimum_saccades)
                values = {
                    "fixation_duration_median_ms": statistics.median(
                        float(event["duration_ms"]) for event in fixations
                    ),
                    "fixation_dispersion_median_deg": statistics.median(
                        float(event["fixation_dispersion_rms_deg"]) for event in fixations
                    ),
                    "saccade_amplitude_median_deg": statistics.median(
                        float(event["saccade_amplitude_deg"]) for event in saccades
                    ),
                    "saccade_rate_per_valid_min": len(saccades) / valid_durations[(condition, participant)] * 60.0,
                    "saccade_direction_entropy_normalized": float(direction["entropy_normalized"]),
                    "restricted_peak_velocity_median_deg_s": statistics.median(
                        float(event["saccade_peak_velocity_deg_s"]) for event in restricted
                    ),
                    "main_sequence_log10_slope_restricted": float(
                        main_sequence["peak_vs_amplitude_log10_slope"]
                    ),
                    "rqa_recurrence_median_pct": rqa_lookup[
                        (threshold, config.primary_rqa_radius_deg, condition, participant)
                    ],
                }
                for metric_id, value in values.items():
                    lookup[(threshold, condition, participant, metric_id)] = value
    return lookup


def build_specifications(config: Week10Config) -> list[dict[str, Any]]:
    all_metrics = ";".join(METRIC_IDS)
    recurrence = "rqa_recurrence_median_pct"
    return [
        {
            "specification_id": PRIMARY_SPEC,
            "label": "Frozen primary analysis",
            "velocity_threshold_deg_s": 90.0,
            "recording_scope": "full_recording",
            "rqa_radius_deg": 2.0,
            "excluded_participant_units": "",
            "applicable_metrics": all_metrics,
            "why": "Reference specification approved in Weeks 8-9.",
        },
        {
            "specification_id": "detector_60_full_r2",
            "label": "Detector sensitivity",
            "velocity_threshold_deg_s": 60.0,
            "recording_scope": "full_recording",
            "rqa_radius_deg": 2.0,
            "excluded_participant_units": "",
            "applicable_metrics": all_metrics,
            "why": "Tests dependence on the mandatory raw I-VT sensitivity threshold.",
        },
        {
            "specification_id": "common210_90_r2",
            "label": "Common-duration primary detector",
            "velocity_threshold_deg_s": 90.0,
            "recording_scope": "first_210_seconds",
            "rqa_radius_deg": 2.0,
            "excluded_participant_units": "",
            "applicable_metrics": all_metrics,
            "why": "Removes unequal recording duration without pretending the interval is a task phase.",
        },
        {
            "specification_id": "common210_60_r2",
            "label": "Common-duration detector sensitivity",
            "velocity_threshold_deg_s": 60.0,
            "recording_scope": "first_210_seconds",
            "rqa_radius_deg": 2.0,
            "excluded_participant_units": "",
            "applicable_metrics": all_metrics,
            "why": "Combines duration and detector sensitivity.",
        },
        {
            "specification_id": "rqa_radius_1_90",
            "label": "Narrow RQA radius",
            "velocity_threshold_deg_s": 90.0,
            "recording_scope": "first_210_seconds",
            "rqa_radius_deg": 1.0,
            "excluded_participant_units": "",
            "applicable_metrics": recurrence,
            "why": "Tests a stricter spatial-return definition.",
        },
        {
            "specification_id": "rqa_radius_3_90",
            "label": "Wide RQA radius",
            "velocity_threshold_deg_s": 90.0,
            "recording_scope": "first_210_seconds",
            "rqa_radius_deg": 3.0,
            "excluded_participant_units": "",
            "applicable_metrics": recurrence,
            "why": "Tests a more permissive spatial-return definition.",
        },
        {
            "specification_id": "exclude_f2f_p2_primary",
            "label": "Fragmentation case excluded",
            "velocity_threshold_deg_s": 90.0,
            "recording_scope": "full_recording",
            "rqa_radius_deg": 2.0,
            "excluded_participant_units": "F2F_P2",
            "applicable_metrics": all_metrics,
            "why": "Tests sensitivity to the predeclared most fragmented F2F recording.",
        },
        {
            "specification_id": "exclude_f2f_p3_primary",
            "label": "High-velocity case excluded",
            "velocity_threshold_deg_s": 90.0,
            "recording_scope": "full_recording",
            "rqa_radius_deg": 2.0,
            "excluded_participant_units": "F2F_P3",
            "applicable_metrics": all_metrics,
            "why": "Tests sensitivity to the predeclared F2F recording with the largest >700 deg/s ratio.",
        },
    ]


def _direction(shift: float | None) -> str:
    if shift is None or math.isclose(shift, 0.0, abs_tol=1e-12):
        return "no_direction"
    return "F2F_higher" if shift > 0 else "F2F_lower"


def _spec_value_lookup(
    specification: dict[str, Any],
    metric_id: str,
    full_lookup: dict[tuple[float, str, str, str], float],
    common_lookup: dict[tuple[float, str, str, str], float],
    rqa_lookup: dict[tuple[float, float, str, str], float],
) -> dict[tuple[str, str], float]:
    threshold = float(specification["velocity_threshold_deg_s"])
    radius = float(specification["rqa_radius_deg"])
    values: dict[tuple[str, str], float] = {}
    for condition in CONDITIONS:
        for participant in PARTICIPANTS:
            unit_name = f"{condition}_{participant}"
            if unit_name in str(specification["excluded_participant_units"]).split(";"):
                continue
            if metric_id == "rqa_recurrence_median_pct":
                value = rqa_lookup[(threshold, radius, condition, participant)]
            else:
                source = common_lookup if specification["recording_scope"] == "first_210_seconds" else full_lookup
                value = source[(threshold, condition, participant, metric_id)]
            values[(condition, participant)] = value
    return values


def build_robustness_results(
    specifications: Sequence[dict[str, Any]],
    full_lookup: dict[tuple[float, str, str, str], float],
    common_lookup: dict[tuple[float, str, str, str], float],
    rqa_lookup: dict[tuple[float, float, str, str], float],
    config: Week10Config,
) -> list[dict[str, Any]]:
    definitions = {definition["metric_id"]: definition for definition in METRIC_DEFINITIONS}
    rows: list[dict[str, Any]] = []
    for specification in specifications:
        applicable = set(str(specification["applicable_metrics"]).split(";"))
        for metric_id in METRIC_IDS:
            if metric_id not in applicable:
                continue
            values = _spec_value_lookup(specification, metric_id, full_lookup, common_lookup, rqa_lookup)
            ar = [value for (condition, _), value in values.items() if condition == "AR"]
            f2f = [value for (condition, _), value in values.items() if condition == "F2F"]
            shift = hodges_lehmann_shift(ar, f2f)
            definition = definitions[metric_id]
            rows.append(
                {
                    "specification_id": specification["specification_id"],
                    "metric_id": metric_id,
                    "metric_label": definition["label"],
                    "selection_role": definition["selection_role"],
                    "ar_n": len(ar),
                    "f2f_n": len(f2f),
                    "ar_median": _rounded(statistics.median(ar)),
                    "f2f_median": _rounded(statistics.median(f2f)),
                    "hodges_lehmann_shift_f2f_minus_ar": _rounded(shift),
                    "cliffs_delta_f2f_vs_ar": _rounded(cliffs_delta(ar, f2f)),
                    "observed_direction": _direction(shift),
                    "same_direction_as_primary": "pending",
                    "velocity_threshold_deg_s": specification["velocity_threshold_deg_s"],
                    "recording_scope": specification["recording_scope"],
                    "rqa_radius_deg": specification["rqa_radius_deg"],
                    "excluded_participant_units": specification["excluded_participant_units"],
                    "participant_design": config.participant_design,
                    "inference_status": config.inference_status,
                }
            )
    primary_direction = {
        row["metric_id"]: row["observed_direction"]
        for row in rows
        if row["specification_id"] == PRIMARY_SPEC
    }
    for row in rows:
        row["same_direction_as_primary"] = str(
            row["observed_direction"] == primary_direction[row["metric_id"]]
        ).lower()
    return rows


def _spec_stable(rows: Sequence[dict[str, Any]], specification_id: str) -> str:
    matches = [row for row in rows if row["specification_id"] == specification_id]
    return "not_applicable" if not matches else str(all(row["same_direction_as_primary"] == "true" for row in matches)).lower()


def _classification(
    all_stable: bool,
    quality_review: str,
    calibration_dependence: str,
    selection_role: str,
) -> tuple[str, str]:
    if not all_stable:
        return "unstable_across_week10_checks", "do_not_use_for_condition_direction"
    if quality_review == "review" or calibration_dependence.startswith("high_"):
        return "direction_stable_but_hardware_limited", "hardware_limited_descriptive_tendency"
    if "quality_sensitive" in selection_role or calibration_dependence.startswith("moderate_"):
        return "direction_stable_but_measurement_limited", "qualified_descriptive_tendency"
    return "most_defensible_descriptive_difference", "descriptive_tendency_candidate"


def build_robustness_summary(
    result_rows: Sequence[dict[str, Any]],
    selection_rows: Sequence[dict[str, str]],
    config: Week10Config,
) -> list[dict[str, Any]]:
    definitions = {definition["metric_id"]: definition for definition in METRIC_DEFINITIONS}
    selection = {row["metric_id"]: row for row in selection_rows}
    summaries: list[dict[str, Any]] = []
    for metric_id in METRIC_IDS:
        rows = [row for row in result_rows if row["metric_id"] == metric_id]
        primary = next(row for row in rows if row["specification_id"] == PRIMARY_SPEC)
        agreement = sum(row["same_direction_as_primary"] == "true" for row in rows) / len(rows)
        all_stable = agreement >= config.direction_agreement_requirement
        quality_review = selection[metric_id]["quality_review_flag"]
        definition = definitions[metric_id]
        classification, claim_level = _classification(
            all_stable,
            quality_review,
            CALIBRATION_DEPENDENCE[metric_id],
            definition["selection_role"],
        )
        direction_text = "higher" if primary["observed_direction"] == "F2F_higher" else "lower"
        summaries.append(
            {
                "metric_id": metric_id,
                "metric_label": definition["label"],
                "selection_role": definition["selection_role"],
                "primary_direction": primary["observed_direction"],
                "primary_hodges_lehmann_shift": primary["hodges_lehmann_shift_f2f_minus_ar"],
                "primary_cliffs_delta": primary["cliffs_delta_f2f_vs_ar"],
                "evaluated_specifications": len(rows),
                "direction_agreement_fraction": _rounded(agreement),
                "detector_60_direction_stable": _spec_stable(rows, "detector_60_full_r2"),
                "common_210_direction_stable": _spec_stable(rows, "common210_90_r2"),
                "common_210_at_60_direction_stable": _spec_stable(rows, "common210_60_r2"),
                "exclude_f2f_p2_direction_stable": _spec_stable(rows, "exclude_f2f_p2_primary"),
                "exclude_f2f_p3_direction_stable": _spec_stable(rows, "exclude_f2f_p3_primary"),
                "rqa_radius_direction_stable": (
                    str(
                        _spec_stable(rows, "rqa_radius_1_90") == "true"
                        and _spec_stable(rows, "rqa_radius_3_90") == "true"
                    ).lower()
                    if metric_id == "rqa_recurrence_median_pct"
                    else "not_applicable"
                ),
                "week9_quality_review_flag": quality_review,
                "calibration_dependence": CALIBRATION_DEPENDENCE[metric_id],
                "robustness_classification": classification,
                "claim_level": claim_level,
                "what_observed": f"F2F was {direction_text} than AR in the frozen primary summary.",
                "why_it_matters": "Tests whether the observed direction survives predefined analysis choices.",
                "what_it_means": (
                    "The direction is a candidate descriptive difference for these recordings."
                    if all_stable
                    else "The condition direction depends on the analysis specification."
                ),
                "what_it_does_not_mean": "It is not a population effect or a task-phase-matched causal result.",
            }
        )
    return summaries


def build_supervisor_answers(config: Week10Config) -> list[dict[str, str]]:
    return [
        {
            "question_id": "Q1",
            "topic": "Task-stage timestamps or annotations",
            "supervisor_answer": "Not available; manual annotation is feasible for a small number of recordings.",
            "week10_action": "Do not invent task phases. Use a common 210-second duration sensitivity and keep MultiMatch exploratory.",
            "why_needed_or_not_needed": "Annotations are not required for pipeline robustness or overall-recording summaries; they are required only for phase-matched behaviour and cross-condition scanpath similarity.",
            "dissertation_meaning": "Goal 2 is limited to overall-recording descriptive differences, not phase-specific behaviour.",
        },
        {
            "question_id": "Q2",
            "topic": "Recording-specific Dikablis calibration metadata",
            "supervisor_answer": "Not available; the manufacturer can be asked once the required information is specific.",
            "week10_action": "Classify angular metrics as calibration-dependent and prepare focused manufacturer questions.",
            "why_needed_or_not_needed": "Pixel-to-ray mapping and distortion handling are needed to defend absolute F2F angular magnitudes.",
            "dissertation_meaning": config.f2f_calibration_status,
        },
        {
            "question_id": "Q3",
            "topic": "AR coordinate convention",
            "supervisor_answer": "Unity coordinate system.",
            "week10_action": "Record +x right, +y up and +z forward as confirmed; no numeric AR reprocessing is needed because the pipeline already used +y/+z.",
            "why_needed_or_not_needed": "Confirms the interpretation of AR azimuth and elevation axes.",
            "dissertation_meaning": config.ar_coordinate_status,
        },
        {
            "question_id": "Q4",
            "topic": "Session notes",
            "supervisor_answer": "No session notes are available.",
            "week10_action": "Use objective coverage, fragmentation and high-velocity diagnostics; do not assign a cause to individual quality failures.",
            "why_needed_or_not_needed": "Notes could explain interruptions or unusual behaviour but cannot be reconstructed reliably.",
            "dissertation_meaning": "Quality differences are measurable, but their recording-specific causes remain unknown.",
        },
    ]


def build_manufacturer_questions() -> list[dict[str, str]]:
    return [
        {
            "priority": "1-essential",
            "question": "Are exported Gaze X/Y coordinates referenced to the raw distorted 1920x1080 scene frame or to a rectified image?",
            "needed_for": "Choosing the correct pixel-to-angle projection.",
            "current_fallback": "Treat the current pinhole conversion as a specification-based approximation.",
        },
        {
            "priority": "1-essential",
            "question": "Can Ergoneers provide the Dikablis Glasses 3 scene-camera intrinsic matrix, distortion coefficients, or an official pixel-to-ray mapping for 1920x1080 exports?",
            "needed_for": "Defending absolute angular dispersion, amplitude, velocity and RQA radius.",
            "current_fallback": "Use 116/60-degree FOV with an explicit calibration limitation.",
        },
        {
            "priority": "2-helpful",
            "question": "Does a D-Lab export contain per-recording gaze calibration or validation accuracy/precision metadata, and where is it stored?",
            "needed_for": "Separating device accuracy from participant behaviour.",
            "current_fallback": "Report coverage and signal diagnostics only.",
        },
        {
            "priority": "3-optional",
            "question": "What algorithm, coordinate units and thresholds produce the exported Dikablis fixation/saccade labels?",
            "needed_for": "Interpreting device labels as a detector sanity check.",
            "current_fallback": "Continue treating device labels as non-ground-truth references.",
        },
    ]


def build_central_goals(summary_rows: Sequence[dict[str, Any]]) -> list[dict[str, str]]:
    most_defensible = [
        row["metric_label"]
        for row in summary_rows
        if row["robustness_classification"] == "most_defensible_descriptive_difference"
    ]
    stable_limited = [
        row["metric_label"]
        for row in summary_rows
        if row["robustness_classification"] in {
            "direction_stable_but_hardware_limited",
            "direction_stable_but_measurement_limited",
        }
    ]
    unstable = [
        row["metric_label"]
        for row in summary_rows
        if row["robustness_classification"] == "unstable_across_week10_checks"
    ]
    return [
        {
            "goal_id": "G1",
            "goal": "Pipeline and method selection",
            "what_was_done": "A reproducible common schema, frozen raw I-VT 90 deg/s detector, 60 deg/s sensitivity, participant-level statistics, primary recurrence RQA and Week 10 robustness layer were implemented.",
            "why": "Cross-device results must be traceable to explicit preprocessing, detector and metric decisions.",
            "what_the_evidence_means": "The pipeline is reproducible and method choices are defended by coverage, threshold, radius and quality diagnostics.",
            "current_claim_status": "central_goal_supported_methodologically",
        },
        {
            "goal_id": "G2",
            "goal": "How region-free gaze behaviour differs between F2F and AR",
            "what_was_done": "Eight participant-level condition directions were tested across detector, duration, radius and quality-exclusion specifications.",
            "why": "A behavioural statement should survive reasonable analysis choices and disclose hardware dependence.",
            "what_the_evidence_means": (
                f"Most defensible: {', '.join(most_defensible) or 'none'}. "
                f"Stable but limited: {', '.join(stable_limited) or 'none'}. "
                f"Unstable: {', '.join(unstable) or 'none'}."
            ),
            "current_claim_status": "preliminary_overall_recording_descriptive_answer_not_population_or_task_phase_inference",
        },
    ]


def build_success_criteria(
    specifications: Sequence[dict[str, Any]],
    result_rows: Sequence[dict[str, Any]],
    summary_rows: Sequence[dict[str, Any]],
    supervisor_rows: Sequence[dict[str, str]],
) -> list[dict[str, Any]]:
    recurrence_rows = [row for row in result_rows if row["metric_id"] == "rqa_recurrence_median_pct"]
    criteria = [
        (
            "predefined_specs",
            "All predefined robustness specifications are executed.",
            8,
            len(specifications),
            len(specifications) == 8,
            "Predefinition reduces result-driven method switching.",
        ),
        (
            "core_metric_coverage",
            "All eight Week 9 metrics receive threshold, duration and quality-exclusion checks.",
            8,
            len(summary_rows),
            len(summary_rows) == 8,
            "Every selected metric receives the same core scrutiny.",
        ),
        (
            "rqa_radius_checks",
            "Primary recurrence is evaluated at 1, 2 and 3 degrees.",
            3,
            len({float(row["rqa_radius_deg"]) for row in recurrence_rows}),
            {float(row["rqa_radius_deg"]) for row in recurrence_rows} == {1.0, 2.0, 3.0},
            "Radius dependence is visible rather than hidden.",
        ),
        (
            "supervisor_answers",
            "All four supervisor answers are translated into an analysis action and dissertation meaning.",
            4,
            len(supervisor_rows),
            len(supervisor_rows) == 4,
            "Evidence gaps become explicit design boundaries.",
        ),
        (
            "central_goal_language",
            "Each metric states what was observed and what it does not mean.",
            8,
            sum(bool(row["what_observed"]) and bool(row["what_it_does_not_mean"]) for row in summary_rows),
            all(row["what_observed"] and row["what_it_does_not_mean"] for row in summary_rows),
            "Supports clear dissertation writing: what, why and meaning.",
        ),
        (
            "inference_boundary",
            "No robustness row claims population or task-phase inference.",
            "all rows descriptive",
            len(result_rows),
            all("no_population_or_task_phase_inference" in row["inference_status"] for row in result_rows),
            "Direction stability is not statistical or causal proof.",
        ),
    ]
    return [
        {
            "criterion_id": criterion_id,
            "criterion": criterion,
            "required": required,
            "observed": observed,
            "status": "pass" if passed else "not_met",
            "meaning": meaning,
        }
        for criterion_id, criterion, required, observed, passed, meaning in criteria
    ]


def _serialisable_config(config: Week10Config) -> dict[str, Any]:
    values = asdict(config)
    for key, value in list(values.items()):
        if isinstance(value, Path):
            values[key] = _portable_path(value)
    values["sensitivity_rqa_radii_deg"] = list(values["sensitivity_rqa_radii_deg"])
    values["quality_exclusion_units"] = list(values["quality_exclusion_units"])
    return values


def run_week10_pipeline(config: Week10Config) -> dict[str, Any]:
    config.validate()
    week9_values = _read_csv(config.week9_participant_values_path)
    selection_rows = _read_csv(config.week9_metric_selection_path)
    events = _read_csv(config.week7_event_path)
    rqa_rows = _read_csv(config.week8_rqa_window_path)

    full_lookup = _full_value_lookup(week9_values)
    rqa_lookup = _rqa_value_lookup(rqa_rows, config)
    common_lookup = build_common_duration_lookup(events, rqa_lookup, config)
    specifications = build_specifications(config)
    result_rows = build_robustness_results(
        specifications, full_lookup, common_lookup, rqa_lookup, config
    )
    summary_rows = build_robustness_summary(result_rows, selection_rows, config)
    supervisor_rows = build_supervisor_answers(config)
    manufacturer_rows = build_manufacturer_questions()
    central_goal_rows = build_central_goals(summary_rows)
    success_rows = build_success_criteria(
        specifications, result_rows, summary_rows, supervisor_rows
    )

    outputs = (
        ("robustness_specifications.csv", specifications, SPECIFICATION_FIELDS),
        ("metric_robustness_results.csv", result_rows, ROBUSTNESS_RESULT_FIELDS),
        ("metric_robustness_summary.csv", summary_rows, ROBUSTNESS_SUMMARY_FIELDS),
        ("supervisor_answers.csv", supervisor_rows, SUPERVISOR_ANSWER_FIELDS),
        ("manufacturer_questions.csv", manufacturer_rows, MANUFACTURER_QUESTION_FIELDS),
        ("central_goal_findings.csv", central_goal_rows, CENTRAL_GOAL_FIELDS),
        ("success_criteria.csv", success_rows, SUCCESS_FIELDS),
    )
    for name, rows, fields in outputs:
        _write_csv(config.output_root / name, rows, fields)
        _write_csv(config.compact_output_root / f"week10_{name}", rows, fields)

    decisions = {
        "central_goals": {
            "goal_1": "pipeline and method selection",
            "goal_2": "region-free gaze behaviour differences between F2F and AR",
        },
        "task_annotations": {
            "available": False,
            "needed_for_primary_robustness": False,
            "needed_for_phase_matched_or_multimatch_claims": True,
            "week10_action": "common-duration sensitivity without task-phase labels",
        },
        "f2f_calibration": {
            "recording_specific_metadata_available": False,
            "current_status": config.f2f_calibration_status,
            "manufacturer_questions_prepared": True,
        },
        "ar_coordinates": {
            "system": config.ar_coordinate_system,
            "status": config.ar_coordinate_status,
            "numeric_reprocessing_required": False,
        },
        "session_notes": {
            "available": False,
            "action": "objective quality diagnostics only; no causal assignment",
        },
        "inference_status": config.inference_status,
    }
    config.output_root.mkdir(parents=True, exist_ok=True)
    for path in (
        config.output_root / "week10_decisions.json",
        config.compact_output_root / "week10_decisions.json",
    ):
        with path.open("w", encoding="utf-8") as handle:
            json.dump(decisions, handle, indent=2, ensure_ascii=True)
            handle.write("\n")

    manifest = {
        "stage": "week10_robustness_and_central_goal_interpretation",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "config": _serialisable_config(config),
        "specification_count": len(specifications),
        "robustness_result_count": len(result_rows),
        "metric_summary_count": len(summary_rows),
        "supervisor_answer_count": len(supervisor_rows),
        "manufacturer_question_count": len(manufacturer_rows),
        "success_criteria_passed": sum(row["status"] == "pass" for row in success_rows),
        "success_criteria_total": len(success_rows),
        "classification_counts": {
            classification: sum(row["robustness_classification"] == classification for row in summary_rows)
            for classification in sorted({row["robustness_classification"] for row in summary_rows})
        },
        "inference_status": config.inference_status,
        "outputs": [name for name, _, _ in outputs] + ["week10_decisions.json", "run_manifest.json"],
    }
    with (config.output_root / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    with (config.compact_output_root / "week10_run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "week10_config.json",
        help="Path to the Week 10 JSON configuration.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    manifest = run_week10_pipeline(Week10Config.from_json(args.config))
    print(
        "Week 10 complete: "
        f"{manifest['specification_count']} specifications, "
        f"{manifest['robustness_result_count']} metric results, "
        f"and {manifest['success_criteria_passed']}/{manifest['success_criteria_total']} success criteria passed."
    )
    print(f"Classification counts: {manifest['classification_counts']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
