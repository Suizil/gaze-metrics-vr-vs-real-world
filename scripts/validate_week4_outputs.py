"""Read-only consistency checks for generated Week 4 outputs."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def validate(output_root: Path) -> None:
    quality_path = output_root / "quality_summary.csv"
    manifest_path = output_root / "run_manifest.json"
    quality_rows = read_rows(quality_path)
    if len(quality_rows) != 8:
        raise AssertionError(f"Expected 8 quality rows, found {len(quality_rows)}")

    checked_files = 0
    for summary in quality_rows:
        participant = summary["participant_id"]
        condition = summary["condition"]
        stem = f"{condition}_{participant}"
        canonical_path = output_root / "canonical" / f"{stem}_canonical.csv"
        resampled_path = output_root / "resampled_50hz" / f"{stem}_resampled.csv"
        canonical = read_rows(canonical_path)
        resampled = read_rows(resampled_path)

        if len(canonical) != int(summary["source_rows"]):
            raise AssertionError(f"Canonical row mismatch for {stem}")
        if len(resampled) != int(summary["resampled_rows"]):
            raise AssertionError(f"Resampled row mismatch for {stem}")

        target_times = [float(row["target_time_s"]) for row in resampled]
        for previous, current in zip(target_times, target_times[1:]):
            if not math.isclose(current - previous, 0.02, abs_tol=1e-7):
                raise AssertionError(f"Non-50 Hz time step for {stem}: {previous} -> {current}")

        valid_count = sum(row["gaze_valid"].lower() == "true" for row in resampled)
        if valid_count != int(summary["resampled_valid_rows"]):
            raise AssertionError(f"Resampled valid-row mismatch for {stem}")

        for row in resampled:
            if row["gaze_valid"].lower() != "true":
                continue
            if condition == "AR" and not all(row[field] for field in ("gaze_dir_x", "gaze_dir_y", "gaze_dir_z")):
                raise AssertionError(f"Valid AR row lacks direction for {stem}")
            if condition == "F2F" and not all(row[field] for field in ("gaze_x_px", "gaze_y_px")):
                raise AssertionError(f"Valid F2F row lacks pixel coordinates for {stem}")
        checked_files += 2

    with manifest_path.open("r", encoding="utf-8") as handle:
        manifest = json.load(handle)
    if manifest["recording_count"] != 8:
        raise AssertionError("Manifest recording_count is not 8")
    if len(manifest["generated_files"]) != 17:
        raise AssertionError("Manifest should list 16 sample CSVs and one quality CSV")

    print(f"Validated {len(quality_rows)} recordings and {checked_files} sample files.")
    print("All canonical counts, 50 Hz steps, valid coordinates, and manifest entries are consistent.")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("output_root", type=Path, nargs="?", default=Path("derived_data/week4_v2"))
    args = parser.parse_args()
    validate(args.output_root.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
