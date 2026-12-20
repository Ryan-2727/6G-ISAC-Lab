import csv
from pathlib import Path
import unittest

import nbformat
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PHASE3_DIR = ROOT / "phase3"

C_M_S = 299_792_458.0
FC_HZ = 28e9
DELTA_F_HZ = 120e3
NC = 512
M_SYM = 256
T_SYM_S = 1.25 / DELTA_F_HZ
DELTA_R_M = C_M_S / (2.0 * NC * DELTA_F_HZ)
DELTA_V_M_S = (C_M_S / FC_HZ) / (2.0 * M_SYM * T_SYM_S)


class Phase3SensingTest(unittest.TestCase):
    def test_notebook_valid_and_figures_present(self):
        nb = nbformat.read(PHASE3_DIR / "ofdm_sensing_baseline.ipynb", as_version=4)
        nbformat.validate(nb)
        for img in ("sensing_rd_maps.png", "sensing_window_resolution.png", "sensing_cfar_performance.png"):
            self.assertGreater((PHASE3_DIR / img).stat().st_size, 10_000)

    def test_single_target_hand_calc_and_offgrid(self):
        with (PHASE3_DIR / "sensing_single_target_checks.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 14)

        on_pos = next(r for r in rows if r["case"] == "on_grid_approaching_noiseless")
        on_neg = next(r for r in rows if r["case"] == "on_grid_receding_noiseless")
        self.assertEqual((int(on_pos["peak_r_idx"]), int(on_pos["peak_d_idx_signed"])), (25, 12))
        self.assertEqual((int(on_neg["peak_r_idx"]), int(on_neg["peak_d_idx_signed"])), (40, -10))
        np.testing.assert_allclose(float(on_pos["r_est_m"]), 25 * DELTA_R_M, rtol=0, atol=1e-11)
        np.testing.assert_allclose(float(on_pos["v_est_m_s"]), 12 * DELTA_V_M_S, rtol=0, atol=1e-11)
        np.testing.assert_allclose(float(on_neg["v_est_m_s"]), -10 * DELTA_V_M_S, rtol=0, atol=1e-11)
        self.assertLessEqual(float(on_pos["r_abs_err_or_rmse_m"]), 1e-11)
        self.assertLessEqual(float(on_pos["v_abs_err_or_rmse_m_s"]), 1e-11)

        # Off-grid noiseless checks: within half FFT grid spacing, Hann PSL < -30 dB, ZP=4 improves estimation not 3 dB width
        off_nl = {(r["window"], int(r["zp_factor"])): r for r in rows if r["case"] == "off_grid_noiseless"}
        for (win, zp), r in off_nl.items():
            self.assertEqual(r["half_grid_pass"], "True")
            self.assertLessEqual(float(r["r_abs_err_or_rmse_m"]), 0.5 * DELTA_R_M / zp + 1e-9)
            self.assertLessEqual(float(r["v_abs_err_or_rmse_m_s"]), 0.5 * DELTA_V_M_S / zp + 1e-9)
        self.assertLess(float(off_nl[("rect", 4)]["r_abs_err_or_rmse_m"]), float(off_nl[("rect", 1)]["r_abs_err_or_rmse_m"]))
        np.testing.assert_allclose(float(off_nl[("rect", 1)]["r_3db_width_m"]), float(off_nl[("rect", 4)]["r_3db_width_m"]), rtol=0, atol=1e-12)
        self.assertLess(float(off_nl[("hann", 4)]["range_psl_db"]), -30.0)
        self.assertGreater(float(off_nl[("rect", 4)]["range_psl_db"]), -14.0)

        # Retained low-SNR failure at -38 dB
        low_snr = [r for r in rows if r["case"] == "off_grid_noisy_mc" and float(r["snr_in_db"]) == -38.0]
        self.assertEqual(len(low_snr), 4)
        self.assertTrue(all(r["half_grid_pass"] == "False" for r in low_snr))

    def test_two_target_resolution_and_bandwidth_scaling(self):
        with (PHASE3_DIR / "sensing_two_target_resolution.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        def lookup(exp, snr, sep, win, zp):
            return next(r for r in rows if (r["experiment"], r["snr_in_db"], float(r["sep_m"]), r["window"], int(r["zp_factor"]))
                        == (exp, snr, sep, win, zp))

        # Retained failures & successes
        self.assertEqual(lookup("close_equal_amp", "inf", 1.5, "rect", 4)["resolved"], "False")
        self.assertEqual(lookup("close_equal_amp", "inf", 2.44, "rect", 4)["resolved"], "False")
        self.assertEqual(lookup("close_equal_amp", "inf", 3.5, "rect", 4)["resolved"], "True")
        self.assertEqual(lookup("close_equal_amp", "inf", 3.5, "hann", 4)["resolved"], "False")
        self.assertEqual(lookup("close_equal_amp", "inf", 5.5, "hann", 4)["resolved"], "True")

        dyn_rect = next(r for r in rows if r["experiment"] == "dynamic_range_20dB" and r["window"] == "rect")
        dyn_hann = next(r for r in rows if r["experiment"] == "dynamic_range_20dB" and r["window"] == "hann")
        self.assertEqual(dyn_rect["resolved"], "False")
        self.assertEqual(dyn_hann["resolved"], "True")

        # Day-3 bandwidth scaling: doubling bandwidth halves min resolvable spacing
        bw_rect = sorted(
            [r for r in rows if r["experiment"] == "bandwidth_min_sep" and r["window"] == "rect"],
            key=lambda x: float(x["bandwidth_mhz"]),
        )
        self.assertEqual(len(bw_rect), 4)
        for a, b in zip(bw_rect[:-1], bw_rect[1:]):
            ratio_b = float(b["bandwidth_mhz"]) / float(a["bandwidth_mhz"])
            ratio_sep = float(a["sep_m"]) / float(b["sep_m"])
            np.testing.assert_allclose(ratio_sep, ratio_b, rtol=0.1, atol=0)

    def test_multi_target_and_cfar_stats(self):
        with (PHASE3_DIR / "sensing_multi_target_cfar.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))

        its = [r for r in rows if r["section"] == "multi_target_its"]
        self.assertEqual(len(its), 4)
        self.assertTrue(all(r["passed"] == "True" for r in its))

        pfa_iid = [r for r in rows if r["section"] == "cfar_pfa_iid"]
        pfa_full = [r for r in rows if r["section"] == "cfar_pfa_fullmap"]
        self.assertEqual(len(pfa_iid), 2)
        self.assertEqual(len(pfa_full), 2)
        self.assertTrue(all(r["passed"] == "True" for r in pfa_iid + pfa_full))

        on_pd = [r for r in rows if r["section"] == "cfar_on_grid_pd"]
        self.assertEqual(len(on_pd), 7)
        self.assertTrue(all(r["passed"] == "True" for r in on_pd))

        mask = next(r for r in rows if r["section"] == "cfar_masking_failure")
        self.assertEqual(mask["passed"], "False")
        self.assertLess(float(mask["empirical_pd"]), 0.05)


if __name__ == "__main__":
    unittest.main()
