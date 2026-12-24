"""Regression checks for the Phase 6 clutter-locking and path-mismatch diagnosis."""

from collections import defaultdict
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

from ofdm_isac_clutter_coherence import ALL_METHODS  # noqa: E402
from ofdm_isac_clutter_initial_phase_replicates import PREFIX as FIXED_PREFIX  # noqa: E402
from ofdm_isac_initial_phase import NEW, OLD  # noqa: E402
from ofdm_isac_interframe_range_walk import PREFIX as WALK_PREFIX  # noqa: E402
from ofdm_isac_mismatch_diagnosis import PREFIX, ROW_PATH_OWNER  # noqa: E402


class Phase6MismatchDiagnosisTest(unittest.TestCase):
    def test_row_path_owner_disjoint_and_covers_all_scenarios(self):
        self.assertEqual(set(ROW_PATH_OWNER), {"gap_0250", "gap_1125", "gap_1500", "middle_reversed"})
        self.assertEqual(len(ROW_PATH_OWNER["gap_0250"]), 9)
        self.assertEqual(len(ROW_PATH_OWNER["gap_1125"]), 9)
        self.assertEqual(len(ROW_PATH_OWNER["gap_1500"]), 9)
        self.assertEqual(len(ROW_PATH_OWNER["middle_reversed"]), 7)
        self.assertEqual(ROW_PATH_OWNER["middle_reversed"][37], "path01_overlap")
        self.assertEqual(ROW_PATH_OWNER["middle_reversed"][38], "path01_overlap")

    def test_saved_diagnosis_matches_archived_local_flags_and_spatial_sums(self):
        phase6 = ROOT / "phase6"
        with (phase6 / f"{PREFIX}_groups.csv").open(encoding="utf-8", newline="") as f:
            groups = list(csv.DictReader(f))
        with (phase6 / f"{PREFIX}_summary.csv").open(encoding="utf-8", newline="") as f:
            summary = list(csv.DictReader(f))
        with (phase6 / f"{PREFIX}_spatial.csv").open(encoding="utf-8", newline="") as f:
            spatial = list(csv.DictReader(f))

        self.assertEqual(len(groups), 2304)
        self.assertEqual(len(summary), 90)
        self.assertEqual(len(spatial), 720)

        # Verify spatial totals equal pooled summary totals for every (regime, coherence, method).
        sp_tot = defaultdict(lambda: [0, 0])
        for r in spatial:
            k = (r["regime"], float(r["coherence"]), r["method"])
            sp_tot[k][0] += int(r["flags"])
            sp_tot[k][1] += int(r["cuts"])
        for r in summary:
            if r["scenario_scope"] != "all_four":
                continue
            k = (r["regime"], float(r["coherence"]), r["method"])
            self.assertEqual(sp_tot[k][0], int(r["local_flags"]))
            self.assertEqual(sp_tot[k][1], int(r["local_cuts"]))
            self.assertGreaterEqual(int(r["local_flags"]), int(r["flags_on_ge025_frames"]))
            self.assertGreaterEqual(int(r["flags_on_ge025_frames"]), int(r["flags_on_ge050_frames"]))

        # Cross-check pooled archived totals for NEW and OLD.
        expected = {
            ("empty", 0.925, OLD): 62,
            ("empty", 1.0, OLD): 60,
            ("empty", 0.925, NEW): 315,
            ("empty", 1.0, NEW): 980,
            ("fixed", 0.925, OLD): 657,
            ("fixed", 1.0, OLD): 620,
            ("fixed", 0.925, NEW): 3369,
            ("fixed", 1.0, NEW): 10747,
            ("walk", 0.925, OLD): 820,
            ("walk", 1.0, OLD): 894,
            ("walk", 0.925, NEW): 3815,
            ("walk", 1.0, NEW): 16386,
        }
        for k, val in expected.items():
            self.assertEqual(sp_tot[k][0], val, k)


if __name__ == "__main__":
    unittest.main()
