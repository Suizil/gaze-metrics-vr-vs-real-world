"""Week 9 participant-level descriptive comparison and metric selection.

The two conditions contain independent groups. Participant summaries are the
analysis units; windows and events only improve each participant estimate and
are never counted as additional independent observations.
"""

from __future__ import annotations

import argparse
import csv
import itertools
import json
import math
import statistics
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Sequence


PROJECT_ROOT = Path(__file__).resolve().parents[1]
CONDITIONS = ("AR", "F2F")
PARTICIPANTS = ("P2", "P3", "P4", "P5")
RQA_METRICS = (
    "recurrence_rate_pct",
    "determinism_pct",
    "laminarity_pct",
    "corm_pct",
)


METRIC_DEFINITIONS = (
    {
        "metric_id": "fixation_duration_median_ms",
        "label": "Median fixation duration",
        "family": "fixation",
        "unit": "ms",
        "source": "week7_recording_summary",
        "source_field": "fixation_duration_median_ms",
        "selection_role": "core_primary_candidate",
        "interpretability": "high",
        "reason": "Direct distribution summary with established eye-tracking interpretation.",
    },
    {
        "metric_id": "fixation_dispersion_median_deg",
        "label": "Median fixation RMS dispersion",
        "family": "fixation",
        "unit": "deg",
        "source": "week7_recording_summary",
        "source_field": "fixation_dispersion_rms_median_deg",
        "selection_role": "supporting_metric",
        "interpretability": "medium",
        "reason": "Region-free spatial compactness, but sensitive to coordinate and hardware precision.",
    },
    {
        "metric_id": "saccade_amplitude_median_deg",
        "label": "Median saccade amplitude",
        "family": "saccade",
        "unit": "deg",
        "source": "week7_recording_summary",
        "source_field": "saccade_amplitude_median_deg",
        "selection_role": "core_primary_candidate",
        "interpretability": "high",
        "reason": "Direct angular movement-size summary and a main-sequence component.",
    },
    {
        "metric_id": "saccade_rate_per_valid_min",
        "label": "Saccade rate per valid minute",
        "family": "saccade",
        "unit": "count/min valid data",
        "source": "week7_recording_summary",
        "source_field": "saccades_per_valid_min",
        "selection_role": "quality_sensitive_descriptive",
        "interpretability": "high",
        "reason": "Easy to explain, but fragmentation can inflate event counts.",
    },
    {
        "metric_id": "saccade_direction_entropy_normalized",
        "label": "Normalized saccade direction entropy",
        "family": "saccade",
        "unit": "0-1",
        "source": "week7_recording_summary",
        "source_field": "saccade_direction_entropy_normalized",
        "selection_role": "exploratory_metric",
        "interpretability": "medium",
        "reason": "AOI-free directional diversity with sensitivity to event segmentation.",
    },
    {
        "metric_id": "restricted_peak_velocity_median_deg_s",
        "label": "Median saccade peak velocity at or below 700 deg/s",
        "family": "saccade",
        "unit": "deg/s",
        "source": "week8_main_sequence",
        "source_field": "peak_velocity_median_deg_s",
        "selection_role": "quality_restricted_supporting",
        "interpretability": "high",
        "reason": "Uses the physiological quality restriction agreed after high-velocity review.",
    },
    {
        "metric_id": "main_sequence_log10_slope_restricted",
        "label": "Restricted main-sequence log-log slope",
        "family": "main_sequence",
        "unit": "log10 slope",
        "source": "week8_main_sequence",
        "source_field": "peak_vs_amplitude_log10_slope",
        "selection_role": "quality_restricted_supporting",
        "interpretability": "medium",
        "reason": "Captures amplitude-velocity scaling after excluding physiologically implausible peaks.",
    },
    {
        "metric_id": "rqa_recurrence_median_pct",
        "label": "Median RQA recurrence rate",
        "family": "scanpath",
        "unit": "%",
        "source": "week8_rqa",
        "source_field": "recurrence_rate_pct",
        "selection_role": "primary_rqa_metric_supervisor_approved",
        "interpretability": "high",
        "reason": "Most detector-stable RQA metric and the clearest measure of spatial return.",
    },
)

QUALITY_DEFINITIONS = (
    ("quality_valid_ratio", "Angular valid-data ratio"),
    ("quality_fragmentation_segments_per_valid_min", "Valid-segment count per valid minute"),
    ("quality_high_velocity_above_700_ratio", "Saccades above 700 deg/s ratio"),
)

PARTICIPANT_VALUE_FIELDS = [
    "participant_id",
    "condition",
    "participant_unit_key",
    "analysis_role",
    "velocity_threshold_deg_s",
    "metric_id",
    "metric_label",
    "metric_family",
    "selection_role",
    "unit",
    "value",
    "source",
    "participant_design",
    "inference_status",
]

PARTICIPANT_SUMMARY_FIELDS = [
    "participant_id",
    "condition",
    "participant_unit_key",
    "statistical_unit",
    *[definition["metric_id"] for definition in METRIC_DEFINITIONS],
    "quality_valid_ratio",
    "quality_fragmentation_segments_per_valid_min",
    "quality_high_velocity_above_700_ratio",
    "quality_median_segment_duration_ms",
    "quality_main_sequence_spearman_rho",
    "participant_design",
    "inference_status",
]

