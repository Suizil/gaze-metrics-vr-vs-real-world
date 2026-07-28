"""Week 5 angular preparation, gap segmentation, and event-detector prototypes.

The module consumes the optimised Week 4 v2 50 Hz CSV files. It applies the
same angular-distance implementation to both conditions, but the F2F angular
coordinates remain a specification-based camera approximation until recording-
specific calibration is confirmed. Outputs are detector diagnostics, not final
behavioural comparisons.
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
from typing import Any, Iterable, Iterator, Sequence


ANGULAR_SAMPLE_FIELDS = [
    "participant_id",
    "condition",
    "target_time_s",
    "week4_gaze_valid",
    "analysis_gaze_valid",
    "invalid_reason",
    "gaze_azimuth_deg",
    "gaze_elevation_deg",
    "angular_coordinate_source",
    "segment_id",
    "angular_speed_deg_s",
    "source_sample_index",
    "source_cleaning_flags",
    "gaze_x_px",
    "gaze_y_px",
]

SEGMENT_FIELDS = [
    "participant_id",
    "condition",
    "segment_id",
    "start_time_s",
    "end_time_s",
    "duration_ms",
    "sample_count",
    "mean_interval_ms",
    "max_speed_deg_s",
    "meets_minimum_duration",
    "angular_coordinate_source",
]

EVENT_FIELDS = [
    "event_id",
    "participant_id",
    "condition",
    "detector",
    "parameter_name",
    "parameter_value",
    "segment_id",
    "event_type",
    "start_time_s",
    "end_time_s",
    "duration_ms",
    "sample_count",
    "amplitude_deg",
    "path_length_deg",
    "peak_velocity_deg_s",
    "dispersion_deg",
    "angular_coordinate_source",
    "calibration_status",
]

QUALITY_FIELDS = [
    "participant_id",
    "condition",
    "source_file",
    "source_grid_rows",
    "week4_valid_rows",
    "angular_valid_rows",
    "angular_valid_ratio",
    "out_of_bounds_rows",
    "missing_angular_coordinate_rows",
    "segment_count",
    "segments_meeting_minimum_duration",
    "median_segment_duration_ms",
    "max_segment_duration_ms",
    "angular_coordinate_source",
    "calibration_status",
    "notes",
]

SUMMARY_FIELDS = [
    "participant_id",
    "condition",
    "detector",
    "parameter_name",
    "parameter_value",
    "is_primary_parameter",
    "angular_valid_samples",
    "segment_count",
    "event_count",
    "fixation_count",
    "saccade_count",
    "median_fixation_duration_ms",
    "median_saccade_duration_ms",
    "median_saccade_amplitude_deg",
    "median_saccade_peak_velocity_deg_s",
    "classified_duration_ratio",
    "calibration_status",
    "interpretation_limit",
]


@dataclass(frozen=True)
class Week5Config:
    input_root: Path
    output_root: Path
    target_hz: float = 50.0
    max_contiguous_gap_ms: float = 30.0
    minimum_segment_duration_ms: float = 100.0
    f2f_video_width_px: int = 1920
    f2f_video_height_px: int = 1080
    f2f_horizontal_fov_deg: float = 116.0
    f2f_vertical_fov_deg: float = 60.0
    f2f_reject_out_of_bounds: bool = True
    ivt_primary_threshold_deg_s: float = 60.0
    ivt_sensitivity_thresholds_deg_s: tuple[float, ...] = (30.0, 60.0, 90.0)
    fixation_min_duration_ms: float = 100.0
    saccade_min_duration_ms: float = 20.0
    idt_primary_dispersion_deg: float = 1.5
    idt_sensitivity_dispersion_deg: tuple[float, ...] = (1.0, 1.5, 2.0)
    idt_min_duration_ms: float = 100.0
    calibration_status: str = "specification_based_approximation"
    calibration_source: str = ""

    @classmethod
    def from_json(cls, config_path: Path) -> "Week5Config":
        config_path = config_path.resolve()
        with config_path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = config_path.parent

        def resolve_path(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            input_root=resolve_path(raw["input_root"]),
            output_root=resolve_path(raw["output_root"]),
            target_hz=float(raw.get("target_hz", 50.0)),
            max_contiguous_gap_ms=float(raw.get("max_contiguous_gap_ms", 30.0)),
            minimum_segment_duration_ms=float(raw.get("minimum_segment_duration_ms", 100.0)),
            f2f_video_width_px=int(raw.get("f2f_video_width_px", 1920)),
            f2f_video_height_px=int(raw.get("f2f_video_height_px", 1080)),
            f2f_horizontal_fov_deg=float(raw.get("f2f_horizontal_fov_deg", 116.0)),
            f2f_vertical_fov_deg=float(raw.get("f2f_vertical_fov_deg", 60.0)),
            f2f_reject_out_of_bounds=bool(raw.get("f2f_reject_out_of_bounds", True)),
            ivt_primary_threshold_deg_s=float(raw.get("ivt_primary_threshold_deg_s", 60.0)),
            ivt_sensitivity_thresholds_deg_s=tuple(
                float(value) for value in raw.get("ivt_sensitivity_thresholds_deg_s", [30.0, 60.0, 90.0])
            ),
            fixation_min_duration_ms=float(raw.get("fixation_min_duration_ms", 100.0)),
            saccade_min_duration_ms=float(raw.get("saccade_min_duration_ms", 20.0)),
            idt_primary_dispersion_deg=float(raw.get("idt_primary_dispersion_deg", 1.5)),
            idt_sensitivity_dispersion_deg=tuple(
                float(value) for value in raw.get("idt_sensitivity_dispersion_deg", [1.0, 1.5, 2.0])
            ),
            idt_min_duration_ms=float(raw.get("idt_min_duration_ms", 100.0)),
            calibration_status=str(raw.get("calibration_status", "specification_based_approximation")),
            calibration_source=str(raw.get("calibration_source", "")),
        )

    def validate(self) -> None:
        if not self.input_root.is_dir():
            raise FileNotFoundError(f"Week 4 v2 input directory does not exist: {self.input_root}")
        if self.target_hz <= 0 or self.max_contiguous_gap_ms <= 0:
            raise ValueError("target_hz and max_contiguous_gap_ms must be positive")
        if self.f2f_video_width_px <= 1 or self.f2f_video_height_px <= 1:
            raise ValueError("F2F video dimensions must be greater than one pixel")
        if not 0 < self.f2f_horizontal_fov_deg < 180 or not 0 < self.f2f_vertical_fov_deg < 180:
            raise ValueError("F2F field of view values must be between 0 and 180 degrees")
        if self.ivt_primary_threshold_deg_s not in self.ivt_sensitivity_thresholds_deg_s:
            raise ValueError("Primary I-VT threshold must appear in the sensitivity thresholds")
        if self.idt_primary_dispersion_deg not in self.idt_sensitivity_dispersion_deg:
            raise ValueError("Primary I-DT threshold must appear in the sensitivity thresholds")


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


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def pixel_to_angles(
    x_px: float,
    y_px: float,
    width_px: int,
    height_px: int,
    horizontal_fov_deg: float,
    vertical_fov_deg: float,
) -> tuple[float, float]:
    """Map a rectilinear scene-camera pixel to camera-centred angles."""
    centre_x = (width_px - 1) / 2.0
    centre_y = (height_px - 1) / 2.0
    focal_x = centre_x / math.tan(math.radians(horizontal_fov_deg) / 2.0)
    focal_y = centre_y / math.tan(math.radians(vertical_fov_deg) / 2.0)
    azimuth = math.degrees(math.atan((x_px - centre_x) / focal_x))
    elevation = -math.degrees(math.atan((y_px - centre_y) / focal_y))
    return azimuth, elevation


def angular_distance_deg(
    azimuth_a: float,
    elevation_a: float,
    azimuth_b: float,
    elevation_b: float,
) -> float:
    """Great-circle distance between two azimuth/elevation gaze samples."""
    az_a = math.radians(azimuth_a)
    el_a = math.radians(elevation_a)
    az_b = math.radians(azimuth_b)
    el_b = math.radians(elevation_b)
    vector_a = (math.cos(el_a) * math.sin(az_a), math.sin(el_a), math.cos(el_a) * math.cos(az_a))
    vector_b = (math.cos(el_b) * math.sin(az_b), math.sin(el_b), math.cos(el_b) * math.cos(az_b))
    dot = sum(left * right for left, right in zip(vector_a, vector_b))
    if dot >= 1.0 - 1e-12:
        return 0.0
    if dot <= -1.0 + 1e-12:
        return 180.0
    return math.degrees(math.acos(max(-1.0, min(1.0, dot))))


def _discover_inputs(config: Week5Config) -> Iterator[Path]:
    files = sorted(config.input_root.glob("*_P*_resampled.csv"))
    if len(files) != 8:
        raise ValueError(f"Expected 8 Week 4 v2 resampled files, found {len(files)} in {config.input_root}")
    yield from files


def prepare_angular_samples(path: Path, config: Week5Config) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    samples: list[dict[str, Any]] = []
    out_of_bounds_rows = 0
    missing_angular_rows = 0

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        for row in reader:
            participant = row.get("participant_id", "")
            condition = row.get("condition", "")
            time_s = _float_or_none(row.get("target_time_s"))
            week4_valid = _bool_value(row.get("gaze_valid"))
            azimuth: float | None = None
            elevation: float | None = None
            invalid_reason = ""
            if condition == "AR":
                coordinate_source = "AR gazeForward using Week 4 v2 configured axes"
            elif condition == "F2F":
                coordinate_source = "F2F scene-camera pinhole approximation from 1920x1080 and 116x60 degree FOV"
            else:
                raise ValueError(f"Unknown condition {condition!r} in {path}")

            if time_s is None:
                analysis_valid = False
                invalid_reason = "missing_target_time"
            elif not week4_valid:
                analysis_valid = False
                invalid_reason = "week4_invalid_or_no_nearby_sample"
            elif condition == "AR":
                azimuth = _float_or_none(row.get("gaze_azimuth_deg"))
                elevation = _float_or_none(row.get("gaze_elevation_deg"))
                analysis_valid = azimuth is not None and elevation is not None
                if not analysis_valid:
                    invalid_reason = "missing_ar_angular_coordinates"
                    missing_angular_rows += 1
            elif condition == "F2F":
                x_px = _float_or_none(row.get("gaze_x_px"))
                y_px = _float_or_none(row.get("gaze_y_px"))
                if x_px is None or y_px is None:
                    analysis_valid = False
                    invalid_reason = "missing_f2f_pixel_coordinates"
                    missing_angular_rows += 1
                else:
                    out_of_bounds = (
                        x_px < 0
                        or x_px >= config.f2f_video_width_px
                        or y_px < 0
                        or y_px >= config.f2f_video_height_px
                    )
                    if out_of_bounds and config.f2f_reject_out_of_bounds:
                        analysis_valid = False
                        invalid_reason = "f2f_pixel_out_of_bounds"
                        out_of_bounds_rows += 1
                    else:
                        azimuth, elevation = pixel_to_angles(
                            x_px,
                            y_px,
                            config.f2f_video_width_px,
                            config.f2f_video_height_px,
                            config.f2f_horizontal_fov_deg,
                            config.f2f_vertical_fov_deg,
                        )
                        analysis_valid = True

            sample = {
                "participant_id": participant,
                "condition": condition,
                "target_time_s": time_s if time_s is not None else "",
                "week4_gaze_valid": _bool_text(week4_valid),
                "analysis_gaze_valid": _bool_text(analysis_valid),
                "invalid_reason": invalid_reason,
                "gaze_azimuth_deg": azimuth if analysis_valid and azimuth is not None else "",
                "gaze_elevation_deg": elevation if analysis_valid and elevation is not None else "",
                "angular_coordinate_source": coordinate_source,
                "segment_id": "",
                "angular_speed_deg_s": "",
                "source_sample_index": row.get("source_sample_index", ""),
                "source_cleaning_flags": row.get("source_cleaning_flags", ""),
                "gaze_x_px": row.get("gaze_x_px", ""),
                "gaze_y_px": row.get("gaze_y_px", ""),
            }
            samples.append(sample)

    assign_segments_and_speed(samples, config.max_contiguous_gap_ms)
    valid_count = sum(_bool_value(sample["analysis_gaze_valid"]) for sample in samples)
    metadata = {
        "source_file": path.name,
        "source_grid_rows": len(samples),
        "week4_valid_rows": sum(_bool_value(sample["week4_gaze_valid"]) for sample in samples),
        "angular_valid_rows": valid_count,
        "out_of_bounds_rows": out_of_bounds_rows,
        "missing_angular_coordinate_rows": missing_angular_rows,
    }
    return samples, metadata


def assign_segments_and_speed(samples: list[dict[str, Any]], max_gap_ms: float) -> None:
    segment_id = 0
    previous: dict[str, Any] | None = None
    for sample in samples:
        if not _bool_value(sample["analysis_gaze_valid"]):
            previous = None
            continue
        time_s = float(sample["target_time_s"])
        if previous is None:
            segment_id += 1
            sample["segment_id"] = segment_id
            previous = sample
            continue
        delta_s = time_s - float(previous["target_time_s"])
        if delta_s <= 0 or delta_s * 1000.0 > max_gap_ms + 1e-9:
            segment_id += 1
            sample["segment_id"] = segment_id
            previous = sample
            continue
        sample["segment_id"] = segment_id
        distance = angular_distance_deg(
            float(previous["gaze_azimuth_deg"]),
            float(previous["gaze_elevation_deg"]),
            float(sample["gaze_azimuth_deg"]),
            float(sample["gaze_elevation_deg"]),
        )
        sample["angular_speed_deg_s"] = distance / delta_s
        previous = sample


def _group_segments(samples: Sequence[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    grouped: dict[int, list[dict[str, Any]]] = {}
    for sample in samples:
        if not _bool_value(sample["analysis_gaze_valid"]) or sample["segment_id"] == "":
            continue
        grouped.setdefault(int(sample["segment_id"]), []).append(sample)
    return [grouped[key] for key in sorted(grouped)]


def summarise_segments(
    samples: Sequence[dict[str, Any]], minimum_duration_ms: float
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for segment in _group_segments(samples):
        start = float(segment[0]["target_time_s"])
        end = float(segment[-1]["target_time_s"])
        duration_ms = (end - start) * 1000.0
        intervals = [
            (float(current["target_time_s"]) - float(previous["target_time_s"])) * 1000.0
            for previous, current in zip(segment, segment[1:])
        ]
        speeds = [
            float(sample["angular_speed_deg_s"])
            for sample in segment
            if sample["angular_speed_deg_s"] != ""
        ]
        rows.append(
            {
                "participant_id": segment[0]["participant_id"],
                "condition": segment[0]["condition"],
                "segment_id": segment[0]["segment_id"],
                "start_time_s": start,
                "end_time_s": end,
                "duration_ms": round(duration_ms, 6),
                "sample_count": len(segment),
                "mean_interval_ms": round(statistics.mean(intervals), 6) if intervals else "",
                "max_speed_deg_s": round(max(speeds), 6) if speeds else "",
                "meets_minimum_duration": _bool_text(duration_ms >= minimum_duration_ms - 1e-9),
                "angular_coordinate_source": segment[0]["angular_coordinate_source"],
            }
        )
    return rows


def _event_geometry(samples: Sequence[dict[str, Any]]) -> dict[str, float | str]:
    if len(samples) < 2:
        path_length = 0.0
        amplitude = 0.0
    else:
        distances = [
            angular_distance_deg(
                float(previous["gaze_azimuth_deg"]),
                float(previous["gaze_elevation_deg"]),
                float(current["gaze_azimuth_deg"]),
                float(current["gaze_elevation_deg"]),
            )
            for previous, current in zip(samples, samples[1:])
        ]
        path_length = sum(distances)
        amplitude = angular_distance_deg(
            float(samples[0]["gaze_azimuth_deg"]),
            float(samples[0]["gaze_elevation_deg"]),
            float(samples[-1]["gaze_azimuth_deg"]),
            float(samples[-1]["gaze_elevation_deg"]),
        )
    speeds = [
        float(sample["angular_speed_deg_s"])
        for sample in samples
        if sample["angular_speed_deg_s"] != ""
    ]
    azimuths = [float(sample["gaze_azimuth_deg"]) for sample in samples]
    elevations = [float(sample["gaze_elevation_deg"]) for sample in samples]
    dispersion = (max(azimuths) - min(azimuths)) + (max(elevations) - min(elevations))
    return {
        "amplitude_deg": round(amplitude, 6),
        "path_length_deg": round(path_length, 6),
        "peak_velocity_deg_s": round(max(speeds), 6) if speeds else "",
        "dispersion_deg": round(dispersion, 6),
    }


def _make_event(
    samples: Sequence[dict[str, Any]],
    detector: str,
    parameter_name: str,
    parameter_value: float,
    event_type: str,
    event_number: int,
    calibration_status: str,
) -> dict[str, Any]:
    start = float(samples[0]["target_time_s"])
    end = float(samples[-1]["target_time_s"])
    row = {
        "event_id": (
            f"{samples[0]['condition']}_{samples[0]['participant_id']}_{detector}_"
            f"{parameter_value:g}_{event_number:05d}"
        ),
        "participant_id": samples[0]["participant_id"],
        "condition": samples[0]["condition"],
        "detector": detector,
        "parameter_name": parameter_name,
        "parameter_value": parameter_value,
        "segment_id": samples[0]["segment_id"],
        "event_type": event_type,
        "start_time_s": start,
        "end_time_s": end,
        "duration_ms": round((end - start) * 1000.0, 6),
        "sample_count": len(samples),
        "angular_coordinate_source": samples[0]["angular_coordinate_source"],
        "calibration_status": calibration_status,
    }
    row.update(_event_geometry(samples))
    return row


def detect_ivt(
    samples: Sequence[dict[str, Any]],
    velocity_threshold_deg_s: float,
    fixation_min_duration_ms: float,
    saccade_min_duration_ms: float,
    calibration_status: str,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    event_number = 0
    for segment in _group_segments(samples):
        if len(segment) < 2:
            continue
        interval_labels = [
            "saccade" if float(current["angular_speed_deg_s"]) >= velocity_threshold_deg_s else "fixation"
            for current in segment[1:]
        ]
        group_start = 0
        while group_start < len(interval_labels):
            label = interval_labels[group_start]
            group_end = group_start
            while group_end + 1 < len(interval_labels) and interval_labels[group_end + 1] == label:
                group_end += 1
            event_samples = segment[group_start : group_end + 2]
            duration_ms = (
                float(event_samples[-1]["target_time_s"]) - float(event_samples[0]["target_time_s"])
            ) * 1000.0
            minimum = fixation_min_duration_ms if label == "fixation" else saccade_min_duration_ms
            if duration_ms >= minimum - 1e-9:
                event_number += 1
                events.append(
                    _make_event(
                        event_samples,
                        "I-VT",
                        "velocity_threshold_deg_s",
                        velocity_threshold_deg_s,
                        label,
                        event_number,
                        calibration_status,
                    )
                )
            group_start = group_end + 1
    return events


def detect_idt(
    samples: Sequence[dict[str, Any]],
    dispersion_threshold_deg: float,
    minimum_duration_ms: float,
    calibration_status: str,
) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    event_number = 0
    for segment in _group_segments(samples):
        index = 0
        while index < len(segment):
            end = index
            while (
                end + 1 < len(segment)
                and (float(segment[end]["target_time_s"]) - float(segment[index]["target_time_s"])) * 1000.0
                < minimum_duration_ms - 1e-9
            ):
                end += 1
            duration_ms = (
                float(segment[end]["target_time_s"]) - float(segment[index]["target_time_s"])
            ) * 1000.0
            if duration_ms < minimum_duration_ms - 1e-9:
                break

            window = segment[index : end + 1]
            geometry = _event_geometry(window)
            if float(geometry["dispersion_deg"]) <= dispersion_threshold_deg:
                last_accepted = end
                while last_accepted + 1 < len(segment):
                    candidate = segment[index : last_accepted + 2]
                    candidate_geometry = _event_geometry(candidate)
                    if float(candidate_geometry["dispersion_deg"]) > dispersion_threshold_deg:
                        break
                    last_accepted += 1
                event_number += 1
                events.append(
                    _make_event(
                        segment[index : last_accepted + 1],
                        "I-DT",
                        "dispersion_threshold_deg",
                        dispersion_threshold_deg,
                        "fixation",
                        event_number,
                        calibration_status,
                    )
                )
                index = last_accepted + 1
            else:
                index += 1
    return events


def _median_or_blank(values: Sequence[float]) -> float | str:
    return round(statistics.median(values), 6) if values else ""


def summarise_detection(
    samples: Sequence[dict[str, Any]],
    segment_rows: Sequence[dict[str, Any]],
    events: Sequence[dict[str, Any]],
    detector: str,
    parameter_name: str,
    parameter_value: float,
    primary_value: float,
    calibration_status: str,
) -> dict[str, Any]:
    fixations = [event for event in events if event["event_type"] == "fixation"]
    saccades = [event for event in events if event["event_type"] == "saccade"]
    valid_segment_duration = sum(float(row["duration_ms"]) for row in segment_rows)
    classified_duration = sum(float(event["duration_ms"]) for event in events)
    return {
        "participant_id": samples[0]["participant_id"],
        "condition": samples[0]["condition"],
        "detector": detector,
        "parameter_name": parameter_name,
        "parameter_value": parameter_value,
        "is_primary_parameter": _bool_text(math.isclose(parameter_value, primary_value)),
        "angular_valid_samples": sum(_bool_value(sample["analysis_gaze_valid"]) for sample in samples),
        "segment_count": len(segment_rows),
        "event_count": len(events),
        "fixation_count": len(fixations),
        "saccade_count": len(saccades),
        "median_fixation_duration_ms": _median_or_blank([float(event["duration_ms"]) for event in fixations]),
        "median_saccade_duration_ms": _median_or_blank([float(event["duration_ms"]) for event in saccades]),
        "median_saccade_amplitude_deg": _median_or_blank([float(event["amplitude_deg"]) for event in saccades]),
        "median_saccade_peak_velocity_deg_s": _median_or_blank(
            [float(event["peak_velocity_deg_s"]) for event in saccades if event["peak_velocity_deg_s"] != ""]
        ),
        "classified_duration_ratio": (
            round(min(1.0, classified_duration / valid_segment_duration), 6)
            if valid_segment_duration > 0
            else ""
        ),
        "calibration_status": calibration_status,
        "interpretation_limit": "Detector diagnostic only; do not interpret as a condition difference in Week 5.",
    }


def _write_csv(path: Path, rows: Iterable[dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _serialisable_config(config: Week5Config) -> dict[str, Any]:
    values = asdict(config)
    values["input_root"] = str(config.input_root)
    values["output_root"] = str(config.output_root)
    values["ivt_sensitivity_thresholds_deg_s"] = list(config.ivt_sensitivity_thresholds_deg_s)
    values["idt_sensitivity_dispersion_deg"] = list(config.idt_sensitivity_dispersion_deg)
    return values


def run_week5_pipeline(config: Week5Config) -> dict[str, Any]:
    config.validate()
    angular_dir = config.output_root / "angular_samples"
    all_segments: list[dict[str, Any]] = []
    all_quality: list[dict[str, Any]] = []
    sensitivity_rows: list[dict[str, Any]] = []
    primary_ivt_events: list[dict[str, Any]] = []
    primary_idt_events: list[dict[str, Any]] = []
    generated_files: list[str] = []

    for path in _discover_inputs(config):
        samples, metadata = prepare_angular_samples(path, config)
        participant = samples[0]["participant_id"]
        condition = samples[0]["condition"]
        stem = f"{condition}_{participant}"
        segment_rows = summarise_segments(samples, config.minimum_segment_duration_ms)
        all_segments.extend(segment_rows)
        segment_durations = [float(row["duration_ms"]) for row in segment_rows]
        coordinate_source = samples[0]["angular_coordinate_source"]
        all_quality.append(
            {
                "participant_id": participant,
                "condition": condition,
                "source_file": metadata["source_file"],
                "source_grid_rows": metadata["source_grid_rows"],
                "week4_valid_rows": metadata["week4_valid_rows"],
                "angular_valid_rows": metadata["angular_valid_rows"],
                "angular_valid_ratio": round(metadata["angular_valid_rows"] / metadata["source_grid_rows"], 6),
                "out_of_bounds_rows": metadata["out_of_bounds_rows"],
                "missing_angular_coordinate_rows": metadata["missing_angular_coordinate_rows"],
                "segment_count": len(segment_rows),
                "segments_meeting_minimum_duration": sum(
                    _bool_value(row["meets_minimum_duration"]) for row in segment_rows
                ),
                "median_segment_duration_ms": _median_or_blank(segment_durations),
                "max_segment_duration_ms": round(max(segment_durations), 6) if segment_durations else "",
                "angular_coordinate_source": coordinate_source,
                "calibration_status": config.calibration_status if condition == "F2F" else "provisional_ar_axis_convention",
                "notes": (
                    "F2F out-of-frame coordinates are excluded before segmentation."
                    if condition == "F2F"
                    else "AR angles are inherited from the optimised Week 4 v2 output."
                ),
            }
        )

        angular_path = angular_dir / f"{stem}_angular.csv"
        _write_csv(angular_path, samples, ANGULAR_SAMPLE_FIELDS)
        generated_files.append(angular_path.relative_to(config.output_root).as_posix())

        calibration = config.calibration_status if condition == "F2F" else "provisional_ar_axis_convention"
        for threshold in config.ivt_sensitivity_thresholds_deg_s:
            events = detect_ivt(
                samples,
                threshold,
                config.fixation_min_duration_ms,
                config.saccade_min_duration_ms,
                calibration,
            )
            sensitivity_rows.append(
                summarise_detection(
                    samples,
                    segment_rows,
                    events,
                    "I-VT",
                    "velocity_threshold_deg_s",
                    threshold,
                    config.ivt_primary_threshold_deg_s,
                    calibration,
                )
            )
            if math.isclose(threshold, config.ivt_primary_threshold_deg_s):
                primary_ivt_events.extend(events)

        for threshold in config.idt_sensitivity_dispersion_deg:
            events = detect_idt(samples, threshold, config.idt_min_duration_ms, calibration)
            sensitivity_rows.append(
                summarise_detection(
                    samples,
                    segment_rows,
                    events,
                    "I-DT",
                    "dispersion_threshold_deg",
                    threshold,
                    config.idt_primary_dispersion_deg,
                    calibration,
                )
            )
            if math.isclose(threshold, config.idt_primary_dispersion_deg):
                primary_idt_events.extend(events)

        print(
            f"{stem}: angular_valid={metadata['angular_valid_rows']}/{metadata['source_grid_rows']}, "
            f"segments={len(segment_rows)}",
            flush=True,
        )

    output_files = [
        (config.output_root / "angular_quality_summary.csv", all_quality, QUALITY_FIELDS),
        (config.output_root / "segments_summary.csv", all_segments, SEGMENT_FIELDS),
        (config.output_root / "events_ivt_primary.csv", primary_ivt_events, EVENT_FIELDS),
        (config.output_root / "events_idt_primary.csv", primary_idt_events, EVENT_FIELDS),
        (config.output_root / "detector_sensitivity.csv", sensitivity_rows, SUMMARY_FIELDS),
        (
            config.output_root / "primary_detector_summary.csv",
            [row for row in sensitivity_rows if _bool_value(row["is_primary_parameter"])],
            SUMMARY_FIELDS,
        ),
    ]
    for path, rows, fields in output_files:
        _write_csv(path, rows, fields)
        generated_files.append(path.relative_to(config.output_root).as_posix())

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_stage": "week5_angular_segment_event_prototype",
        "week4_authoritative_input": str(config.input_root),
        "config": _serialisable_config(config),
        "recording_count": len(all_quality),
        "generated_files": generated_files,
        "event_counts": {
            "ivt_primary": len(primary_ivt_events),
            "idt_primary": len(primary_idt_events),
        },
        "important_limits": [
            "F2F visual angles use a specification-based pinhole approximation, not recording-specific calibration.",
            "AR angles retain the provisional Week 4 v2 axis convention.",
            "Out-of-frame F2F coordinates are excluded only from Week 5 angular analysis; Week 4 v2 outputs are unchanged.",
            "I-VT and I-DT thresholds are sensitivity-analysis candidates, not validated final parameters.",
            "Week 5 event counts are detector diagnostics and are not behavioural conclusions.",
        ],
    }
    manifest_path = config.output_root / "run_manifest.json"
    manifest_path.parent.mkdir(parents=True, exist_ok=True)
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    generated_files.append(manifest_path.relative_to(config.output_root).as_posix())
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run Week 5 gaze segmentation and detector prototypes.")
    parser.add_argument("--config", type=Path, default=Path("config/week5_config.json"))
    args = parser.parse_args(argv)
    config = Week5Config.from_json(args.config)
    manifest = run_week5_pipeline(config)
    print(f"Processed {manifest['recording_count']} recordings.")
    print(f"Outputs: {config.output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
