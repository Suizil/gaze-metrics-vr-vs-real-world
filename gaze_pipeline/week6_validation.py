"""Week 6 detector validation against Dikablis labels and speed diagnostics.

The Week 5 angular samples remain the authoritative detector input. Dikablis
fixation/saccade fields are used only as a conservative sanity-check reference,
not as ground truth. The module compares raw angular samples with a transparent
three-sample median filter and does not overwrite earlier derived products.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from copy import deepcopy
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

from gaze_pipeline.week5_events import (
    angular_distance_deg,
    detect_idt,
    detect_ivt,
)


PROJECT_ROOT = Path(__file__).resolve().parents[1]


SPEED_FIELDS = [
    "participant_id",
    "condition",
    "smoothing_mode",
    "speed_sample_count",
    "median_speed_deg_s",
    "p90_speed_deg_s",
    "p95_speed_deg_s",
    "p99_speed_deg_s",
    "maximum_speed_deg_s",
    "count_above_200_deg_s",
    "ratio_above_200_deg_s",
    "count_above_500_deg_s",
    "ratio_above_500_deg_s",
    "count_above_1000_deg_s",
    "ratio_above_1000_deg_s",
]

LABEL_QUALITY_FIELDS = [
    "participant_id",
    "angular_valid_samples",
    "device_fixation_samples",
    "device_saccade_samples",
    "device_conflict_samples",
    "device_unlabelled_samples",
    "usable_device_label_samples",
    "usable_device_label_ratio",
    "conflict_ratio",
    "label_policy",
    "interpretation_status",
]

AGREEMENT_FIELDS = [
    "participant_id",
    "smoothing_mode",
    "velocity_threshold_deg_s",
    "angular_valid_samples",
    "usable_device_label_samples",
    "compared_samples",
    "comparison_coverage_ratio",
    "reference_fixation_predicted_fixation",
    "reference_fixation_predicted_saccade",
    "reference_saccade_predicted_fixation",
    "reference_saccade_predicted_saccade",
    "accuracy",
    "balanced_accuracy",
    "cohen_kappa",
    "fixation_precision",
    "fixation_recall",
    "fixation_f1",
    "saccade_precision",
    "saccade_recall",
    "saccade_f1",
    "interpretation_status",
]

AGGREGATE_FIELDS = [
    "smoothing_mode",
    "velocity_threshold_deg_s",
    "participant_count",
    "compared_samples",
    "reference_fixation_predicted_fixation",
    "reference_fixation_predicted_saccade",
    "reference_saccade_predicted_fixation",
    "reference_saccade_predicted_saccade",
    "accuracy",
    "balanced_accuracy",
    "cohen_kappa",
    "fixation_f1",
    "saccade_f1",
    "macro_balanced_accuracy",
    "minimum_participant_balanced_accuracy",
    "interpretation_status",
]

IDT_FIELDS = [
    "participant_id",
    "smoothing_mode",
    "dispersion_threshold_deg",
    "usable_device_label_samples",
    "predicted_fixation_samples",
    "device_fixation_predicted_fixation",
    "device_saccade_predicted_fixation",
    "device_fixation_not_predicted_fixation",
    "fixation_precision",
    "fixation_recall",
    "fixation_f1",
    "interpretation_status",
]

SMOOTHING_FIELDS = [
    "participant_id",
    "condition",
    "primary_velocity_threshold_deg_s",
    "raw_p99_speed_deg_s",
    "median3_p99_speed_deg_s",
    "p99_reduction_ratio",
    "raw_count_above_500_deg_s",
    "median3_count_above_500_deg_s",
    "raw_count_above_1000_deg_s",
    "median3_count_above_1000_deg_s",
    "raw_ivt_fixation_count",
    "median3_ivt_fixation_count",
    "raw_ivt_saccade_count",
    "median3_ivt_saccade_count",
    "fixation_count_change_ratio",
    "saccade_count_change_ratio",
]


@dataclass(frozen=True)
class Week6Config:
    angular_input_root: Path
    canonical_input_root: Path
    output_root: Path
    velocity_thresholds_deg_s: tuple[float, ...] = (30.0, 60.0, 90.0)
    primary_velocity_threshold_deg_s: float = 60.0
    dispersion_thresholds_deg: tuple[float, ...] = (1.0, 1.5, 2.0)
    primary_dispersion_threshold_deg: float = 1.5
    fixation_min_duration_ms: float = 100.0
    saccade_min_duration_ms: float = 20.0
    smoothing_modes: tuple[str, ...] = ("raw", "median3")
    speed_diagnostic_thresholds_deg_s: tuple[float, ...] = (200.0, 500.0, 1000.0)
    device_label_policy: str = "conservative_binocular"
    interpretation_status: str = "sanity_check_not_ground_truth"

    @classmethod
    def from_json(cls, path: Path) -> "Week6Config":
        path = path.resolve()
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = path.parent

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            angular_input_root=resolve(raw["angular_input_root"]),
            canonical_input_root=resolve(raw["canonical_input_root"]),
            output_root=resolve(raw["output_root"]),
            velocity_thresholds_deg_s=tuple(float(value) for value in raw["velocity_thresholds_deg_s"]),
            primary_velocity_threshold_deg_s=float(raw["primary_velocity_threshold_deg_s"]),
            dispersion_thresholds_deg=tuple(float(value) for value in raw["dispersion_thresholds_deg"]),
            primary_dispersion_threshold_deg=float(raw["primary_dispersion_threshold_deg"]),
            fixation_min_duration_ms=float(raw["fixation_min_duration_ms"]),
            saccade_min_duration_ms=float(raw["saccade_min_duration_ms"]),
            smoothing_modes=tuple(str(value) for value in raw["smoothing_modes"]),
            speed_diagnostic_thresholds_deg_s=tuple(
                float(value) for value in raw["speed_diagnostic_thresholds_deg_s"]
            ),
            device_label_policy=str(raw["device_label_policy"]),
            interpretation_status=str(raw["interpretation_status"]),
        )

    def validate(self) -> None:
        if not self.angular_input_root.is_dir():
            raise FileNotFoundError(f"Week 5 angular input is missing: {self.angular_input_root}")
        if not self.canonical_input_root.is_dir():
            raise FileNotFoundError(f"Week 4 v2 canonical input is missing: {self.canonical_input_root}")
        if set(self.smoothing_modes) != {"raw", "median3"}:
            raise ValueError("smoothing_modes must contain exactly raw and median3")
        if self.primary_velocity_threshold_deg_s not in self.velocity_thresholds_deg_s:
            raise ValueError("Primary velocity threshold must appear in velocity candidates")
        if self.primary_dispersion_threshold_deg not in self.dispersion_thresholds_deg:
            raise ValueError("Primary dispersion threshold must appear in dispersion candidates")


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        result = float(value)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _bool_value(value: Any) -> bool:
    return value is True or str(value).strip().lower() == "true"


def _positive_flag(value: Any) -> bool:
    parsed = _float_or_none(value)
    return parsed is not None and parsed > 0


def conservative_device_label(row: dict[str, Any]) -> str:
    """Combine left/right device flags without resolving eye disagreements."""
    eye_labels: list[str] = []
    for eye in ("left", "right"):
        fixation = _positive_flag(row.get(f"source_fixation_{eye}"))
        saccade = _positive_flag(row.get(f"source_saccade_{eye}"))
        if fixation and saccade:
            return "conflict"
        if fixation:
            eye_labels.append("fixation")
        elif saccade:
            eye_labels.append("saccade")
    unique = set(eye_labels)
    if len(unique) > 1:
        return "conflict"
    if unique:
        return next(iter(unique))
    return "unlabelled"


def load_angular_samples(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            rows.append(dict(row))
    if not rows:
        raise ValueError(f"Angular sample file is empty: {path}")
    return rows


def load_device_labels(path: Path) -> dict[int, str]:
    labels: dict[int, str] = {}
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            sample_index = _float_or_none(row.get("sample_index"))
            if sample_index is not None:
                labels[int(sample_index)] = conservative_device_label(row)
    return labels


def attach_device_labels(samples: list[dict[str, Any]], labels: dict[int, str]) -> None:
    for sample in samples:
        source_index = _float_or_none(sample.get("source_sample_index"))
        sample["device_label"] = labels.get(int(source_index), "unlabelled") if source_index is not None else "unlabelled"


def _segment_positions(samples: Sequence[dict[str, Any]]) -> list[list[int]]:
    grouped: dict[int, list[int]] = {}
    for position, sample in enumerate(samples):
        if not _bool_value(sample.get("analysis_gaze_valid")) or not sample.get("segment_id"):
            continue
        grouped.setdefault(int(float(sample["segment_id"])), []).append(position)
    return [grouped[key] for key in sorted(grouped)]


def median3_smooth(samples: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Median-filter azimuth/elevation within segments, preserving endpoints."""
    output = deepcopy(list(samples))
    for positions in _segment_positions(samples):
        for offset in range(1, len(positions) - 1):
            left, centre, right = positions[offset - 1 : offset + 2]
            output[centre]["gaze_azimuth_deg"] = statistics.median(
                float(samples[index]["gaze_azimuth_deg"]) for index in (left, centre, right)
            )
            output[centre]["gaze_elevation_deg"] = statistics.median(
                float(samples[index]["gaze_elevation_deg"]) for index in (left, centre, right)
            )
    recompute_speeds(output)
    return output


