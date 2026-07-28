import csv
import json
import tempfile
import unittest
from pathlib import Path

from gaze_pipeline.week4_pipeline import (
    F2F_GAZE_X,
    F2F_GAZE_Y,
    PipelineConfig,
    load_ar_file,
    load_f2f_file,
    parse_rec_time,
    resample_nearest,
    summarise_quality,
)


class Week4PipelineTests(unittest.TestCase):
    def test_parse_rec_time(self):
        self.assertAlmostEqual(parse_rec_time("01:02:03.500"), 3723.5)
        self.assertIsNone(parse_rec_time("bad"))
        self.assertIsNone(parse_rec_time(""))

    def test_ar_loader_uses_frame_number_timeline_and_validity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            ar_dir = root / "Augmented Reality"
            ar_dir.mkdir()
            source = ar_dir / "P2.json"
            payload = {
                "frameDataArray": [
                    {
                        "time": 100,
                        "frameNumber": 1,
                        "avatarVisible": True,
                        "avatarIsTalking": False,
                        "segmentName": "None",
                        "varjoEyetrackingData": {
                            "gazeForward": {"x": 0, "y": 0, "z": 1},
                            "status": "Valid",
                            "leftStatus": "Tracked",
                            "rightStatus": "Tracked",
                        },
                    },
                    {
                        "time": 100,
                        "frameNumber": 2,
                        "varjoEyetrackingData": {
                            "gazeForward": {"x": 0, "y": 0, "z": 0},
                            "status": "Invalid",
                        },
                    },
                ]
            }
            source.write_text(json.dumps(payload), encoding="utf-8")
            config = PipelineConfig(root, root / "out", target_hz=50.0)

            rows, metadata = load_ar_file(source, "P2", config)

            self.assertEqual(rows[0]["gaze_valid"], "true")
            self.assertAlmostEqual(rows[0]["gaze_azimuth_deg"], 0.0)
            self.assertAlmostEqual(rows[1]["time_s"], 0.02)
            self.assertEqual(rows[1]["gaze_valid"], "false")
            self.assertEqual(metadata["source_rows"], 2)

    def test_f2f_loader_distinguishes_missing_zero_and_valid_rows(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            f2f_dir = root / "Face-to-Face" / "P2"
            f2f_dir.mkdir(parents=True)
            source = f2f_dir / "P2_CsvData.txt"
            fieldnames = ["rec_time", "UTC", F2F_GAZE_X, F2F_GAZE_Y]
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=fieldnames, delimiter="\t")
                writer.writeheader()
                writer.writerow({"rec_time": "00:00:00.000", "UTC": "1000", F2F_GAZE_X: "", F2F_GAZE_Y: ""})
                writer.writerow({"rec_time": "00:00:00.010", "UTC": "1010", F2F_GAZE_X: "0", F2F_GAZE_Y: "0"})
                writer.writerow({"rec_time": "00:00:00.020", "UTC": "1020", F2F_GAZE_X: "10", F2F_GAZE_Y: "20"})
            config = PipelineConfig(root, root / "out", f2f_zero_pair_is_invalid=True)

            rows, metadata = load_f2f_file(source, "P2", config)

            self.assertEqual([row["gaze_valid"] for row in rows], ["false", "false", "true"])
            self.assertEqual(metadata["missing_gaze_rows"], 1)
            self.assertEqual(metadata["zero_pair_rows"], 1)
            self.assertAlmostEqual(rows[2]["time_s"], 0.02)

    def test_resampling_uses_nearest_valid_sample_without_interpolation(self):
        records = [
            {"participant_id": "P2", "condition": "F2F", "sample_index": 1, "time_s": 0.0, "gaze_valid": "true", "gaze_x_px": 10, "gaze_y_px": 20, "gaze_x_norm": "", "gaze_y_norm": "", "gaze_dir_x": "", "gaze_dir_y": "", "gaze_dir_z": "", "gaze_azimuth_deg": "", "gaze_elevation_deg": ""},
            {"participant_id": "P2", "condition": "F2F", "sample_index": 2, "time_s": 0.02, "gaze_valid": "false", "gaze_x_px": "", "gaze_y_px": "", "gaze_x_norm": "", "gaze_y_norm": "", "gaze_dir_x": "", "gaze_dir_y": "", "gaze_dir_z": "", "gaze_azimuth_deg": "", "gaze_elevation_deg": ""},
            {"participant_id": "P2", "condition": "F2F", "sample_index": 3, "time_s": 0.04, "gaze_valid": "true", "gaze_x_px": 30, "gaze_y_px": 40, "gaze_x_norm": "", "gaze_y_norm": "", "gaze_dir_x": "", "gaze_dir_y": "", "gaze_dir_z": "", "gaze_azimuth_deg": "", "gaze_elevation_deg": ""},
        ]

        output = resample_nearest(records, target_hz=50.0, max_offset_ms=5.0)

        self.assertEqual(len(output), 3)
        self.assertEqual([row["gaze_valid"] for row in output], ["true", "false", "true"])
        self.assertEqual(output[1]["resample_method"], "no_sample_within_tolerance")

    def test_quality_summary_uses_valid_stream_for_sampling_rate(self):
        records = [
            {"participant_id": "P2", "condition": "F2F", "source_file": "x.txt", "time_s": 0.0, "gaze_valid": "true"},
            {"participant_id": "P2", "condition": "F2F", "source_file": "x.txt", "time_s": 0.005, "gaze_valid": "false"},
            {"participant_id": "P2", "condition": "F2F", "source_file": "x.txt", "time_s": 0.02, "gaze_valid": "true"},
        ]
        metadata = {
            "source_rows": 3,
            "zero_pair_rows": 0,
            "missing_gaze_rows": 1,
            "timing_basis": "UTC",
            "coordinate_representation": "pixels",
            "notes": "",
        }
        resampled = [{"gaze_valid": "true"}, {"gaze_valid": "false"}]

        summary = summarise_quality(records, metadata, resampled)

        self.assertAlmostEqual(summary["valid_median_interval_ms"], 20.0)
        self.assertAlmostEqual(summary["estimated_valid_sampling_hz"], 50.0)
        self.assertAlmostEqual(summary["raw_row_gaze_presence_ratio"], 2 / 3, places=6)
        self.assertAlmostEqual(summary["recommended_cross_condition_quality_ratio"], 0.5, places=6)


if __name__ == "__main__":
    unittest.main()
