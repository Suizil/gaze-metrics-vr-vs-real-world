import csv
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from gaze_pipeline.week4_pipeline import F2F_GAZE_X, F2F_GAZE_Y
from gaze_pipeline.week4_pipeline_v2 import (
    PipelineConfigV2,
    load_ar_dataframe,
    load_f2f_dataframe,
    resample_nearest_dataframe,
    summarise_quality_dataframe,
)


class Week4PipelineV2Tests(unittest.TestCase):
    def test_ar_loader_reads_real_pupil_size_keys_and_audits_vector_norm(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "Augmented Reality" / "P2.json"
            source.parent.mkdir()
            source.write_text(
                json.dumps(
                    {
                        "frameDataArray": [
                            {
                                "time": 100,
                                "frameNumber": 1,
                                "varjoEyetrackingData": {
                                    "gazeForward": {"x": 0, "y": 0, "z": 1},
                                    "status": "Valid",
                                    "leftPupilSize": 3.1,
                                    "rightPupilSize": 3.2,
                                },
                            },
                            {
                                "time": 100,
                                "frameNumber": 2,
                                "varjoEyetrackingData": {
                                    "gazeForward": {"x": 0, "y": 0, "z": 2},
                                    "status": "Valid",
                                    "leftPupilSize": 0,
                                    "rightPupilSize": 3.0,
                                },
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            config = PipelineConfigV2(root, root / "out", target_hz=50)

            rows, metadata = load_ar_dataframe(source, "P2", config)

            self.assertEqual(metadata["source_rows"], 2)
            self.assertAlmostEqual(float(rows.loc[0, "left_pupil_raw"]), 3.1)
            self.assertTrue(bool(rows.loc[0, "left_pupil_valid"]))
            self.assertIn("abnormal_gaze_vector_norm", rows.loc[1, "cleaning_flags"])
            self.assertTrue(bool(rows.loc[1, "gaze_valid"]))

    def test_ar_abnormal_norm_can_be_configured_as_invalid(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "Augmented Reality" / "P2.json"
            source.parent.mkdir()
            source.write_text(
                json.dumps({"frameDataArray": [{
                    "time": 100,
                    "frameNumber": 1,
                    "varjoEyetrackingData": {
                        "gazeForward": {"x": 0, "y": 0, "z": 2},
                        "status": "Valid",
                    },
                }]}),
                encoding="utf-8",
            )
            config = PipelineConfigV2(root, root / "out", ar_reject_abnormal_vector_norm=True)

            rows, _ = load_ar_dataframe(source, "P2", config)

            self.assertFalse(bool(rows.loc[0, "gaze_valid"]))
            self.assertEqual(rows.loc[0, "validity_source"], "abnormal_gaze_vector_norm")

    def test_f2f_loader_keeps_reason_flags_separate_from_final_validity(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "Face-to-Face" / "P2" / "P2_CsvData.txt"
            source.parent.mkdir(parents=True)
            with source.open("w", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(
                    handle,
                    fieldnames=["rec_time", "UTC", F2F_GAZE_X, F2F_GAZE_Y],
                    delimiter="\t",
                )
                writer.writeheader()
                writer.writerow({"rec_time": "00:00:00.000", "UTC": 1000, F2F_GAZE_X: "", F2F_GAZE_Y: ""})
                writer.writerow({"rec_time": "00:00:00.020", "UTC": 1020, F2F_GAZE_X: 0, F2F_GAZE_Y: 0})
                writer.writerow({"rec_time": "00:00:00.040", "UTC": 1040, F2F_GAZE_X: 20, F2F_GAZE_Y: 10})
            config = PipelineConfigV2(root, root / "out")

            rows, metadata = load_f2f_dataframe(source, "P2", config)

            self.assertEqual(rows["gaze_valid"].tolist(), [False, False, True])
            self.assertIn("missing_gaze_coordinates", rows.loc[0, "cleaning_flags"])
            self.assertIn("zero_pair", rows.loc[1, "cleaning_flags"])
            self.assertEqual(metadata["missing_gaze_rows"], 1)

    def test_f2f_bounds_are_only_enforced_when_dimensions_are_known(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            source = root / "Face-to-Face" / "P2" / "P2_CsvData.txt"
            source.parent.mkdir(parents=True)
            source.write_text(
                f"rec_time\tUTC\t{F2F_GAZE_X}\t{F2F_GAZE_Y}\n"
                "00:00:00.000\t1000\t120\t20\n",
                encoding="utf-8",
            )
            config = PipelineConfigV2(root, root / "out", f2f_video_width_px=100, f2f_video_height_px=50)

            rows, _ = load_f2f_dataframe(source, "P2", config)

            self.assertFalse(bool(rows.loc[0, "gaze_valid"]))
            self.assertIn("out_of_bounds", rows.loc[0, "cleaning_flags"])

    def test_vectorised_resampler_uses_earlier_sample_for_exact_tie(self):
        import pandas as pd

        records = pd.DataFrame([
            {"participant_id": "P2", "condition": "F2F", "sample_index": 1, "time_s": 0.01,
             "gaze_valid": True, "gaze_x_px": 10, "gaze_y_px": 20, "cleaning_flags": ""},
            {"participant_id": "P2", "condition": "F2F", "sample_index": 2, "time_s": 0.03,
             "gaze_valid": True, "gaze_x_px": 30, "gaze_y_px": 40, "cleaning_flags": ""},
        ])
        for field in (
            "gaze_x_norm", "gaze_y_norm", "gaze_dir_x", "gaze_dir_y", "gaze_dir_z",
            "gaze_azimuth_deg", "gaze_elevation_deg",
        ):
            records[field] = np.nan

        output = resample_nearest_dataframe(records, target_hz=50, max_offset_ms=10)

        self.assertEqual(float(output.loc[1, "target_time_s"]), 0.02)
        self.assertEqual(float(output.loc[1, "gaze_x_px"]), 10)
        self.assertEqual(float(output.loc[1, "resample_offset_ms"]), -10)

    def test_quality_summary_reports_new_audit_counts(self):
        import pandas as pd

        records = pd.DataFrame([
            {"participant_id": "P2", "condition": "AR", "source_file": "P2.json", "time_s": 0.0,
             "time_valid": True, "gaze_valid": True, "cleaning_flags": ""},
            {"participant_id": "P2", "condition": "AR", "source_file": "P2.json", "time_s": 0.02,
             "time_valid": True, "gaze_valid": False, "cleaning_flags": "abnormal_gaze_vector_norm"},
        ])
        metadata = {
            "source_rows": 2,
            "zero_pair_rows": 0,
            "missing_gaze_rows": 0,
            "timing_basis": "frameNumber",
            "coordinate_representation": "vector",
            "notes": "",
        }
        resampled = pd.DataFrame({"gaze_valid": [True, False]})

        summary = summarise_quality_dataframe(records, metadata, resampled)

        self.assertEqual(summary["cleaned_invalid_rows"], 1)
        self.assertEqual(summary["abnormal_vector_norm_rows"], 1)
        self.assertEqual(summary["rows_with_cleaning_flags"], 1)


if __name__ == "__main__":
    unittest.main()
