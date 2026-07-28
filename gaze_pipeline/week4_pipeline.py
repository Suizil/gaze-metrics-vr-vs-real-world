"""Week 4 loaders, quality reporting, and conservative rate matching.

The raw demo-data directory is treated as read-only. This module writes canonical
sample tables, 50 Hz nearest-neighbour tables, and a quality summary to a separate
derived-data directory. It deliberately does not interpolate missing gaze samples
or perform fixation/saccade detection.
"""

from __future__ import annotations

import argparse
import bisect
import csv
import json
import math
import statistics
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence


F2F_GAZE_X = "Dikablis Glasses 3_Field Data_Scene Cam_Original_Gaze_Gaze X"
F2F_GAZE_Y = "Dikablis Glasses 3_Field Data_Scene Cam_Original_Gaze_Gaze Y"
F2F_LEFT_PUPIL_AREA = "Dikablis Glasses 3_Eye Data_Original_Left Eye_Pupil Area"
F2F_RIGHT_PUPIL_AREA = "Dikablis Glasses 3_Eye Data_Original_Right Eye_Pupil Area"
F2F_LEFT_FIXATION = "Dikablis Glasses 3_Eye Data_Original_Left Eye_Fixations_Fixations"
F2F_RIGHT_FIXATION = "Dikablis Glasses 3_Eye Data_Original_Right Eye_Fixations_Fixations"
F2F_LEFT_SACCADE = "Dikablis Glasses 3_Eye Data_Original_Left Eye_Saccades_Saccades"
F2F_RIGHT_SACCADE = "Dikablis Glasses 3_Eye Data_Original_Right Eye_Saccades_Saccades"


CANONICAL_FIELDS = [
    "participant_id",
    "condition",
    "source_file",
    "sample_index",
    "time_raw",
    "timestamp_utc_ms",
    "time_s",
    "gaze_valid",
    "validity_source",
    "gaze_x_px",
    "gaze_y_px",
    "gaze_x_norm",
    "gaze_y_norm",
    "gaze_dir_x",
    "gaze_dir_y",
    "gaze_dir_z",
    "gaze_azimuth_deg",
    "gaze_elevation_deg",
    "left_pupil_raw",
    "right_pupil_raw",
    "pupil_definition",
    "left_eye_status",
    "right_eye_status",
    "source_fixation_left",
    "source_fixation_right",
    "source_saccade_left",
    "source_saccade_right",
    "avatar_visible",
    "avatar_is_talking",
    "segment_name",
]


RESAMPLED_FIELDS = [
    "participant_id",
    "condition",
    "target_time_s",
    "gaze_valid",
    "source_time_s",
    "resample_offset_ms",
    "resample_method",
    "source_sample_index",
    "gaze_x_px",
    "gaze_y_px",
    "gaze_x_norm",
    "gaze_y_norm",
    "gaze_dir_x",
    "gaze_dir_y",
    "gaze_dir_z",
    "gaze_azimuth_deg",
    "gaze_elevation_deg",
]


QUALITY_FIELDS = [
    "participant_id",
    "condition",
    "source_file",
    "source_rows",
    "gaze_coordinate_rows",
    "raw_row_gaze_presence_ratio",
    "duration_s",
    "timing_basis",
    "source_median_interval_ms",
    "valid_median_interval_ms",
    "valid_interval_p05_ms",
    "valid_interval_p95_ms",
    "estimated_valid_sampling_hz",
    "duplicate_source_time_count",
    "nonmonotonic_source_time_count",
    "valid_gap_count_over_40ms",
    "max_valid_gap_ms",
    "zero_pair_rows",
    "missing_gaze_rows",
    "resampled_rows",
    "resampled_valid_rows",
    "resampled_valid_ratio",
    "recommended_cross_condition_quality_ratio",
    "coordinate_representation",
    "notes",
]


