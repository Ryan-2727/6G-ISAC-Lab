"""Mixed-width storage, shared replay and discrete fit checks for Phase 7B."""

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "phase7" / "phase7b"))
from ofdm_isac_mixed_precision import FixedTracker, PROFILES, fit_steps, storage, diagnosis_plan, read_csv, OUTPUT
from ofdm_isac_per_path_registration import PathRegistration
from summarize_mixed_precision import paired_rows, numeric_summary, decide
from summarize_fixed_point import summary_rows
from ofdm_isac_mixed_precision import gen


class Phase7MixedPrecisionTest(unittest.TestCase):
    def test_stage_widths_and_persistent_cost(self):
        self.assertEqual(storage("16")["packed_state_bytes"], 4704)
        self.assertEqual(storage("20")["packed_state_bytes"], 5880)
        self.assertEqual(storage("profile_ema20")["state_bits"]-storage("16")["state_bits"], 96)
        self.assertEqual(storage("template20")["coefficient_bits"]-storage("16")["coefficient_bits"], 4*3*81*12)

    def test_uniform_equivalence_cache_and_causality(self):
        cal = np.ones((512, 256))
        for anchor, gain in zip((36, 39, 43), (20, 10, 5)):
            cal[anchor, 127:130] += gain
        reg = PathRegistration(1/cal)
        rng = np.random.default_rng(20261224)
        samples = rng.normal(size=(64, len(reg.rows), 2)) + 1j*rng.normal(size=(64, len(reg.rows), 2))
        changed = samples.copy()
        changed[30:] *= 2j
        cache = {}
        for name in ("16", "20", "profile_ema20", "history16"):
            tracker = FixedTracker(reg, name, PROFILES[name])
            expected = tracker.history(samples, 1.)
            actual = tracker.history(samples, 1., fft_cache=cache)
            for x,y in zip(expected, actual):
                np.testing.assert_array_equal(x,y)
            if name in ("16", "20"):
                for x,y in zip(actual, FixedTracker(reg,int(name)).history(samples,1.)):
                    np.testing.assert_array_equal(x,y)
            h,a = tracker.history(changed, 1.)
            np.testing.assert_array_equal(expected[0][:31],h[:31])
            np.testing.assert_array_equal(expected[1][:30],a[:30])
            obs = np.linspace(0., 3., len(reg.rows))
            start = np.full(3, reg.center)
            np.testing.assert_array_equal(fit_steps(tracker.reg, obs, start)[0], tracker.reg.fit(obs,start))

    def test_diagnosis_covers_archived_failures(self):
        rows = read_csv(OUTPUT.parent/"isac_fixed_point_metrics.csv")
        failed, selected, traces = diagnosis_plan(rows)
        self.assertEqual(len(failed), 18)
        self.assertEqual(len(selected), 536)
        self.assertTrue(traces.issubset(selected.keys()))

    def test_diagnostic_replay_and_gate_event(self):
        metrics = read_csv(OUTPUT/"mixed_precision_diagnosis_metrics.csv")
        groups = read_csv(OUTPUT/"mixed_precision_diagnosis_groups.csv")
        ranking = {r["configuration"]: r for r in read_csv(OUTPUT/"mixed_precision_diagnosis_ranking.csv")}
        self.assertEqual(len(metrics), 536*len(PROFILES))
        self.assertEqual(len(groups), 18*len(PROFILES))
        self.assertEqual(int(ranking["16"]["failed_known_groups"]), 17)
        self.assertEqual(int(ranking["20"]["failed_known_groups"]), 1)
        for name in ("ema_template20", "history16"):
            self.assertEqual(int(ranking[name]["failed_known_groups"]), 0)
        probe = {r["configuration"]:r for r in read_csv(OUTPUT/"mixed_precision_gate_probe.csv")}
        self.assertEqual(probe["0"]["effective_compensation"], "False")
        self.assertEqual(probe["20"]["effective_compensation"], "True")
        self.assertAlmostEqual(float(probe["20"]["following_registration_max_error_bins"]), 1.175)
        for name in ("ema_template20", "history16"):
            self.assertEqual(probe[name]["effective_compensation"], "False")

    def test_full_pairing_and_selection(self):
        archive = read_csv(OUTPUT.parent/"isac_fixed_point_metrics.csv")
        replay = read_csv(OUTPUT/"mixed_precision_replay_metrics.csv")
        self.assertEqual(len(replay), 84160)
        rows, names = paired_rows(archive, replay)
        self.assertEqual(len(names), 6)
        pooled = summary_rows(rows)
        individual = [dict(replicate=rep, **r) for rep in gen.REPLICATES
                      for r in summary_rows([r for r in rows if int(r["replicate"])==rep])]
        numeric = [r for r in read_csv(OUTPUT.parent/"isac_fixed_point_numeric.csv") if r["bits"] in ("16", "20")]
        numeric.extend(read_csv(OUTPUT/"mixed_precision_replay_numeric.csv"))
        decisions = decide(pooled, individual, numeric_summary(numeric), names)
        self.assertEqual([r["configuration"] for r in decisions if r["strict_pass"]], ["ema_template20", "history16"])
        self.assertEqual([r["configuration"] for r in decisions if r["recommended"]], ["ema_template20"])
        self.assertTrue(all(r["pooled_pass"] and r["saturation"]==0 for r in decisions))


if __name__ == "__main__":
    unittest.main()
