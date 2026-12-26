"""Regression checks for symmetry-gated phase-slope compensation, generalization, and complexity."""

import csv
from collections import defaultdict
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy.stats import f as f_dist

ROOT = Path(__file__).resolve().parents[1]
for phase in ("phase4", "phase5", "phase6"):
    folder = str(ROOT / phase)
    if folder not in sys.path:
        sys.path.insert(0, folder)

from ofdm_isac_background_normalization import (  # noqa: E402
    CLUTTER_BINS, CLUTTER_DB, DATA_KEY, SENSING_SNR_DB, background_gain, load_mvp, mean_power, rng, static_clutter,
)
from ofdm_isac_clutter_range_separation import accepted_case  # noqa: E402
from ofdm_isac_online_background import ALPHA  # noqa: E402
from ofdm_isac_per_path_registration import PathRegistration  # noqa: E402
from ofdm_isac_symmetry_gated_guard import (  # noqa: E402
    ABLATION_TRI, K_EFF, PREFIX as SYM_PREFIX, PROPOSED, TAU_F99, TAU_F995, verify_causality,
)


class Phase6SymmetryGatedAndGeneralizationTest(unittest.TestCase):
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
        cls.reg = PathRegistration(cls.fixed)

    def test_exact_ema_f_gate_and_causality(self):
        self.assertAlmostEqual(K_EFF, (2.0 - ALPHA) / ALPHA, places=12)
        self.assertAlmostEqual(TAU_F99, float(f_dist.ppf(0.99, 2.0 * K_EFF, 2.0 * K_EFF)), places=12)
        self.assertAlmostEqual(TAU_F995, float(f_dist.ppf(0.995, 2.0 * K_EFF, 2.0 * K_EFF)), places=12)
        verify_causality(self.reg, self.fixed)

    def test_saved_symmetry_gated_and_generalization_artifacts(self):
        phase6 = ROOT / "phase6"
        expected_rows = {
            f"{SYM_PREFIX}_false_alarms.csv": 1536,
            f"{SYM_PREFIX}_fixed_metrics.csv": 18432,
            f"{SYM_PREFIX}_walk_metrics.csv": 18432,
            f"{SYM_PREFIX}_groups.csv": 1792,
            f"{SYM_PREFIX}_summary.csv": 56,
            "isac_phase6_generalization_coherence.csv": 192,
            "isac_phase6_generalization_speed.csv": 192,
            "isac_phase6_generalization_interpath_phase.csv": 256,
            "isac_phase6_complexity.csv": 9,
        }
        for name, n_rows in expected_rows.items():
            path = phase6 / name
            self.assertTrue(path.exists(), name)
            with path.open(encoding="utf-8", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertEqual(len(rows), n_rows, name)

        # Verify key acceptance assertions on saved 64-group summary.
        with (phase6 / f"{SYM_PREFIX}_summary.csv").open(encoding="utf-8", newline="") as f:
            by_key = {(float(r["coherence"]), r["metric"], r["method"]): r for r in csv.DictReader(f)}
        for rho in (0.925, 1.0):
            # Target-free FA matches OLD exactly and beats NEW sharply.
            fa_prop = int(by_key[(rho, "target_free_local_false_alarms", PROPOSED)]["fixed_count"])
            fa_old = int(by_key[(rho, "target_free_local_false_alarms", "history_guarded_per_path_ca_cfar")]["fixed_count"])
            fa_new = int(by_key[(rho, "target_free_local_false_alarms", "phase_slope_guarded_per_path_ca_cfar")]["fixed_count"])
            self.assertEqual(fa_prop, fa_old)
            self.assertLess(fa_prop, fa_new)
            # Walk detection beats both OLD and NEW; walk attenuation beats both OLD and NEW.
            det_prop = int(by_key[(rho, "confirmed_detection", PROPOSED)]["walk_count"])
            det_old = int(by_key[(rho, "confirmed_detection", "history_guarded_per_path_ca_cfar")]["walk_count"])
            det_new = int(by_key[(rho, "confirmed_detection", "phase_slope_guarded_per_path_ca_cfar")]["walk_count"])
            self.assertGreater(det_prop, det_old)
            self.assertGreater(det_prop, det_new)
            abs_prop = int(by_key[(rho, "target_attenuation", PROPOSED)]["walk_count"])
            abs_old = int(by_key[(rho, "target_attenuation", "history_guarded_per_path_ca_cfar")]["walk_count"])
            abs_new = int(by_key[(rho, "target_attenuation", "phase_slope_guarded_per_path_ca_cfar")]["walk_count"])
            self.assertLess(abs_prop, abs_old)
            self.assertLess(abs_prop, abs_new)

        # Verify TRI_MED negative result at 0.5 dv is recorded cleanly and complexity rows are positive.
        with (phase6 / "isac_phase6_generalization_speed.csv").open(encoding="utf-8", newline="") as f:
            tri_half = [int(r["wlk_det"]) for r in csv.DictReader(f)
                        if float(r["speed_bins"]) == 0.5 and r["method"] == ABLATION_TRI]
        self.assertEqual(sum(tri_half), 0)
        with (phase6 / "isac_phase6_complexity.csv").open(encoding="utf-8", newline="") as f:
            for r in csv.DictReader(f):
                self.assertGreater(float(r["total_120f_ms"]), 0.0)

    def test_saved_summary_matches_group_records(self):
        phase6 = ROOT / "phase6"
        groups = defaultdict(list)
        with (phase6 / f"{SYM_PREFIX}_groups.csv").open(encoding="utf-8", newline="") as stream:
            for row in csv.DictReader(stream):
                if row["phase"] == "late":
                    groups[row["metric"], row["method"]].append(row)

        self.assertEqual(len(groups), 28)
        expected_pairs = {(str(rep), str(offset)) for rep in range(1, 9) for offset in (0, 90, 180, 270)}
        for rows in groups.values():
            self.assertEqual(len(rows), 32)
            self.assertEqual({(row["replicate"], row["clutter_initial_phase_deg"]) for row in rows}, expected_pairs)

        with (phase6 / f"{SYM_PREFIX}_summary.csv").open(encoding="utf-8", newline="") as stream:
            summaries = list(csv.DictReader(stream))
        self.assertEqual({(row["metric"], row["method"], float(row["coherence"])) for row in summaries},
                         {(metric, method, rho) for metric, method in groups for rho in (0.925, 1.0)})
        self.assertEqual(len(summaries), 56)
        for row in summaries:
            rho = float(row["coherence"])
            tag = "0925" if rho == 0.925 else "100"
            rows = groups[row["metric"], row["method"]]
            exposure = sum(int(r["exposure"]) for r in rows)
            self.assertEqual(int(row["exposure"]), exposure)
            for echo in ("fixed", "walk"):
                count = sum(int(r[f"{echo}_{tag}"]) for r in rows)
                self.assertEqual(int(row[f"{echo}_count"]), count)
                self.assertAlmostEqual(float(row[f"{echo}_pct"]), 100 * count / exposure, places=12)


if __name__ == "__main__":
    unittest.main()