@dataclass(frozen=True)
class PipelineConfig:
    data_root: Path
    output_root: Path
    target_hz: float = 50.0
    max_nearest_offset_ms: float = 10.0
    f2f_zero_pair_is_invalid: bool = True
    f2f_video_width_px: int | None = None
    f2f_video_height_px: int | None = None
    ar_forward_axis: str = "+z"
    ar_vertical_axis: str = "+y"

    @classmethod
    def from_json(cls, config_path: Path) -> "PipelineConfig":
        config_path = config_path.resolve()
        with config_path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)

        base = config_path.parent

        def resolve_path(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        return cls(
            data_root=resolve_path(raw["data_root"]),
            output_root=resolve_path(raw["output_root"]),
            target_hz=float(raw.get("target_hz", 50.0)),
            max_nearest_offset_ms=float(raw.get("max_nearest_offset_ms", 10.0)),
            f2f_zero_pair_is_invalid=bool(raw.get("f2f_zero_pair_is_invalid", True)),
            f2f_video_width_px=_optional_int(raw.get("f2f_video_width_px")),
            f2f_video_height_px=_optional_int(raw.get("f2f_video_height_px")),
            ar_forward_axis=str(raw.get("ar_forward_axis", "+z")),
            ar_vertical_axis=str(raw.get("ar_vertical_axis", "+y")),
        )

    def validate(self) -> None:
        if not self.data_root.is_dir():
            raise FileNotFoundError(f"Data root does not exist: {self.data_root}")
        if self.target_hz <= 0:
            raise ValueError("target_hz must be positive")
        if self.max_nearest_offset_ms < 0:
            raise ValueError("max_nearest_offset_ms must be non-negative")
        if self.ar_forward_axis not in {"+z", "-z"}:
            raise ValueError("ar_forward_axis must be '+z' or '-z'")
        if self.ar_vertical_axis not in {"+y", "-y"}:
            raise ValueError("ar_vertical_axis must be '+y' or '-y'")


def _optional_int(value: Any) -> int | None:
    if value is None or value == "":
        return None
    return int(value)


def _float_or_none(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return None
    return parsed if math.isfinite(parsed) else None


def _int_or_none(value: Any) -> int | None:
    parsed = _float_or_none(value)
    return int(parsed) if parsed is not None else None


def _bool_text(value: bool) -> str:
    return "true" if value else "false"


def _is_true(value: Any) -> bool:
    return value is True or str(value).strip().lower() == "true"


def _relative_source(path: Path, data_root: Path) -> str:
    try:
        return path.resolve().relative_to(data_root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def parse_rec_time(value: str) -> float | None:
    """Parse Dikablis HH:MM:SS.mmm recording time into seconds."""
    if not value:
        return None
    parts = value.strip().split(":")
    if len(parts) != 3:
        return None
    try:
        hours = int(parts[0])
        minutes = int(parts[1])
        seconds = float(parts[2])
    except ValueError:
        return None
    return hours * 3600.0 + minutes * 60.0 + seconds


def _vector_angles(
    x: float,
    y: float,
    z: float,
    forward_axis: str,
    vertical_axis: str,
) -> tuple[float, float]:
    forward_z = z if forward_axis == "+z" else -z
    vertical_y = y if vertical_axis == "+y" else -y
    azimuth = math.degrees(math.atan2(x, forward_z))
    elevation = math.degrees(math.atan2(vertical_y, math.hypot(x, forward_z)))
    return azimuth, elevation


def _blank_record() -> dict[str, Any]:
    return {field: "" for field in CANONICAL_FIELDS}


def _estimate_ar_rate(frames: Sequence[dict[str, Any]], fallback_hz: float) -> float:
    usable = [
        (int(frame["frameNumber"]), float(frame["time"]))
        for frame in frames
        if _float_or_none(frame.get("frameNumber")) is not None
        and _float_or_none(frame.get("time")) is not None
    ]
    if len(usable) < 2:
        return fallback_hz
    frame_span = usable[-1][0] - usable[0][0]
    time_span = usable[-1][1] - usable[0][1]
    if frame_span <= 0 or time_span <= 0:
        return fallback_hz
    estimate = frame_span / time_span
    return estimate if 1.0 <= estimate <= 1000.0 else fallback_hz


def load_ar_file(path: Path, participant_id: str, config: PipelineConfig) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    frames = payload.get("frameDataArray")
    if not isinstance(frames, list):
        raise ValueError(f"Expected frameDataArray list in {path}")

    nominal_hz = _estimate_ar_rate(frames, config.target_hz)
    first_frame_number = int(frames[0].get("frameNumber", 0)) if frames else 0
    records: list[dict[str, Any]] = []

    for row_index, frame in enumerate(frames):
        eye = frame.get("varjoEyetrackingData") or {}
        direction = eye.get("gazeForward") or {}
        x = _float_or_none(direction.get("x"))
        y = _float_or_none(direction.get("y"))
        z = _float_or_none(direction.get("z"))
        vector_nonzero = None not in (x, y, z) and math.sqrt(x * x + y * y + z * z) > 0
        status = str(eye.get("status", ""))
        valid = status == "Valid" and vector_nonzero
        frame_number = _int_or_none(frame.get("frameNumber"))
        sample_number = frame_number if frame_number is not None else row_index
        time_s = (sample_number - first_frame_number) / nominal_hz

        azimuth: float | str = ""
        elevation: float | str = ""
        if valid and x is not None and y is not None and z is not None:
            azimuth, elevation = _vector_angles(
                x,
                y,
                z,
                config.ar_forward_axis,
                config.ar_vertical_axis,
            )

        raw_time = frame.get("time", "")
        raw_time_number = _float_or_none(raw_time)
        record = _blank_record()
        record.update(
            {
                "participant_id": participant_id,
                "condition": "AR",
                "source_file": _relative_source(path, config.data_root),
                "sample_index": sample_number,
                "time_raw": raw_time,
                "timestamp_utc_ms": int(raw_time_number * 1000) if raw_time_number is not None else "",
                "time_s": time_s,
                "gaze_valid": _bool_text(valid),
                "validity_source": status or "missing_status",
                "gaze_dir_x": x if x is not None else "",
                "gaze_dir_y": y if y is not None else "",
                "gaze_dir_z": z if z is not None else "",
                "gaze_azimuth_deg": azimuth,
                "gaze_elevation_deg": elevation,
                "left_pupil_raw": eye.get("leftPupilDiameterInMM", ""),
                "right_pupil_raw": eye.get("rightPupilDiameterInMM", ""),
                "pupil_definition": "diameter_mm",
                "left_eye_status": eye.get("leftStatus", ""),
                "right_eye_status": eye.get("rightStatus", ""),
                "avatar_visible": _bool_text(bool(frame.get("avatarVisible", False))),
                "avatar_is_talking": _bool_text(bool(frame.get("avatarIsTalking", False))),
                "segment_name": frame.get("segmentName", ""),
            }
        )
        records.append(record)

    metadata = {
        "source_rows": len(records),
        "zero_pair_rows": 0,
        "missing_gaze_rows": sum(1 for row in records if not _is_true(row["gaze_valid"])),
        "timing_basis": f"frameNumber / estimated {nominal_hz:.5f} Hz",
        "coordinate_representation": "3D direction plus provisional azimuth/elevation",
        "notes": "AR angles assume configured forward and vertical axes; confirm coordinate convention with supervisor.",
    }
    return records, metadata


def _normalise_pixel(value: float, extent: int | None) -> float | str:
    if extent is None or extent <= 1:
        return ""
    return 2.0 * value / (extent - 1) - 1.0


def load_f2f_file(path: Path, participant_id: str, config: PipelineConfig) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    records: list[dict[str, Any]] = []
    zero_pair_rows = 0
    missing_gaze_rows = 0
    first_utc_ms: int | None = None
    first_rec_time_s: float | None = None

    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter="\t")
        if not reader.fieldnames or F2F_GAZE_X not in reader.fieldnames or F2F_GAZE_Y not in reader.fieldnames:
            raise ValueError(f"Required F2F gaze columns are missing in {path}")

        for row_index, row in enumerate(reader):
            utc_ms = _int_or_none(row.get("UTC"))
            rec_seconds = parse_rec_time(row.get("rec_time", ""))
            if first_utc_ms is None and utc_ms is not None:
                first_utc_ms = utc_ms
            if first_rec_time_s is None and rec_seconds is not None:
                first_rec_time_s = rec_seconds

            if utc_ms is not None and first_utc_ms is not None:
                time_s = (utc_ms - first_utc_ms) / 1000.0
                timing_source = "UTC"
            elif rec_seconds is not None and first_rec_time_s is not None:
                time_s = rec_seconds - first_rec_time_s
                timing_source = "rec_time"
            else:
                time_s = ""
                timing_source = "missing_time"

            x = _float_or_none(row.get(F2F_GAZE_X))
            y = _float_or_none(row.get(F2F_GAZE_Y))
            coordinates_present = x is not None and y is not None
            zero_pair = coordinates_present and x == 0.0 and y == 0.0
            if zero_pair:
                zero_pair_rows += 1
            valid = coordinates_present and not (config.f2f_zero_pair_is_invalid and zero_pair)
            if not coordinates_present:
                missing_gaze_rows += 1

            if not coordinates_present:
                validity_source = "missing_gaze_coordinates"
            elif zero_pair and config.f2f_zero_pair_is_invalid:
                validity_source = "zero_pair_configured_invalid"
            else:
                validity_source = "finite_gaze_coordinates"

            record = _blank_record()
            record.update(
                {
                    "participant_id": participant_id,
                    "condition": "F2F",
                    "source_file": _relative_source(path, config.data_root),
                    "sample_index": row_index + 1,
                    "time_raw": row.get("rec_time", ""),
                    "timestamp_utc_ms": utc_ms if utc_ms is not None else "",
                    "time_s": time_s,
                    "gaze_valid": _bool_text(valid),
                    "validity_source": validity_source,
                    "gaze_x_px": x if x is not None else "",
                    "gaze_y_px": y if y is not None else "",
                    "gaze_x_norm": _normalise_pixel(x, config.f2f_video_width_px) if x is not None else "",
                    "gaze_y_norm": _normalise_pixel(y, config.f2f_video_height_px) if y is not None else "",
                    "left_pupil_raw": row.get(F2F_LEFT_PUPIL_AREA, ""),
                    "right_pupil_raw": row.get(F2F_RIGHT_PUPIL_AREA, ""),
                    "pupil_definition": "area_device_units",
                    "source_fixation_left": row.get(F2F_LEFT_FIXATION, ""),
                    "source_fixation_right": row.get(F2F_RIGHT_FIXATION, ""),
                    "source_saccade_left": row.get(F2F_LEFT_SACCADE, ""),
                    "source_saccade_right": row.get(F2F_RIGHT_SACCADE, ""),
                }
            )
            records.append(record)

    timing_basis = "UTC milliseconds; rec_time fallback"
    metadata = {
        "source_rows": len(records),
        "zero_pair_rows": zero_pair_rows,
        "missing_gaze_rows": missing_gaze_rows,
        "timing_basis": timing_basis,
        "coordinate_representation": "scene-camera pixels" + (
            " plus normalised coordinates" if config.f2f_video_width_px and config.f2f_video_height_px else ""
        ),
        "notes": (
            "F2F zero-pair validity follows configuration. Pixel coordinates are not converted to visual angle "
            "because camera calibration metadata are unavailable."
        ),
    }
    return records, metadata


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


def _positive_intervals_ms(times: Sequence[float]) -> list[float]:
    return [
        (current - previous) * 1000.0
        for previous, current in zip(times, times[1:])
        if current > previous
    ]


def _finite_times(records: Sequence[dict[str, Any]]) -> list[float]:
    times: list[float] = []
    for row in records:
        value = _float_or_none(row.get("time_s"))
        if value is not None:
            times.append(value)
    return times


def summarise_quality(
    records: Sequence[dict[str, Any]],
    metadata: dict[str, Any],
    resampled: Sequence[dict[str, Any]],
) -> dict[str, Any]:
    if not records:
        raise ValueError("Cannot summarise an empty recording")
    source_times = _finite_times(records)
    valid_records = [row for row in records if _is_true(row.get("gaze_valid"))]
    valid_times = _finite_times(valid_records)
    source_intervals = _positive_intervals_ms(source_times)
    valid_intervals = _positive_intervals_ms(valid_times)

    duplicate_count = sum(1 for previous, current in zip(source_times, source_times[1:]) if current == previous)
    nonmonotonic_count = sum(1 for previous, current in zip(source_times, source_times[1:]) if current < previous)
    valid_gap_count = sum(1 for interval in valid_intervals if interval > 40.0)
    valid_median = statistics.median(valid_intervals) if valid_intervals else None
    resampled_valid = sum(1 for row in resampled if _is_true(row.get("gaze_valid")))

    def display(value: float | None, digits: int = 5) -> float | str:
        return round(value, digits) if value is not None else ""

    return {
        "participant_id": records[0]["participant_id"],
        "condition": records[0]["condition"],
        "source_file": records[0]["source_file"],
        "source_rows": metadata["source_rows"],
        "gaze_coordinate_rows": len(valid_records),
        "raw_row_gaze_presence_ratio": round(len(valid_records) / len(records), 6),
        "duration_s": round(max(source_times) - min(source_times), 5) if source_times else "",
        "timing_basis": metadata["timing_basis"],
        "source_median_interval_ms": display(statistics.median(source_intervals) if source_intervals else None),
        "valid_median_interval_ms": display(valid_median),
        "valid_interval_p05_ms": display(_percentile(valid_intervals, 0.05)),
        "valid_interval_p95_ms": display(_percentile(valid_intervals, 0.95)),
        "estimated_valid_sampling_hz": display(1000.0 / valid_median if valid_median and valid_median > 0 else None),
        "duplicate_source_time_count": duplicate_count,
        "nonmonotonic_source_time_count": nonmonotonic_count,
        "valid_gap_count_over_40ms": valid_gap_count,
        "max_valid_gap_ms": display(max(valid_intervals) if valid_intervals else None),
        "zero_pair_rows": metadata["zero_pair_rows"],
        "missing_gaze_rows": metadata["missing_gaze_rows"],
        "resampled_rows": len(resampled),
        "resampled_valid_rows": resampled_valid,
        "resampled_valid_ratio": round(resampled_valid / len(resampled), 6) if resampled else "",
        "recommended_cross_condition_quality_ratio": (
            round(resampled_valid / len(resampled), 6) if resampled else ""
        ),
        "coordinate_representation": metadata["coordinate_representation"],
        "notes": metadata["notes"],
    }


def resample_nearest(
    records: Sequence[dict[str, Any]],
    target_hz: float,
    max_offset_ms: float,
) -> list[dict[str, Any]]:
    """Match valid samples to a regular grid without interpolation."""
    source = []
    for row in records:
        time_s = _float_or_none(row.get("time_s"))
        if _is_true(row.get("gaze_valid")) and time_s is not None:
            source.append((time_s, row))
    source.sort(key=lambda item: item[0])

    all_times = _finite_times(records)
    if not all_times:
        return []
    duration_s = max(all_times) - min(all_times)
    step_s = 1.0 / target_hz
    grid_count = int(math.floor(duration_s * target_hz + 1e-9)) + 1
    source_times = [item[0] for item in source]
    tolerance_s = max_offset_ms / 1000.0
    output: list[dict[str, Any]] = []

    for grid_index in range(grid_count):
        target_time = grid_index * step_s
        selected: tuple[float, dict[str, Any]] | None = None
        if source:
            insert_at = bisect.bisect_left(source_times, target_time)
            candidates = []
            if insert_at < len(source):
                candidates.append(source[insert_at])
            if insert_at > 0:
                candidates.append(source[insert_at - 1])
            selected = min(candidates, key=lambda item: (abs(item[0] - target_time), item[0]))
            if abs(selected[0] - target_time) > tolerance_s + 1e-12:
                selected = None

        row_out = {field: "" for field in RESAMPLED_FIELDS}
        row_out.update(
            {
                "participant_id": records[0]["participant_id"],
                "condition": records[0]["condition"],
                "target_time_s": round(target_time, 6),
                "gaze_valid": _bool_text(selected is not None),
                "resample_method": "nearest_no_interpolation" if selected is not None else "no_sample_within_tolerance",
            }
        )
        if selected is not None:
            source_time, source_row = selected
            row_out.update(
                {
                    "source_time_s": source_time,
                    "resample_offset_ms": round((source_time - target_time) * 1000.0, 6),
                    "source_sample_index": source_row["sample_index"],
                }
            )
            for field in (
                "gaze_x_px",
                "gaze_y_px",
                "gaze_x_norm",
                "gaze_y_norm",
                "gaze_dir_x",
                "gaze_dir_y",
                "gaze_dir_z",
                "gaze_azimuth_deg",
                "gaze_elevation_deg",
            ):
                row_out[field] = source_row[field]
        output.append(row_out)
    return output


def _write_csv(path: Path, rows: Iterable[dict[str, Any]], fieldnames: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _discover_recordings(config: PipelineConfig) -> Iterator[tuple[str, str, Path]]:
    ar_root = config.data_root / "Augmented Reality"
    f2f_root = config.data_root / "Face-to-Face"
    for path in sorted(ar_root.glob("P*.json")):
        yield path.stem, "AR", path
    for participant_dir in sorted(path for path in f2f_root.glob("P*") if path.is_dir()):
        files = sorted(participant_dir.glob("*CsvData.txt"))
        if len(files) != 1:
            raise ValueError(f"Expected one CsvData.txt in {participant_dir}, found {len(files)}")
        yield participant_dir.name, "F2F", files[0]


def _serialisable_config(config: PipelineConfig) -> dict[str, Any]:
    values = asdict(config)
    values["data_root"] = str(config.data_root)
    values["output_root"] = str(config.output_root)
    return values


def run_pipeline(config: PipelineConfig) -> list[dict[str, Any]]:
    config.validate()
    canonical_dir = config.output_root / "canonical"
    resampled_dir = config.output_root / f"resampled_{config.target_hz:g}hz"
    config.output_root.mkdir(parents=True, exist_ok=True)

    quality_rows: list[dict[str, Any]] = []
    generated_files: list[str] = []

    for participant_id, condition, source_path in _discover_recordings(config):
        print(f"Loading {participant_id} {condition}: {source_path.name}", flush=True)
        if condition == "AR":
            records, metadata = load_ar_file(source_path, participant_id, config)
        else:
            records, metadata = load_f2f_file(source_path, participant_id, config)

        resampled = resample_nearest(records, config.target_hz, config.max_nearest_offset_ms)
        stem = f"{condition}_{participant_id}"
        canonical_path = canonical_dir / f"{stem}_canonical.csv"
        resampled_path = resampled_dir / f"{stem}_resampled.csv"
        _write_csv(canonical_path, records, CANONICAL_FIELDS)
        _write_csv(resampled_path, resampled, RESAMPLED_FIELDS)
        quality_rows.append(summarise_quality(records, metadata, resampled))
        print(
            f"Wrote {participant_id} {condition}: {len(records)} canonical rows, "
            f"{len(resampled)} resampled rows",
            flush=True,
        )
        generated_files.extend(
            [
                canonical_path.relative_to(config.output_root).as_posix(),
                resampled_path.relative_to(config.output_root).as_posix(),
            ]
        )

    quality_path = config.output_root / "quality_summary.csv"
    _write_csv(quality_path, quality_rows, QUALITY_FIELDS)
    generated_files.append(quality_path.relative_to(config.output_root).as_posix())

    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_stage": "week4_load_quality_resample",
        "config": _serialisable_config(config),
        "recording_count": len(quality_rows),
        "generated_files": generated_files,
        "important_limits": [
            "No interpolation is performed.",
            "No fixation or saccade detection is performed.",
            "F2F pixels are not converted to visual angle without camera calibration metadata.",
            "AR azimuth/elevation use provisional configured axis assumptions.",
        ],
    }
    manifest_path = config.output_root / "run_manifest.json"
    with manifest_path.open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)

    return quality_rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the Week 4 gaze-data preparation pipeline.")
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/week4_config.json"),
        help="Path to the JSON configuration file.",
    )
    args = parser.parse_args(argv)
    config = PipelineConfig.from_json(args.config)
    rows = run_pipeline(config)
    print(f"Processed {len(rows)} recordings.")
    print(f"Outputs: {config.output_root}")
    for row in rows:
        print(
            f"{row['participant_id']} {row['condition']}: "
            f"raw_row_gaze_presence={float(row['raw_row_gaze_presence_ratio']):.2%}, "
            f"50hz_coverage={float(row['recommended_cross_condition_quality_ratio']):.2%}"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