GROUP_COMPARISON_FIELDS = [
    "metric_id",
    "metric_label",
    "metric_family",
    "selection_role",
    "unit",
    "ar_n",
    "f2f_n",
    "ar_median",
    "ar_q1",
    "ar_q3",
    "ar_min",
    "ar_max",
    "f2f_median",
    "f2f_q1",
    "f2f_q3",
    "f2f_min",
    "f2f_max",
    "median_difference_f2f_minus_ar",
    "hodges_lehmann_shift_f2f_minus_ar",
    "cliffs_delta_f2f_vs_ar",
    "balanced_leave_one_per_group_sign_agreement",
    "observed_direction",
    "participant_design",
    "inference_status",
]

STABILITY_FIELDS = [
    "metric_id",
    "metric_label",
    "matched_participant_units",
    "spearman_90_vs_60",
    "median_absolute_change",
    "minimum_required_spearman",
    "stability_gate",
    "interpretation",
]

RADIUS_STABILITY_FIELDS = [
    "rqa_metric",
    "radius_a_deg",
    "radius_b_deg",
    "matched_participant_units",
    "spearman",
    "median_absolute_change_pct_points",
    "minimum_required_spearman",
    "stability_gate",
]

QUALITY_ASSOCIATION_FIELDS = [
    "metric_id",
    "quality_metric",
    "quality_label",
    "participant_units",
    "pooled_spearman",
    "condition_centered_spearman",
    "ar_spearman",
    "f2f_spearman",
    "review_threshold_abs_spearman",
    "review_flag",
    "interpretation",
]

RQA_SELECTION_FIELDS = [
    "rqa_metric",
    "participant_completeness",
    "detector_spearman_90_vs_60",
    "minimum_radius_pair_spearman",
    "interpretability",
    "technical_gates_pass",
    "project_role",
    "selection_reason",
    "supervisor_status",
]

METRIC_SELECTION_FIELDS = [
    "metric_id",
    "metric_label",
    "metric_family",
    "selection_role",
    "participant_completeness",
    "detector_spearman_90_vs_60",
    "detector_stability_gate",
    "max_abs_condition_centered_quality_spearman",
    "quality_review_flag",
    "task_phase_alignment_required",
    "interpretability",
    "selection_reason",
    "inference_status",
]

SUCCESS_FIELDS = [
    "criterion_id",
    "criterion",
    "required",
    "observed",
    "status",
    "rationale",
]


