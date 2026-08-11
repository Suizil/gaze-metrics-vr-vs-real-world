import math
import unittest

from gaze_pipeline.week7_metrics import (
    detect_ivt_interval_events,
    direction_distribution_metrics,
    fit_main_sequence,
    saccade_direction_deg,
    spherical_centroid,
)


def sample(time_s, azimuth, elevation=0.0, speed="", segment=1):
    return {
        "participant_id": "P2",
        "condition": "AR",
        "target_time_s": time_s,
        "analysis_gaze_valid": "true",
        "gaze_azimuth_deg": azimuth,
        "gaze_elevation_deg": elevation,
        "segment_id": segment,
        "angular_speed_deg_s": speed,
        "angular_coordinate_source": "test",
    }


class Week7MetricsTests(unittest.TestCase):
    def test_interval_peak_does_not_leak_into_following_fixation(self):
        samples = [
            sample(0.00, 0.0),
            sample(0.02, 2.0, speed=100.0),
            sample(0.04, 2.2, speed=10.0),
            sample(0.06, 2.4, speed=10.0),
        ]
        events = detect_ivt_interval_events(
            samples,
            velocity_threshold_deg_s=60.0,
            fixation_min_duration_ms=40.0,
            saccade_min_duration_ms=20.0,
            analysis_role="test",
            parameter_status="test",
            interpretation_status="test",
        )

        self.assertEqual([event["event_type"] for event in events], ["saccade", "fixation"])
        self.assertEqual(float(events[0]["saccade_peak_velocity_deg_s"]), 100.0)
        self.assertEqual(events[1]["saccade_peak_velocity_deg_s"], "")
        self.assertAlmostEqual(float(events[1]["fixation_dispersion_max_deg"]), 0.2, places=5)

    def test_spherical_centroid_handles_azimuth_wrap(self):
        azimuth, elevation = spherical_centroid(
            [sample(0.0, 179.0), sample(0.02, -179.0, speed=1.0)]
        )

        self.assertAlmostEqual(abs(azimuth), 180.0, places=6)
        self.assertAlmostEqual(elevation, 0.0, places=6)

    def test_saccade_direction_uses_right_zero_and_up_ninety(self):
        self.assertAlmostEqual(float(saccade_direction_deg(0.0, 0.0, 2.0, 0.0)), 0.0, places=6)
        self.assertAlmostEqual(float(saccade_direction_deg(0.0, 0.0, 0.0, 2.0)), 90.0, places=6)

    def test_direction_entropy_distinguishes_uniform_and_concentrated(self):
        uniform = direction_distribution_metrics([22.5 + 45.0 * index for index in range(8)], 8)
        concentrated = direction_distribution_metrics([5.0] * 8, 8)

        self.assertAlmostEqual(float(uniform["entropy_normalized"]), 1.0, places=6)
        self.assertAlmostEqual(float(concentrated["entropy_normalized"]), 0.0, places=6)
        self.assertAlmostEqual(float(concentrated["resultant_length"]), 1.0, places=6)

    def test_main_sequence_fit_recovers_known_power_relation(self):
        events = []
        for amplitude in range(1, 13):
            events.append(
                {
                    "saccade_amplitude_deg": float(amplitude),
                    "saccade_peak_velocity_deg_s": 20.0 * math.sqrt(amplitude),
                    "duration_ms": 30.0 + 2.0 * amplitude,
                }
            )
        fit = fit_main_sequence(events, minimum_events=10)

        self.assertEqual(fit["fit_status"], "diagnostic_fit")
        self.assertAlmostEqual(float(fit["peak_vs_amplitude_log10_slope"]), 0.5, places=6)
        self.assertAlmostEqual(float(fit["peak_vs_amplitude_log10_r_squared"]), 1.0, places=6)
        self.assertAlmostEqual(float(fit["peak_vs_amplitude_spearman_rho"]), 1.0, places=6)
        self.assertAlmostEqual(float(fit["duration_vs_amplitude_slope_ms_per_deg"]), 2.0, places=6)

    def test_main_sequence_fit_excludes_zero_amplitude_events(self):
        events = [
            {
                "saccade_amplitude_deg": 0.0,
                "saccade_peak_velocity_deg_s": 100.0,
                "duration_ms": 20.0,
            },
            {
                "saccade_amplitude_deg": 2.0,
                "saccade_peak_velocity_deg_s": 120.0,
                "duration_ms": 20.0,
            },
        ]

        fit = fit_main_sequence(events, minimum_events=3)

        self.assertEqual(fit["event_count"], 1)
        self.assertEqual(fit["fit_status"], "insufficient_events")


if __name__ == "__main__":
    unittest.main()
