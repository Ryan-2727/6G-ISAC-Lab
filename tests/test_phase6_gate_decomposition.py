"""Regression checks for the Phase 6 2x2 echo-vs-gate decomposition."""

import csv
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
for phase in ("phase4", "phase5", "phase6"):
    folder = str(ROOT / phase)
    if folder not in sys.path:
        sys.path.insert(0, folder)

from ofdm_isac_background_normalization import (  # noqa: E402
    CLUTTER_BINS, CLUTTER_DB, DATA_KEY, SENSING_SNR_DB, background_gain, load_mvp, mean_power, rng, static_clutter,
)
from ofdm_isac_clutter_range_separation import accepted_case, range_cases  # noqa: E402
from ofdm_isac_gate_decomposition import PREFIX, score_from_power  # noqa: E402
from ofdm_isac_interframe_phase import FRAME_PERIOD_S  # noqa: E402
from ofdm_isac_motion_scoring import gate_history, walk_truth  # noqa: E402
from ofdm_isac_online_background import ClutterRegistration  # noqa: E402
from ofdm_isac_per_path_registration import PathRegistration  # noqa: E402


class Phase6GateDecompositionTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mvp = {}
        exec(load_mvp(), cls.mvp)
        cls.shape = (cls.mvp["N_SUBCARRIERS"], cls.mvp["N_SYMBOLS"])
        cls.tx = cls.mvp["qpsk_map"](rng(cls.mvp, DATA_KEY).integers(0, 2, size=(*cls.shape, 2), dtype=np.int8))
        static = static_clutter(cls.mvp, cls.tx, cls.mvp["ofdm_transmit"](cls.tx))[list(CLUTTER_BINS), cls.shape[1] // 2]
        noise_std = abs(cls.mvp["ALPHA"]) * np.sqrt(10 ** (-SENSING_SNR_DB / 10))
        scale = np.sqrt(mean_power(accepted_case(cls.mvp, cls.tx, 25)[3]) * 10 ** (CLUTTER_DB / 10))
        cls.fixed = background_gain(cls.mvp, cls.tx, static, scale, noise_std)
        cls.single = ClutterRegistration(cls.fixed)
        cls.reg = PathRegistration(cls.fixed)

    def test_static_and_dynamic_gate_cells(self):
        case = accepted_case(self.mvp, self.tx, self.mvp["DELTA_V_M_S"])
        _, scenes = range_cases(self.mvp, self.tx, case)
        _, truth, _ = next(s for s in scenes if s[0]["separation_label"] == "0")
        center = self.shape[1] // 2
        dummy = np.ones((self.mvp["N_TRIALS"], *self.shape), dtype=complex)
        truths_static = np.broadcast_to(truth, (self.mvp["N_TRIALS"], *truth.shape)).copy()
        truths_walk = walk_truth(truth, self.mvp["N_TRIALS"], FRAME_PERIOD_S)
        _, _, _, gates_s = gate_history(self.mvp, truths_static, dummy, self.reg)
        _, _, _, gates_w = gate_history(self.mvp, truths_walk, dummy, self.reg)
        expected_four = ((36, 0), (36, 1), (36, 2), (37, 1))
        expected_two = ((35, 1), (36, 1))
        self.assertEqual({tuple(zip(g[0].tolist(), (g[1] - center).tolist())) for g in gates_s}, {expected_four})
        self.assertEqual(tuple(zip(gates_w[0][0].tolist(), (gates_w[0][1] - center).tolist())), expected_four)
        self.assertEqual({tuple(zip(g[0].tolist(), (g[1] - center).tolist())) for g in gates_w[1:]}, {expected_two})

    def test_score_from_power_matches_registration_score_bit_identically(self):
        gen = np.random.default_rng(20261224)
        received = gen.standard_normal(self.shape) + 1j * gen.standard_normal(self.shape)
        power = abs(received) ** 2
        base = power * self.fixed
        buf = np.empty_like(self.fixed)
        for idx in (0, self.single.center, len(self.single.gains) - 1):
            np.testing.assert_array_equal(
                score_from_power(self.single, power, base, idx, buf),
                self.single.score(received, idx, self.fixed),
            )
        for indices in (
            np.full(3, self.reg.center, dtype=int),
            np.array([10, 40, 70], dtype=int),
            np.array([0, 25, 80], dtype=int),
        ):
            np.testing.assert_array_equal(
                score_from_power(self.reg, power, base, indices, buf),
                self.reg.score(received, indices, self.fixed),
            )

    def test_saved_decomposition_identities_and_local_invariance(self):
        phase6 = ROOT / "phase6"
        groups_path = phase6 / f"{PREFIX}_groups.csv"
        summary_path = phase6 / f"{PREFIX}_summary.csv"
        self.assertTrue(groups_path.exists() and summary_path.exists())
        with groups_path.open(encoding="utf-8", newline="") as f:
            groups = list(csv.DictReader(f))
        with summary_path.open(encoding="utf-8", newline="") as f:
            summary = list(csv.DictReader(f))
        self.assertEqual(len(groups), 1600)
        self.assertEqual(len(summary), 250)
        for row in groups:
            for tag in ("0925", "100"):
                fs = int(row[f"fixed_static_{tag}"])
                fd = int(row[f"fixed_dynamic_{tag}"])
                ws = int(row[f"walk_static_{tag}"])
                wd = int(row[f"walk_dynamic_{tag}"])
                self.assertEqual(int(row[f"total_shift_{tag}"]), wd - fs)
                self.assertEqual(int(row[f"gate_on_fixed_{tag}"]), fd - fs)
                self.assertEqual(int(row[f"gate_on_walk_{tag}"]), wd - ws)
                self.assertEqual(int(row[f"echo_on_static_{tag}"]), ws - fs)
                self.assertEqual(int(row[f"echo_on_dynamic_{tag}"]), wd - fd)
                self.assertEqual(int(row[f"interaction_{tag}"]), (wd - ws) - (fd - fs))
                if row["metric"] in ("held_out_local_flags", "target_free_local_false_alarms"):
                    self.assertEqual(fd, fs)
                    self.assertEqual(wd, ws)
                if row["metric"] == "target_free_local_false_alarms":
                    self.assertEqual(ws, fs)
        for row in summary:
            tot = int(row["total_shift"])
            sh_g = float(row["shapley_gate"])
            sh_e = float(row["shapley_echo"])
            self.assertAlmostEqual(sh_g + sh_e, tot, places=12)


if __name__ == "__main__":
    unittest.main()
