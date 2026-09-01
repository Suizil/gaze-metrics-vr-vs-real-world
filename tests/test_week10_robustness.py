import unittest

from gaze_pipeline.week10_robustness import (
    Week10Config,
    _classification,
    _direction,
    build_specifications,
    event_midpoint_s,
    valid_interval_duration_s,
)


def minimal_config():
    config = object.__new__(Week10Config)
    object.__setattr__(config, "primary_velocity_threshold_deg_s", 90.0)
    object.__setattr__(config, "sensitivity_velocity_threshold_deg_s", 60.0)
    object.__setattr__(config, "primary_rqa_radius_deg", 2.0)
    object.__setattr__(config, "sensitivity_rqa_radii_deg", (1.0, 3.0))
    return config


class Week10RobustnessTests(unittest.TestCase):
    def test_event_midpoint_controls_common_duration_membership(self):
        event = {"start_time_s": "209.8", "end_time_s": "210.0"}
        self.assertAlmostEqual(event_midpoint_s(event), 209.9)

    def test_valid_duration_does_not_bridge_invalid_samples_or_segments(self):
        samples = [
            {"target_time_s": "0.00", "analysis_gaze_valid": "true", "segment_id": "1"},
            {"target_time_s": "0.02", "analysis_gaze_valid": "true", "segment_id": "1"},
            {"target_time_s": "0.04", "analysis_gaze_valid": "false", "segment_id": ""},
            {"target_time_s": "0.06", "analysis_gaze_valid": "true", "segment_id": "2"},
            {"target_time_s": "0.08", "analysis_gaze_valid": "true", "segment_id": "2"},
            {"target_time_s": "0.10", "analysis_gaze_valid": "true", "segment_id": "3"},
        ]
        self.assertAlmostEqual(valid_interval_duration_s(samples, 1.0), 0.04)

    def test_valid_duration_respects_cutoff(self):
        samples = [
            {"target_time_s": "0.00", "analysis_gaze_valid": "true", "segment_id": "1"},
            {"target_time_s": "0.02", "analysis_gaze_valid": "true", "segment_id": "1"},
            {"target_time_s": "0.04", "analysis_gaze_valid": "true", "segment_id": "1"},
        ]
        self.assertAlmostEqual(valid_interval_duration_s(samples, 0.04), 0.02)

    def test_classification_prioritises_instability(self):
        result = _classification(False, "none", "low_timing", "core")
        self.assertEqual(result[0], "unstable_across_week10_checks")

    def test_classification_keeps_stable_high_angle_metric_hardware_limited(self):
        result = _classification(True, "none", "high_angular_scale", "core")
        self.assertEqual(result[0], "direction_stable_but_hardware_limited")

    def test_specification_plan_is_predeclared_and_contains_radius_checks(self):
        specifications = build_specifications(minimal_config())
        self.assertEqual(len(specifications), 8)
        self.assertEqual(
            {float(row["rqa_radius_deg"]) for row in specifications},
            {1.0, 2.0, 3.0},
        )
        self.assertEqual(_direction(-1.0), "F2F_lower")


if __name__ == "__main__":
    unittest.main()
