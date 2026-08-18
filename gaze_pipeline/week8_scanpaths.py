"""Week 8 scanpath-method evaluation and frozen detector decisions.

This stage keeps the Week 7 event geometry, freezes raw I-VT at 90 deg/s,
and retains 60 deg/s as a sensitivity setting. Participants are independent
across conditions. Thirty-second ordinal windows are therefore used only to
evaluate method stability; they are not treated as matched task phases.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import random
import statistics
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence

from gaze_pipeline.week5_events import angular_distance_deg
from gaze_pipeline.week7_metrics import fit_main_sequence


PROJECT_ROOT = Path(__file__).resolve().parents[1]
PARTICIPANTS = ("P2", "P3", "P4", "P5")
CONDITIONS = ("AR", "F2F")


RQA_FIELDS = [
    "participant_id",
    "condition",
    "analysis_role",
    "velocity_threshold_deg_s",
    "window_index",
    "window_start_s",
    "window_end_s",
    "window_design",
    "fixation_count",
    "eligible",
    "status",
    "radius_deg",
    "radius_role",
    "minimum_line_length",
    "recurrence_point_count",
    "recurrence_rate_pct",
    "determinism_pct",
    "laminarity_pct",
    "corm_pct",
    "shuffle_count",
    "shuffle_determinism_mean_pct",
    "shuffle_laminarity_mean_pct",
    "shuffle_corm_mean_pct",
    "determinism_above_shuffle_pct_points",
    "laminarity_above_shuffle_pct_points",
    "corm_minus_shuffle_pct_points",
    "detector_status",
    "interpretation_status",
]


MULTIMATCH_FIELDS = [
    "comparison_key",
    "comparison_scope",
    "condition_a",
    "participant_a",
    "condition_b",
    "participant_b",
    "analysis_role",
    "velocity_threshold_deg_s",
    "window_index",
    "window_start_s",
    "window_end_s",
    "window_design",
    "fixation_count_a",
    "fixation_count_b",
    "eligible",
    "status",
    "vector_similarity",
    "direction_similarity",
    "length_similarity",
    "position_similarity",
    "duration_similarity",
    "canvas_width_deg",
    "canvas_height_deg",
    "implementation",
    "participant_design",
    "detector_status",
    "interpretation_status",
]


HIGH_VELOCITY_SUMMARY_FIELDS = [
    "participant_id",
    "condition",
    "velocity_threshold_deg_s",
    "saccade_count",
    "above_500_deg_s_count",
    "above_500_deg_s_ratio",
    "above_700_deg_s_count",
    "above_700_deg_s_ratio",
    "above_1000_deg_s_count",
    "above_1000_deg_s_ratio",
    "review_threshold_deg_s",
    "review_threshold_basis",
]


REVIEW_FIELDS = [
    "event_id",
    "participant_id",
    "condition",
    "selection_reason",
    "start_time_s",
    "end_time_s",
    "video_timestamp_s",
    "duration_ms",
    "saccade_amplitude_deg",
    "saccade_path_length_deg",
    "saccade_path_efficiency",
    "saccade_peak_velocity_deg_s",
    "interval_count",
    "segment_id",
    "segment_event_position",
    "previous_event_type",
    "next_event_type",
    "numeric_trace_flag",
    "scene_video_file",
    "scene_video_review_status",
]


TRACE_FIELDS = [
    "event_id",
    "participant_id",
    "target_time_s",
    "relative_to_event_start_s",
    "in_event",
    "analysis_gaze_valid",
    "segment_id",
    "gaze_azimuth_deg",
    "gaze_elevation_deg",
    "angular_speed_deg_s",
    "gaze_x_px",
    "gaze_y_px",
]


EVALUATION_FIELDS = [
    "method",
    "metric",
    "primary_available_units",
    "sensitivity_available_units",
    "matched_units",
    "spearman_90_vs_60",
    "median_absolute_change",
    "project_role",
    "selection_reason",
]


RQA_SUMMARY_FIELDS = [
    "condition",
    "analysis_role",
    "velocity_threshold_deg_s",
    "radius_deg",
    "window_count",
    "fixation_count_median",
    "recurrence_rate_median_pct",
    "determinism_median_pct",
    "laminarity_median_pct",
    "corm_median_pct",
    "determinism_above_shuffle_median_pct_points",
    "laminarity_above_shuffle_median_pct_points",
    "interpretation_status",
]


MULTIMATCH_SUMMARY_FIELDS = [
    "comparison_scope",
    "analysis_role",
    "velocity_threshold_deg_s",
    "comparison_count",
    "vector_similarity_median",
    "direction_similarity_median",
    "length_similarity_median",
    "position_similarity_median",
    "duration_similarity_median",
    "participant_design",
    "interpretation_status",
]


MAIN_SEQUENCE_REASSESSMENT_FIELDS = [
    "participant_id",
    "condition",
    "analysis_role",
    "velocity_threshold_deg_s",
    "fit_scope",
    "quality_limit_deg_s",
    "input_saccade_count",
    "included_saccade_count",
    "excluded_saccade_count",
    "amplitude_min_deg",
    "amplitude_median_deg",
    "amplitude_max_deg",
    "peak_velocity_min_deg_s",
    "peak_velocity_median_deg_s",
    "peak_velocity_max_deg_s",
    "peak_vs_amplitude_log10_slope",
    "peak_vs_amplitude_log10_intercept",
    "peak_vs_amplitude_log10_r_squared",
    "peak_vs_amplitude_spearman_rho",
    "duration_vs_amplitude_slope_ms_per_deg",
    "duration_vs_amplitude_intercept_ms",
    "duration_vs_amplitude_r_squared",
    "fit_status",
    "detector_status",
    "interpretation_status",
]


@dataclass(frozen=True)
class Week8Config:
    week7_event_path: Path
    angular_input_root: Path
    raw_data_root: Path
    output_root: Path
    frozen_velocity_threshold_deg_s: float = 90.0
    sensitivity_velocity_threshold_deg_s: float = 60.0
    physiological_review_threshold_deg_s: float = 700.0
    window_duration_s: float = 30.0
    window_count: int = 7
    minimum_fixations_per_window: int = 5
    rqa_radii_deg: tuple[float, ...] = (2.0, 1.0, 3.0)
    rqa_primary_radius_deg: float = 2.0
    rqa_minimum_line_length: int = 2
    rqa_shuffle_count: int = 20
    random_seed: int = 20260818
    multimatch_canvas_width_deg: float = 120.0
    multimatch_canvas_height_deg: float = 120.0
    high_velocity_review_events_per_participant: int = 4
    main_sequence_min_saccades: int = 10
    detector_status: str = "frozen_supervisor_approved_raw_ivt_90_deg_s"
    participant_design: str = "independent_groups_not_paired_by_participant_id"
    window_design: str = "ordinal_30s_windows_for_method_evaluation_not_task_phases"
    interpretation_status: str = "method_evaluation_no_condition_effect_inference"

    @classmethod
    def from_json(cls, path: Path) -> "Week8Config":
        path = path.resolve()
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = path.parent

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            week7_event_path=resolve(raw["week7_event_path"]),
            angular_input_root=resolve(raw["angular_input_root"]),
            raw_data_root=resolve(raw["raw_data_root"]),
            output_root=resolve(raw["output_root"]),
            frozen_velocity_threshold_deg_s=float(raw["frozen_velocity_threshold_deg_s"]),
            sensitivity_velocity_threshold_deg_s=float(
                raw["sensitivity_velocity_threshold_deg_s"]
            ),
            physiological_review_threshold_deg_s=float(
                raw["physiological_review_threshold_deg_s"]
            ),
            window_duration_s=float(raw["window_duration_s"]),
            window_count=int(raw["window_count"]),
            minimum_fixations_per_window=int(raw["minimum_fixations_per_window"]),
            rqa_radii_deg=tuple(float(value) for value in raw["rqa_radii_deg"]),
            rqa_primary_radius_deg=float(raw["rqa_primary_radius_deg"]),
            rqa_minimum_line_length=int(raw["rqa_minimum_line_length"]),
            rqa_shuffle_count=int(raw["rqa_shuffle_count"]),
            random_seed=int(raw["random_seed"]),
            multimatch_canvas_width_deg=float(raw["multimatch_canvas_width_deg"]),
            multimatch_canvas_height_deg=float(raw["multimatch_canvas_height_deg"]),
            high_velocity_review_events_per_participant=int(
                raw["high_velocity_review_events_per_participant"]
            ),
            main_sequence_min_saccades=int(raw["main_sequence_min_saccades"]),
            detector_status=str(raw["detector_status"]),
            participant_design=str(raw["participant_design"]),
            window_design=str(raw["window_design"]),
            interpretation_status=str(raw["interpretation_status"]),
        )

    @property
    def thresholds(self) -> tuple[float, float]:
        return (self.frozen_velocity_threshold_deg_s, self.sensitivity_velocity_threshold_deg_s)

    def validate(self) -> None:
        if not self.week7_event_path.is_file():
            raise FileNotFoundError(f"Week 7 event table is missing: {self.week7_event_path}")
        if not self.angular_input_root.is_dir():
            raise FileNotFoundError(f"Angular sample directory is missing: {self.angular_input_root}")
        if not self.raw_data_root.is_dir():
            raise FileNotFoundError(f"Raw data directory is missing: {self.raw_data_root}")
        if self.frozen_velocity_threshold_deg_s != 90.0:
            raise ValueError("The supervisor-approved primary threshold must be raw I-VT 90 deg/s")
        if self.sensitivity_velocity_threshold_deg_s != 60.0:
            raise ValueError("The retained sensitivity threshold must be raw I-VT 60 deg/s")
        if self.physiological_review_threshold_deg_s <= self.frozen_velocity_threshold_deg_s:
            raise ValueError("Physiological review threshold must exceed the detector threshold")
        if self.window_duration_s <= 0 or self.window_count < 1:
            raise ValueError("Window duration and count must be positive")
        if self.minimum_fixations_per_window < 3:
            raise ValueError("At least three fixations are required per window")
        if self.rqa_primary_radius_deg not in self.rqa_radii_deg:
            raise ValueError("Primary RQA radius must be included in rqa_radii_deg")
        if any(radius <= 0 for radius in self.rqa_radii_deg):
            raise ValueError("RQA radii must be positive")
        if self.rqa_minimum_line_length < 2 or self.rqa_shuffle_count < 1:
            raise ValueError("RQA line length and shuffle count are too small")
        if self.multimatch_canvas_width_deg <= 0 or self.multimatch_canvas_height_deg <= 0:
            raise ValueError("MultiMatch canvas dimensions must be positive")
        if self.main_sequence_min_saccades < 3:
            raise ValueError("Main-sequence minimum must be at least three saccades")


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def _rounded(value: float | None, digits: int = 6) -> float | str:
    return round(value, digits) if value is not None and math.isfinite(value) else ""


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


def _mean(values: Sequence[float]) -> float | None:
    return statistics.mean(values) if values else None


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: Iterable[dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _portable_path(path: Path) -> str:
    resolved = path.resolve()
    try:
        return resolved.relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return resolved.as_posix()


def _role(threshold: float, config: Week8Config) -> str:
    if math.isclose(threshold, config.frozen_velocity_threshold_deg_s):
        return "frozen_primary"
    if math.isclose(threshold, config.sensitivity_velocity_threshold_deg_s):
        return "sensitivity"
    raise ValueError(f"Unexpected Week 8 threshold: {threshold}")


def build_fixation_windows(
    events: Sequence[dict[str, Any]], config: Week8Config
) -> dict[tuple[float, str, str, int], list[dict[str, Any]]]:
    windows: dict[tuple[float, str, str, int], list[dict[str, Any]]] = {}
    for event in events:
        if event.get("event_type") != "fixation":
            continue
        threshold = _float_or_none(event.get("velocity_threshold_deg_s"))
        start = _float_or_none(event.get("start_time_s"))
        end = _float_or_none(event.get("end_time_s"))
        if threshold not in config.thresholds or start is None or end is None:
            continue
        midpoint = (start + end) / 2.0
        window_index = int(midpoint // config.window_duration_s)
        if not 0 <= window_index < config.window_count:
            continue
        key = (threshold, str(event["condition"]), str(event["participant_id"]), window_index)
        windows.setdefault(key, []).append(event)
    for fixations in windows.values():
        fixations.sort(key=lambda row: float(row["start_time_s"]))
    return windows


def _run_point_count(values: Sequence[bool], minimum_length: int) -> int:
    total = 0
    run = 0
    for value in itertools.chain(values, (False,)):
        if value:
            run += 1
        else:
            if run >= minimum_length:
                total += run
            run = 0
    return total


def recurrence_quantification(
    fixations: Sequence[dict[str, Any]], radius_deg: float, minimum_line_length: int = 2
) -> dict[str, float | int]:
    """Compute Anderson et al. fixation-distance RQA on the upper triangle."""
    points = [
        (
            float(fixation["fixation_centroid_azimuth_deg"]),
            float(fixation["fixation_centroid_elevation_deg"]),
        )
        for fixation in fixations
    ]
    count = len(points)
    if count < 2:
        return {
            "recurrence_point_count": 0,
            "recurrence_rate_pct": 0.0,
            "determinism_pct": 0.0,
            "laminarity_pct": 0.0,
            "corm_pct": 0.0,
        }

    matrix = [[False] * count for _ in range(count)]
    recurrence_points = 0
    weighted_lag = 0.0
    for left in range(count - 1):
        for right in range(left + 1, count):
            distance = angular_distance_deg(*points[left], *points[right])
            if distance <= radius_deg:
                matrix[left][right] = True
                recurrence_points += 1
                weighted_lag += right - left

    possible_pairs = count * (count - 1) / 2.0
    recurrence_rate = 100.0 * recurrence_points / possible_pairs
    if recurrence_points == 0:
        return {
            "recurrence_point_count": 0,
            "recurrence_rate_pct": recurrence_rate,
            "determinism_pct": 0.0,
            "laminarity_pct": 0.0,
            "corm_pct": 0.0,
        }

    diagonal_points = 0
    for offset in range(1, count):
        diagonal_points += _run_point_count(
            [matrix[index][index + offset] for index in range(count - offset)],
            minimum_line_length,
        )

    horizontal_points = sum(
        _run_point_count([matrix[row][column] for column in range(row + 1, count)], minimum_line_length)
        for row in range(count - 1)
    )
    vertical_points = sum(
        _run_point_count([matrix[row][column] for row in range(column)], minimum_line_length)
        for column in range(1, count)
    )

    return {
        "recurrence_point_count": recurrence_points,
        "recurrence_rate_pct": recurrence_rate,
        "determinism_pct": 100.0 * diagonal_points / recurrence_points,
        "laminarity_pct": 100.0 * (horizontal_points + vertical_points) / (2.0 * recurrence_points),
        "corm_pct": 100.0 * weighted_lag / ((count - 1) * recurrence_points),
    }


def shuffled_rqa_baseline(
    fixations: Sequence[dict[str, Any]],
    radius_deg: float,
    minimum_line_length: int,
    shuffle_count: int,
    seed: int,
) -> dict[str, float]:
    generator = random.Random(seed)
    metrics: list[dict[str, float | int]] = []
    for _ in range(shuffle_count):
        shuffled = list(fixations)
        generator.shuffle(shuffled)
        metrics.append(recurrence_quantification(shuffled, radius_deg, minimum_line_length))
    return {
        "shuffle_determinism_mean_pct": statistics.mean(
            float(row["determinism_pct"]) for row in metrics
        ),
        "shuffle_laminarity_mean_pct": statistics.mean(
            float(row["laminarity_pct"]) for row in metrics
        ),
        "shuffle_corm_mean_pct": statistics.mean(float(row["corm_pct"]) for row in metrics),
    }


def compute_rqa_rows(
    windows: dict[tuple[float, str, str, int], list[dict[str, Any]]], config: Week8Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for threshold in config.thresholds:
        for condition in CONDITIONS:
            for participant in PARTICIPANTS:
                for window_index in range(config.window_count):
                    fixations = windows.get((threshold, condition, participant, window_index), [])
                    for radius in config.rqa_radii_deg:
                        eligible = len(fixations) >= config.minimum_fixations_per_window
                        row: dict[str, Any] = {
                            "participant_id": participant,
                            "condition": condition,
                            "analysis_role": _role(threshold, config),
                            "velocity_threshold_deg_s": threshold,
                            "window_index": window_index,
                            "window_start_s": window_index * config.window_duration_s,
                            "window_end_s": (window_index + 1) * config.window_duration_s,
                            "window_design": config.window_design,
                            "fixation_count": len(fixations),
                            "eligible": str(eligible).lower(),
                            "status": "computed" if eligible else "insufficient_fixations",
                            "radius_deg": radius,
                            "radius_role": (
                                "primary" if math.isclose(radius, config.rqa_primary_radius_deg) else "sensitivity"
                            ),
                            "minimum_line_length": config.rqa_minimum_line_length,
                            "shuffle_count": config.rqa_shuffle_count if eligible else 0,
                            "detector_status": config.detector_status,
                            "interpretation_status": config.interpretation_status,
                        }
                        if eligible:
                            observed = recurrence_quantification(
                                fixations, radius, config.rqa_minimum_line_length
                            )
                            stable_seed = (
                                config.random_seed
                                + int(participant[1:]) * 10000
                                + window_index * 100
                                + int(round(radius * 10))
                                + (0 if condition == "AR" else 100000)
                                + int(threshold)
                            )
                            baseline = shuffled_rqa_baseline(
                                fixations,
                                radius,
                                config.rqa_minimum_line_length,
                                config.rqa_shuffle_count,
                                stable_seed,
                            )
                            row.update({name: _rounded(float(value)) for name, value in observed.items()})
                            row.update({name: _rounded(value) for name, value in baseline.items()})
                            row["determinism_above_shuffle_pct_points"] = _rounded(
                                float(observed["determinism_pct"])
                                - baseline["shuffle_determinism_mean_pct"]
                            )
                            row["laminarity_above_shuffle_pct_points"] = _rounded(
                                float(observed["laminarity_pct"])
                                - baseline["shuffle_laminarity_mean_pct"]
                            )
                            row["corm_minus_shuffle_pct_points"] = _rounded(
                                float(observed["corm_pct"]) - baseline["shuffle_corm_mean_pct"]
                            )
                        rows.append(row)
    return rows


def _multimatch_array(
    fixations: Sequence[dict[str, Any]], width_deg: float, height_deg: float
) -> Any:
    import numpy as np

    dtype = [("start_x", "f8"), ("start_y", "f8"), ("duration", "f8")]
    values = []
    for fixation in fixations:
        azimuth = float(fixation["fixation_centroid_azimuth_deg"])
        elevation = float(fixation["fixation_centroid_elevation_deg"])
        values.append(
            (
                azimuth + width_deg / 2.0,
                height_deg / 2.0 - elevation,
                float(fixation["duration_ms"]) / 1000.0,
            )
        )
    return np.array(values, dtype=dtype)


def multimatch_similarity(
    fixations_a: Sequence[dict[str, Any]],
    fixations_b: Sequence[dict[str, Any]],
    width_deg: float,
    height_deg: float,
) -> dict[str, float]:
    import multimatch_gaze

    scores = multimatch_gaze.docomparison(
        _multimatch_array(fixations_a, width_deg, height_deg),
        _multimatch_array(fixations_b, width_deg, height_deg),
        screensize=[width_deg, height_deg],
        grouping=False,
    )
    names = (
        "vector_similarity",
        "direction_similarity",
        "length_similarity",
        "position_similarity",
        "duration_similarity",
    )
    result = {name: float(value) for name, value in zip(names, scores)}
    if not all(math.isfinite(value) and 0.0 <= value <= 1.0 for value in result.values()):
        raise ValueError("MultiMatch returned a non-finite or out-of-range score")
    return result


def _comparison_pairs() -> list[tuple[str, str, str, str, str]]:
    pairs: list[tuple[str, str, str, str, str]] = []
    for condition in CONDITIONS:
        for left, right in itertools.combinations(PARTICIPANTS, 2):
            pairs.append((f"within_{condition}", condition, left, condition, right))
    for left in PARTICIPANTS:
        for right in PARTICIPANTS:
            pairs.append(("cross_condition_unpaired", "AR", left, "F2F", right))
    return pairs


def compute_multimatch_rows(
    windows: dict[tuple[float, str, str, int], list[dict[str, Any]]], config: Week8Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for threshold in config.thresholds:
        for window_index in range(config.window_count):
            for scope, condition_a, participant_a, condition_b, participant_b in _comparison_pairs():
                fixations_a = windows.get((threshold, condition_a, participant_a, window_index), [])
                fixations_b = windows.get((threshold, condition_b, participant_b, window_index), [])
                comparison_key = (
                    f"W{window_index:02d}_{scope}_{condition_a}_{participant_a}_{condition_b}_{participant_b}"
                )
                eligible = min(len(fixations_a), len(fixations_b)) >= config.minimum_fixations_per_window
                row: dict[str, Any] = {
                    "comparison_key": comparison_key,
                    "comparison_scope": scope,
                    "condition_a": condition_a,
                    "participant_a": participant_a,
                    "condition_b": condition_b,
                    "participant_b": participant_b,
                    "analysis_role": _role(threshold, config),
                    "velocity_threshold_deg_s": threshold,
                    "window_index": window_index,
                    "window_start_s": window_index * config.window_duration_s,
                    "window_end_s": (window_index + 1) * config.window_duration_s,
                    "window_design": config.window_design,
                    "fixation_count_a": len(fixations_a),
                    "fixation_count_b": len(fixations_b),
                    "eligible": str(eligible).lower(),
                    "status": "pending" if eligible else "insufficient_fixations",
                    "canvas_width_deg": config.multimatch_canvas_width_deg,
                    "canvas_height_deg": config.multimatch_canvas_height_deg,
                    "implementation": "multimatch-gaze 0.1.3; no simplification",
                    "participant_design": config.participant_design,
                    "detector_status": config.detector_status,
                    "interpretation_status": config.interpretation_status,
                }
                if eligible:
                    try:
                        scores = multimatch_similarity(
                            fixations_a,
                            fixations_b,
                            config.multimatch_canvas_width_deg,
                            config.multimatch_canvas_height_deg,
                        )
                    except (IndexError, RuntimeError, TypeError, ValueError) as error:
                        row["eligible"] = "false"
                        row["status"] = f"comparison_error_{type(error).__name__}"
                    else:
                        row.update({name: _rounded(value) for name, value in scores.items()})
                        row["status"] = "computed"
                rows.append(row)
    return rows


def high_velocity_summary(
    events: Sequence[dict[str, Any]], config: Week8Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for condition in CONDITIONS:
        for participant in PARTICIPANTS:
            saccades = [
                event
                for event in events
                if event.get("event_type") == "saccade"
                and event.get("condition") == condition
                and event.get("participant_id") == participant
                and _float_or_none(event.get("velocity_threshold_deg_s"))
                == config.frozen_velocity_threshold_deg_s
            ]
            peaks = [
                float(event["saccade_peak_velocity_deg_s"])
                for event in saccades
                if _float_or_none(event.get("saccade_peak_velocity_deg_s")) is not None
            ]
            row: dict[str, Any] = {
                "participant_id": participant,
                "condition": condition,
                "velocity_threshold_deg_s": config.frozen_velocity_threshold_deg_s,
                "saccade_count": len(peaks),
                "review_threshold_deg_s": config.physiological_review_threshold_deg_s,
                "review_threshold_basis": "human_saccadic_velocity_saturates_approximately_500_to_700_deg_s",
            }
            for limit in (500, 700, 1000):
                count = sum(value > limit for value in peaks)
                row[f"above_{limit}_deg_s_count"] = count
                row[f"above_{limit}_deg_s_ratio"] = _rounded(count / len(peaks) if peaks else 0.0)
            rows.append(row)
    return rows


def main_sequence_quality_reassessment(
    events: Sequence[dict[str, Any]], config: Week8Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for threshold in config.thresholds:
        for condition in CONDITIONS:
            for participant in PARTICIPANTS:
                saccades = [
                    event
                    for event in events
                    if event.get("event_type") == "saccade"
                    and event.get("condition") == condition
                    and event.get("participant_id") == participant
                    and _float_or_none(event.get("velocity_threshold_deg_s")) == threshold
                ]
                scopes = (
                    ("all_events_descriptive", saccades, ""),
                    (
                        "physiological_quality_restricted",
                        [
                            event
                            for event in saccades
                            if float(event["saccade_peak_velocity_deg_s"])
                            <= config.physiological_review_threshold_deg_s
                        ],
                        config.physiological_review_threshold_deg_s,
                    ),
                )
                for scope, included, quality_limit in scopes:
                    fit = fit_main_sequence(included, config.main_sequence_min_saccades)
                    row: dict[str, Any] = {
                        "participant_id": participant,
                        "condition": condition,
                        "analysis_role": _role(threshold, config),
                        "velocity_threshold_deg_s": threshold,
                        "fit_scope": scope,
                        "quality_limit_deg_s": quality_limit,
                        "input_saccade_count": len(saccades),
                        "included_saccade_count": fit["event_count"],
                        "excluded_saccade_count": len(saccades) - int(fit["event_count"]),
                        "detector_status": config.detector_status,
                        "interpretation_status": config.interpretation_status,
                    }
                    row.update(fit)
                    rows.append(row)
    return rows


def _scene_video(config: Week8Config, participant: str) -> str:
    folder = config.raw_data_root / "Face-to-Face" / participant
    candidates = sorted(
        path for path in folder.glob("*Scene Cam.mp4") if "Original_Eye Tracking" not in path.name
    )
    return _portable_path(candidates[0]) if candidates else ""


def _review_selection(
    events: Sequence[dict[str, Any]], config: Week8Config
) -> list[tuple[dict[str, Any], str]]:
    selected: list[tuple[dict[str, Any], str]] = []
    for participant in PARTICIPANTS:
        candidates = [
            event
            for event in events
            if event.get("event_type") == "saccade"
            and event.get("condition") == "F2F"
            and event.get("participant_id") == participant
            and _float_or_none(event.get("velocity_threshold_deg_s"))
            == config.frozen_velocity_threshold_deg_s
            and float(event["saccade_peak_velocity_deg_s"])
            > config.physiological_review_threshold_deg_s
        ]
        candidates.sort(key=lambda row: float(row["saccade_peak_velocity_deg_s"]))
        if not candidates:
            continue
        median_peak = statistics.median(float(row["saccade_peak_velocity_deg_s"]) for row in candidates)
        options = [
            (candidates[0], "closest_above_700"),
            (
                min(candidates, key=lambda row: abs(float(row["saccade_peak_velocity_deg_s"]) - median_peak)),
                "participant_median_high_velocity",
            ),
            (candidates[-1], "participant_maximum_velocity"),
            (max(candidates, key=lambda row: float(row["duration_ms"])), "longest_high_velocity_event"),
        ]
        seen: set[str] = set()
        participant_selected: list[tuple[dict[str, Any], str]] = []
        for event, reason in options:
            if event["event_id"] not in seen:
                participant_selected.append((event, reason))
                seen.add(event["event_id"])
        for event in reversed(candidates):
            if len(participant_selected) >= config.high_velocity_review_events_per_participant:
                break
            if event["event_id"] not in seen:
                participant_selected.append((event, "next_highest_to_fill_stratum"))
                seen.add(event["event_id"])
        selected.extend(participant_selected[: config.high_velocity_review_events_per_participant])
    return selected


def build_high_velocity_review(
    events: Sequence[dict[str, Any]], config: Week8Config
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    primary_events = [
        event
        for event in events
        if _float_or_none(event.get("velocity_threshold_deg_s"))
        == config.frozen_velocity_threshold_deg_s
    ]
    grouped: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for event in primary_events:
        key = (str(event["condition"]), str(event["participant_id"]), str(event["segment_id"]))
        grouped.setdefault(key, []).append(event)
    for values in grouped.values():
        values.sort(key=lambda row: float(row["start_time_s"]))

    review_rows: list[dict[str, Any]] = []
    selected = _review_selection(events, config)
    for event, reason in selected:
        key = (str(event["condition"]), str(event["participant_id"]), str(event["segment_id"]))
        segment_events = grouped[key]
        index = next(i for i, row in enumerate(segment_events) if row["event_id"] == event["event_id"])
        duration = float(event["duration_ms"])
        efficiency = float(event["saccade_path_efficiency"])
        peak = float(event["saccade_peak_velocity_deg_s"])
        if peak > 1000.0:
            flag = "far_above_human_range"
        elif duration <= 20.001:
            flag = "single_interval_jump_at_50_hz"
        elif efficiency < 0.8:
            flag = "irregular_multi_interval_path"
        else:
            flag = "above_human_saturation_range"
        review_rows.append(
            {
                "event_id": event["event_id"],
                "participant_id": event["participant_id"],
                "condition": event["condition"],
                "selection_reason": reason,
                "start_time_s": event["start_time_s"],
                "end_time_s": event["end_time_s"],
                "video_timestamp_s": _rounded(
                    (float(event["start_time_s"]) + float(event["end_time_s"])) / 2.0
                ),
                "duration_ms": event["duration_ms"],
                "saccade_amplitude_deg": event["saccade_amplitude_deg"],
                "saccade_path_length_deg": event["saccade_path_length_deg"],
                "saccade_path_efficiency": event["saccade_path_efficiency"],
                "saccade_peak_velocity_deg_s": event["saccade_peak_velocity_deg_s"],
                "interval_count": event["interval_count"],
                "segment_id": event["segment_id"],
                "segment_event_position": f"{index + 1}/{len(segment_events)}",
                "previous_event_type": segment_events[index - 1]["event_type"] if index else "segment_start",
                "next_event_type": (
                    segment_events[index + 1]["event_type"]
                    if index + 1 < len(segment_events)
                    else "segment_end"
                ),
                "numeric_trace_flag": flag,
                "scene_video_file": _scene_video(config, str(event["participant_id"])),
                "scene_video_review_status": "pending_scene_video_confirmation",
            }
        )

    traces: list[dict[str, Any]] = []
    samples_by_participant: dict[str, list[dict[str, str]]] = {}
    for participant in PARTICIPANTS:
        path = config.angular_input_root / f"F2F_{participant}_angular.csv"
        samples_by_participant[participant] = _read_csv(path)
    for review in review_rows:
        start = float(review["start_time_s"])
        end = float(review["end_time_s"])
        participant = str(review["participant_id"])
        for sample in samples_by_participant[participant]:
            time = float(sample["target_time_s"])
            if start - 0.1 <= time <= end + 0.1:
                traces.append(
                    {
                        "event_id": review["event_id"],
                        "participant_id": participant,
                        "target_time_s": sample["target_time_s"],
                        "relative_to_event_start_s": _rounded(time - start),
                        "in_event": str(start <= time <= end).lower(),
                        "analysis_gaze_valid": sample["analysis_gaze_valid"],
                        "segment_id": sample["segment_id"],
                        "gaze_azimuth_deg": sample["gaze_azimuth_deg"],
                        "gaze_elevation_deg": sample["gaze_elevation_deg"],
                        "angular_speed_deg_s": sample["angular_speed_deg_s"],
                        "gaze_x_px": sample["gaze_x_px"],
                        "gaze_y_px": sample["gaze_y_px"],
                    }
                )
    return review_rows, traces


def _average_ranks(values: Sequence[float]) -> list[float]:
    ordered = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    index = 0
    while index < len(ordered):
        end = index
        while end + 1 < len(ordered) and values[ordered[end + 1]] == values[ordered[index]]:
            end += 1
        rank = (index + end + 2) / 2.0
        for position in range(index, end + 1):
            ranks[ordered[position]] = rank
        index = end + 1
    return ranks


def _pearson(left: Sequence[float], right: Sequence[float]) -> float | None:
    if len(left) < 3 or len(left) != len(right):
        return None
    left_mean = statistics.mean(left)
    right_mean = statistics.mean(right)
    numerator = sum((a - left_mean) * (b - right_mean) for a, b in zip(left, right))
    left_scale = math.sqrt(sum((a - left_mean) ** 2 for a in left))
    right_scale = math.sqrt(sum((b - right_mean) ** 2 for b in right))
    if left_scale == 0.0 or right_scale == 0.0:
        return None
    return numerator / (left_scale * right_scale)


def _spearman(left: Sequence[float], right: Sequence[float]) -> float | None:
    return _pearson(_average_ranks(left), _average_ranks(right))


def _stability_row(
    method: str,
    metric: str,
    primary_rows: dict[Any, dict[str, Any]],
    sensitivity_rows: dict[Any, dict[str, Any]],
    project_role: str,
    selection_reason: str,
) -> dict[str, Any]:
    matched = sorted(set(primary_rows) & set(sensitivity_rows), key=str)
    left = [float(primary_rows[key][metric]) for key in matched]
    right = [float(sensitivity_rows[key][metric]) for key in matched]
    return {
        "method": method,
        "metric": metric,
        "primary_available_units": len(primary_rows),
        "sensitivity_available_units": len(sensitivity_rows),
        "matched_units": len(matched),
        "spearman_90_vs_60": _rounded(_spearman(left, right)),
        "median_absolute_change": _rounded(_median([abs(a - b) for a, b in zip(left, right)])),
        "project_role": project_role,
        "selection_reason": selection_reason,
    }


def method_evaluation_rows(
    rqa_rows: Sequence[dict[str, Any]],
    multimatch_rows: Sequence[dict[str, Any]],
    config: Week8Config,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    rqa_metrics = ("recurrence_rate_pct", "determinism_pct", "laminarity_pct", "corm_pct")
    for metric in rqa_metrics:
        primary = {
            (row["condition"], row["participant_id"], int(row["window_index"])): row
            for row in rqa_rows
            if row["eligible"] == "true"
            and float(row["radius_deg"]) == config.rqa_primary_radius_deg
            and float(row["velocity_threshold_deg_s"]) == config.frozen_velocity_threshold_deg_s
        }
        sensitivity = {
            (row["condition"], row["participant_id"], int(row["window_index"])): row
            for row in rqa_rows
            if row["eligible"] == "true"
            and float(row["radius_deg"]) == config.rqa_primary_radius_deg
            and float(row["velocity_threshold_deg_s"]) == config.sensitivity_velocity_threshold_deg_s
        }
        rows.append(
            _stability_row(
                "RQA",
                metric,
                primary,
                sensitivity,
                "selected_primary_scanpath_structure",
                "Human-eye validated and does not require participant or task-phase pairing",
            )
        )

    multimatch_metrics = (
        "vector_similarity",
        "direction_similarity",
        "length_similarity",
        "position_similarity",
        "duration_similarity",
    )
    for metric in multimatch_metrics:
        primary = {
            row["comparison_key"]: row
            for row in multimatch_rows
            if row["eligible"] == "true"
            and float(row["velocity_threshold_deg_s"]) == config.frozen_velocity_threshold_deg_s
        }
        sensitivity = {
            row["comparison_key"]: row
            for row in multimatch_rows
            if row["eligible"] == "true"
            and float(row["velocity_threshold_deg_s"]) == config.sensitivity_velocity_threshold_deg_s
        }
        rows.append(
            _stability_row(
                "MultiMatch",
                metric,
                primary,
                sensitivity,
                "exploratory_similarity_only",
                "Standard implementation works, but cross-condition meaning requires shared task phases and spatial reference",
            )
        )
    return rows


def compact_scanpath_summaries(
    rqa_rows: Sequence[dict[str, Any]],
    multimatch_rows: Sequence[dict[str, Any]],
    config: Week8Config,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    rqa_summary: list[dict[str, Any]] = []
    for threshold in config.thresholds:
        for condition in CONDITIONS:
            matching = [
                row
                for row in rqa_rows
                if row["eligible"] == "true"
                and float(row["velocity_threshold_deg_s"]) == threshold
                and float(row["radius_deg"]) == config.rqa_primary_radius_deg
                and row["condition"] == condition
            ]

            def median_field(name: str) -> float | str:
                return _rounded(_median([float(row[name]) for row in matching]))

            rqa_summary.append(
                {
                    "condition": condition,
                    "analysis_role": _role(threshold, config),
                    "velocity_threshold_deg_s": threshold,
                    "radius_deg": config.rqa_primary_radius_deg,
                    "window_count": len(matching),
                    "fixation_count_median": median_field("fixation_count"),
                    "recurrence_rate_median_pct": median_field("recurrence_rate_pct"),
                    "determinism_median_pct": median_field("determinism_pct"),
                    "laminarity_median_pct": median_field("laminarity_pct"),
                    "corm_median_pct": median_field("corm_pct"),
                    "determinism_above_shuffle_median_pct_points": median_field(
                        "determinism_above_shuffle_pct_points"
                    ),
                    "laminarity_above_shuffle_median_pct_points": median_field(
                        "laminarity_above_shuffle_pct_points"
                    ),
                    "interpretation_status": config.interpretation_status,
                }
            )

    multimatch_summary: list[dict[str, Any]] = []
    for threshold in config.thresholds:
        for scope in ("within_AR", "within_F2F", "cross_condition_unpaired"):
            matching = [
                row
                for row in multimatch_rows
                if row["eligible"] == "true"
                and float(row["velocity_threshold_deg_s"]) == threshold
                and row["comparison_scope"] == scope
            ]

            def median_field(name: str) -> float | str:
                return _rounded(_median([float(row[name]) for row in matching]))

            multimatch_summary.append(
                {
                    "comparison_scope": scope,
                    "analysis_role": _role(threshold, config),
                    "velocity_threshold_deg_s": threshold,
                    "comparison_count": len(matching),
                    "vector_similarity_median": median_field("vector_similarity"),
                    "direction_similarity_median": median_field("direction_similarity"),
                    "length_similarity_median": median_field("length_similarity"),
                    "position_similarity_median": median_field("position_similarity"),
                    "duration_similarity_median": median_field("duration_similarity"),
                    "participant_design": config.participant_design,
                    "interpretation_status": config.interpretation_status,
                }
            )
    return rqa_summary, multimatch_summary


def _serialisable_config(config: Week8Config) -> dict[str, Any]:
    values = asdict(config)
    for name in ("week7_event_path", "angular_input_root", "raw_data_root", "output_root"):
        values[name] = _portable_path(getattr(config, name))
    values["rqa_radii_deg"] = list(values["rqa_radii_deg"])
    return values


def run_week8_pipeline(config: Week8Config) -> dict[str, Any]:
    config.validate()
    events = _read_csv(config.week7_event_path)
    available_thresholds = sorted(
        {
            float(row["velocity_threshold_deg_s"])
            for row in events
            if _float_or_none(row.get("velocity_threshold_deg_s")) is not None
        }
    )
    if available_thresholds != sorted(config.thresholds):
        raise ValueError(f"Week 7 event thresholds do not match Week 8 decisions: {available_thresholds}")

    windows = build_fixation_windows(events, config)
    rqa_rows = compute_rqa_rows(windows, config)
    multimatch_rows = compute_multimatch_rows(windows, config)
    velocity_summary = high_velocity_summary(events, config)
    main_sequence_reassessment = main_sequence_quality_reassessment(events, config)
    review_rows, trace_rows = build_high_velocity_review(events, config)
    evaluation_rows = method_evaluation_rows(rqa_rows, multimatch_rows, config)
    rqa_summary, multimatch_summary = compact_scanpath_summaries(
        rqa_rows, multimatch_rows, config
    )

    config.output_root.mkdir(parents=True, exist_ok=True)
    _write_csv(config.output_root / "rqa_window_metrics.csv", rqa_rows, RQA_FIELDS)
    _write_csv(
        config.output_root / "multimatch_window_comparisons.csv", multimatch_rows, MULTIMATCH_FIELDS
    )
    _write_csv(
        config.output_root / "high_velocity_summary.csv",
        velocity_summary,
        HIGH_VELOCITY_SUMMARY_FIELDS,
    )
    _write_csv(
        config.output_root / "high_velocity_review_sample.csv", review_rows, REVIEW_FIELDS
    )
    _write_csv(config.output_root / "high_velocity_review_traces.csv", trace_rows, TRACE_FIELDS)
    _write_csv(config.output_root / "method_evaluation.csv", evaluation_rows, EVALUATION_FIELDS)
    _write_csv(config.output_root / "rqa_summary.csv", rqa_summary, RQA_SUMMARY_FIELDS)
    _write_csv(
        config.output_root / "multimatch_summary.csv",
        multimatch_summary,
        MULTIMATCH_SUMMARY_FIELDS,
    )
    _write_csv(
        config.output_root / "main_sequence_quality_reassessment.csv",
        main_sequence_reassessment,
        MAIN_SEQUENCE_REASSESSMENT_FIELDS,
    )

    rqa_primary = [
        row
        for row in rqa_rows
        if row["radius_role"] == "primary"
        and row["analysis_role"] == "frozen_primary"
        and row["eligible"] == "true"
    ]
    multimatch_primary = [
        row
        for row in multimatch_rows
        if row["analysis_role"] == "frozen_primary" and row["eligible"] == "true"
    ]
    rqa_stability = [
        float(row["spearman_90_vs_60"])
        for row in evaluation_rows
        if row["method"] == "RQA" and row["spearman_90_vs_60"] != ""
    ]
    multimatch_stability = [
        float(row["spearman_90_vs_60"])
        for row in evaluation_rows
        if row["method"] == "MultiMatch" and row["spearman_90_vs_60"] != ""
    ]
    method_selection = {
        "selected_primary_method": "RQA",
        "secondary_exploratory_method": "MultiMatch",
        "selection_basis": [
            "RQA has a direct human eye-movement validation paper.",
            "RQA characterises each independent participant window without inventing participant pairs.",
            "MultiMatch was implemented with the standard package, but its cross-condition interpretation requires matched task phases and a shared spatial frame.",
            "Threshold stability and eligible-unit counts are reported rather than using apparent condition separation as a selection criterion.",
        ],
        "rqa_primary_eligible_windows": len(rqa_primary),
        "rqa_primary_possible_windows": len(CONDITIONS) * len(PARTICIPANTS) * config.window_count,
        "rqa_median_metric_spearman_90_vs_60": _rounded(_median(rqa_stability)),
        "multimatch_primary_eligible_comparisons": len(multimatch_primary),
        "multimatch_primary_possible_comparisons": len(_comparison_pairs()) * config.window_count,
        "multimatch_median_metric_spearman_90_vs_60": _rounded(
            _median(multimatch_stability)
        ),
        "inference_status": config.interpretation_status,
    }
    with (config.output_root / "method_selection.json").open("w", encoding="utf-8") as handle:
        json.dump(method_selection, handle, indent=2, ensure_ascii=True)
        handle.write("\n")

    supervisor_decisions = {
        "detector": {
            "primary": "raw I-VT 90 deg/s",
            "status": "frozen with supervisor approval",
            "sensitivity": "raw I-VT 60 deg/s",
        },
        "high_velocity_review": {
            "previous_limit_deg_s": 1000.0,
            "week8_review_threshold_deg_s": config.physiological_review_threshold_deg_s,
            "decision": "Treat events above the human saturation range as signal-quality flags, not normal human saccades.",
            "automatic_exclusion": False,
        },
        "participant_design": {
            "paired": False,
            "decision": "AR and F2F P2-P5 labels do not identify the same people.",
            "analysis_unit": config.window_design,
            "paired_tests_allowed": False,
        },
        "scanpath_methods": {
            "implemented": ["RQA", "MultiMatch"],
            "selected_primary": "RQA",
            "secondary": "MultiMatch exploratory until task and spatial alignment are available",
        },
    }
    with (config.output_root / "supervisor_decisions.json").open("w", encoding="utf-8") as handle:
        json.dump(supervisor_decisions, handle, indent=2, ensure_ascii=True)
        handle.write("\n")

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_stage": "week8_scanpath_method_evaluation",
        "config": _serialisable_config(config),
        "input_event_count": len(events),
        "rqa_row_count": len(rqa_rows),
        "multimatch_row_count": len(multimatch_rows),
        "high_velocity_summary_row_count": len(velocity_summary),
        "high_velocity_review_event_count": len(review_rows),
        "high_velocity_trace_row_count": len(trace_rows),
        "method_evaluation_row_count": len(evaluation_rows),
        "rqa_summary_row_count": len(rqa_summary),
        "multimatch_summary_row_count": len(multimatch_summary),
        "main_sequence_reassessment_row_count": len(main_sequence_reassessment),
        "generated_files": [
            "rqa_window_metrics.csv",
            "multimatch_window_comparisons.csv",
            "high_velocity_summary.csv",
            "high_velocity_review_sample.csv",
            "high_velocity_review_traces.csv",
            "method_evaluation.csv",
            "rqa_summary.csv",
            "multimatch_summary.csv",
            "main_sequence_quality_reassessment.csv",
            "method_selection.json",
            "supervisor_decisions.json",
        ],
        "method_decisions": supervisor_decisions,
        "important_limits": [
            "Ordinal windows are not task phases and are not paired observations.",
            "F2F angles remain specification-based and AR axes remain provisional.",
            "The 50 Hz common rate under-resolves short-event peak velocity.",
            "High-velocity flags require scene-video confirmation before event exclusion.",
            "No AR-versus-F2F condition-effect inference is performed in Week 8.",
        ],
    }
    with (config.output_root / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run Week 8 scanpath method evaluation")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "week8_config.json",
        help="Path to Week 8 JSON configuration",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = Week8Config.from_json(args.config)
    manifest = run_week8_pipeline(config)
    print(
        f"Week 8 complete: {manifest['rqa_row_count']} RQA rows, "
        f"{manifest['multimatch_row_count']} MultiMatch rows, and "
        f"{manifest['high_velocity_review_event_count']} review events."
    )
    print(f"Outputs: {config.output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
