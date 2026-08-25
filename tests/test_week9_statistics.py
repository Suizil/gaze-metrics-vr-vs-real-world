import unittest

from gaze_pipeline.week9_statistics import (
    METRIC_DEFINITIONS,
    Week9Config,
    _condition_center,
    balanced_leave_one_sign_agreement,
    build_group_comparisons,
    cliffs_delta,
    hodges_lehmann_shift,
    spearman,
)


def minimal_config():
    config = object.__new__(Week9Config)
    object.__setattr__(config, "participant_design", "independent_groups_not_paired_by_participant_id")
    object.__setattr__(config, "inference_status", "preliminary_descriptive_unpaired_no_population_inference")
    return config


class Week9StatisticsTests(unittest.TestCase):
    def test_cliffs_delta_uses_f2f_relative_to_ar_direction(self):
        self.assertEqual(cliffs_delta([1.0, 2.0], [3.0, 4.0]), 1.0)
        self.assertEqual(cliffs_delta([3.0, 4.0], [1.0, 2.0]), -1.0)

    def test_hodges_lehmann_uses_all_unpaired_differences(self):
        self.assertEqual(hodges_lehmann_shift([1.0, 2.0], [4.0, 5.0]), 3.0)

    def test_balanced_leave_one_sign_agreement_detects_stable_direction(self):
        agreement = balanced_leave_one_sign_agreement([1.0, 2.0, 3.0], [8.0, 9.0, 10.0])
        self.assertEqual(agreement, 1.0)

    def test_spearman_is_rank_based_and_handles_ties(self):
        self.assertAlmostEqual(float(spearman([1.0, 2.0, 3.0], [10.0, 20.0, 30.0])), 1.0)
        self.assertAlmostEqual(float(spearman([1.0, 1.0, 2.0], [3.0, 3.0, 4.0])), 1.0)

    def test_condition_centering_removes_group_medians(self):
        centered = _condition_center([1.0, 3.0, 10.0, 14.0], ["AR", "AR", "F2F", "F2F"])
        self.assertEqual(centered, [-1.0, 1.0, -2.0, 2.0])

    def test_group_comparison_keeps_four_independent_units_per_condition(self):
        summaries = []
        for condition, base in (("AR", 0.0), ("F2F", 10.0)):
            for index in range(4):
                row = {"condition": condition, "participant_id": f"P{index + 2}"}
                for definition in METRIC_DEFINITIONS:
                    row[definition["metric_id"]] = base + index + 1.0
                summaries.append(row)

        comparisons = build_group_comparisons(summaries, minimal_config())

        self.assertEqual(len(comparisons), len(METRIC_DEFINITIONS))
        self.assertTrue(all(row["ar_n"] == 4 and row["f2f_n"] == 4 for row in comparisons))
        self.assertTrue(all(row["observed_direction"] == "F2F_higher" for row in comparisons))
        self.assertTrue(all(row["participant_design"].startswith("independent_groups") for row in comparisons))


if __name__ == "__main__":
    unittest.main()