@dataclass(frozen=True)
class Week9Config:
    week7_recording_summary_path: Path
    week8_rqa_window_path: Path
    week8_method_evaluation_path: Path
    week8_high_velocity_path: Path
    week8_main_sequence_path: Path
    week5_quality_path: Path
    output_root: Path
    compact_output_root: Path
    frozen_velocity_threshold_deg_s: float = 90.0
    sensitivity_velocity_threshold_deg_s: float = 60.0
    rqa_primary_metric: str = "recurrence_rate_pct"
    rqa_primary_radius_deg: float = 2.0
    rqa_sensitivity_radii_deg: tuple[float, ...] = (1.0, 3.0)
    minimum_participant_completeness: float = 1.0
    minimum_detector_stability_spearman: float = 0.8
    minimum_radius_stability_spearman: float = 0.8
    quality_review_abs_spearman: float = 0.6
    expected_participants_per_condition: int = 4
    participant_design: str = "independent_groups_not_paired_by_participant_id"
    statistical_unit: str = "condition_by_participant_recording"
    inference_status: str = "preliminary_descriptive_unpaired_no_population_inference"
    supervisor_decision_status: str = "approved"

    @classmethod
    def from_json(cls, path: Path) -> "Week9Config":
        path = path.resolve()
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = path.parent

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            week7_recording_summary_path=resolve(raw["week7_recording_summary_path"]),
            week8_rqa_window_path=resolve(raw["week8_rqa_window_path"]),
            week8_method_evaluation_path=resolve(raw["week8_method_evaluation_path"]),
            week8_high_velocity_path=resolve(raw["week8_high_velocity_path"]),
            week8_main_sequence_path=resolve(raw["week8_main_sequence_path"]),
            week5_quality_path=resolve(raw["week5_quality_path"]),
            output_root=resolve(raw["output_root"]),
            compact_output_root=resolve(raw["compact_output_root"]),
            frozen_velocity_threshold_deg_s=float(raw["frozen_velocity_threshold_deg_s"]),
            sensitivity_velocity_threshold_deg_s=float(raw["sensitivity_velocity_threshold_deg_s"]),
            rqa_primary_metric=str(raw["rqa_primary_metric"]),
            rqa_primary_radius_deg=float(raw["rqa_primary_radius_deg"]),
            rqa_sensitivity_radii_deg=tuple(float(value) for value in raw["rqa_sensitivity_radii_deg"]),
            minimum_participant_completeness=float(raw["minimum_participant_completeness"]),
            minimum_detector_stability_spearman=float(raw["minimum_detector_stability_spearman"]),
            minimum_radius_stability_spearman=float(raw["minimum_radius_stability_spearman"]),
            quality_review_abs_spearman=float(raw["quality_review_abs_spearman"]),
            expected_participants_per_condition=int(raw["expected_participants_per_condition"]),
            participant_design=str(raw["participant_design"]),
            statistical_unit=str(raw["statistical_unit"]),
            inference_status=str(raw["inference_status"]),
            supervisor_decision_status=str(raw["supervisor_decision_status"]),
        )

    @property
    def thresholds(self) -> tuple[float, float]:
        return (self.frozen_velocity_threshold_deg_s, self.sensitivity_velocity_threshold_deg_s)

    @property
    def rqa_radii(self) -> tuple[float, ...]:
        return tuple(sorted({self.rqa_primary_radius_deg, *self.rqa_sensitivity_radii_deg}))

    def validate(self) -> None:
        inputs = (
            self.week7_recording_summary_path,
            self.week8_rqa_window_path,
            self.week8_method_evaluation_path,
            self.week8_high_velocity_path,
            self.week8_main_sequence_path,
            self.week5_quality_path,
        )
        for path in inputs:
            if not path.is_file():
                raise FileNotFoundError(f"Required Week 9 input is missing: {path}")
        if self.frozen_velocity_threshold_deg_s != 90.0:
            raise ValueError("The frozen detector must remain raw I-VT 90 deg/s")
        if self.sensitivity_velocity_threshold_deg_s != 60.0:
            raise ValueError("The detector sensitivity setting must remain raw I-VT 60 deg/s")
        if self.rqa_primary_metric != "recurrence_rate_pct":
            raise ValueError("Supervisor-approved primary RQA metric must be recurrence_rate_pct")
        if self.rqa_primary_radius_deg != 2.0 or set(self.rqa_sensitivity_radii_deg) != {1.0, 3.0}:
            raise ValueError("Supervisor-approved RQA radius design is 2 deg primary with 1/3 deg sensitivity")
        for value in (
            self.minimum_participant_completeness,
            self.minimum_detector_stability_spearman,
            self.minimum_radius_stability_spearman,
            self.quality_review_abs_spearman,
        ):
            if not 0.0 <= value <= 1.0:
                raise ValueError("Completeness, stability and review thresholds must be in [0, 1]")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _write_csv(path: Path, rows: Iterable[dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _portable_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT).as_posix()
    except ValueError:
        return path.name


def _rounded(value: float | None, digits: int = 6) -> float | str:
    return "" if value is None or not math.isfinite(value) else round(value, digits)


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


def _percentile(values: Sequence[float], proportion: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * proportion
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _average_ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    position = 0
    while position < len(order):
        end = position + 1
        while end < len(order) and values[order[end]] == values[order[position]]:
            end += 1
        average = (position + 1 + end) / 2.0
        for ranked_index in order[position:end]:
            ranks[ranked_index] = average
        position = end
    return ranks


def _pearson(left: Sequence[float], right: Sequence[float]) -> float | None:
    if len(left) != len(right) or len(left) < 2:
        return None
    left_mean = statistics.mean(left)
    right_mean = statistics.mean(right)
    numerator = sum((a - left_mean) * (b - right_mean) for a, b in zip(left, right))
    left_scale = math.sqrt(sum((a - left_mean) ** 2 for a in left))
    right_scale = math.sqrt(sum((b - right_mean) ** 2 for b in right))
    if left_scale == 0.0 or right_scale == 0.0:
        return None
    return numerator / (left_scale * right_scale)


def spearman(left: Sequence[float], right: Sequence[float]) -> float | None:
    return _pearson(_average_ranks(left), _average_ranks(right))


def cliffs_delta(reference: Sequence[float], comparison: Sequence[float]) -> float | None:
    """Return Cliff's delta for comparison (F2F) relative to reference (AR)."""
    if not reference or not comparison:
        return None
    greater = sum(b > a for a in reference for b in comparison)
    lower = sum(b < a for a in reference for b in comparison)
    return (greater - lower) / (len(reference) * len(comparison))


def hodges_lehmann_shift(reference: Sequence[float], comparison: Sequence[float]) -> float | None:
    differences = [b - a for a in reference for b in comparison]
    return _median(differences)


def balanced_leave_one_sign_agreement(reference: Sequence[float], comparison: Sequence[float]) -> float | None:
    full = hodges_lehmann_shift(reference, comparison)
    if full is None or full == 0.0 or len(reference) < 2 or len(comparison) < 2:
        return None
    full_sign = 1 if full > 0 else -1
    shifts = [
        hodges_lehmann_shift(
            [value for index, value in enumerate(reference) if index != omit_reference],
            [value for index, value in enumerate(comparison) if index != omit_comparison],
        )
        for omit_reference in range(len(reference))
        for omit_comparison in range(len(comparison))
    ]
    return sum((1 if shift and shift > 0 else -1 if shift and shift < 0 else 0) == full_sign for shift in shifts) / len(shifts)


def _unit_key(condition: str, participant: str) -> tuple[str, str]:
    return condition, participant


def _analysis_role(threshold: float, config: Week9Config) -> str:
    return "frozen_primary" if math.isclose(threshold, config.frozen_velocity_threshold_deg_s) else "sensitivity"


def _metric_lookup(
    recording_rows: Sequence[dict[str, str]],
    main_sequence_rows: Sequence[dict[str, str]],
    rqa_rows: Sequence[dict[str, str]],
    config: Week9Config,
) -> dict[tuple[float, str, str, str], float]:
    lookup: dict[tuple[float, str, str, str], float] = {}
    definitions = {definition["metric_id"]: definition for definition in METRIC_DEFINITIONS}
    for row in recording_rows:
        threshold = float(row["velocity_threshold_deg_s"])
        if threshold not in config.thresholds:
            continue
        for definition in METRIC_DEFINITIONS:
            if definition["source"] != "week7_recording_summary":
                continue
            lookup[(threshold, row["condition"], row["participant_id"], definition["metric_id"])] = float(
                row[definition["source_field"]]
            )

    for row in main_sequence_rows:
        threshold = float(row["velocity_threshold_deg_s"])
        if threshold not in config.thresholds or row["fit_scope"] != "physiological_quality_restricted":
            continue
        for definition in METRIC_DEFINITIONS:
            if definition["source"] != "week8_main_sequence":
                continue
            lookup[(threshold, row["condition"], row["participant_id"], definition["metric_id"])] = float(
                row[definition["source_field"]]
            )

    grouped: dict[tuple[float, str, str], list[float]] = {}
    for row in rqa_rows:
        threshold = float(row["velocity_threshold_deg_s"])
        if (
            threshold not in config.thresholds
            or row["eligible"].lower() != "true"
            or not math.isclose(float(row["radius_deg"]), config.rqa_primary_radius_deg)
        ):
            continue
        key = (threshold, row["condition"], row["participant_id"])
        grouped.setdefault(key, []).append(float(row[config.rqa_primary_metric]))
    rqa_definition = definitions["rqa_recurrence_median_pct"]
    for (threshold, condition, participant), values in grouped.items():
        lookup[(threshold, condition, participant, rqa_definition["metric_id"])] = statistics.median(values)
    return lookup


def build_participant_values(
    lookup: dict[tuple[float, str, str, str], float], config: Week9Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for threshold in config.thresholds:
        for condition in CONDITIONS:
            for participant in PARTICIPANTS:
                for definition in METRIC_DEFINITIONS:
                    key = (threshold, condition, participant, definition["metric_id"])
                    if key not in lookup:
                        continue
                    rows.append(
                        {
                            "participant_id": participant,
                            "condition": condition,
                            "participant_unit_key": f"{condition}_{participant}",
                            "analysis_role": _analysis_role(threshold, config),
                            "velocity_threshold_deg_s": threshold,
                            "metric_id": definition["metric_id"],
                            "metric_label": definition["label"],
                            "metric_family": definition["family"],
                            "selection_role": definition["selection_role"],
                            "unit": definition["unit"],
                            "value": _rounded(lookup[key]),
                            "source": definition["source"],
                            "participant_design": config.participant_design,
                            "inference_status": config.inference_status,
                        }
                    )
    return rows


def build_participant_summary(
    participant_values: Sequence[dict[str, Any]],
    recording_rows: Sequence[dict[str, str]],
    quality_rows: Sequence[dict[str, str]],
    velocity_rows: Sequence[dict[str, str]],
    main_sequence_rows: Sequence[dict[str, str]],
    config: Week9Config,
) -> list[dict[str, Any]]:
    value_map = {
        (row["condition"], row["participant_id"], row["metric_id"]): float(row["value"])
        for row in participant_values
        if row["analysis_role"] == "frozen_primary"
    }
    primary_recording = {
        _unit_key(row["condition"], row["participant_id"]): row
        for row in recording_rows
        if math.isclose(float(row["velocity_threshold_deg_s"]), config.frozen_velocity_threshold_deg_s)
    }
    quality_map = {_unit_key(row["condition"], row["participant_id"]): row for row in quality_rows}
    velocity_map = {_unit_key(row["condition"], row["participant_id"]): row for row in velocity_rows}
    main_sequence_map = {
        _unit_key(row["condition"], row["participant_id"]): row
        for row in main_sequence_rows
        if row["fit_scope"] == "physiological_quality_restricted"
        and math.isclose(float(row["velocity_threshold_deg_s"]), config.frozen_velocity_threshold_deg_s)
    }
    summaries: list[dict[str, Any]] = []
    for condition in CONDITIONS:
        for participant in PARTICIPANTS:
            unit = _unit_key(condition, participant)
            recording = primary_recording[unit]
            quality = quality_map[unit]
            velocity = velocity_map[unit]
            main_sequence = main_sequence_map[unit]
            valid_duration_s = float(recording["valid_interval_duration_s"])
            row: dict[str, Any] = {
                "participant_id": participant,
                "condition": condition,
                "participant_unit_key": f"{condition}_{participant}",
                "statistical_unit": config.statistical_unit,
                "quality_valid_ratio": _rounded(float(quality["angular_valid_ratio"])),
                "quality_fragmentation_segments_per_valid_min": _rounded(
                    float(quality["segment_count"]) / valid_duration_s * 60.0
                ),
                "quality_high_velocity_above_700_ratio": _rounded(
                    float(velocity["above_700_deg_s_ratio"])
                ),
                "quality_median_segment_duration_ms": _rounded(
                    float(quality["median_segment_duration_ms"])
                ),
                "quality_main_sequence_spearman_rho": _rounded(
                    float(main_sequence["peak_vs_amplitude_spearman_rho"])
                ),
                "participant_design": config.participant_design,
                "inference_status": config.inference_status,
            }
            for definition in METRIC_DEFINITIONS:
                row[definition["metric_id"]] = _rounded(
                    value_map[(condition, participant, definition["metric_id"])]
                )
            summaries.append(row)
    return summaries


def build_group_comparisons(
    participant_summary: Sequence[dict[str, Any]], config: Week9Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for definition in METRIC_DEFINITIONS:
        metric_id = definition["metric_id"]
        ar = [float(row[metric_id]) for row in participant_summary if row["condition"] == "AR"]
        f2f = [float(row[metric_id]) for row in participant_summary if row["condition"] == "F2F"]
        ar_median = statistics.median(ar)
        f2f_median = statistics.median(f2f)
        shift = hodges_lehmann_shift(ar, f2f)
        direction = "F2F_higher" if shift and shift > 0 else "F2F_lower" if shift and shift < 0 else "no_direction"
        rows.append(
            {
                "metric_id": metric_id,
                "metric_label": definition["label"],
                "metric_family": definition["family"],
                "selection_role": definition["selection_role"],
                "unit": definition["unit"],
                "ar_n": len(ar),
                "f2f_n": len(f2f),
                "ar_median": _rounded(ar_median),
                "ar_q1": _rounded(_percentile(ar, 0.25)),
                "ar_q3": _rounded(_percentile(ar, 0.75)),
                "ar_min": _rounded(min(ar)),
                "ar_max": _rounded(max(ar)),
                "f2f_median": _rounded(f2f_median),
                "f2f_q1": _rounded(_percentile(f2f, 0.25)),
                "f2f_q3": _rounded(_percentile(f2f, 0.75)),
                "f2f_min": _rounded(min(f2f)),
                "f2f_max": _rounded(max(f2f)),
                "median_difference_f2f_minus_ar": _rounded(f2f_median - ar_median),
                "hodges_lehmann_shift_f2f_minus_ar": _rounded(shift),
                "cliffs_delta_f2f_vs_ar": _rounded(cliffs_delta(ar, f2f)),
                "balanced_leave_one_per_group_sign_agreement": _rounded(
                    balanced_leave_one_sign_agreement(ar, f2f)
                ),
                "observed_direction": direction,
                "participant_design": config.participant_design,
                "inference_status": config.inference_status,
            }
        )
    return rows


def build_threshold_stability(
    participant_values: Sequence[dict[str, Any]], config: Week9Config
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for definition in METRIC_DEFINITIONS:
        metric_id = definition["metric_id"]
        primary = {
            row["participant_unit_key"]: float(row["value"])
            for row in participant_values
            if row["metric_id"] == metric_id and row["analysis_role"] == "frozen_primary"
        }
        sensitivity = {
            row["participant_unit_key"]: float(row["value"])
            for row in participant_values
            if row["metric_id"] == metric_id and row["analysis_role"] == "sensitivity"
        }
        matched = sorted(set(primary) & set(sensitivity))
        correlation = spearman([primary[key] for key in matched], [sensitivity[key] for key in matched])
        gate = correlation is not None and correlation >= config.minimum_detector_stability_spearman
        rows.append(
            {
                "metric_id": metric_id,
                "metric_label": definition["label"],
                "matched_participant_units": len(matched),
                "spearman_90_vs_60": _rounded(correlation),
                "median_absolute_change": _rounded(
                    _median([abs(primary[key] - sensitivity[key]) for key in matched])
                ),
                "minimum_required_spearman": config.minimum_detector_stability_spearman,
                "stability_gate": "pass" if gate else "review",
                "interpretation": "Project screening criterion, not a universal validity threshold.",
            }
        )
    return rows


def _rqa_participant_medians(
    rqa_rows: Sequence[dict[str, str]], config: Week9Config
) -> dict[tuple[str, str, str, float], float]:
    grouped: dict[tuple[str, str, str, float], list[float]] = {}
    for row in rqa_rows:
        if (
            row["eligible"].lower() != "true"
            or not math.isclose(float(row["velocity_threshold_deg_s"]), config.frozen_velocity_threshold_deg_s)
        ):
            continue
        radius = float(row["radius_deg"])
        for metric in RQA_METRICS:
            grouped.setdefault((metric, row["condition"], row["participant_id"], radius), []).append(
                float(row[metric])
            )
    return {key: statistics.median(values) for key, values in grouped.items()}


def build_radius_stability(
    rqa_rows: Sequence[dict[str, str]], config: Week9Config
) -> list[dict[str, Any]]:
    medians = _rqa_participant_medians(rqa_rows, config)
    units = [(condition, participant) for condition in CONDITIONS for participant in PARTICIPANTS]
    rows: list[dict[str, Any]] = []
    for metric in RQA_METRICS:
        for radius_a, radius_b in itertools.combinations(config.rqa_radii, 2):
            left = [medians[(metric, condition, participant, radius_a)] for condition, participant in units]
            right = [medians[(metric, condition, participant, radius_b)] for condition, participant in units]
            correlation = spearman(left, right)
            rows.append(
                {
                    "rqa_metric": metric,
                    "radius_a_deg": radius_a,
                    "radius_b_deg": radius_b,
                    "matched_participant_units": len(units),
                    "spearman": _rounded(correlation),
                    "median_absolute_change_pct_points": _rounded(
                        _median([abs(a - b) for a, b in zip(left, right)])
                    ),
                    "minimum_required_spearman": config.minimum_radius_stability_spearman,
                    "stability_gate": (
                        "pass"
                        if correlation is not None and correlation >= config.minimum_radius_stability_spearman
                        else "review"
                    ),
                }
            )
    return rows


def _condition_center(values: Sequence[float], conditions: Sequence[str]) -> list[float]:
    medians = {
        condition: statistics.median([value for value, item_condition in zip(values, conditions) if item_condition == condition])
        for condition in set(conditions)
    }
    return [value - medians[condition] for value, condition in zip(values, conditions)]


def build_quality_associations(
    participant_summary: Sequence[dict[str, Any]], config: Week9Config
) -> list[dict[str, Any]]:
    conditions = [str(row["condition"]) for row in participant_summary]
    rows: list[dict[str, Any]] = []
    for definition in METRIC_DEFINITIONS:
        outcome = [float(row[definition["metric_id"]]) for row in participant_summary]
        for quality_metric, quality_label in QUALITY_DEFINITIONS:
            quality = [float(row[quality_metric]) for row in participant_summary]
            centered = spearman(_condition_center(outcome, conditions), _condition_center(quality, conditions))
            pooled = spearman(outcome, quality)
            ar_outcome = [value for value, condition in zip(outcome, conditions) if condition == "AR"]
            ar_quality = [value for value, condition in zip(quality, conditions) if condition == "AR"]
            f2f_outcome = [value for value, condition in zip(outcome, conditions) if condition == "F2F"]
            f2f_quality = [value for value, condition in zip(quality, conditions) if condition == "F2F"]
            review = centered is not None and abs(centered) >= config.quality_review_abs_spearman
            rows.append(
                {
                    "metric_id": definition["metric_id"],
                    "quality_metric": quality_metric,
                    "quality_label": quality_label,
                    "participant_units": len(participant_summary),
                    "pooled_spearman": _rounded(pooled),
                    "condition_centered_spearman": _rounded(centered),
                    "ar_spearman": _rounded(spearman(ar_outcome, ar_quality)),
                    "f2f_spearman": _rounded(spearman(f2f_outcome, f2f_quality)),
                    "review_threshold_abs_spearman": config.quality_review_abs_spearman,
                    "review_flag": "potential_quality_sensitivity" if review else "no_large_association_observed",
                    "interpretation": "Diagnostic only; n=8 is insufficient for a stable adjusted model.",
                }
            )
    return rows


def build_rqa_selection(
    participant_summary: Sequence[dict[str, Any]],
    method_rows: Sequence[dict[str, str]],
    radius_rows: Sequence[dict[str, Any]],
    config: Week9Config,
) -> list[dict[str, Any]]:
    detector = {
        row["metric"]: float(row["spearman_90_vs_60"])
        for row in method_rows
        if row["method"] == "RQA"
    }
    interpretation = {
        "recurrence_rate_pct": "high",
        "determinism_pct": "medium",
        "laminarity_pct": "medium",
        "corm_pct": "lower",
    }
    rows: list[dict[str, Any]] = []
    for metric in RQA_METRICS:
        radius_values = [float(row["spearman"]) for row in radius_rows if row["rqa_metric"] == metric]
        completeness = 1.0 if len(participant_summary) == len(CONDITIONS) * len(PARTICIPANTS) else 0.0
        gates = (
            completeness >= config.minimum_participant_completeness
            and detector[metric] >= config.minimum_detector_stability_spearman
            and min(radius_values) >= config.minimum_radius_stability_spearman
        )
        selected = metric == config.rqa_primary_metric
        rows.append(
            {
                "rqa_metric": metric,
                "participant_completeness": _rounded(completeness),
                "detector_spearman_90_vs_60": _rounded(detector[metric]),
                "minimum_radius_pair_spearman": _rounded(min(radius_values)),
                "interpretability": interpretation[metric],
                "technical_gates_pass": str(gates).lower(),
                "project_role": "primary_supervisor_approved" if selected else "supporting_rqa_metric",
                "selection_reason": (
                    "Highest detector stability and clearest spatial-return interpretation; approved by supervisor."
                    if selected
                    else "Retained to describe temporal recurrence structure, but not used as the headline RQA outcome."
                ),
                "supervisor_status": config.supervisor_decision_status if selected else "retained_supporting",
            }
        )
    return rows


def build_metric_selection(
    participant_summary: Sequence[dict[str, Any]],
    threshold_rows: Sequence[dict[str, Any]],
    quality_rows: Sequence[dict[str, Any]],
    config: Week9Config,
) -> list[dict[str, Any]]:
    threshold_map = {row["metric_id"]: row for row in threshold_rows}
    rows: list[dict[str, Any]] = []
    expected = len(CONDITIONS) * len(PARTICIPANTS)
    for definition in METRIC_DEFINITIONS:
        metric_id = definition["metric_id"]
        available = sum(row[metric_id] != "" for row in participant_summary)
        completeness = available / expected
        detector_value = float(threshold_map[metric_id]["spearman_90_vs_60"])
        quality_values = [
            abs(float(row["condition_centered_spearman"]))
            for row in quality_rows
            if row["metric_id"] == metric_id and row["condition_centered_spearman"] != ""
        ]
        quality_max = max(quality_values) if quality_values else None
        rows.append(
            {
                "metric_id": metric_id,
                "metric_label": definition["label"],
                "metric_family": definition["family"],
                "selection_role": definition["selection_role"],
                "participant_completeness": _rounded(completeness),
                "detector_spearman_90_vs_60": _rounded(detector_value),
                "detector_stability_gate": (
                    "pass" if detector_value >= config.minimum_detector_stability_spearman else "review"
                ),
                "max_abs_condition_centered_quality_spearman": _rounded(quality_max),
                "quality_review_flag": (
                    "review" if quality_max is not None and quality_max >= config.quality_review_abs_spearman else "none"
                ),
                "task_phase_alignment_required": "false",
                "interpretability": definition["interpretability"],
                "selection_reason": definition["reason"],
                "inference_status": config.inference_status,
            }
        )
    return rows


def build_success_criteria(
    participant_summary: Sequence[dict[str, Any]],
    group_rows: Sequence[dict[str, Any]],
    rqa_selection: Sequence[dict[str, Any]],
    quality_rows: Sequence[dict[str, Any]],
    config: Week9Config,
) -> list[dict[str, Any]]:
    condition_counts = {
        condition: sum(row["condition"] == condition for row in participant_summary)
        for condition in CONDITIONS
    }
    metric_completeness = min(
        sum(row[definition["metric_id"]] != "" for row in participant_summary)
        / len(participant_summary)
        for definition in METRIC_DEFINITIONS
    )
    recurrence = next(row for row in rqa_selection if row["rqa_metric"] == config.rqa_primary_metric)
    criteria = [
        (
            "independent_units",
            "All participant-condition recordings are represented once as independent units.",
            len(CONDITIONS) * config.expected_participants_per_condition,
            len(participant_summary),
            len(participant_summary) == len(CONDITIONS) * config.expected_participants_per_condition,
            "Windows and events are nested observations, not extra participants.",
        ),
        (
            "balanced_descriptive_groups",
            "Each condition contributes the expected participant count.",
            f"{config.expected_participants_per_condition} per condition",
            "; ".join(f"{condition}={condition_counts[condition]}" for condition in CONDITIONS),
            all(count == config.expected_participants_per_condition for count in condition_counts.values()),
            "The groups are balanced but unpaired.",
        ),
        (
            "metric_completeness",
            "Every selected metric is available for all eight participant units.",
            config.minimum_participant_completeness,
            metric_completeness,
            metric_completeness >= config.minimum_participant_completeness,
            "Missing participant summaries would block a fair descriptive comparison.",
        ),
        (
            "recurrence_detector_stability",
            "Primary RQA recurrence retains participant/window ordering across 90 and 60 deg/s.",
            f"Spearman >= {config.minimum_detector_stability_spearman}",
            recurrence["detector_spearman_90_vs_60"],
            float(recurrence["detector_spearman_90_vs_60"]) >= config.minimum_detector_stability_spearman,
            "This is a transparent project screening threshold, not a universal standard.",
        ),
        (
            "recurrence_radius_stability",
            "Primary RQA recurrence is rank-stable across 1, 2 and 3 degree radii.",
            f"minimum pairwise Spearman >= {config.minimum_radius_stability_spearman}",
            recurrence["minimum_radius_pair_spearman"],
            float(recurrence["minimum_radius_pair_spearman"]) >= config.minimum_radius_stability_spearman,
            "The supervisor approved 2 deg primary with 1/3 deg sensitivity.",
        ),
        (
            "quality_diagnostics",
            "Every outcome is checked against all planned signal-quality descriptors.",
            len(METRIC_DEFINITIONS) * len(QUALITY_DEFINITIONS),
            len(quality_rows),
            len(quality_rows) == len(METRIC_DEFINITIONS) * len(QUALITY_DEFINITIONS),
            "Associations trigger review but are not fitted as unstable covariate models at n=8.",
        ),
        (
            "descriptive_boundary",
            "All condition contrasts remain explicitly descriptive and unpaired.",
            config.inference_status,
            len(group_rows),
            all(row["inference_status"] == config.inference_status for row in group_rows),
            "Project success does not require a statistically significant condition difference.",
        ),
    ]
    return [
        {
            "criterion_id": criterion_id,
            "criterion": criterion,
            "required": required,
            "observed": observed,
            "status": "pass" if passed else "not_met",
            "rationale": rationale,
        }
        for criterion_id, criterion, required, observed, passed, rationale in criteria
    ]


def _serialisable_config(config: Week9Config) -> dict[str, Any]:
    values = asdict(config)
    for key, value in list(values.items()):
        if isinstance(value, Path):
            values[key] = _portable_path(value)
    values["rqa_sensitivity_radii_deg"] = list(values["rqa_sensitivity_radii_deg"])
    return values


def run_week9_pipeline(config: Week9Config) -> dict[str, Any]:
    config.validate()
    recording_rows = _read_csv(config.week7_recording_summary_path)
    rqa_rows = _read_csv(config.week8_rqa_window_path)
    method_rows = _read_csv(config.week8_method_evaluation_path)
    velocity_rows = _read_csv(config.week8_high_velocity_path)
    main_sequence_rows = _read_csv(config.week8_main_sequence_path)
    quality_source_rows = _read_csv(config.week5_quality_path)

    lookup = _metric_lookup(recording_rows, main_sequence_rows, rqa_rows, config)
    participant_values = build_participant_values(lookup, config)
    participant_summary = build_participant_summary(
        participant_values,
        recording_rows,
        quality_source_rows,
        velocity_rows,
        main_sequence_rows,
        config,
    )
    group_rows = build_group_comparisons(participant_summary, config)
    threshold_rows = build_threshold_stability(participant_values, config)
    radius_rows = build_radius_stability(rqa_rows, config)
    quality_rows = build_quality_associations(participant_summary, config)
    rqa_selection = build_rqa_selection(participant_summary, method_rows, radius_rows, config)
    metric_selection = build_metric_selection(participant_summary, threshold_rows, quality_rows, config)
    success_rows = build_success_criteria(
        participant_summary, group_rows, rqa_selection, quality_rows, config
    )

    outputs = (
        ("participant_metric_values.csv", participant_values, PARTICIPANT_VALUE_FIELDS),
        ("participant_summary.csv", participant_summary, PARTICIPANT_SUMMARY_FIELDS),
        ("group_comparisons.csv", group_rows, GROUP_COMPARISON_FIELDS),
        ("metric_threshold_stability.csv", threshold_rows, STABILITY_FIELDS),
        ("rqa_radius_stability.csv", radius_rows, RADIUS_STABILITY_FIELDS),
        ("quality_associations.csv", quality_rows, QUALITY_ASSOCIATION_FIELDS),
        ("rqa_metric_selection.csv", rqa_selection, RQA_SELECTION_FIELDS),
        ("metric_selection.csv", metric_selection, METRIC_SELECTION_FIELDS),
        ("success_criteria.csv", success_rows, SUCCESS_FIELDS),
    )
    for name, rows, fields in outputs:
        _write_csv(config.output_root / name, rows, fields)

    compact_names = {
        "participant_summary.csv",
        "group_comparisons.csv",
        "metric_threshold_stability.csv",
        "rqa_radius_stability.csv",
        "quality_associations.csv",
        "rqa_metric_selection.csv",
        "metric_selection.csv",
        "success_criteria.csv",
    }
    for name, rows, fields in outputs:
        if name in compact_names:
            _write_csv(config.compact_output_root / f"week9_{name}", rows, fields)

    decision = {
        "success_definition": "Reproducible participant-level evidence and robustness reporting, not statistical significance.",
        "selection_order": [
            "scientific relevance and region-free definition",
            "valid independent analysis unit",
            "participant-level completeness",
            "detector and parameter stability",
            "interpretability",
            "signal-quality sensitivity review",
        ],
        "primary_rqa_metric": config.rqa_primary_metric,
        "rqa_radius_design": {
            "primary_radius_deg": config.rqa_primary_radius_deg,
            "sensitivity_radii_deg": list(config.rqa_sensitivity_radii_deg),
        },
        "supervisor_status": config.supervisor_decision_status,
        "participant_design": config.participant_design,
        "inference_status": config.inference_status,
    }
    config.output_root.mkdir(parents=True, exist_ok=True)
    with (config.output_root / "week9_decisions.json").open("w", encoding="utf-8") as handle:
        json.dump(decision, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    with (config.compact_output_root / "week9_decisions.json").open("w", encoding="utf-8") as handle:
        json.dump(decision, handle, indent=2, ensure_ascii=True)
        handle.write("\n")

    manifest = {
        "stage": "week9_participant_level_descriptive_comparison",
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "config": _serialisable_config(config),
        "participant_unit_count": len(participant_summary),
        "participant_metric_value_count": len(participant_values),
        "group_comparison_count": len(group_rows),
        "quality_association_count": len(quality_rows),
        "rqa_radius_stability_count": len(radius_rows),
        "success_criteria_passed": sum(row["status"] == "pass" for row in success_rows),
        "success_criteria_total": len(success_rows),
        "primary_rqa_metric": config.rqa_primary_metric,
        "participant_design": config.participant_design,
        "inference_status": config.inference_status,
        "outputs": [name for name, _, _ in outputs] + ["week9_decisions.json", "run_manifest.json"],
    }
    with (config.output_root / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    with (config.compact_output_root / "week9_run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "week9_config.json",
        help="Path to the Week 9 JSON configuration.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    manifest = run_week9_pipeline(Week9Config.from_json(args.config))
    print(
        "Week 9 complete: "
        f"{manifest['participant_unit_count']} participant units, "
        f"{manifest['group_comparison_count']} descriptive metric contrasts, and "
        f"{manifest['success_criteria_passed']}/{manifest['success_criteria_total']} success criteria passed."
    )
    print("Recurrence is the supervisor-approved primary RQA metric; 2 deg is primary with 1/3 deg sensitivity.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
