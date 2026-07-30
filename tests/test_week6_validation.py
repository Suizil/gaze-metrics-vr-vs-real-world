import unittest

from gaze_pipeline.week6_validation import (
    binary_metrics,
    classify_ivt_samples,
    conservative_device_label,
    median3_smooth,
)


def angular_sample(time_s, azimuth, segment=1, valid=True):
    return {
        "participant_id": "P2",
        "condition": "F2F",
        "target_time_s": time_s,
        "analysis_gaze_valid": "true" if valid else "false",
        "gaze_azimuth_deg": azimuth if valid else "",
        "gaze_elevation_deg": 0.0 if valid else "",
        "segment_id": segment if valid else "",
        "angular_speed_deg_s": "",
    }


class Week6ValidationTests(unittest.TestCase):
    def test_conservative_device_label_handles_binocular_agreement_and_conflict(self):
        fixation = {
            "source_fixation_left": "1",
            "source_fixation_right": "1",
            "source_saccade_left": "0",
            "source_saccade_right": "0",
        }
        conflict = {
            "source_fixation_left": "1",
            "source_fixation_right": "0",
            "source_saccade_left": "0",
            "source_saccade_right": "1",
        }
        unlabelled = {
            "source_fixation_left": "0",
            "source_fixation_right": "",
            "source_saccade_left": "0",
            "source_saccade_right": "",
        }

        self.assertEqual(conservative_device_label(fixation), "fixation")
        self.assertEqual(conservative_device_label(conflict), "conflict")
        self.assertEqual(conservative_device_label(unlabelled), "unlabelled")

    def test_median3_smoothing_reduces_single_sample_spike(self):
        samples = [
            angular_sample(0.00, 0.0),
            angular_sample(0.02, 0.1),
            angular_sample(0.04, 20.0),
            angular_sample(0.06, 0.2),
            angular_sample(0.08, 0.3),
        ]

        smoothed = median3_smooth(samples)

        self.assertAlmostEqual(float(smoothed[2]["gaze_azimuth_deg"]), 0.2)
        self.assertLess(float(smoothed[2]["angular_speed_deg_s"]), 20.0)
        self.assertEqual(float(samples[2]["gaze_azimuth_deg"]), 20.0)

    def test_smoothing_does_not_cross_segment_boundary(self):
        samples = [
            angular_sample(0.00, 0.0, segment=1),
            angular_sample(0.02, 10.0, segment=1),
            angular_sample(0.04, 30.0, segment=2),
            angular_sample(0.06, 31.0, segment=2),
        ]

        smoothed = median3_smooth(samples)

        self.assertEqual(float(smoothed[1]["gaze_azimuth_deg"]), 10.0)
        self.assertEqual(float(smoothed[2]["gaze_azimuth_deg"]), 30.0)

    def test_ivt_classification_uses_recomputed_speed(self):
        samples = [
            angular_sample(0.00, 0.0),
            angular_sample(0.02, 0.2),
            angular_sample(0.04, 4.0),
        ]
        smoothed = median3_smooth(samples)

        labels = classify_ivt_samples(smoothed, threshold=60.0)

        self.assertEqual(labels[0], "unclassified")
        self.assertEqual(labels[1], "fixation")
        self.assertEqual(labels[2], "saccade")

    def test_binary_metrics_match_known_confusion_matrix(self):
        metrics = binary_metrics(
            {
                "reference_fixation_predicted_fixation": 40,
                "reference_fixation_predicted_saccade": 10,
                "reference_saccade_predicted_fixation": 5,
                "reference_saccade_predicted_saccade": 45,
            }
        )

        self.assertAlmostEqual(float(metrics["accuracy"]), 0.85)
        self.assertAlmostEqual(float(metrics["balanced_accuracy"]), 0.85)
        self.assertGreater(float(metrics["cohen_kappa"]), 0.6)


if __name__ == "__main__":
    unittest.main()
