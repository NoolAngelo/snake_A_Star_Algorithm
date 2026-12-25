import unittest

from analysis.trial_data import load_trials


class TrialDataTests(unittest.TestCase):
    def test_trials_are_sequenced_and_have_valid_measurements(self):
        trials = load_trials()
        self.assertEqual([trial for trial, _, _ in trials], list(range(1, 21)))
        self.assertTrue(all(score >= 0 and seconds > 0 for _, score, seconds in trials))


if __name__ == "__main__":
    unittest.main()
