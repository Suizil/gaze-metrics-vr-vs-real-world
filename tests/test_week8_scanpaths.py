import unittest

from gaze_pipeline.week8_scanpaths import (
    Week8Config,
    _run_point_count,
    _spearman,
    build_fixation_windows,
    multimatch_similarity,
    recurrence_quantification,
)


def fixation(azimuth, elevation=0.0, start=0.0, duration_ms=200.0):
    return {
        "event_type": "fixation",
        "participant_id": "P2",
        "condition": "AR",
        "velocity_threshold_deg_s": "90.0",
        "start_time_s": str(start),
        "end_time_s": str(start + duration_ms / 1000.0),
        "duration_ms": str(duration_ms),
        "fixation_centroid_azimuth_deg": str(azimuth),
        "fixation_centroid_elevation_deg": str(elevation),
    }


class Week8ScanpathTests(unittest.TestCase):
    def test_run_point_count_only_counts_complete_runs(self):
        self.assertEqual(_run_point_count([True, True, False, True], 2), 2)
        self.assertEqual(_run_point_count([True, False, True], 2), 0)

    def test_rqa_all_same_locations_matches_upper_triangle_formulas(self):
        metrics = recurrence_quantification(
            [fixation(0.0), fixation(0.0), fixation(0.0)], radius_deg=0.1
        )

        self.assertEqual(metrics["recurrence_point_count"], 3)
        self.assertAlmostEqual(float(metrics["recurrence_rate_pct"]), 100.0, places=6)
        self.assertAlmostEqual(float(metrics["determinism_pct"]), 200.0 / 3.0, places=6)
        self.assertAlmostEqual(float(metrics["laminarity_pct"]), 200.0 / 3.0, places=6)
        self.assertAlmostEqual(float(metrics["corm_pct"]), 200.0 / 3.0, places=6)

    def test_rqa_detects_repeated_two_fixation_sequence(self):
        metrics = recurrence_quantification(
            [fixation(0.0), fixation(10.0), fixation(0.0), fixation(10.0)],
            radius_deg=0.1,
        )

        self.assertEqual(metrics["recurrence_point_count"], 2)
        self.assertAlmostEqual(float(metrics["determinism_pct"]), 100.0, places=6)
        self.assertAlmostEqual(float(metrics["laminarity_pct"]), 0.0, places=6)

    def test_rqa_returns_zero_when_no_fixations_recur(self):
        metrics = recurrence_quantification(
            [fixation(0.0), fixation(10.0), fixation(20.0)], radius_deg=1.0
        )

        self.assertEqual(metrics["recurrence_point_count"], 0)
        self.assertEqual(metrics["recurrence_rate_pct"], 0.0)
        self.assertEqual(metrics["determinism_pct"], 0.0)

    def test_multimatch_identity_returns_one_in_all_dimensions(self):
        scanpath = [fixation(0.0), fixation(5.0, start=0.2), fixation(5.0, 5.0, start=0.4)]
        scores = multimatch_similarity(scanpath, scanpath, 120.0, 120.0)

        self.assertEqual(set(scores), {
            "vector_similarity",
            "direction_similarity",
            "length_similarity",
            "position_similarity",
            "duration_similarity",
        })
        for value in scores.values():
            self.assertAlmostEqual(value, 1.0, places=6)

    def test_spearman_is_rank_based(self):
        self.assertAlmostEqual(float(_spearman([1.0, 2.0, 3.0], [10.0, 20.0, 30.0])), 1.0)
        self.assertAlmostEqual(float(_spearman([1.0, 2.0, 3.0], [30.0, 20.0, 10.0])), -1.0)

    def test_window_assignment_uses_fixation_midpoint(self):
        config = object.__new__(Week8Config)
        object.__setattr__(config, "window_duration_s", 30.0)
        object.__setattr__(config, "window_count", 8)
        object.__setattr__(config, "frozen_velocity_threshold_deg_s", 90.0)
        object.__setattr__(config, "sensitivity_velocity_threshold_deg_s", 60.0)
        events = [fixation(0.0, start=29.9, duration_ms=400.0)]

        windows = build_fixation_windows(events, config)

        self.assertEqual(len(windows[(90.0, "AR", "P2", 1)]), 1)


if __name__ == "__main__":
    unittest.main()
