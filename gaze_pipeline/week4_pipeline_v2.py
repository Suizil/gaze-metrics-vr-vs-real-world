"""Vectorised Week 4 gaze-data cleaning and conservative rate matching.

The source recordings are read-only.  This module uses pandas/NumPy for
explicit, auditable cleaning and writes all derived products to a separate
output directory.  It does not interpolate gaze trajectories or infer
fixations/saccades.
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Sequence

import numpy as np
import pandas as pd
import scipy

from gaze_pipeline.week4_pipeline import (
    CANONICAL_FIELDS,
    F2F_GAZE_X,
    F2F_GAZE_Y,
    F2F_LEFT_FIXATION,
    F2F_LEFT_PUPIL_AREA,
    F2F_LEFT_SACCADE,
    F2F_RIGHT_FIXATION,
    F2F_RIGHT_PUPIL_AREA,
    F2F_RIGHT_SACCADE,
    QUALITY_FIELDS,
    RESAMPLED_FIELDS,
)


AUDIT_FIELDS = [
    "source_gaze_valid",
    "time_valid",
    "cleaning_flags",
    "gaze_vector_norm",
    "left_pupil_valid",
    "right_pupil_valid",
]
CANONICAL_FIELDS_V2 = CANONICAL_FIELDS + AUDIT_FIELDS
RESAMPLED_FIELDS_V2 = RESAMPLED_FIELDS + ["source_cleaning_flags"]
QUALITY_FIELDS_V2 = QUALITY_FIELDS + [
    "time_missing_rows",
    "unique_valid_time_count",
    "cleaned_invalid_rows",
    "out_of_bounds_rows",
    "abnormal_vector_norm_rows",
    "rows_with_cleaning_flags",
]


@dataclass(frozen=True)
class PipelineConfigV2:
    data_root: Path
    output_root: Path
    target_hz: float = 50.0
    max_nearest_offset_ms: float = 10.0
    f2f_zero_pair_is_invalid: bool = True
    f2f_video_width_px: int | None = None
    f2f_video_height_px: int | None = None
    f2f_reject_out_of_bounds: bool = True
    ar_forward_axis: str = "+z"
    ar_vertical_axis: str = "+y"
    ar_unit_vector_tolerance: float = 0.25
    ar_reject_abnormal_vector_norm: bool = False

    @classmethod
    def from_json(cls, config_path: Path) -> "PipelineConfigV2":
        config_path = config_path.resolve()
        with config_path.open("r", encoding="utf-8") as handle:
            raw = json.load(handle)
        base = config_path.parent

        def resolve_path(value: str) -> Path:
            candidate = Path(value)
            return candidate.resolve() if candidate.is_absolute() else (base / candidate).resolve()

        def optional_int(value: Any) -> int | None:
            return None if value is None or value == "" else int(value)

        return cls(
            data_root=resolve_path(raw["data_root"]),
            output_root=resolve_path(raw["output_root"]),
            target_hz=float(raw.get("target_hz", 50.0)),
            max_nearest_offset_ms=float(raw.get("max_nearest_offset_ms", 10.0)),
            f2f_zero_pair_is_invalid=bool(raw.get("f2f_zero_pair_is_invalid", True)),
            f2f_video_width_px=optional_int(raw.get("f2f_video_width_px")),
            f2f_video_height_px=optional_int(raw.get("f2f_video_height_px")),
            f2f_reject_out_of_bounds=bool(raw.get("f2f_reject_out_of_bounds", True)),
            ar_forward_axis=str(raw.get("ar_forward_axis", "+z")),
            ar_vertical_axis=str(raw.get("ar_vertical_axis", "+y")),
            ar_unit_vector_tolerance=float(raw.get("ar_unit_vector_tolerance", 0.25)),
            ar_reject_abnormal_vector_norm=bool(raw.get("ar_reject_abnormal_vector_norm", False)),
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
        if self.ar_unit_vector_tolerance < 0:
            raise ValueError("ar_unit_vector_tolerance must be non-negative")
        for name, extent in (
            ("f2f_video_width_px", self.f2f_video_width_px),
            ("f2f_video_height_px", self.f2f_video_height_px),
        ):
            if extent is not None and extent <= 1:
                raise ValueError(f"{name} must be greater than 1 when supplied")


def _relative_source(path: Path, root: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def _numeric(values: Any) -> pd.Series:
    result = pd.to_numeric(values, errors="coerce")
    return result.replace([np.inf, -np.inf], np.nan)


def _flags(length: int, rules: Sequence[tuple[str, Any]]) -> pd.Series:
    result = np.full(length, "", dtype=object)
    for name, mask in rules:
        selected = np.asarray(mask, dtype=bool)
        result[selected] = np.where(result[selected] == "", name, result[selected] + ";" + name)
    return pd.Series(result, dtype="string")


def _blank_frame(length: int) -> pd.DataFrame:
    return pd.DataFrame({field: pd.Series([pd.NA] * length, dtype="object") for field in CANONICAL_FIELDS_V2})


def _estimate_ar_rate(frame_number: pd.Series, raw_time: pd.Series, fallback_hz: float) -> float:
    usable = pd.DataFrame({"frame": frame_number, "time": raw_time}).dropna()
    if len(usable) < 2:
        return fallback_hz
    frame_span = float(usable.iloc[-1]["frame"] - usable.iloc[0]["frame"])
    time_span = float(usable.iloc[-1]["time"] - usable.iloc[0]["time"])
    if frame_span <= 0 or time_span <= 0:
        return fallback_hz
    estimate = frame_span / time_span
    return estimate if 1.0 <= estimate <= 1000.0 else fallback_hz


def load_ar_dataframe(
    path: Path, participant_id: str, config: PipelineConfigV2
) -> tuple[pd.DataFrame, dict[str, Any]]:
    with path.open("r", encoding="utf-8-sig") as handle:
        payload = json.load(handle)
    frames = payload.get("frameDataArray")
    if not isinstance(frames, list):
        raise ValueError(f"Expected frameDataArray list in {path}")

    length = len(frames)
    eyes = [(frame.get("varjoEyetrackingData") or {}) for frame in frames]
    directions = [(eye.get("gazeForward") or {}) for eye in eyes]
    frame_number = _numeric(pd.Series([frame.get("frameNumber") for frame in frames]))
    raw_time = _numeric(pd.Series([frame.get("time") for frame in frames]))
    x = _numeric(pd.Series([direction.get("x") for direction in directions]))
    y = _numeric(pd.Series([direction.get("y") for direction in directions]))
    z = _numeric(pd.Series([direction.get("z") for direction in directions]))
    status = pd.Series([str(eye.get("status", "")) for eye in eyes], dtype="string")

    rate = _estimate_ar_rate(frame_number, raw_time, config.target_hz)
    fallback_index = pd.Series(np.arange(length), dtype="float64")
    sample_index = frame_number.fillna(fallback_index)
    first_frame = float(sample_index.iloc[0]) if length else 0.0
    time_s = (sample_index - first_frame) / rate

    finite_vector = x.notna() & y.notna() & z.notna()
    vector_norm = np.sqrt(x.pow(2) + y.pow(2) + z.pow(2))
    nonzero_vector = finite_vector & vector_norm.gt(0)
    source_valid = status.eq("Valid")
    abnormal_norm = source_valid & nonzero_vector & vector_norm.sub(1.0).abs().gt(config.ar_unit_vector_tolerance)
    gaze_valid = source_valid & nonzero_vector
    if config.ar_reject_abnormal_vector_norm:
        gaze_valid &= ~abnormal_norm

    forward_z = z if config.ar_forward_axis == "+z" else -z
    vertical_y = y if config.ar_vertical_axis == "+y" else -y
    azimuth = pd.Series(np.degrees(np.arctan2(x, forward_z))).where(gaze_valid)
    elevation = pd.Series(np.degrees(np.arctan2(vertical_y, np.hypot(x, forward_z)))).where(gaze_valid)

    left_pupil = _numeric(pd.Series([
        eye.get("leftPupilDiameterInMM", eye.get("leftPupilSize")) for eye in eyes
    ]))
    right_pupil = _numeric(pd.Series([
        eye.get("rightPupilDiameterInMM", eye.get("rightPupilSize")) for eye in eyes
    ]))
    left_pupil_valid = left_pupil.gt(0) & left_pupil.notna()
    right_pupil_valid = right_pupil.gt(0) & right_pupil.notna()
    time_valid = time_s.notna() & np.isfinite(time_s)
    cleaning_flags = _flags(length, [
        ("invalid_device_status", ~source_valid),
        ("missing_or_nonfinite_gaze_vector", ~finite_vector),
        ("zero_gaze_vector", finite_vector & ~nonzero_vector),
        ("abnormal_gaze_vector_norm", abnormal_norm),
        ("missing_or_nonpositive_left_pupil", ~left_pupil_valid),
        ("missing_or_nonpositive_right_pupil", ~right_pupil_valid),
        ("missing_time", ~time_valid),
    ])

    validity_source = np.select(
        [~source_valid, ~finite_vector, ~nonzero_vector, config.ar_reject_abnormal_vector_norm & abnormal_norm],
        ["invalid_device_status", "missing_or_nonfinite_gaze_vector", "zero_gaze_vector", "abnormal_gaze_vector_norm"],
        default="valid_status_and_vector",
    )

    output = _blank_frame(length)
    values: dict[str, Any] = {
        "participant_id": participant_id,
        "condition": "AR",
        "source_file": _relative_source(path, config.data_root),
        "sample_index": sample_index.astype("Int64"),
        "time_raw": pd.Series([frame.get("time", pd.NA) for frame in frames]),
        "timestamp_utc_ms": (raw_time * 1000).round().astype("Int64"),
        "time_s": time_s,
        "gaze_valid": gaze_valid,
        "source_gaze_valid": source_valid,
        "time_valid": time_valid,
        "validity_source": validity_source,
        "cleaning_flags": cleaning_flags,
        "gaze_dir_x": x,
        "gaze_dir_y": y,
        "gaze_dir_z": z,
        "gaze_vector_norm": vector_norm,
        "gaze_azimuth_deg": azimuth,
        "gaze_elevation_deg": elevation,
        "left_pupil_raw": left_pupil,
        "right_pupil_raw": right_pupil,
        "pupil_definition": "diameter_or_device_size_raw",
        "left_pupil_valid": left_pupil_valid,
        "right_pupil_valid": right_pupil_valid,
        "left_eye_status": pd.Series([eye.get("leftStatus", pd.NA) for eye in eyes]),
        "right_eye_status": pd.Series([eye.get("rightStatus", pd.NA) for eye in eyes]),
        "avatar_visible": pd.Series([bool(frame.get("avatarVisible", False)) for frame in frames]),
        "avatar_is_talking": pd.Series([bool(frame.get("avatarIsTalking", False)) for frame in frames]),
        "segment_name": pd.Series([frame.get("segmentName", pd.NA) for frame in frames]),
    }
    for field, value in values.items():
        output[field] = value

    metadata = {
        "source_rows": length,
        "zero_pair_rows": 0,
        "missing_gaze_rows": int((~finite_vector).sum()),
        "timing_basis": f"frameNumber / estimated {rate:.5f} Hz",
        "coordinate_representation": "3D direction plus provisional azimuth/elevation",
        "notes": (
            "AR angles use configured axes. Abnormal vector norms are flagged"
            + (" and rejected." if config.ar_reject_abnormal_vector_norm else " but not rejected.")
        ),
    }
    return output, metadata


def _read_f2f_source(path: Path) -> pd.DataFrame:
    header = pd.read_csv(path, sep="\t", encoding="utf-8-sig", nrows=0).columns.tolist()
    required = {"rec_time", "UTC", F2F_GAZE_X, F2F_GAZE_Y}
    missing = required.difference(header)
    if missing:
        raise ValueError(f"Required F2F columns are missing in {path}: {sorted(missing)}")
    optional = {
        F2F_LEFT_PUPIL_AREA,
        F2F_RIGHT_PUPIL_AREA,
        F2F_LEFT_FIXATION,
        F2F_RIGHT_FIXATION,
        F2F_LEFT_SACCADE,
        F2F_RIGHT_SACCADE,
    }
    usecols = [name for name in header if name in required | optional]
    return pd.read_csv(
        path,
        sep="\t",
        encoding="utf-8-sig",
        usecols=usecols,
        dtype="string",
        keep_default_na=False,
    )


def load_f2f_dataframe(
    path: Path, participant_id: str, config: PipelineConfigV2
) -> tuple[pd.DataFrame, dict[str, Any]]:
    raw = _read_f2f_source(path)
    length = len(raw)
    utc_ms = _numeric(raw["UTC"])
    rec_delta = pd.to_timedelta(raw["rec_time"], errors="coerce").dt.total_seconds()
    first_utc = utc_ms.dropna().iloc[0] if utc_ms.notna().any() else np.nan
    first_rec = rec_delta.dropna().iloc[0] if rec_delta.notna().any() else np.nan
    utc_relative = (utc_ms - first_utc) / 1000.0
    rec_relative = rec_delta - first_rec
    time_s = utc_relative.where(utc_ms.notna(), rec_relative)
    time_valid = time_s.notna() & np.isfinite(time_s)

    x = _numeric(raw[F2F_GAZE_X])
    y = _numeric(raw[F2F_GAZE_Y])
    x_present = x.notna()
    y_present = y.notna()
    coordinates_present = x_present & y_present
    partial_coordinates = x_present ^ y_present
    zero_pair = coordinates_present & x.eq(0) & y.eq(0)

    out_of_bounds = pd.Series(False, index=raw.index)
    if config.f2f_video_width_px is not None:
        out_of_bounds |= x.lt(0) | x.ge(config.f2f_video_width_px)
    if config.f2f_video_height_px is not None:
        out_of_bounds |= y.lt(0) | y.ge(config.f2f_video_height_px)
    out_of_bounds &= coordinates_present

    source_valid = coordinates_present
    gaze_valid = coordinates_present.copy()
    if config.f2f_zero_pair_is_invalid:
        gaze_valid &= ~zero_pair
    if config.f2f_reject_out_of_bounds:
        gaze_valid &= ~out_of_bounds

    left_pupil = _numeric(raw.get(F2F_LEFT_PUPIL_AREA, pd.Series(pd.NA, index=raw.index)))
    right_pupil = _numeric(raw.get(F2F_RIGHT_PUPIL_AREA, pd.Series(pd.NA, index=raw.index)))
    left_pupil_valid = left_pupil.gt(0) & left_pupil.notna()
    right_pupil_valid = right_pupil.gt(0) & right_pupil.notna()
    cleaning_flags = _flags(length, [
        ("missing_gaze_coordinates", ~coordinates_present),
        ("partial_gaze_coordinates", partial_coordinates),
        ("zero_pair", zero_pair),
        ("out_of_bounds", out_of_bounds),
        ("missing_or_nonpositive_left_pupil", ~left_pupil_valid),
        ("missing_or_nonpositive_right_pupil", ~right_pupil_valid),
        ("missing_time", ~time_valid),
    ])
    validity_source = np.select(
        [~coordinates_present, config.f2f_zero_pair_is_invalid & zero_pair, config.f2f_reject_out_of_bounds & out_of_bounds],
        ["missing_gaze_coordinates", "zero_pair_configured_invalid", "out_of_bounds_configured_invalid"],
        default="finite_gaze_coordinates",
    )

    output = _blank_frame(length)
    output["participant_id"] = participant_id
    output["condition"] = "F2F"
    output["source_file"] = _relative_source(path, config.data_root)
    output["sample_index"] = pd.Series(np.arange(1, length + 1), dtype="Int64")
    output["time_raw"] = raw["rec_time"]
    output["timestamp_utc_ms"] = utc_ms.round().astype("Int64")
    output["time_s"] = time_s
    output["gaze_valid"] = gaze_valid
    output["source_gaze_valid"] = source_valid
    output["time_valid"] = time_valid
    output["validity_source"] = validity_source
    output["cleaning_flags"] = cleaning_flags
    output["gaze_x_px"] = x
    output["gaze_y_px"] = y
    if config.f2f_video_width_px is not None:
        output["gaze_x_norm"] = 2.0 * x / (config.f2f_video_width_px - 1) - 1.0
    if config.f2f_video_height_px is not None:
        output["gaze_y_norm"] = 2.0 * y / (config.f2f_video_height_px - 1) - 1.0
    output["left_pupil_raw"] = left_pupil
    output["right_pupil_raw"] = right_pupil
    output["pupil_definition"] = "area_device_units"
    output["left_pupil_valid"] = left_pupil_valid
    output["right_pupil_valid"] = right_pupil_valid
    for source_name, target_name in (
        (F2F_LEFT_FIXATION, "source_fixation_left"),
        (F2F_RIGHT_FIXATION, "source_fixation_right"),
        (F2F_LEFT_SACCADE, "source_saccade_left"),
        (F2F_RIGHT_SACCADE, "source_saccade_right"),
    ):
        if source_name in raw:
            output[target_name] = raw[source_name]

    metadata = {
        "source_rows": length,
        "zero_pair_rows": int(zero_pair.sum()),
        "missing_gaze_rows": int((~coordinates_present).sum()),
        "timing_basis": "UTC milliseconds; rec_time fallback",
        "coordinate_representation": "scene-camera pixels" + (
            " plus normalised coordinates"
            if config.f2f_video_width_px and config.f2f_video_height_px
            else ""
        ),
        "notes": (
            "F2F zero-pair and bounds validity follow configuration. Pixels are not converted "
            "to visual angle without camera calibration metadata."
        ),
    }
    return output, metadata


def resample_nearest_dataframe(
    records: pd.DataFrame, target_hz: float, max_offset_ms: float
) -> pd.DataFrame:
    """Vectorised nearest-neighbour matching with deterministic earlier-sample ties."""
    finite_times = _numeric(records["time_s"]).dropna()
    if finite_times.empty:
        return pd.DataFrame(columns=RESAMPLED_FIELDS_V2)
    duration_s = float(finite_times.max() - finite_times.min())
    grid_count = int(math.floor(duration_s * target_hz + 1e-9)) + 1
    target_times = np.arange(grid_count, dtype=float) / target_hz

    source = records.loc[records["gaze_valid"].astype(bool)].copy()
    source["time_s"] = _numeric(source["time_s"])
    source = source.dropna(subset=["time_s"]).sort_values(["time_s", "sample_index"], kind="stable")
    output = pd.DataFrame({
        "participant_id": records.iloc[0]["participant_id"],
        "condition": records.iloc[0]["condition"],
        "target_time_s": np.round(target_times, 6),
    })
    output["gaze_valid"] = False
    output["resample_method"] = "no_sample_within_tolerance"
    for field in RESAMPLED_FIELDS_V2:
        if field not in output:
            output[field] = pd.NA

    if source.empty:
        return output[RESAMPLED_FIELDS_V2]

    source_times = source["time_s"].to_numpy(dtype=float)
    insert = np.searchsorted(source_times, target_times, side="left")
    upper = np.clip(insert, 0, len(source_times) - 1)
    lower = np.clip(insert - 1, 0, len(source_times) - 1)
    lower_distance = np.abs(source_times[lower] - target_times)
    upper_distance = np.abs(source_times[upper] - target_times)
    choose_lower = (lower_distance < upper_distance) | np.isclose(
        lower_distance, upper_distance, rtol=0.0, atol=1e-12
    )
    chosen = np.where(choose_lower, lower, upper)
    offsets = source_times[chosen] - target_times
    accepted = np.abs(offsets) <= max_offset_ms / 1000.0 + 1e-12
    accepted_positions = np.flatnonzero(accepted)
    selected = source.iloc[chosen[accepted]].reset_index(drop=True)

    output.loc[accepted, "gaze_valid"] = True
    output.loc[accepted, "resample_method"] = "nearest_no_interpolation"
    output.loc[accepted, "source_time_s"] = source_times[chosen[accepted]]
    output.loc[accepted, "resample_offset_ms"] = np.round(offsets[accepted] * 1000.0, 6)
    output.loc[accepted, "source_sample_index"] = selected["sample_index"].to_numpy()
    copy_fields = [
        "gaze_x_px", "gaze_y_px", "gaze_x_norm", "gaze_y_norm",
        "gaze_dir_x", "gaze_dir_y", "gaze_dir_z", "gaze_azimuth_deg", "gaze_elevation_deg",
    ]
    for field in copy_fields:
        output.loc[accepted_positions, field] = selected[field].to_numpy()
    output.loc[accepted_positions, "source_cleaning_flags"] = selected["cleaning_flags"].to_numpy()
    return output[RESAMPLED_FIELDS_V2]


def _positive_intervals_ms(values: pd.Series) -> np.ndarray:
    times = _numeric(values).dropna().to_numpy(dtype=float)
    intervals = np.diff(times) * 1000.0
    return intervals[intervals > 0]


def summarise_quality_dataframe(
    records: pd.DataFrame, metadata: dict[str, Any], resampled: pd.DataFrame
) -> dict[str, Any]:
    if records.empty:
        raise ValueError("Cannot summarise an empty recording")
    source_times = _numeric(records["time_s"]).dropna()
    valid = records.loc[records["gaze_valid"].astype(bool)]
    valid_times = _numeric(valid["time_s"]).dropna()
    source_intervals = _positive_intervals_ms(source_times)
    valid_intervals = _positive_intervals_ms(valid_times)
    source_diffs = np.diff(source_times.to_numpy(dtype=float))
    valid_count = len(valid)
    resampled_valid = int(resampled["gaze_valid"].astype(bool).sum()) if not resampled.empty else 0

    def display(value: float | None, digits: int = 5) -> float | str:
        return round(float(value), digits) if value is not None and np.isfinite(value) else ""

    valid_median = float(np.median(valid_intervals)) if valid_intervals.size else None
    result = {
        "participant_id": records.iloc[0]["participant_id"],
        "condition": records.iloc[0]["condition"],
        "source_file": records.iloc[0]["source_file"],
        "source_rows": metadata["source_rows"],
        "gaze_coordinate_rows": valid_count,
        "raw_row_gaze_presence_ratio": round(valid_count / len(records), 6),
        "duration_s": round(float(source_times.max() - source_times.min()), 5) if not source_times.empty else "",
        "timing_basis": metadata["timing_basis"],
        "source_median_interval_ms": display(np.median(source_intervals) if source_intervals.size else None),
        "valid_median_interval_ms": display(valid_median),
        "valid_interval_p05_ms": display(np.quantile(valid_intervals, 0.05) if valid_intervals.size else None),
        "valid_interval_p95_ms": display(np.quantile(valid_intervals, 0.95) if valid_intervals.size else None),
        "estimated_valid_sampling_hz": display(1000.0 / valid_median if valid_median and valid_median > 0 else None),
        "duplicate_source_time_count": int(np.count_nonzero(source_diffs == 0)),
        "nonmonotonic_source_time_count": int(np.count_nonzero(source_diffs < 0)),
        "valid_gap_count_over_40ms": int(np.count_nonzero(valid_intervals > 40.0)),
        "max_valid_gap_ms": display(valid_intervals.max() if valid_intervals.size else None),
        "zero_pair_rows": metadata["zero_pair_rows"],
        "missing_gaze_rows": metadata["missing_gaze_rows"],
        "resampled_rows": len(resampled),
        "resampled_valid_rows": resampled_valid,
        "resampled_valid_ratio": round(resampled_valid / len(resampled), 6) if len(resampled) else "",
        "recommended_cross_condition_quality_ratio": round(resampled_valid / len(resampled), 6) if len(resampled) else "",
        "coordinate_representation": metadata["coordinate_representation"],
        "notes": metadata["notes"],
        "time_missing_rows": int((~records["time_valid"].astype(bool)).sum()),
        "unique_valid_time_count": int(valid_times.nunique()),
        "cleaned_invalid_rows": int((~records["gaze_valid"].astype(bool)).sum()),
        "out_of_bounds_rows": int(records["cleaning_flags"].fillna("").str.contains(r"(?:^|;)out_of_bounds(?:;|$)", regex=True).sum()),
        "abnormal_vector_norm_rows": int(records["cleaning_flags"].fillna("").str.contains(r"(?:^|;)abnormal_gaze_vector_norm(?:;|$)", regex=True).sum()),
        "rows_with_cleaning_flags": int(records["cleaning_flags"].fillna("").ne("").sum()),
    }
    return result


def _discover_recordings(config: PipelineConfigV2) -> Iterator[tuple[str, str, Path]]:
    for path in sorted((config.data_root / "Augmented Reality").glob("P*.json")):
        yield path.stem, "AR", path
    f2f_root = config.data_root / "Face-to-Face"
    for participant_dir in sorted(path for path in f2f_root.glob("P*") if path.is_dir()):
        files = sorted(participant_dir.glob("*CsvData.txt"))
        if len(files) != 1:
            raise ValueError(f"Expected one CsvData.txt in {participant_dir}, found {len(files)}")
        yield participant_dir.name, "F2F", files[0]


def _serialisable_config(config: PipelineConfigV2) -> dict[str, Any]:
    values = asdict(config)
    values["data_root"] = str(config.data_root)
    values["output_root"] = str(config.output_root)
    return values


def _write_dataframe(path: Path, frame: pd.DataFrame, columns: Sequence[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    output = frame.reindex(columns=columns).copy()
    for column in output.select_dtypes(include=["bool"]).columns:
        output[column] = output[column].map({True: "true", False: "false"})
    output.to_csv(path, index=False, encoding="utf-8-sig", na_rep="", float_format="%.10g")


def run_pipeline_v2(config: PipelineConfigV2) -> list[dict[str, Any]]:
    config.validate()
    canonical_dir = config.output_root / "canonical"
    resampled_dir = config.output_root / f"resampled_{config.target_hz:g}hz"
    config.output_root.mkdir(parents=True, exist_ok=True)
    quality_rows: list[dict[str, Any]] = []
    generated_files: list[str] = []

    for participant_id, condition, source_path in _discover_recordings(config):
        print(f"Loading {participant_id} {condition}: {source_path.name}", flush=True)
        if condition == "AR":
            records, metadata = load_ar_dataframe(source_path, participant_id, config)
        else:
            records, metadata = load_f2f_dataframe(source_path, participant_id, config)
        resampled = resample_nearest_dataframe(records, config.target_hz, config.max_nearest_offset_ms)
        stem = f"{condition}_{participant_id}"
        canonical_path = canonical_dir / f"{stem}_canonical.csv"
        resampled_path = resampled_dir / f"{stem}_resampled.csv"
        _write_dataframe(canonical_path, records, CANONICAL_FIELDS_V2)
        _write_dataframe(resampled_path, resampled, RESAMPLED_FIELDS_V2)
        quality_rows.append(summarise_quality_dataframe(records, metadata, resampled))
        print(f"Wrote {participant_id} {condition}: {len(records)} canonical rows, {len(resampled)} resampled rows", flush=True)
        generated_files.extend([
            canonical_path.relative_to(config.output_root).as_posix(),
            resampled_path.relative_to(config.output_root).as_posix(),
        ])

    quality = pd.DataFrame(quality_rows, columns=QUALITY_FIELDS_V2)
    quality_path = config.output_root / "quality_summary.csv"
    _write_dataframe(quality_path, quality, QUALITY_FIELDS_V2)
    generated_files.append(quality_path.relative_to(config.output_root).as_posix())
    manifest = {
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "pipeline_stage": "week4_vectorised_clean_quality_resample_v2",
        "implementation": {"pandas": pd.__version__, "numpy": np.__version__, "scipy": scipy.__version__},
        "config": _serialisable_config(config),
        "recording_count": len(quality_rows),
        "generated_files": generated_files,
        "important_limits": [
            "No gaze interpolation is performed.",
            "No fixation or saccade detection is performed.",
            "Pupil validity flags do not invalidate otherwise valid gaze coordinates.",
            "F2F pixels are not converted to visual angle without camera calibration metadata.",
            "AR azimuth/elevation and vector-norm checks use provisional configured assumptions.",
        ],
    }
    with (config.output_root / "run_manifest.json").open("w", encoding="utf-8") as handle:
        json.dump(manifest, handle, ensure_ascii=False, indent=2)
    return quality_rows


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the vectorised Week 4 gaze cleaning pipeline.")
    parser.add_argument("--config", type=Path, default=Path("config/week4_config_v2.json"))
    args = parser.parse_args(argv)
    config = PipelineConfigV2.from_json(args.config)
    rows = run_pipeline_v2(config)
    print(f"Processed {len(rows)} recordings.")
    print(f"Outputs: {config.output_root}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
