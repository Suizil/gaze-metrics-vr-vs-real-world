"""Week 7 region-free fixation, saccade, and main-sequence metrics.

Week 5 angular samples remain the input. This stage uses raw, segment-aware
I-VT at 90 deg/s as a candidate primary configuration and 60 deg/s as a
sensitivity configuration. It does not perform AR-versus-F2F inference.

Velocity belongs to the interval ending at the current sample. The Week 7
event implementation therefore excludes the event's boundary sample from
peak-velocity calculations while retaining both endpoints for geometry.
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

from gaze_pipeline.week5_events import angular_distance_deg


PROJECT_ROOT = Path(__file__).resolve().parents[1]


EVENT_FIELDS = [
    "event_id",
    "participant_id",
    "condition",
    "detector",
    "analysis_role",
    "velocity_threshold_deg_s",
    "segment_id",
    "event_type",
    "start_time_s",
    "end_time_s",
    "duration_ms",
    "sample_count",
    "interval_count",
    "start_azimuth_deg",
    "start_elevation_deg",
    "end_azimuth_deg",
    "end_elevation_deg",
    "fixation_centroid_azimuth_deg",
    "fixation_centroid_elevation_deg",
    "fixation_dispersion_rms_deg",
    "fixation_dispersion_p95_deg",
    "fixation_dispersion_max_deg",
    "saccade_amplitude_deg",
    "saccade_path_length_deg",
    "saccade_path_efficiency",
    "saccade_peak_velocity_deg_s",
    "saccade_mean_interval_velocity_deg_s",
    "saccade_direction_deg",
    "angular_coordinate_source",
    "calibration_status",
    "parameter_status",
    "interpretation_status",
]


SUMMARY_FIELDS = [
    "participant_id",
    "condition",
    "analysis_role",
    "velocity_threshold_deg_s",
    "total_grid_samples",
    "angular_valid_samples",
    "angular_valid_ratio",
    "segment_count",
    "valid_interval_duration_s",
    "recording_duration_s",
    "fixation_count",
    "saccade_count",
    "fixations_per_valid_min",
    "saccades_per_valid_min",
    "saccades_per_recording_min",
    "classified_duration_ratio",
    "fixation_duration_mean_ms",
    "fixation_duration_median_ms",
    "fixation_duration_p10_ms",
    "fixation_duration_p90_ms",
    "fixation_dispersion_rms_mean_deg",
    "fixation_dispersion_rms_median_deg",
    "fixation_dispersion_rms_p90_deg",
    "saccade_amplitude_mean_deg",
    "saccade_amplitude_median_deg",
    "saccade_amplitude_p10_deg",
    "saccade_amplitude_p90_deg",
    "saccade_duration_mean_ms",
    "saccade_duration_median_ms",
    "saccade_duration_p90_ms",
    "saccade_peak_velocity_mean_deg_s",
    "saccade_peak_velocity_median_deg_s",
    "saccade_peak_velocity_p90_deg_s",
    "saccade_peak_velocity_above_limit_count",
    "saccade_peak_velocity_above_limit_ratio",
    "saccade_path_efficiency_mean",
    "saccade_direction_entropy_bits",
    "saccade_direction_entropy_normalized",
    "saccade_direction_resultant_length",
    "main_sequence_peak_velocity_limit_deg_s",
    "parameter_status",
    "interpretation_status",
]


MAIN_SEQUENCE_FIELDS = [
    "participant_id",
    "condition",
    "analysis_role",
    "velocity_threshold_deg_s",
    "fit_scope",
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
    "parameter_status",
    "interpretation_status",
]


@dataclass(frozen=True)
class Week7Config:
    angular_input_root: Path
    output_root: Path
    velocity_thresholds_deg_s: tuple[float, ...] = (90.0, 60.0)
    candidate_primary_velocity_threshold_deg_s: float = 90.0
    fixation_min_duration_ms: float = 100.0
    saccade_min_duration_ms: float = 20.0
    direction_bin_count: int = 8
    main_sequence_min_saccades: int = 10
    main_sequence_peak_velocity_limit_deg_s: float = 1000.0
    parameter_status: str = "provisional_pending_supervisor_approval"
    interpretation_status: str = "descriptive_diagnostic_no_condition_inference"

    @classmethod
    def from_json(cls, path: Path) -> "Week7Config":
        path = path.resolve()
        with path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = path.parent

        def resolve(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            angular_input_root=resolve(raw["angular_input_root"]),
            output_root=resolve(raw["output_root"]),
            velocity_thresholds_deg_s=tuple(float(value) for value in raw["velocity_thresholds_deg_s"]),
            candidate_primary_velocity_threshold_deg_s=float(
                raw["candidate_primary_velocity_threshold_deg_s"]
            ),
            fixation_min_duration_ms=float(raw["fixation_min_duration_ms"]),
            saccade_min_duration_ms=float(raw["saccade_min_duration_ms"]),
            direction_bin_count=int(raw["direction_bin_count"]),
            main_sequence_min_saccades=int(raw["main_sequence_min_saccades"]),
            main_sequence_peak_velocity_limit_deg_s=float(
                raw["main_sequence_peak_velocity_limit_deg_s"]
            ),
            parameter_status=str(raw["parameter_status"]),
            interpretation_status=str(raw["interpretation_status"]),
        )

    def validate(self) -> None:
        if not self.angular_input_root.is_dir():
            raise FileNotFoundError(f"Week 5 angular input is missing: {self.angular_input_root}")
        if self.candidate_primary_velocity_threshold_deg_s not in self.velocity_thresholds_deg_s:
            raise ValueError("Candidate primary threshold must appear in velocity_thresholds_deg_s")
        if len(set(self.velocity_thresholds_deg_s)) != len(self.velocity_thresholds_deg_s):
            raise ValueError("Velocity thresholds must be unique")
        if any(value <= 0 for value in self.velocity_thresholds_deg_s):
            raise ValueError("Velocity thresholds must be positive")
        if self.fixation_min_duration_ms <= 0 or self.saccade_min_duration_ms <= 0:
            raise ValueError("Minimum event durations must be positive")
        if self.direction_bin_count < 2:
            raise ValueError("direction_bin_count must be at least 2")
        if self.main_sequence_min_saccades < 3:
            raise ValueError("main_sequence_min_saccades must be at least 3")
        if self.main_sequence_peak_velocity_limit_deg_s <= 0:
            raise ValueError("Main-sequence peak-velocity limit must be positive")


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def _bool_value(value: Any) -> bool:
    return value is True or str(value).strip().lower() == "true"


def _rounded(value: float | None, digits: int = 6) -> float | str:
    return round(value, digits) if value is not None and math.isfinite(value) else ""


def _mean(values: Sequence[float]) -> float | None:
    return statistics.mean(values) if values else None


def _median(values: Sequence[float]) -> float | None:
    return statistics.median(values) if values else None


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


def load_angular_samples(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    if not rows:
        raise ValueError(f"Angular sample file is empty: {path}")
    return rows


def group_valid_segments(samples: Sequence[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for sample in samples:
        if not _bool_value(sample.get("analysis_gaze_valid")) or sample.get("segment_id") in (None, ""):
            continue
        grouped.setdefault(int(float(sample["segment_id"])), []).append(sample)
    segments = [grouped[key] for key in sorted(grouped)]
    for segment in segments:
        segment.sort(key=lambda row: float(row["target_time_s"]))
    return segments


def _unit_vector(azimuth_deg: float, elevation_deg: float) -> tuple[float, float, float]:
    azimuth = math.radians(azimuth_deg)
    elevation = math.radians(elevation_deg)
    return (
        math.cos(elevation) * math.sin(azimuth),
        math.sin(elevation),
        math.cos(elevation) * math.cos(azimuth),
    )


def spherical_centroid(samples: Sequence[dict[str, Any]]) -> tuple[float, float]:
    vectors = [
        _unit_vector(float(sample["gaze_azimuth_deg"]), float(sample["gaze_elevation_deg"]))
        for sample in samples
    ]
    x = sum(vector[0] for vector in vectors)
    y = sum(vector[1] for vector in vectors)
    z = sum(vector[2] for vector in vectors)
    magnitude = math.sqrt(x * x + y * y + z * z)
    if magnitude <= 1e-12:
        return float(samples[0]["gaze_azimuth_deg"]), float(samples[0]["gaze_elevation_deg"])
    x, y, z = x / magnitude, y / magnitude, z / magnitude
    return math.degrees(math.atan2(x, z)), math.degrees(math.asin(max(-1.0, min(1.0, y))))


def saccade_direction_deg(
    start_azimuth_deg: float,
    start_elevation_deg: float,
    end_azimuth_deg: float,
    end_elevation_deg: float,
) -> float | None:
    if angular_distance_deg(
        start_azimuth_deg,
        start_elevation_deg,
        end_azimuth_deg,
        end_elevation_deg,
    ) <= 1e-12:
        return None
    longitude_1 = math.radians(start_azimuth_deg)
    latitude_1 = math.radians(start_elevation_deg)
    longitude_2 = math.radians(end_azimuth_deg)
    latitude_2 = math.radians(end_elevation_deg)
    delta_longitude = longitude_2 - longitude_1
    x = math.sin(delta_longitude) * math.cos(latitude_2)
    y = (
        math.cos(latitude_1) * math.sin(latitude_2)
        - math.sin(latitude_1) * math.cos(latitude_2) * math.cos(delta_longitude)
    )
    bearing_clockwise_from_up = math.degrees(math.atan2(x, y))
    return (90.0 - bearing_clockwise_from_up) % 360.0


def fixation_geometry(samples: Sequence[dict[str, Any]]) -> dict[str, float]:
    centroid_azimuth, centroid_elevation = spherical_centroid(samples)
    radii = [
        angular_distance_deg(
            centroid_azimuth,
            centroid_elevation,
            float(sample["gaze_azimuth_deg"]),
            float(sample["gaze_elevation_deg"]),
        )
        for sample in samples
    ]
    return {
        "fixation_centroid_azimuth_deg": centroid_azimuth,
        "fixation_centroid_elevation_deg": centroid_elevation,
        "fixation_dispersion_rms_deg": math.sqrt(statistics.mean(value * value for value in radii)),
        "fixation_dispersion_p95_deg": _percentile(radii, 0.95) or 0.0,
        "fixation_dispersion_max_deg": max(radii),
    }


def saccade_geometry(
    coordinate_samples: Sequence[dict[str, Any]],
    interval_end_samples: Sequence[dict[str, Any]],
) -> dict[str, float | None]:
    start = coordinate_samples[0]
    end = coordinate_samples[-1]
    amplitude = angular_distance_deg(
        float(start["gaze_azimuth_deg"]),
        float(start["gaze_elevation_deg"]),
        float(end["gaze_azimuth_deg"]),
        float(end["gaze_elevation_deg"]),
    )
    interval_distances = [
        angular_distance_deg(
            float(previous["gaze_azimuth_deg"]),
            float(previous["gaze_elevation_deg"]),
            float(current["gaze_azimuth_deg"]),
            float(current["gaze_elevation_deg"]),
        )
        for previous, current in zip(coordinate_samples, coordinate_samples[1:])
    ]
    path_length = sum(interval_distances)
    speeds = [
        float(sample["angular_speed_deg_s"])
        for sample in interval_end_samples
        if _float_or_none(sample.get("angular_speed_deg_s")) is not None
    ]
    return {
        "saccade_amplitude_deg": amplitude,
        "saccade_path_length_deg": path_length,
        "saccade_path_efficiency": min(1.0, amplitude / path_length) if path_length > 0 else None,
        "saccade_peak_velocity_deg_s": max(speeds) if speeds else None,
        "saccade_mean_interval_velocity_deg_s": statistics.mean(speeds) if speeds else None,
        "saccade_direction_deg": saccade_direction_deg(
            float(start["gaze_azimuth_deg"]),
            float(start["gaze_elevation_deg"]),
            float(end["gaze_azimuth_deg"]),
            float(end["gaze_elevation_deg"]),
        ),
    }


def _calibration_status(condition: str) -> str:
    return "provisional_ar_axis_convention" if condition == "AR" else "specification_based_approximation"


def detect_ivt_interval_events(
    samples: Sequence[dict[str, Any]],
    velocity_threshold_deg_s: float,
    fixation_min_duration_ms: float,
    saccade_min_duration_ms: float,
    analysis_role: str,
    parameter_status: str,
    interpretation_status: str,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    event_number = 0
    for segment in group_valid_segments(samples):
        if len(segment) < 2:
            continue
        labels = [
            "saccade" if float(current["angular_speed_deg_s"]) >= velocity_threshold_deg_s else "fixation"
            for current in segment[1:]
        ]
        group_start = 0
        while group_start < len(labels):
            label = labels[group_start]
            group_end = group_start
            while group_end + 1 < len(labels) and labels[group_end + 1] == label:
                group_end += 1
            coordinate_samples = segment[group_start : group_end + 2]
            interval_end_samples = segment[group_start + 1 : group_end + 2]
            start_time = float(coordinate_samples[0]["target_time_s"])
            end_time = float(coordinate_samples[-1]["target_time_s"])
            duration_ms = (end_time - start_time) * 1000.0
            minimum = fixation_min_duration_ms if label == "fixation" else saccade_min_duration_ms
            if duration_ms >= minimum - 1e-9:
                event_number += 1
                participant = str(coordinate_samples[0]["participant_id"])
                condition = str(coordinate_samples[0]["condition"])
                row: dict[str, Any] = {
                    field: "" for field in EVENT_FIELDS
                }
                row.update(
                    {
                        "event_id": (
                            f"{condition}_{participant}_W7_IVT_{velocity_threshold_deg_s:g}_"
                            f"{event_number:05d}"
                        ),
                        "participant_id": participant,
                        "condition": condition,
                        "detector": "I-VT interval-aware",
                        "analysis_role": analysis_role,
                        "velocity_threshold_deg_s": velocity_threshold_deg_s,
                        "segment_id": coordinate_samples[0]["segment_id"],
                        "event_type": label,
                        "start_time_s": _rounded(start_time),
                        "end_time_s": _rounded(end_time),
                        "duration_ms": _rounded(duration_ms),
                        "sample_count": len(coordinate_samples),
                        "interval_count": len(interval_end_samples),
                        "start_azimuth_deg": _rounded(float(coordinate_samples[0]["gaze_azimuth_deg"])),
                        "start_elevation_deg": _rounded(float(coordinate_samples[0]["gaze_elevation_deg"])),
                        "end_azimuth_deg": _rounded(float(coordinate_samples[-1]["gaze_azimuth_deg"])),
                        "end_elevation_deg": _rounded(float(coordinate_samples[-1]["gaze_elevation_deg"])),
                        "angular_coordinate_source": coordinate_samples[0]["angular_coordinate_source"],
                        "calibration_status": _calibration_status(condition),
                        "parameter_status": parameter_status,
                        "interpretation_status": interpretation_status,
                    }
                )
                geometry: dict[str, float | None]
                if label == "fixation":
                    geometry = fixation_geometry(coordinate_samples)
                else:
                    geometry = saccade_geometry(coordinate_samples, interval_end_samples)
                row.update({field: _rounded(value) for field, value in geometry.items()})
                events.append(row)
            group_start = group_end + 1
    return events


def direction_distribution_metrics(directions_deg: Sequence[float], bin_count: int) -> dict[str, float | None]:
    if not directions_deg:
        return {
            "entropy_bits": None,
            "entropy_normalized": None,
            "resultant_length": None,
        }
    counts = [0] * bin_count
    width = 360.0 / bin_count
    for direction in directions_deg:
        counts[min(bin_count - 1, int((direction % 360.0) / width))] += 1
    probabilities = [count / len(directions_deg) for count in counts if count]
    entropy = -sum(probability * math.log2(probability) for probability in probabilities)
    radians = [math.radians(value) for value in directions_deg]
    resultant = math.sqrt(
        sum(math.cos(value) for value in radians) ** 2
        + sum(math.sin(value) for value in radians) ** 2
    ) / len(radians)
    return {
        "entropy_bits": entropy,
        "entropy_normalized": entropy / math.log2(bin_count),
        "resultant_length": resultant,
    }


def _linear_fit(x_values: Sequence[float], y_values: Sequence[float]) -> dict[str, float] | None:
    if len(x_values) < 2 or len(x_values) != len(y_values):
        return None
    mean_x = statistics.mean(x_values)
    mean_y = statistics.mean(y_values)
    ss_x = sum((value - mean_x) ** 2 for value in x_values)
    if ss_x <= 1e-15:
        return None
    slope = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_values, y_values)) / ss_x
    intercept = mean_y - slope * mean_x
    predicted = [intercept + slope * x for x in x_values]
    ss_residual = sum((actual - estimate) ** 2 for actual, estimate in zip(y_values, predicted))
    ss_total = sum((actual - mean_y) ** 2 for actual in y_values)
    r_squared = 1.0 - ss_residual / ss_total if ss_total > 1e-15 else 1.0
    return {"slope": slope, "intercept": intercept, "r_squared": r_squared}


def _average_ranks(values: Sequence[float]) -> list[float]:
    order = sorted(range(len(values)), key=lambda index: values[index])
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start
        while end + 1 < len(order) and values[order[end + 1]] == values[order[start]]:
            end += 1
        average_rank = (start + end + 2) / 2.0
        for position in range(start, end + 1):
            ranks[order[position]] = average_rank
        start = end + 1
    return ranks


def _pearson(x_values: Sequence[float], y_values: Sequence[float]) -> float | None:
    if len(x_values) < 2 or len(x_values) != len(y_values):
        return None
    mean_x = statistics.mean(x_values)
    mean_y = statistics.mean(y_values)
    numerator = sum((x - mean_x) * (y - mean_y) for x, y in zip(x_values, y_values))
    denominator = math.sqrt(
        sum((x - mean_x) ** 2 for x in x_values)
        * sum((y - mean_y) ** 2 for y in y_values)
    )
    return numerator / denominator if denominator > 1e-15 else None


def fit_main_sequence(saccades: Sequence[dict[str, Any]], minimum_events: int) -> dict[str, Any]:
    usable = [
        event
        for event in saccades
        if (_float_or_none(event.get("saccade_amplitude_deg")) or 0.0) > 0
        and (_float_or_none(event.get("saccade_peak_velocity_deg_s")) or 0.0) > 0
        and (_float_or_none(event.get("duration_ms")) or 0.0) > 0
    ]
    amplitudes = [float(event["saccade_amplitude_deg"]) for event in usable]
    peaks = [float(event["saccade_peak_velocity_deg_s"]) for event in usable]
    durations = [float(event["duration_ms"]) for event in usable]
    result: dict[str, Any] = {
        "event_count": len(usable),
        "amplitude_min_deg": _rounded(min(amplitudes) if amplitudes else None),
        "amplitude_median_deg": _rounded(_median(amplitudes)),
        "amplitude_max_deg": _rounded(max(amplitudes) if amplitudes else None),
        "peak_velocity_min_deg_s": _rounded(min(peaks) if peaks else None),
        "peak_velocity_median_deg_s": _rounded(_median(peaks)),
        "peak_velocity_max_deg_s": _rounded(max(peaks) if peaks else None),
        "fit_status": "insufficient_events" if len(usable) < minimum_events else "diagnostic_fit",
    }
    for field in (
        "peak_vs_amplitude_log10_slope",
        "peak_vs_amplitude_log10_intercept",
        "peak_vs_amplitude_log10_r_squared",
        "peak_vs_amplitude_spearman_rho",
        "duration_vs_amplitude_slope_ms_per_deg",
        "duration_vs_amplitude_intercept_ms",
        "duration_vs_amplitude_r_squared",
    ):
        result[field] = ""
    if len(usable) < minimum_events:
        return result

    log_fit = _linear_fit([math.log10(value) for value in amplitudes], [math.log10(value) for value in peaks])
    duration_fit = _linear_fit(amplitudes, durations)
    spearman = _pearson(_average_ranks(amplitudes), _average_ranks(peaks))
    if log_fit is not None:
        result.update(
            {
                "peak_vs_amplitude_log10_slope": _rounded(log_fit["slope"]),
                "peak_vs_amplitude_log10_intercept": _rounded(log_fit["intercept"]),
                "peak_vs_amplitude_log10_r_squared": _rounded(log_fit["r_squared"]),
            }
        )
    if duration_fit is not None:
        result.update(
            {
                "duration_vs_amplitude_slope_ms_per_deg": _rounded(duration_fit["slope"]),
                "duration_vs_amplitude_intercept_ms": _rounded(duration_fit["intercept"]),
                "duration_vs_amplitude_r_squared": _rounded(duration_fit["r_squared"]),
            }
        )
    result["peak_vs_amplitude_spearman_rho"] = _rounded(spearman)
    if log_fit is None or duration_fit is None or spearman is None:
        result["fit_status"] = "degenerate_diagnostic_fit"
    return result


def _analysis_role(threshold: float, config: Week7Config) -> str:
    return (
        "candidate_primary"
        if math.isclose(threshold, config.candidate_primary_velocity_threshold_deg_s)
        else "sensitivity"
    )


def recording_metric_summary(
    samples: Sequence[dict[str, Any]],
    events: Sequence[dict[str, Any]],
    threshold: float,
    role: str,
    config: Week7Config,
) -> dict[str, Any]:
    segments = group_valid_segments(samples)
    valid_interval_duration_s = sum(
        float(segment[-1]["target_time_s"]) - float(segment[0]["target_time_s"])
        for segment in segments
        if len(segment) >= 2
    )
    all_times = [float(sample["target_time_s"]) for sample in samples]
    recording_duration_s = max(all_times) - min(all_times) if len(all_times) >= 2 else 0.0
    fixations = [event for event in events if event["event_type"] == "fixation"]
    saccades = [event for event in events if event["event_type"] == "saccade"]
    fixation_durations = [float(event["duration_ms"]) for event in fixations]
    fixation_dispersion = [float(event["fixation_dispersion_rms_deg"]) for event in fixations]
    saccade_amplitudes = [float(event["saccade_amplitude_deg"]) for event in saccades]
    saccade_durations = [float(event["duration_ms"]) for event in saccades]
    saccade_peaks = [float(event["saccade_peak_velocity_deg_s"]) for event in saccades]
    saccade_efficiencies = [
        float(event["saccade_path_efficiency"])
        for event in saccades
        if event["saccade_path_efficiency"] != ""
    ]
    directions = [
        float(event["saccade_direction_deg"])
        for event in saccades
        if event["saccade_direction_deg"] != ""
    ]
    direction = direction_distribution_metrics(directions, config.direction_bin_count)
    above_limit = sum(value > config.main_sequence_peak_velocity_limit_deg_s for value in saccade_peaks)
    classified_duration_s = sum(float(event["duration_ms"]) for event in events) / 1000.0
    valid_samples = sum(_bool_value(sample.get("analysis_gaze_valid")) for sample in samples)

    def rate(count: int, duration_s: float) -> float | None:
        return count / (duration_s / 60.0) if duration_s > 0 else None

    return {
        "participant_id": samples[0]["participant_id"],
        "condition": samples[0]["condition"],
        "analysis_role": role,
        "velocity_threshold_deg_s": threshold,
        "total_grid_samples": len(samples),
        "angular_valid_samples": valid_samples,
        "angular_valid_ratio": _rounded(valid_samples / len(samples) if samples else None),
        "segment_count": len(segments),
        "valid_interval_duration_s": _rounded(valid_interval_duration_s),
        "recording_duration_s": _rounded(recording_duration_s),
        "fixation_count": len(fixations),
        "saccade_count": len(saccades),
        "fixations_per_valid_min": _rounded(rate(len(fixations), valid_interval_duration_s)),
        "saccades_per_valid_min": _rounded(rate(len(saccades), valid_interval_duration_s)),
        "saccades_per_recording_min": _rounded(rate(len(saccades), recording_duration_s)),
        "classified_duration_ratio": _rounded(
            min(1.0, classified_duration_s / valid_interval_duration_s)
            if valid_interval_duration_s > 0
            else None
        ),
        "fixation_duration_mean_ms": _rounded(_mean(fixation_durations)),
        "fixation_duration_median_ms": _rounded(_median(fixation_durations)),
        "fixation_duration_p10_ms": _rounded(_percentile(fixation_durations, 0.10)),
        "fixation_duration_p90_ms": _rounded(_percentile(fixation_durations, 0.90)),
        "fixation_dispersion_rms_mean_deg": _rounded(_mean(fixation_dispersion)),
        "fixation_dispersion_rms_median_deg": _rounded(_median(fixation_dispersion)),
        "fixation_dispersion_rms_p90_deg": _rounded(_percentile(fixation_dispersion, 0.90)),
        "saccade_amplitude_mean_deg": _rounded(_mean(saccade_amplitudes)),
        "saccade_amplitude_median_deg": _rounded(_median(saccade_amplitudes)),
        "saccade_amplitude_p10_deg": _rounded(_percentile(saccade_amplitudes, 0.10)),
        "saccade_amplitude_p90_deg": _rounded(_percentile(saccade_amplitudes, 0.90)),
        "saccade_duration_mean_ms": _rounded(_mean(saccade_durations)),
        "saccade_duration_median_ms": _rounded(_median(saccade_durations)),
        "saccade_duration_p90_ms": _rounded(_percentile(saccade_durations, 0.90)),
        "saccade_peak_velocity_mean_deg_s": _rounded(_mean(saccade_peaks)),
        "saccade_peak_velocity_median_deg_s": _rounded(_median(saccade_peaks)),
        "saccade_peak_velocity_p90_deg_s": _rounded(_percentile(saccade_peaks, 0.90)),
        "saccade_peak_velocity_above_limit_count": above_limit,
        "saccade_peak_velocity_above_limit_ratio": _rounded(
            above_limit / len(saccade_peaks) if saccade_peaks else None
        ),
        "saccade_path_efficiency_mean": _rounded(_mean(saccade_efficiencies)),
        "saccade_direction_entropy_bits": _rounded(direction["entropy_bits"]),
        "saccade_direction_entropy_normalized": _rounded(direction["entropy_normalized"]),
        "saccade_direction_resultant_length": _rounded(direction["resultant_length"]),
        "main_sequence_peak_velocity_limit_deg_s": config.main_sequence_peak_velocity_limit_deg_s,
        "parameter_status": config.parameter_status,
        "interpretation_status": config.interpretation_status,
    }


def main_sequence_rows(
    samples: Sequence[dict[str, Any]],
    events: Sequence[dict[str, Any]],
    threshold: float,
    role: str,
    config: Week7Config,
) -> list[dict[str, Any]]:
    saccades = [event for event in events if event["event_type"] == "saccade"]
    scopes = {
        "all_detected_saccades": saccades,
        "peak_velocity_at_or_below_limit": [
            event
            for event in saccades
            if float(event["saccade_peak_velocity_deg_s"])
            <= config.main_sequence_peak_velocity_limit_deg_s
        ],
    }
    rows: list[dict[str, Any]] = []
    for scope, included in scopes.items():
        fit = fit_main_sequence(included, config.main_sequence_min_saccades)
        usable_count = int(fit.pop("event_count"))
        rows.append(
            {
                "participant_id": samples[0]["participant_id"],
                "condition": samples[0]["condition"],
                "analysis_role": role,
                "velocity_threshold_deg_s": threshold,
                "fit_scope": scope,
                "input_saccade_count": len(saccades),
                "included_saccade_count": usable_count,
                "excluded_saccade_count": len(saccades) - usable_count,
                **fit,
                "parameter_status": config.parameter_status,
                "interpretation_status": config.interpretation_status,
            }
        )
    return rows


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


def _serialisable_config(config: Week7Config) -> dict[str, Any]:
    values = asdict(config)
    values["angular_input_root"] = _portable_path(config.angular_input_root)
    values["output_root"] = _portable_path(config.output_root)
    values["velocity_thresholds_deg_s"] = list(values["velocity_thresholds_deg_s"])
    return values


def run_week7_pipeline(config: Week7Config) -> dict[str, Any]:
    config.validate()
    all_events: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    main_sequence: list[dict[str, Any]] = []
    angular_files = sorted(config.angular_input_root.glob("*_P*_angular.csv"))
    if len(angular_files) != 8:
        raise ValueError(f"Expected 8 Week 5 angular files, found {len(angular_files)}")

    for path in angular_files:
        samples = load_angular_samples(path)
        for threshold in config.velocity_thresholds_deg_s:
            role = _analysis_role(threshold, config)
            events = detect_ivt_interval_events(
                samples,
                threshold,
                config.fixation_min_duration_ms,
                config.saccade_min_duration_ms,
                role,
                config.parameter_status,
                config.interpretation_status,
            )
            all_events.extend(events)
            summary_rows.append(recording_metric_summary(samples, events, threshold, role, config))
            main_sequence.extend(main_sequence_rows(samples, events, threshold, role, config))
        print(f"Computed Week 7 metrics for {samples[0]['condition']}_{samples[0]['participant_id']}", flush=True)

    config.output_root.mkdir(parents=True, exist_ok=True)
    _write_csv(config.output_root / "ivt_events.csv", all_events, EVENT_FIELDS)
    _write_csv(config.output_root / "recording_metric_summary.csv", summary_rows, SUMMARY_FIELDS)
    _write_csv(config.output_root / "main_sequence_summary.csv", main_sequence, MAIN_SEQUENCE_FIELDS)

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_stage": "week7_core_metrics",
        "config": _serialisable_config(config),
        "recording_count": len(angular_files),
        "event_count": len(all_events),
        "summary_row_count": len(summary_rows),
        "main_sequence_row_count": len(main_sequence),
        "generated_files": [
            "ivt_events.csv",
            "recording_metric_summary.csv",
            "main_sequence_summary.csv",
        ],
        "method_decisions": [
            "Velocity is assigned to the interval ending at the current sample.",
            "Raw 90 deg/s is a candidate primary configuration, not a frozen parameter.",
            "Raw 60 deg/s is retained as a sensitivity configuration.",
            "Fixation dispersion uses spherical RMS radius around a unit-vector centroid.",
            "Main-sequence fits are participant-level diagnostics and are not pooled condition tests.",
            "Events above the peak-velocity quality limit remain in the event table.",
        ],
        "important_limits": [
            "The common 50 Hz rate limits peak-velocity resolution for short saccades.",
            "F2F angles use a specification-based FOV approximation rather than recording calibration.",
            "The AR axis convention remains provisional.",
            "Task-phase equivalence and participant pairing are not yet confirmed for inference.",
            "No AR-versus-F2F behavioural comparison is performed in Week 7.",
        ],
    }
    with (config.output_root / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=True)
        handle.write("\n")
    return manifest


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compute Week 7 core gaze metrics")
    parser.add_argument(
        "--config",
        type=Path,
        default=PROJECT_ROOT / "config" / "week7_config.json",
        help="Path to Week 7 JSON configuration",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    config = Week7Config.from_json(args.config)
    manifest = run_week7_pipeline(config)
    print(f"Processed {manifest['recording_count']} recordings and {manifest['event_count']} events.")
    print(f"Outputs: {config.output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
