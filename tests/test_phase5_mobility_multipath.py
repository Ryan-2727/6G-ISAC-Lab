"""Automated verification tests for Phase 5 high-mobility, range-walk, multipath, and LOS/NLOS models."""

import csv
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
PHASE4_DIR = ROOT / "phase4"
PHASE5_DIR = ROOT / "phase5"
for folder in (str(PHASE4_DIR), str(PHASE5_DIR)):
    if folder not in sys.path:
        sys.path.insert(0, folder)

import ofdm_isac_high_mobility as high_mobility  # noqa: E402
import ofdm_isac_los_nlos as los_nlos  # noqa: E402
import ofdm_isac_range_walk as range_walk  # noqa: E402
from ofdm_isac_sweeps import TARGET_RANGE_M, load_mvp  # noqa: E402


class Phase5MobilityMultipathTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.mvp = {}
        exec(load_mvp(), cls.mvp)
        n, m = cls.mvp["N_SUBCARRIERS"], cls.mvp["N_SYMBOLS"]
        bits = high_mobility.rng(cls.mvp, high_mobility.DATA_KEY).integers(0, 2, size=(n, m, 2), dtype=np.int8)
        cls.tx_grid = cls.mvp["qpsk_map"](bits)
        cls.tx_frame = cls.mvp["ofdm_transmit"](cls.tx_grid)
        cls.delay_s = 2 * TARGET_RANGE_M / cls.mvp["C_M_S"]
        delay_phase = np.exp(-2j * np.pi * np.arange(n) * cls.mvp["DELTA_F_HZ"] * cls.delay_s)
        cls.delayed_frame = cls.mvp["ofdm_transmit"](cls.tx_grid * delay_phase[:, None])

    def test_time_domain_ici_operator_and_zero_speed_identity(self):
        high_mobility.validate_time_model(self.mvp, self.tx_grid, self.tx_frame)
        comm, sensing = high_mobility.clean_grids(self.mvp, self.tx_grid, self.tx_frame, self.delayed_frame, 0.0)
        np.testing.assert_allclose(*comm, atol=self.mvp["ATOL"], rtol=0)
        np.testing.assert_allclose(*sensing, atol=self.mvp["ATOL"], rtol=0)

        # At 120 m/s, verify exact Parseval power conservation and analytic ICI power fraction.
        velocity = 120.0
        comm_hi, sensing_hi = high_mobility.clean_grids(
            self.mvp, self.tx_grid, self.tx_frame, self.delayed_frame, velocity
        )
        n = self.tx_grid.shape[0]
        eps_s = 2 * velocity / (self.mvp["WAVELENGTH_M"] * self.mvp["DELTA_F_HZ"])
        c0_s = high_mobility.diagonal_coefficient(eps_s, n)
        ici_s = high_mobility.mean_power(sensing_hi[1] - c0_s * sensing_hi[0]) / high_mobility.mean_power(
            sensing_hi[0]
        )
        theory_s = max(0.0, 1.0 - abs(c0_s) ** 2)
        np.testing.assert_allclose(
            high_mobility.mean_power(sensing_hi[0]),
            high_mobility.mean_power(sensing_hi[1]),
            atol=self.mvp["ATOL"],
            rtol=0,
        )
        np.testing.assert_allclose(ici_s, theory_s, rtol=0.015, atol=self.mvp["ATOL"])
        self.assertGreater(ici_s, 0.01)

    def test_retarded_time_range_walk_operator_matches_analytic_tones(self):
        range_walk.verify_delay_model(self.mvp, self.tx_grid, self.delayed_frame, self.delay_s)
        zero_moving = range_walk.moving_grid(self.mvp, self.tx_grid, self.delay_s, 0.0, path_factor=2)
        _, sensing_zero = high_mobility.clean_grids(self.mvp, self.tx_grid, self.tx_frame, self.delayed_frame, 0.0)
        np.testing.assert_allclose(self.mvp["ALPHA"] * zero_moving, sensing_zero[1], atol=self.mvp["ATOL"], rtol=0)

    def test_weak_direct_blockage_removes_only_weak_direct_component(self):
        cases = los_nlos.blockage_cases(self.mvp, self.tx_grid, 0.0)
        self.assertEqual(len(cases), 7)
        for info, _truth, _cells, (los, blocked), (los_direct, main_direct), weak_ratios in cases:
            self.assertAlmostEqual(weak_ratios[0], -6.0, places=9)
            self.assertLess(weak_ratios[1], weak_ratios[0])
            self.assertLess(info["scene_power_change_db"], 0.0)
            np.testing.assert_allclose(los - blocked, los_direct - main_direct, atol=1e-12, rtol=0)

    def test_archived_phase5_csvs_and_figures_are_consistent(self):
        expected_figures = (
            "isac_velocity_comparison.png",
            "isac_range_walk_comparison.png",
            "isac_two_path_comparison.png",
            "isac_multi_target_comparison.png",
            "isac_relative_velocity_comparison.png",
            "isac_los_nlos_comparison.png",
        )
        for name in expected_figures:
            path = PHASE5_DIR / name
            self.assertTrue(path.is_file() and path.stat().st_size > 10_000, f"Missing or tiny figure: {name}")

        with (PHASE5_DIR / "isac_los_nlos_summary.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        all_los = next(r for r in rows if r["scope"] == "all_offsets" and r["scenario"] == "los")
        all_blk = next(r for r in rows if r["scope"] == "all_offsets" and r["scenario"] == "weak_direct_blocked")
        self.assertEqual(int(all_los["frames"]), 13440)
        self.assertEqual(int(all_blk["frames"]), 13440)
        self.assertEqual(int(all_los["weak_selected_frames"]), 377)
        self.assertEqual(int(all_blk["weak_selected_frames"]), 0)
        self.assertEqual(int(all_los["any_secondary_lock_frames"]), 142)
        self.assertEqual(int(all_blk["any_secondary_lock_frames"]), 148)


if __name__ == "__main__":
    unittest.main()
