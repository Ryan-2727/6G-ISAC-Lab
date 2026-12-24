"""Regression checks for signed inter-frame motion and the equivalent sparse CFAR scorer."""

import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for phase in ("phase4", "phase5", "phase6"):
    folder = str(ROOT / phase)
    if folder not in sys.path:
        sys.path.insert(0, folder)

from ofdm_isac_background_normalization import load_mvp, projected_detector  # noqa: E402
from ofdm_isac_motion_scoring import SparseCFAR, walk_truth  # noqa: E402
from ofdm_isac_multi_target import MAIN, MAIN_SECONDARY, WEAK, WEAK_SECONDARY  # noqa: E402
from ofdm_isac_online_background import peaks_for_score  # noqa: E402


class Phase6MotionScoringTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mvp = {}
        exec(load_mvp(), cls.mvp)

    def test_signed_motion_and_first_frame(self):
        truth = np.array([[90.0, 2.0], [50.0, 15.0], [97.0, -2.0], [55.0, -15.0]])
        history = walk_truth(truth, 120, 0.0031)
        np.testing.assert_array_equal(history[0], truth)
        np.testing.assert_allclose(history[-1, [MAIN, MAIN_SECONDARY], 0], [90-2*119*.0031, 97+2*119*.0031], atol=1e-12, rtol=0)
        np.testing.assert_array_equal(history[:, [WEAK, WEAK_SECONDARY]], np.broadcast_to(truth[[WEAK, WEAK_SECONDARY]], (120,2,2)))
        np.testing.assert_array_equal(walk_truth(truth, 3, 0), np.broadcast_to(truth, (3,4,2)))

    def test_sparse_flags_and_global_peak_membership(self):
        rng = np.random.default_rng(77123)
        shape = (48, 40)
        query = SparseCFAR(self.mvp, shape)
        ca = self.mvp["cfar_detections"]
        projected = projected_detector(self.mvp, shape)
        r, b = np.mgrid[5:shape[0]-5, 5:shape[1]-5]
        r, b = r.ravel(), b.ravel()
        for trial in range(100):
            power = rng.exponential(1, shape)
            if trial % 3 == 0:
                power = np.round(power)
            if trial % 10 == 0:
                power.fill(1)
                power[17,14] = power[24,25] = power[7,21] = 30
            for project, detector in ((False, ca), (True, projected)):
                score = power.copy()
                if project:
                    score[:, shape[1]//2] = 0
                flags = detector(score)
                np.testing.assert_array_equal(query.flags(score, r, b, project), flags[r, b])
                peaks = peaks_for_score(score, flags)
                for _ in range(4):
                    selected = np.sort(rng.choice(len(r), 100, replace=False))
                    gate = (r[selected], b[selected])
                    expected = any(np.any((gate[0] == i) & (gate[1] == j)) for i, j in peaks if i >= 0)
                    self.assertEqual(query.main_detected(score, gate, project), expected)


if __name__ == "__main__":
    unittest.main()
