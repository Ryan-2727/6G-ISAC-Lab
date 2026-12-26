"""Hand checks and causal regression for the Phase 7A fixed-point model."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase7"))
from ofdm_isac_fixed_point import FixedTracker, quantize, RANGES
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_symmetry_gated_guard import symmetry_gated_history
from summarize_fixed_point import OUTPUT, decisions, numeric_summary, read_csv, summary_rows, verify_archives


class Phase7FixedPointTest(unittest.TestCase):
    def test_signed_rounding_and_saturation(self):
        values = np.array([-5, -4, -2.5, -1.5, 0.5, 1.5, 3, 4])
        np.testing.assert_array_equal(quantize(values, 3, 4), [-4, -4, -2, -2, 0, 2, 3, 3])
        for bits in (12, 16, 20):
            for limit in RANGES.values():
                x = np.linspace(-limit/2, limit/2, 101)
                step = limit / 2**(bits-1)
                self.assertLessEqual(float(abs(quantize(x, bits, limit)-x).max()), step/2+1e-12)

    def test_float_identity_and_fixed_causality(self):
        calibrated = np.ones((512, 256))
        for anchor, power in zip((36, 39, 43), (20, 10, 5)):
            calibrated[anchor, 127:130] += power
        reg = PathRegistration(1/calibrated)
        rng = np.random.default_rng(20261224)
        samples = rng.normal(size=(64, len(reg.rows), 2)) + 1j*rng.normal(size=(64, len(reg.rows), 2))
        changed = samples.copy()
        changed[30:] *= 2j
        for observed, expected in zip(FixedTracker(reg, 0).history(samples, 1), symmetry_gated_history(reg, samples, 1)):
            np.testing.assert_array_equal(observed, expected)
        for bits in (12, 16, 20):
            tracker = FixedTracker(reg, bits)
            h0, a0 = tracker.history(samples, 1)
            h1, a1 = tracker.history(changed, 1)
            np.testing.assert_array_equal(h0[:31], h1[:31])
            np.testing.assert_array_equal(a0[:30], a1[:30])
            self.assertTrue(np.all((h0 >= 0) & (h0 < 81)))
            self.assertEqual(sum(int(a[3]) for a in tracker.stats.values()), 0)

    def test_archived_full_pairing_and_word_length_decision(self):
        rows = read_csv(OUTPUT / "isac_fixed_point_metrics.csv")
        self.assertEqual(len(rows), 67328)
        self.assertEqual({int(r["replicate"]) for r in rows}, set(range(1, 9)))
        self.assertEqual(verify_archives(rows), (12800, 160))
        numeric = numeric_summary(read_csv(OUTPUT / "isac_fixed_point_numeric.csv"))
        result = decisions(summary_rows(rows), numeric)
        self.assertEqual([r["bits"] for r in result if r["bits"] and r["passes"]], [16, 20])
        self.assertTrue(all(r["saturation"] == 0 and r["configurations"] == 96 for r in result))


if __name__ == "__main__":
    unittest.main()