def recompute_speeds(samples: list[dict[str, Any]]) -> None:
    for sample in samples:
        sample["angular_speed_deg_s"] = ""
    for positions in _segment_positions(samples):
        for previous_position, current_position in zip(positions, positions[1:]):
            previous = samples[previous_position]
            current = samples[current_position]
            delta = float(current["target_time_s"]) - float(previous["target_time_s"])
            if delta <= 0:
                continue
            distance = angular_distance_deg(
                float(previous["gaze_azimuth_deg"]),
                float(previous["gaze_elevation_deg"]),
                float(current["gaze_azimuth_deg"]),
                float(current["gaze_elevation_deg"]),
            )
            current["angular_speed_deg_s"] = distance / delta


def classify_ivt_samples(samples: Sequence[dict[str, Any]], threshold: float) -> list[str]:
    labels = ["unclassified"] * len(samples)
    for positions in _segment_positions(samples):
        for position in positions[1:]:
            speed = _float_or_none(samples[position].get("angular_speed_deg_s"))
            if speed is not None:
                labels[position] = "saccade" if speed >= threshold else "fixation"
    return labels


def _percentile(values: Sequence[float], probability: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    fraction = position - lower
    return ordered[lower] * (1.0 - fraction) + ordered[upper] * fraction


def speed_summary(samples: Sequence[dict[str, Any]], mode: str) -> dict[str, Any]:
    speeds = [
        value
        for sample in samples
        if (value := _float_or_none(sample.get("angular_speed_deg_s"))) is not None
    ]

    def rounded(value: float | None) -> float | str:
        return round(value, 6) if value is not None else ""

    count = len(speeds)
    row = {
        "participant_id": samples[0]["participant_id"],
        "condition": samples[0]["condition"],
        "smoothing_mode": mode,
        "speed_sample_count": count,
        "median_speed_deg_s": rounded(statistics.median(speeds) if speeds else None),
        "p90_speed_deg_s": rounded(_percentile(speeds, 0.90)),
        "p95_speed_deg_s": rounded(_percentile(speeds, 0.95)),
        "p99_speed_deg_s": rounded(_percentile(speeds, 0.99)),
        "maximum_speed_deg_s": rounded(max(speeds) if speeds else None),
    }
    for threshold in (200, 500, 1000):
        above = sum(value > threshold for value in speeds)
        row[f"count_above_{threshold}_deg_s"] = above
        row[f"ratio_above_{threshold}_deg_s"] = round(above / count, 6) if count else ""
    return row


def _safe_divide(numerator: float, denominator: float) -> float | str:
    return round(numerator / denominator, 6) if denominator else ""


def binary_metrics(confusion: dict[str, int]) -> dict[str, float | str]:
    ff = confusion["reference_fixation_predicted_fixation"]
    fs = confusion["reference_fixation_predicted_saccade"]
    sf = confusion["reference_saccade_predicted_fixation"]
    ss = confusion["reference_saccade_predicted_saccade"]
    total = ff + fs + sf + ss
    fixation_recall = ff / (ff + fs) if ff + fs else None
    saccade_recall = ss / (ss + sf) if ss + sf else None
    fixation_precision = ff / (ff + sf) if ff + sf else None
    saccade_precision = ss / (ss + fs) if ss + fs else None

    def f1(precision: float | None, recall: float | None) -> float | None:
        if precision is None or recall is None or precision + recall == 0:
            return None
        return 2.0 * precision * recall / (precision + recall)

    accuracy = (ff + ss) / total if total else None
    balanced = (
        (fixation_recall + saccade_recall) / 2.0
        if fixation_recall is not None and saccade_recall is not None
        else None
    )
    if total:
        reference_fixation = ff + fs
        reference_saccade = sf + ss
        predicted_fixation = ff + sf
        predicted_saccade = fs + ss
        expected = (
            reference_fixation * predicted_fixation + reference_saccade * predicted_saccade
        ) / (total * total)
        kappa = (accuracy - expected) / (1.0 - expected) if expected < 1.0 else None
    else:
        kappa = None

    def rounded(value: float | None) -> float | str:
        return round(value, 6) if value is not None else ""

    return {
        "accuracy": rounded(accuracy),
        "balanced_accuracy": rounded(balanced),
        "cohen_kappa": rounded(kappa),
        "fixation_precision": rounded(fixation_precision),
        "fixation_recall": rounded(fixation_recall),
        "fixation_f1": rounded(f1(fixation_precision, fixation_recall)),
        "saccade_precision": rounded(saccade_precision),
        "saccade_recall": rounded(saccade_recall),
        "saccade_f1": rounded(f1(saccade_precision, saccade_recall)),
    }


def label_quality_summary(samples: Sequence[dict[str, Any]], config: Week6Config) -> dict[str, Any]:
    valid = [sample for sample in samples if _bool_value(sample.get("analysis_gaze_valid"))]
    counts = {label: 0 for label in ("fixation", "saccade", "conflict", "unlabelled")}
    for sample in valid:
        counts[sample.get("device_label", "unlabelled")] += 1
    usable = counts["fixation"] + counts["saccade"]
    return {
        "participant_id": samples[0]["participant_id"],
        "angular_valid_samples": len(valid),
        "device_fixation_samples": counts["fixation"],
        "device_saccade_samples": counts["saccade"],
        "device_conflict_samples": counts["conflict"],
        "device_unlabelled_samples": counts["unlabelled"],
        "usable_device_label_samples": usable,
        "usable_device_label_ratio": _safe_divide(usable, len(valid)),
        "conflict_ratio": _safe_divide(counts["conflict"], len(valid)),
        "label_policy": config.device_label_policy,
        "interpretation_status": config.interpretation_status,
    }


def agreement_summary(
    samples: Sequence[dict[str, Any]],
    predictions: Sequence[str],
    mode: str,
    threshold: float,
    config: Week6Config,
) -> dict[str, Any]:
    confusion = {
        "reference_fixation_predicted_fixation": 0,
        "reference_fixation_predicted_saccade": 0,
        "reference_saccade_predicted_fixation": 0,
        "reference_saccade_predicted_saccade": 0,
    }
    angular_valid = 0
    usable_reference = 0
    compared = 0
    for sample, prediction in zip(samples, predictions):
        if not _bool_value(sample.get("analysis_gaze_valid")):
            continue
        angular_valid += 1
        reference = sample.get("device_label", "unlabelled")
        if reference not in {"fixation", "saccade"}:
            continue
        usable_reference += 1
        if prediction not in {"fixation", "saccade"}:
            continue
        compared += 1
        confusion[f"reference_{reference}_predicted_{prediction}"] += 1
    row = {
        "participant_id": samples[0]["participant_id"],
        "smoothing_mode": mode,
        "velocity_threshold_deg_s": threshold,
        "angular_valid_samples": angular_valid,
        "usable_device_label_samples": usable_reference,
        "compared_samples": compared,
        "comparison_coverage_ratio": _safe_divide(compared, angular_valid),
        **confusion,
        "interpretation_status": config.interpretation_status,
    }
    row.update(binary_metrics(confusion))
    return row


def aggregate_agreement(rows: Sequence[dict[str, Any]], config: Week6Config) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for mode in config.smoothing_modes:
        for threshold in config.velocity_thresholds_deg_s:
            selected = [
                row
                for row in rows
                if row["smoothing_mode"] == mode
                and math.isclose(float(row["velocity_threshold_deg_s"]), threshold)
            ]
            confusion = {
                field: sum(int(row[field]) for row in selected)
                for field in (
                    "reference_fixation_predicted_fixation",
                    "reference_fixation_predicted_saccade",
                    "reference_saccade_predicted_fixation",
                    "reference_saccade_predicted_saccade",
                )
            }
            metrics = binary_metrics(confusion)
            participant_balanced = [
                float(row["balanced_accuracy"])
                for row in selected
                if row["balanced_accuracy"] != ""
            ]
            output.append(
                {
                    "smoothing_mode": mode,
                    "velocity_threshold_deg_s": threshold,
                    "participant_count": len(selected),
                    "compared_samples": sum(int(row["compared_samples"]) for row in selected),
                    **confusion,
                    "accuracy": metrics["accuracy"],
                    "balanced_accuracy": metrics["balanced_accuracy"],
                    "cohen_kappa": metrics["cohen_kappa"],
                    "fixation_f1": metrics["fixation_f1"],
                    "saccade_f1": metrics["saccade_f1"],
                    "macro_balanced_accuracy": (
                        round(statistics.mean(participant_balanced), 6) if participant_balanced else ""
                    ),
                    "minimum_participant_balanced_accuracy": (
                        round(min(participant_balanced), 6) if participant_balanced else ""
                    ),
                    "interpretation_status": config.interpretation_status,
                }
            )
    return output


def idt_predicted_fixations(
    samples: Sequence[dict[str, Any]], events: Sequence[dict[str, Any]]
) -> list[bool]:
    predictions = [False] * len(samples)
    events_by_segment: dict[int, list[tuple[float, float]]] = {}
    for event in events:
        events_by_segment.setdefault(int(event["segment_id"]), []).append(
            (float(event["start_time_s"]), float(event["end_time_s"]))
        )
    for position, sample in enumerate(samples):
        if not _bool_value(sample.get("analysis_gaze_valid")) or not sample.get("segment_id"):
            continue
        time_s = float(sample["target_time_s"])
        intervals = events_by_segment.get(int(float(sample["segment_id"])), [])
        predictions[position] = any(start - 1e-9 <= time_s <= end + 1e-9 for start, end in intervals)
    return predictions


def idt_overlap_summary(
    samples: Sequence[dict[str, Any]],
    predictions: Sequence[bool],
    mode: str,
    threshold: float,
    config: Week6Config,
) -> dict[str, Any]:
    true_positive = 0
    false_positive = 0
    false_negative = 0
    usable = 0
    predicted_count = 0
    for sample, predicted in zip(samples, predictions):
        if not _bool_value(sample.get("analysis_gaze_valid")):
            continue
        reference = sample.get("device_label", "unlabelled")
        if reference not in {"fixation", "saccade"}:
            continue
        usable += 1
        if predicted:
            predicted_count += 1
            if reference == "fixation":
                true_positive += 1
            else:
                false_positive += 1
        elif reference == "fixation":
            false_negative += 1
    precision = true_positive / (true_positive + false_positive) if true_positive + false_positive else None
    recall = true_positive / (true_positive + false_negative) if true_positive + false_negative else None
    f1 = (
        2 * precision * recall / (precision + recall)
        if precision is not None and recall is not None and precision + recall
        else None
    )
    return {
        "participant_id": samples[0]["participant_id"],
        "smoothing_mode": mode,
        "dispersion_threshold_deg": threshold,
        "usable_device_label_samples": usable,
        "predicted_fixation_samples": predicted_count,
        "device_fixation_predicted_fixation": true_positive,
        "device_saccade_predicted_fixation": false_positive,
        "device_fixation_not_predicted_fixation": false_negative,
        "fixation_precision": round(precision, 6) if precision is not None else "",
        "fixation_recall": round(recall, 6) if recall is not None else "",
        "fixation_f1": round(f1, 6) if f1 is not None else "",
        "interpretation_status": config.interpretation_status,
    }


def _event_counts(events: Sequence[dict[str, Any]]) -> tuple[int, int]:
    fixation = sum(event["event_type"] == "fixation" for event in events)
    saccade = sum(event["event_type"] == "saccade" for event in events)
    return fixation, saccade


def smoothing_impact(
    participant: str,
    condition: str,
    raw_speed: dict[str, Any],
    smooth_speed: dict[str, Any],
    raw_events: Sequence[dict[str, Any]],
    smooth_events: Sequence[dict[str, Any]],
    threshold: float,
) -> dict[str, Any]:
    raw_fix, raw_sac = _event_counts(raw_events)
    smooth_fix, smooth_sac = _event_counts(smooth_events)
    raw_p99 = float(raw_speed["p99_speed_deg_s"])
    smooth_p99 = float(smooth_speed["p99_speed_deg_s"])

    def change(new: int, old: int) -> float | str:
        return round((new - old) / old, 6) if old else ""

    return {
        "participant_id": participant,
        "condition": condition,
        "primary_velocity_threshold_deg_s": threshold,
        "raw_p99_speed_deg_s": raw_p99,
        "median3_p99_speed_deg_s": smooth_p99,
        "p99_reduction_ratio": round((raw_p99 - smooth_p99) / raw_p99, 6) if raw_p99 else "",
        "raw_count_above_500_deg_s": raw_speed["count_above_500_deg_s"],
        "median3_count_above_500_deg_s": smooth_speed["count_above_500_deg_s"],
        "raw_count_above_1000_deg_s": raw_speed["count_above_1000_deg_s"],
        "median3_count_above_1000_deg_s": smooth_speed["count_above_1000_deg_s"],
        "raw_ivt_fixation_count": raw_fix,
        "median3_ivt_fixation_count": smooth_fix,
        "raw_ivt_saccade_count": raw_sac,
        "median3_ivt_saccade_count": smooth_sac,
        "fixation_count_change_ratio": change(smooth_fix, raw_fix),
        "saccade_count_change_ratio": change(smooth_sac, raw_sac),
    }


def _write_csv(path: Path, rows: Iterable[dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _serialisable_config(config: Week6Config) -> dict[str, Any]:
    values = asdict(config)
    for field in ("angular_input_root", "canonical_input_root", "output_root"):
        path = getattr(config, field).resolve()
        try:
            values[field] = path.relative_to(PROJECT_ROOT).as_posix()
        except ValueError:
            values[field] = path.as_posix()
    for field in (
        "velocity_thresholds_deg_s",
        "dispersion_thresholds_deg",
        "smoothing_modes",
        "speed_diagnostic_thresholds_deg_s",
    ):
        values[field] = list(values[field])
    return values


def run_week6_pipeline(config: Week6Config) -> dict[str, Any]:
    config.validate()
    speed_rows: list[dict[str, Any]] = []
    label_quality_rows: list[dict[str, Any]] = []
    agreement_rows: list[dict[str, Any]] = []
    idt_rows: list[dict[str, Any]] = []
    smoothing_rows: list[dict[str, Any]] = []

    angular_files = sorted(config.angular_input_root.glob("*_P*_angular.csv"))
    if len(angular_files) != 8:
        raise ValueError(f"Expected 8 Week 5 angular files, found {len(angular_files)}")

    for angular_path in angular_files:
        samples = load_angular_samples(angular_path)
        participant = samples[0]["participant_id"]
        condition = samples[0]["condition"]
        variants = {"raw": samples, "median3": median3_smooth(samples)}
        if condition == "F2F":
            canonical_path = config.canonical_input_root / f"F2F_{participant}_canonical.csv"
            labels = load_device_labels(canonical_path)
            for variant in variants.values():
                attach_device_labels(variant, labels)
            label_quality_rows.append(label_quality_summary(samples, config))

        variant_speed: dict[str, dict[str, Any]] = {}
        primary_events: dict[str, list[dict[str, Any]]] = {}
        for mode, variant in variants.items():
            speed = speed_summary(variant, mode)
            speed_rows.append(speed)
            variant_speed[mode] = speed
            for threshold in config.velocity_thresholds_deg_s:
                if condition == "F2F":
                    predictions = classify_ivt_samples(variant, threshold)
                    agreement_rows.append(agreement_summary(variant, predictions, mode, threshold, config))
                events = detect_ivt(
                    variant,
                    threshold,
                    config.fixation_min_duration_ms,
                    config.saccade_min_duration_ms,
                    "week6_validation",
                )
                if math.isclose(threshold, config.primary_velocity_threshold_deg_s):
                    primary_events[mode] = events
            if condition == "F2F":
                for threshold in config.dispersion_thresholds_deg:
                    events = detect_idt(
                        variant,
                        threshold,
                        config.fixation_min_duration_ms,
                        "week6_validation",
                    )
                    predictions = idt_predicted_fixations(variant, events)
                    idt_rows.append(idt_overlap_summary(variant, predictions, mode, threshold, config))

        smoothing_rows.append(
            smoothing_impact(
                participant,
                condition,
                variant_speed["raw"],
                variant_speed["median3"],
                primary_events["raw"],
                primary_events["median3"],
                config.primary_velocity_threshold_deg_s,
            )
        )
        print(f"Validated {condition}_{participant}", flush=True)

    aggregate_rows = aggregate_agreement(agreement_rows, config)
    aggregate_ranked = sorted(
        aggregate_rows,
        key=lambda row: (
            float(row["macro_balanced_accuracy"]) if row["macro_balanced_accuracy"] != "" else -1,
            float(row["cohen_kappa"]) if row["cohen_kappa"] != "" else -1,
        ),
        reverse=True,
    )
    best = aggregate_ranked[0] if aggregate_ranked else None
    decision = {
        "status": "not_frozen_pending_supervisor_review",
        "best_label_agreement_candidate": (
            {
                "smoothing_mode": best["smoothing_mode"],
                "velocity_threshold_deg_s": best["velocity_threshold_deg_s"],
                "macro_balanced_accuracy": best["macro_balanced_accuracy"],
                "minimum_participant_balanced_accuracy": best["minimum_participant_balanced_accuracy"],
                "cohen_kappa": best["cohen_kappa"],
            }
            if best
            else None
        ),
        "reason": (
            "Dikablis labels are a sanity-check reference rather than ground truth; smoothing and threshold choices "
            "must also be judged by spike reduction, event-count stability, and participant-level consistency."
        ),
        "recommended_next_action": (
            "Review participant-level agreement and smoothing impact with the supervisor before freezing the "
            "primary I-VT configuration."
        ),
    }

    output_specs = [
        ("speed_distribution_summary.csv", speed_rows, SPEED_FIELDS),
        ("device_label_quality_summary.csv", label_quality_rows, LABEL_QUALITY_FIELDS),
        ("ivt_label_agreement_by_recording.csv", agreement_rows, AGREEMENT_FIELDS),
        ("ivt_label_agreement_aggregate.csv", aggregate_rows, AGGREGATE_FIELDS),
        ("idt_fixation_overlap.csv", idt_rows, IDT_FIELDS),
        ("smoothing_impact_summary.csv", smoothing_rows, SMOOTHING_FIELDS),
    ]
    generated_files: list[str] = []
    for filename, rows, fields in output_specs:
        path = config.output_root / filename
        _write_csv(path, rows, fields)
        generated_files.append(filename)

    decision_path = config.output_root / "detector_decision.json"
    decision_path.parent.mkdir(parents=True, exist_ok=True)
    with decision_path.open("w", encoding="utf-8") as handle:
        json.dump(decision, handle, ensure_ascii=False, indent=2)
    generated_files.append(decision_path.name)

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_stage": "week6_detector_validation",
        "config": _serialisable_config(config),
        "recording_count": len(angular_files),
        "f2f_recording_count": len(label_quality_rows),
        "generated_files": generated_files,
        "decision": decision,
        "important_limits": [
            "Dikablis labels are device-generated sanity-check references, not manual ground truth.",
            "Conflicting binocular labels and unlabelled samples are excluded from agreement metrics.",
            "I-VT sample-level agreement is evaluated before minimum-duration event filtering.",
            "Median-3 smoothing is a candidate sensitivity transform, not an automatically accepted correction.",
            "No AR versus F2F behavioural comparison is performed in Week 6.",
        ],
    }
    with (config.output_root / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Week 6 detector validation diagnostics.")
    parser.add_argument("--config", type=Path, default=Path("config/week6_config.json"))
    args = parser.parse_args(argv)
    config = Week6Config.from_json(args.config)
    manifest = run_week6_pipeline(config)
    print(f"Processed {manifest['recording_count']} recordings.")
    print(f"Outputs: {config.output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
