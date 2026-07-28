import math
import unittest

from gaze_pipeline.week5_events import (
    angular_distance_deg,
    assign_segments_and_speed,
    detect_idt,
    detect_ivt,
    pixel_to_angles,
)


def sample(time_s, azimuth, elevation=0.0, valid=True):
    return {
        "participant_id": "P2",
        "condition": "AR",
        "target_time_s": time_s,
        "analysis_gaze_valid": "true" if valid else "false",
        "gaze_azimuth_deg": azimuth if valid else "",
        "gaze_elevation_deg": elevation if valid else "",
        "angular_coordinate_source": "test",
        "segment_id": "",
        "angular_speed_deg_s": "",
    }


class Week5EventTests(unittest.TestCase):
    def test_pixel_to_angles_maps_centre_and_edges(self):
        centre = pixel_to_angles(959.5, 539.5, 1920, 1080, 116, 60)
        left = pixel_to_angles(0, 539.5, 1920, 1080, 116, 60)
        top = pixel_to_angles(959.5, 0, 1920, 1080, 116, 60)

        self.assertAlmostEqual(centre[0], 0.0)
        self.assertAlmostEqual(centre[1], 0.0)
        self.assertAlmostEqual(left[0], -58.0)
        self.assertAlmostEqual(top[1], 30.0)

    def test_angular_distance_uses_great_circle_geometry(self):
        self.assertAlmostEqual(angular_distance_deg(0, 0, 90, 0), 90.0)
        self.assertAlmostEqual(angular_distance_deg(10, 5, 10, 5), 0.0)

    def test_gap_and_invalid_rows_split_segments(self):
        samples = [
            sample(0.00, 0.0),
            sample(0.02, 0.1),
            sample(0.04, 0.0, valid=False),
            sample(0.06, 0.2),
            sample(0.10, 0.3),
        ]

        assign_segments_and_speed(samples, max_gap_ms=30.0)

        self.assertEqual([row["segment_id"] for row in samples], [1, 1, "", 2, 3])
        self.assertGreater(float(samples[1]["angular_speed_deg_s"]), 0)

    def test_ivt_detects_stationary_fixation_and_fast_saccade(self):
        samples = [sample(index * 0.02, 0.02 * index) for index in range(7)]
        samples.extend([sample(0.14, 4.0), sample(0.16, 8.0)])
        assign_segments_and_speed(samples, max_gap_ms=30.0)

        events = detect_ivt(
            samples,
            velocity_threshold_deg_s=60.0,
            fixation_min_duration_ms=100.0,
            saccade_min_duration_ms=20.0,
            calibration_status="test",
        )

        self.assertEqual([event["event_type"] for event in events], ["fixation", "saccade"])
        self.assertGreater(float(events[1]["peak_velocity_deg_s"]), 60.0)

    def test_idt_detects_stable_window(self):
        samples = [sample(index * 0.02, (-1) ** index * 0.1) for index in range(8)]
        assign_segments_and_speed(samples, max_gap_ms=30.0)

        events = detect_idt(
            samples,
            dispersion_threshold_deg=1.0,
            minimum_duration_ms=100.0,
            calibration_status="test",
        )

        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["event_type"], "fixation")
        self.assertTrue(math.isclose(float(events[0]["duration_ms"]), 140.0))


if __name__ == "__main__":
    unittest.main()
