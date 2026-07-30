"""Read-only consistency checks for Week 6 detector-validation outputs."""

from __future__ import annotations

import csv
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "derived_data" / "week6"


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def require_unique(rows: list[dict[str, str]], fields: tuple[str, ...], label: str) -> None:
    keys = {tuple(row[field] for field in fields) for row in rows}
    if len(keys) != len(rows):
        raise AssertionError(f"{label} contains duplicate keys for {fields}")


def main() -> int:
    speed = read_rows(OUTPUT / "speed_distribution_summary.csv")
    label_quality = read_rows(OUTPUT / "device_label_quality_summary.csv")
    ivt_by_recording = read_rows(OUTPUT / "ivt_label_agreement_by_recording.csv")
    ivt_aggregate = read_rows(OUTPUT / "ivt_label_agreement_aggregate.csv")
    idt_overlap = read_rows(OUTPUT / "idt_fixation_overlap.csv")
    smoothing = read_rows(OUTPUT / "smoothing_impact_summary.csv")

    expected_counts = {
        "speed rows": (len(speed), 16),
        "device-label rows": (len(label_quality), 4),
        "I-VT recording rows": (len(ivt_by_recording), 24),
        "I-VT aggregate rows": (len(ivt_aggregate), 6),
        "I-DT overlap rows": (len(idt_overlap), 24),
        "smoothing-impact rows": (len(smoothing), 8),
    }
    for label, (actual, expected) in expected_counts.items():
        if actual != expected:
            raise AssertionError(f"Expected {expected} {label}, found {actual}")

    require_unique(speed, ("condition", "participant_id", "smoothing_mode"), "Speed summary")
    require_unique(label_quality, ("participant_id",), "Device-label summary")
    require_unique(
        ivt_by_recording,
        ("participant_id", "smoothing_mode", "velocity_threshold_deg_s"),
        "I-VT recording summary",
    )
    require_unique(
        ivt_aggregate,
        ("smoothing_mode", "velocity_threshold_deg_s"),
        "I-VT aggregate summary",
    )
    require_unique(
        idt_overlap,
        ("participant_id", "smoothing_mode", "dispersion_threshold_deg"),
        "I-DT overlap summary",
    )
    require_unique(smoothing, ("condition", "participant_id"), "Smoothing summary")

    for row in label_quality:
        valid = int(row["angular_valid_samples"])
        parts = sum(
            int(row[field])
            for field in (
                "device_fixation_samples",
                "device_saccade_samples",
                "device_conflict_samples",
                "device_unlabelled_samples",
            )
        )
        if valid != parts:
            raise AssertionError(f"Device-label partition mismatch for {row['participant_id']}")
        if int(row["usable_device_label_samples"]) != (
            int(row["device_fixation_samples"]) + int(row["device_saccade_samples"])
        ):
            raise AssertionError(f"Usable label mismatch for {row['participant_id']}")

    for row in ivt_aggregate:
        if int(row["participant_count"]) != 4:
            raise AssertionError("Every aggregate I-VT row must include four F2F participants")
        for field in ("accuracy", "balanced_accuracy", "fixation_f1", "saccade_f1"):
            value = float(row[field])
            if not 0.0 <= value <= 1.0:
                raise AssertionError(f"Metric outside [0, 1]: {field}={value}")

    with (OUTPUT / "detector_decision.json").open("r", encoding="utf-8") as handle:
        decision = json.load(handle)
    with (OUTPUT / "run_manifest.json").open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)

    if decision["status"] != "not_frozen_pending_supervisor_review":
        raise AssertionError("Week 6 decision must remain explicitly not frozen")
    if manifest["recording_count"] != 8 or manifest["f2f_recording_count"] != 4:
        raise AssertionError("Manifest recording counts do not match the dataset")
    if manifest["decision"] != decision:
        raise AssertionError("Manifest decision does not match detector_decision.json")
    for field in ("angular_input_root", "canonical_input_root", "output_root"):
        if Path(manifest["config"][field]).is_absolute():
            raise AssertionError(f"Manifest path must be repository-relative: {field}")

    print("Validated all Week 6 tables: 16 speed rows, 4 label-quality rows, and 54 detector rows.")
    print("Decision remains not frozen pending supervisor review.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
