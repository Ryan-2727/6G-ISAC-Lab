import csv
from math import erfc, sqrt
from pathlib import Path
import unittest

import nbformat
import numpy as np


PHASE4_DIR = Path(__file__).resolve().parents[1] / "phase4"


class Phase4ISACMVPTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        notebook_path = PHASE4_DIR / "ofdm_isac_mvp.ipynb"
        notebook = nbformat.read(notebook_path, as_version=4)
        nbformat.validate(notebook)
        definitions, = [cell for cell in notebook.cells if "mvp-definitions" in cell.metadata.get("tags", [])]
        cls.model = {}
        exec(compile(definitions.source, str(notebook_path), "exec"), cls.model)

    def test_same_qpsk_frame_for_communication_and_signed_doppler(self):
        model = self.model
        bits = np.indices((512, 256)).transpose(1, 2, 0).astype(np.int8) % 2
        tx_grid = model["qpsk_map"](bits)
        expected = np.array([[1 + 1j, 1 - 1j], [-1 + 1j, -1 - 1j]]) / np.sqrt(2)
        np.testing.assert_allclose(tx_grid[:2, :2], expected, rtol=0, atol=1e-12)
        frame = model["ofdm_transmit"](tx_grid)
        self.assertEqual(frame.shape, (640, 256))
        np.testing.assert_array_equal(frame[:128], frame[-128:])
        np.testing.assert_array_equal(model["qpsk_decide"](model["ofdm_receive"](frame)), bits)

        # Build the echo phase from chosen integer cycles, independently of echo_response().
        k = np.arange(512)[:, None]
        m = np.arange(256)[None, :]
        rx_grid = tx_grid * np.exp(-2j * np.pi * (17 * k / 512 + 9 * m / 256))
        power = model["range_doppler_power"](rx_grid, tx_grid)
        self.assertEqual(np.unravel_index(power.argmax(), power.shape), (17, 119))
        np.testing.assert_allclose(power[17, 119], 512 * 256, rtol=1e-12)
        self.assertLess(np.count_nonzero(power > 1e-18), 2)

    def test_shared_model_matches_notebook_and_isolates_configurations(self):
        from phase4.ofdm_isac_sweeps import create_mvp_model, load_mvp

        reference = self.model
        model = create_mvp_model()
        legacy = {}
        exec(load_mvp(), legacy)
        notebook = nbformat.read(PHASE4_DIR / "ofdm_isac_mvp.ipynb", as_version=4)
        definitions, = [cell.source for cell in notebook.cells if "mvp-definitions" in cell.metadata.get("tags", [])]
        model_source = (PHASE4_DIR / "isac_model.py").read_text(encoding="utf-8").split("\n\n", 1)[1]
        self.assertEqual(model_source.rstrip(), definitions.rstrip())
        bits = np.indices((512, 256)).transpose(1, 2, 0).astype(np.int8) % 2
        for candidate in (model, legacy):
            tx = candidate["qpsk_map"](bits)
            np.testing.assert_array_equal(tx, reference["qpsk_map"](bits))
            np.testing.assert_array_equal(candidate["ofdm_transmit"](tx), reference["ofdm_transmit"](tx))
            echo = tx * reference["echo_response"](62.15, 25.0)
            np.testing.assert_array_equal(candidate["range_doppler_power"](echo, tx),
                                          reference["range_doppler_power"](echo, tx))

        model.update(N_SUBCARRIERS=32, N_SYMBOLS=8, CP_SAMPLES=8)
        tx = model["qpsk_map"](np.zeros((32, 8, 2), dtype=np.int8))
        self.assertEqual(model["ofdm_transmit"](tx).shape, (40, 8))
        self.assertEqual(model["echo_response"](62.15, 25.0).shape, (32, 8))
        self.assertEqual(create_mvp_model()["N_SUBCARRIERS"], 512)
        self.assertEqual(reference["CP_SAMPLES"], 128)

    def test_cfar_uses_training_ring_and_only_counts_interior_cells(self):
        power = np.full((13, 15), 2.0)
        power[4:9, 5:10] = 100.0
        # The center training ring contains only 2s; the raised guard cells must be ignored.
        scale = 96 * (1e-4 ** (-1 / 96) - 1)
        power[6, 7] = 2 * scale + 0.01
        detected = self.model["cfar_detections"](power)
        self.assertTrue(detected[6, 7])
        self.assertFalse(detected[:5].any() or detected[-5:].any())
        self.assertFalse(detected[:, :5].any() or detected[:, -5:].any())
        power[6, 7] = 2 * scale - 0.01
        self.assertFalse(self.model["cfar_detections"](power)[6, 7])

    def test_saved_joint_metrics_and_sample_counts(self):
        with (PHASE4_DIR / "isac_joint_metrics.csv").open(encoding="utf-8", newline="") as output:
            rows = list(csv.DictReader(output))
        self.assertEqual(len(rows), 3)
        for row in rows:
            frames = int(row["frames"])
            self.assertEqual(int(row["symbol_count"]), frames * 512 * 256)
            self.assertEqual(int(row["bit_count"]), frames * 512 * 256 * 2)
            self.assertAlmostEqual(float(row["ber"]), int(row["bit_errors"]) / int(row["bit_count"]))
            self.assertAlmostEqual(float(row["ser"]), int(row["symbol_errors"]) / int(row["symbol_count"]))
            self.assertAlmostEqual(float(row["cfar_pd"]), int(row["cfar_detections"]) / frames)
            self.assertAlmostEqual(float(row["spectral_efficiency_bit_s_hz"]), 1.6)

        with (PHASE4_DIR / "isac_noise_only_cfar.csv").open(encoding="utf-8", newline="") as output:
            control, = csv.DictReader(output)
        cuts = int(control["inner_cuts"])
        self.assertEqual(cuts, int(control["frames"]) * (512 - 10) * (256 - 10))
        self.assertAlmostEqual(float(control["cfar_pfa"]), int(control["false_alarms"]) / cuts)

    def test_sweeps_change_one_dimension_and_preserve_rate_accounting(self):
        with (PHASE4_DIR / "isac_sweep_checks.csv").open(encoding="utf-8", newline="") as output:
            checks = {(int(row["subcarriers"]), int(row["symbols"])): row for row in csv.DictReader(output)}
        expected_sweeps = {(512, 256): "baseline", (256, 256): "bandwidth", (1024, 256): "bandwidth",
                           (512, 128): "observation_time", (512, 512): "observation_time"}
        self.assertEqual(set(checks), set(expected_sweeps))
        base = checks[512, 256]
        for (subcarriers, symbols), label in expected_sweeps.items():
            check = checks[subcarriers, symbols]
            self.assertEqual(check["sweep"], label)
            self.assertEqual(int(check["cp_samples"]) * 4, subcarriers)
            self.assertEqual(int(check["noiseless_bit_errors"]), 0)
            self.assertAlmostEqual(float(check["range_step_m"]), float(base["range_step_m"]) * 512 / subcarriers)
            self.assertAlmostEqual(float(check["velocity_step_m_s"]), float(base["velocity_step_m_s"]) * 256 / symbols)
            self.assertEqual(int(check["inner_cuts"]), int(check["frames"]) * (subcarriers - 10) * (symbols - 10))

        with (PHASE4_DIR / "isac_sweep_metrics.csv").open(encoding="utf-8", newline="") as output:
            rows = list(csv.DictReader(output))
        snr_pairs = {(0, -40), (6, -34), (12, -20)}
        actual_grid = [(int(row["subcarriers"]), int(row["symbols"]),
                       float(row["comm_snr_es_n0_db"]), float(row["sensing_snr_in_db"])) for row in rows]
        self.assertCountEqual(actual_grid, [(n, m, c, s) for n, m in expected_sweeps for c, s in snr_pairs])
        for row in rows:
            bits = 2 * int(row["subcarriers"]) * int(row["symbols"])
            self.assertEqual(int(row["raw_data_bits_per_frame"]), bits)
            self.assertEqual(int(row["bit_count"]), bits * int(row["frames"]))
            self.assertAlmostEqual(float(row["spectral_efficiency_bit_s_hz"]), 1.6)
            np.testing.assert_allclose(float(row["raw_data_rate_bps"]), bits / float(row["observation_time_s"]),
                                       rtol=1e-12)

    def test_subcarrier_spacing_couples_bandwidth_and_observation_time(self):
        with (PHASE4_DIR / "isac_spacing_checks.csv").open(encoding="utf-8", newline="") as output:
            checks = list(csv.DictReader(output))
        self.assertCountEqual([int(row["subcarrier_spacing_hz"]) for row in checks], [96_000, 120_000, 240_000])
        for row in checks:
            spacing = int(row["subcarrier_spacing_hz"])
            self.assertEqual((int(row["subcarriers"]), int(row["symbols"]), int(row["cp_samples"])), (512, 256, 128))
            self.assertEqual(int(row["noiseless_bit_errors"]), 0)
            self.assertEqual(float(row["bandwidth_hz"]), 512 * spacing)
            np.testing.assert_allclose(float(row["cp_duration_s"]), 0.25 / spacing, rtol=1e-12)
            np.testing.assert_allclose(float(row["observation_time_s"]), 320 / spacing, rtol=1e-12)
            np.testing.assert_allclose(float(row["range_step_m"]), 299_792_458 / (1024 * spacing), rtol=1e-12)
            np.testing.assert_allclose(float(row["velocity_step_m_s"]),
                                       (299_792_458 / 28e9) * spacing / 640, rtol=1e-12)
            self.assertLess(float(row["normalized_abs_doppler"]), 0.05)
            self.assertGreater(float(row["cp_range_limit_m"]), 62.15)
        self.assertEqual(len({row["false_alarms"] for row in checks}), 1)

        with (PHASE4_DIR / "isac_spacing_metrics.csv").open(encoding="utf-8", newline="") as output:
            rows = list(csv.DictReader(output))
        self.assertEqual(len(rows), 9)
        for comm_snr, sensing_snr in ((0, -40), (6, -34), (12, -20)):
            point = [row for row in rows if float(row["comm_snr_es_n0_db"]) == comm_snr
                     and float(row["sensing_snr_in_db"]) == sensing_snr]
            self.assertCountEqual([int(row["subcarrier_spacing_hz"]) for row in point], [96_000, 120_000, 240_000])
            for metric in ("bit_errors", "symbol_errors", "rms_evm", "spectral_efficiency_bit_s_hz"):
                self.assertEqual(len({row[metric] for row in point}), 1, metric)
            for row in point:
                self.assertEqual(int(row["raw_data_bits_per_frame"]), 262_144)
                self.assertAlmostEqual(float(row["raw_data_rate_bps"]), 1.6 * float(row["bandwidth_hz"]))

    def test_modulation_normalization_and_gray_qam_awgn_reference(self):
        with (PHASE4_DIR / "isac_modulation_comm.csv").open(encoding="utf-8", newline="") as output:
            rows = list(csv.DictReader(output))
        self.assertCountEqual([(row["modulation"], float(row["comm_snr_es_n0_db"])) for row in rows],
                              [(modulation, snr) for modulation in ("QPSK", "16QAM") for snr in (0, 6, 12)])
        for row in rows:
            self.assertAlmostEqual(float(row["actual_frame_mean_es"]), 1.0)
            if row["modulation"] == "16QAM":
                distance = sqrt(0.2 * 10 ** (float(row["comm_snr_es_n0_db"]) / 10))
                q1, q3, q5 = (0.5 * erfc(multiple * distance / sqrt(2)) for multiple in (1, 3, 5))
                self.assertAlmostEqual(float(row["ber_theory"]), (3 * q1 + 2 * q3 - q5) / 4, places=12)
                self.assertAlmostEqual(float(row["ser_theory"]), 1 - (1 - 1.5 * q1)**2, places=12)
                self.assertEqual(int(row["bit_count"]), 4 * int(row["symbol_count"]))
                self.assertAlmostEqual(float(row["spectral_efficiency_bit_s_hz"]), 3.2)

    def test_modulation_noise_factors_and_matched_filter_sidelobes(self):
        with (PHASE4_DIR / "isac_modulation_noise.csv").open(encoding="utf-8", newline="") as output:
            rows = [row for row in csv.DictReader(output) if row["modulation"] == "16QAM"]
        self.assertCountEqual([(row["method"], float(row["symbol_energy"])) for row in rows],
                              [(method, level) for method in ("division", "matched") for level in (0.2, 1, 1.8)])
        for row in rows:
            energy = float(row["symbol_energy"])
            factor = 1 / energy if row["method"] == "division" else energy
            self.assertAlmostEqual(float(row["noise_factor_theory"]), factor)
            self.assertLessEqual(abs(float(row["noise_factor_measured"]) - factor), 5 * float(row["noise_factor_se"]))
        with (PHASE4_DIR / "isac_modulation_checks.csv").open(encoding="utf-8", newline="") as output:
            checks = {(row["modulation"], row["method"]): row for row in csv.DictReader(output)}
        qam_division, qam_matched = checks["16QAM", "division"], checks["16QAM", "matched"]
        self.assertAlmostEqual(float(qam_division["rd_noise_factor_theory"]), 17 / 9)
        self.assertAlmostEqual(float(qam_matched["rd_noise_factor_theory"]), 1.0)
        self.assertAlmostEqual(float(qam_matched["on_grid_sidelobe_energy_ratio"]), 0.32)
        self.assertLess(float(qam_division["on_grid_sidelobe_energy_ratio"]), 1e-22)
        self.assertEqual(checks["QPSK", "division"]["false_alarms"], checks["QPSK", "matched"]["false_alarms"])

    def test_resource_allocation_preserves_energy_and_isolates_sensing_roles(self):
        with (PHASE4_DIR / "isac_resource_checks.csv").open(encoding="utf-8", newline="") as output:
            checks = {row["configuration"]: row for row in csv.DictReader(output)}
        with (PHASE4_DIR / "isac_resource_layouts.csv").open(encoding="utf-8", newline="") as output:
            layouts = {row["configuration"]: row for row in csv.DictReader(output)}
        expected = {"full_p16": (512, 32), "full_p8": (512, 64), "full_p4": (512, 128),
                    "notch_p8": (384, 48), "periodic_p8": (384, 48), "random_p8": (384, 48)}
        self.assertEqual(set(checks), set(expected))
        self.assertEqual(set(layouts), set(expected))
        for name, (active, pilot_count) in expected.items():
            row = checks[name]
            pilots = set(map(int, layouts[name]["pilot_indices"].split()))
            holes = set(map(int, layouts[name]["hole_indices"].split()))
            self.assertEqual((512 - len(holes), len(pilots)), (active, pilot_count))
            self.assertTrue(pilots.isdisjoint(holes))
            self.assertTrue((pilots | holes) <= set(range(512)))
            self.assertAlmostEqual(float(row["energy_per_active_tone"]) * active, 512)
            self.assertAlmostEqual(float(row["spectral_efficiency_bit_s_hz"]), 2 * (active - pilot_count) / 640)
            self.assertAlmostEqual(float(row["on_grid_peak_power"]), 512 * 256)
            self.assertEqual(int(row["noiseless_bit_errors"]), 0)

        self.assertEqual(layouts["periodic_p8"]["hole_indices"], " ".join(map(str, range(2, 512, 4))))
        self.assertAlmostEqual(float(checks["periodic_p8"]["native_psl_dbc"]), 10 * np.log10(1 / 9))
        with (PHASE4_DIR / "isac_resource_metrics.csv").open(encoding="utf-8", newline="") as output:
            rows = list(csv.DictReader(output))
        self.assertCountEqual([(row["configuration"], float(row["comm_snr_ref_db"])) for row in rows],
                              [(name, snr) for name in expected for snr in (0, 6, 12)])
        middle = {row["configuration"]: row for row in rows if float(row["comm_snr_ref_db"]) == 6}
        full = [middle[name] for name in ("full_p16", "full_p8", "full_p4")]
        self.assertGreater(float(full[0]["pilot_nmse"]), float(full[1]["pilot_nmse"]))
        self.assertGreater(float(full[1]["pilot_nmse"]), float(full[2]["pilot_nmse"]))
        for metric in ("cfar_detections", "r_rmse_m", "v_rmse_m_s"):
            self.assertEqual(len({row[metric] for row in full}), 1, metric)
