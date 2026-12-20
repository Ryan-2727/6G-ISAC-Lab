import csv
from pathlib import Path
import unittest

import nbformat
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
PHASE2_DIR = ROOT / "phase2"


class Phase2CFODopplerTest(unittest.TestCase):
    def test_notebooks_valid_nbformat(self):
        for name in ("ofdm_minimal.ipynb", "ofdm_cfo_doppler.ipynb"):
            nb = nbformat.read(PHASE2_DIR / name, as_version=4)
            nbformat.validate(nb)

    def test_cfo_csv_regression_and_compensation(self):
        with (PHASE2_DIR / "ofdm_cfo_checks.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 14)

        # Verify Eb_tx matches existing Phase 2 AWGN CSV
        with (PHASE2_DIR / "ofdm_pilot_awgn_stats.csv").open(encoding="utf-8", newline="") as f:
            ref_eb = float(next(csv.DictReader(f))["eb_tx"])

        uncomp = {float(r["norm_cfo"]): r for r in rows if r["mode"] == "uncompensated"}
        comp = {float(r["norm_cfo"]): r for r in rows if r["mode"] == "compensated"}
        self.assertEqual(set(uncomp.keys()), set(comp.keys()))

        # Zero-CFO regression
        self.assertLessEqual(float(uncomp[0.0]["noiseless_null_leakage_ratio"]), 1e-12)
        self.assertLessEqual(float(uncomp[0.0]["noiseless_data_ici_ratio"]), 1e-12)
        self.assertEqual(float(uncomp[0.0]["noiseless_known_ber"]), 0.0)
        self.assertEqual(float(uncomp[0.0]["noiseless_ls_ber"]), 0.0)
        self.assertEqual(float(uncomp[0.0]["awgn_known_ber"]), float(comp[0.0]["awgn_known_ber"]))
        self.assertEqual(float(uncomp[0.0]["awgn_ls_ber"]), float(comp[0.0]["awgn_ls_ber"]))

        for eps, r_u in uncomp.items():
            r_c = comp[eps]
            np.testing.assert_allclose(float(r_u["eb_tx"]), ref_eb, rtol=0, atol=1e-12)
            self.assertLessEqual(float(r_u["matrix_check_max_error"]), 1e-12)
            self.assertLessEqual(float(r_c["noiseless_null_leakage_ratio"]), 1e-12)
            self.assertEqual(float(r_c["noiseless_known_ber"]), 0.0)
            self.assertEqual(float(r_c["noiseless_ls_ber"]), 0.0)
            self.assertLessEqual(float(r_c["noiseless_known_evm"]), 1e-12)
            self.assertLessEqual(float(r_c["noiseless_ls_evm"]), 1e-12)
            if eps >= 0.05:
                self.assertGreater(float(r_u["awgn_known_ber"]), 0.45)
                self.assertLess(float(r_c["awgn_known_ber"]), 0.03)
                self.assertGreater(float(r_u["awgn_ls_ber"]), float(r_c["awgn_ls_ber"]))

    def test_doppler_csv_physics_and_bounds(self):
        with (PHASE2_DIR / "ofdm_doppler_checks.csv").open(encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 9)
        by_nu = {float(r["norm_doppler_nu"]): r for r in rows}

        # Zero Doppler exactness
        self.assertLessEqual(float(by_nu[0.0]["noiseless_qs_rel_rms_error"]), 1e-12)
        self.assertLessEqual(float(by_nu[0.0]["noiseless_null_leakage_ratio"]), 1e-12)

        # Verify analytic tap phase advance per symbol: 2*pi*nu*(20/16)
        for nu, r in by_nu.items():
            self.assertLessEqual(float(r["ltv_matrix_check_max_error"]), 1e-12)
            np.testing.assert_allclose(
                float(r["tap_phase_step_per_symbol_rad"]), 2.0 * np.pi * nu * 20.0 / 16.0, rtol=0, atol=1e-12
            )
            np.testing.assert_allclose(
                float(r["intra_symbol_phase_span_rad"]), 2.0 * np.pi * nu * 15.0 / 16.0, rtol=0, atol=1e-12
            )

        # Small-Doppler vs ICI-breakdown regimes
        self.assertLess(float(by_nu[0.02]["noiseless_data_ici_db"]), -29.0)
        self.assertLess(float(by_nu[0.05]["noiseless_data_ici_db"]), -20.0)
        self.assertGreater(float(by_nu[0.10]["noiseless_data_ici_db"]), -20.0)
        self.assertGreater(float(by_nu[0.20]["awgn_midpoint_zf_ber"]), 2.0 * float(by_nu[0.20]["awgn_qs_ber_theory"]))
        self.assertGreater(float(by_nu[0.002]["awgn_static_t0_ber"]), 0.45)

        for img in ("ofdm_cfo_effects.png", "ofdm_doppler_effects.png"):
            self.assertGreater((PHASE2_DIR / img).stat().st_size, 10_000)


if __name__ == "__main__":
    unittest.main()
