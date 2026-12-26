"""Audit the archived Phase 7D frame, RTL and routed timing evidence."""

import csv
import hashlib
import json
import re
import unittest
from collections import defaultdict
from pathlib import Path

PHASE = Path(__file__).resolve().parents[1] / "phase7" / "phase7d"
EVIDENCE = PHASE / "evidence"


def read_rows(name):
    with (PHASE / name).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def trajectory(row):
    return row["replicate"], row["config"], row["scenario"], row["echo"]


def log_fields(name, prefix):
    text = (EVIDENCE / name).read_text(encoding="utf-8")
    lines = [line for line in text.splitlines() if line.startswith(prefix + " ")]
    if len(lines) != 1 or "FATAL" in text or "$finish called" not in text:
        raise AssertionError(f"Incomplete or failed simulation: {name}")
    return {key: int(value) for key, value in re.findall(r"(\w+)\s*=\s*(\d+)", lines[0])}


class Phase7RDRTLTest(unittest.TestCase):
    def test_source_manifest(self):
        records = read_rows("evidence/source_sha256.csv")
        required = {"history_ema_gate.sv", "path_registration.sv", "gain_scorer.sv", "ca_cfar_2d.sv",
                    "asym_f99_top.sv", "rd_frame_parallel.sv", "fft_vector.sv", "mul36x28_pipe.sv",
                    "tb_asym_f99.sv", "tb_rd_frame_parallel.sv", "rd_frame_summary.csv",
                    "closed_loop_summary.csv"}
        self.assertTrue(required.issubset({row["file"] for row in records}))
        for row in records:
            with self.subTest(file=row["file"]):
                self.assertEqual(hashlib.sha256((PHASE / row["file"]).read_bytes()).hexdigest(), row["sha256"])

    def test_complete_frame_summary(self):
        frames = read_rows("rd_frame_validation.csv")
        summaries = {row["echo"]: row for row in read_rows("rd_frame_summary.csv")}
        grouped = defaultdict(list)
        for row in frames:
            grouped[trajectory(row)].append(int(row["frame"]))
        self.assertEqual(len(grouped), 704)
        self.assertTrue(all(sorted(indices) == list(range(120)) for indices in grouped.values()))
        self.assertEqual({int(row["replicate"]) for row in frames}, set(range(1, 9)))
        self.assertEqual({int(row["config"]) for row in frames}, set(range(22)))
        self.assertEqual(set(summaries), {"all", "empty", "walk"})
        for echo, expected in (("all", 84480), ("empty", 42240), ("walk", 42240)):
            with self.subTest(echo=echo):
                rows = [row for row in frames if echo == "all" or row["echo"] == echo]
                summary = summaries[echo]
                self.assertEqual(len(rows), expected)
                self.assertEqual(int(summary["frames"]), expected)
                self.assertEqual(int(summary["planned_frames"]), expected)
                self.assertEqual(int(summary["trajectories"]), expected // 120)
                self.assertEqual(summary["complete"], "True")
                self.assertAlmostEqual(float(summary["mean_rmse"]), sum(float(r["rmse"]) for r in rows) / expected, places=12)
                self.assertAlmostEqual(float(summary["max_rmse"]), max(float(r["rmse"]) for r in rows), places=12)
                self.assertLessEqual(float(summary["max_rmse"]), 0.000201)
                for name in ("input_clips", "output_clips", "history_index_flips", "history_gate_flips",
                             "reference_local_flags", "integer_rd_local_flags", "component_code_flips", "components"):
                    self.assertEqual(int(summary[name]), sum(int(r[name]) for r in rows))
                self.assertEqual(max(int(r["max_component_code_delta"]) for r in rows), 1)
                self.assertEqual(int(summary["max_component_code_delta"]), 1)
                self.assertEqual(int(summary["input_clips"]), 0)
                self.assertEqual(int(summary["output_clips"]), 0)
                self.assertEqual(sum(r["reference_detected"] != r["integer_rd_detected"] for r in rows), 0)
                self.assertEqual(int(summary["detection_flips"]), 0)
                for field in ("reference_detected", "integer_rd_detected"):
                    self.assertEqual(int(summary[field]), sum(r[field] == "True" for r in rows))
        self.assertEqual(int(summaries["all"]["reference_detected"]), 21079)
        self.assertEqual(int(summaries["all"]["local_flag_count_change_frames"]), 1)
        count_changes = [r for r in frames if r["reference_local_flags"] != r["integer_rd_local_flags"]]
        self.assertEqual(len(count_changes), 1)
        self.assertEqual(trajectory(count_changes[0]), ("6", "10", "middle_reversed", "walk"))
        self.assertEqual(count_changes[0]["frame"], "1")
        self.assertEqual((count_changes[0]["reference_local_flags"], count_changes[0]["integer_rd_local_flags"]), ("2", "1"))
        self.assertEqual((count_changes[0]["history_index_flips"], count_changes[0]["history_gate_flips"]), ("0", "0"))
        self.assertEqual(int(summaries["all"]["csharp_exact_frames"]), 16)

    def test_closed_loop_and_critical_track(self):
        changes = read_rows("closed_loop_changed_frames.csv")
        summaries = {row["echo"]: row for row in read_rows("closed_loop_summary.csv")}
        rd = {row["echo"]: row for row in read_rows("rd_frame_summary.csv")}
        critical = ("6", "9", "gap_0250", "walk")
        self.assertEqual(len(changes), 63)
        self.assertEqual(len({trajectory(r) for r in changes}), 46)
        for echo, count in (("all", 84480), ("empty", 42240), ("walk", 42240)):
            rows = [r for r in changes if echo == "all" or r["echo"] == echo]
            s = summaries[echo]
            self.assertEqual(int(s["total_frames"]), count)
            self.assertEqual(int(s["changed_frames"]), len(rows))
            self.assertEqual(int(s["affected_trajectories"]), len({trajectory(r) for r in rows}))
            for name in ("index_flips", "gate_flips"):
                self.assertEqual(int(s[name]), sum(int(r[name]) for r in rows))
                self.assertEqual(int(s[name]), int(rd[echo]["history_" + name]))
            self.assertAlmostEqual(float(s["max_shift_bins"]), max(float(r["max_shift_bins"]) for r in rows))
            square_sum = sum(sum(((int(a) - int(b)) * 0.025) ** 2 for a, b in
                                 zip(r["h_ref"].split("_"), r["h_front"].split("_"))) for r in rows)
            self.assertAlmostEqual(float(s["registration_rmse_bins"]), (square_sum / (3 * count)) ** 0.5)
            for mode, original in (("ref", "ref"), ("open", "open")):
                flips = [r for r in rows if r[original + "_detected"] != r["closed_detected"]]
                xor = [r for r in rows if int(r["local_xor_closed_vs_" + mode])]
                self.assertEqual(int(s["detection_flips_closed_vs_" + mode]), len(flips))
                self.assertEqual(int(s["local_flag_cell_xor_closed_vs_" + mode]),
                                 sum(int(r["local_xor_closed_vs_" + mode]) for r in rows))
                self.assertEqual(len(flips), 0 if echo == "empty" else 4)
                self.assertEqual(sum(int(r["local_xor_closed_vs_" + mode]) for r in xor), 0 if echo == "empty" else 4)
                for row in flips + xor:
                    self.assertEqual(trajectory(row), critical)
                    self.assertIn(int(row["frame"]), range(86, 96))
        self.assertAlmostEqual(float(summaries["all"]["registration_rmse_bins"]), 0.005688994836302342)
        detection = [r for r in changes if r["open_detected"] != r["closed_detected"]]
        self.assertEqual({int(r["frame"]) for r in detection}, {87, 88, 89, 92})
        self.assertTrue(all(r["open_detected"] == "True" and r["closed_detected"] == "False" for r in detection))
        marked = [r for r in changes if int(r["local_xor_closed_vs_open"])]
        self.assertEqual({int(r["frame"]) for r in marked}, {87, 89, 92, 94})
        absorption = [r for r in changes if abs(float(r["atten_diff_db"])) > 1.0]
        self.assertEqual(len(absorption), int(summaries["all"]["absorption_flips_closed_vs_open"]))
        self.assertEqual(len(absorption), 7)
        self.assertTrue(all(trajectory(r) == critical for r in absorption))
        self.assertAlmostEqual(max(abs(float(r["atten_diff_db"])) for r in changes), 2.022566196026428)

    def test_rd_rtl_regressions(self):
        cases = (("impulse", 6, 1, 0, 288012, 0), ("noise", 6, 1, 0, 288012, 0),
                 ("stall", 6, 4, 1, 358717, 0), ("fullscale", 6, 1, 0, 288012, 1),
                 ("lanes4", 4, 1, 0, 428304, 0), ("lanes5", 5, 1, 0, 344757, 0))
        for name, lanes, latency, stall, cycles, sat in cases:
            with self.subTest(case=name):
                data = log_fields(f"sim_parallel_{name}.log", "RD_FRAME_PARALLEL")
                self.assertEqual(data, dict(lanes=lanes, lat=latency, stall=stall, cycles=cycles,
                                            reads=262144, writes=262144, mismatches=0, overflow=0, saturation=sat))

    def test_adaptive_rtl_regression(self):
        name = "sim_asym_f99_release.log"
        history = log_fields(name, "ADAPT_HISTORY")
        self.assertEqual(history["frames"], 120)
        for key in ("err_h", "err_open", "err_app", "hist_sat"):
            self.assertEqual(history[key], 0)
        self.assertEqual(history["max_reg_cyc"], 77149)
        self.assertEqual(history["max_hist_cyc"], 47569)
        self.assertEqual(log_fields(name, "ADAPT_NEAR_GAIN"), dict(cells=5632, err_ng=0, total_cyc=197120))
        cfar = log_fields(name, "ADAPT_CFAR")
        self.assertEqual(cfar["checked"], 502 * 246)
        for key in ("err_cfar", "err_max", "err_top"):
            self.assertEqual(cfar[key], 0)
        self.assertEqual(cfar["total_cyc"], 131088)

    def test_single_chip_lane_budget(self):
        # Synthesis only for 4/5 lanes: both exceed the 3.1 ms budget at the target clock.
        top = json.loads((EVIDENCE / "asym_f99_top_release_tw40_pnr.json").read_text(encoding="utf-8"))
        adaptive_dsp = top["utilization"]["MULT18X18D"]["used"]
        self.assertEqual(adaptive_dsp, 66)
        for lanes, cycles, dsp in ((4, 428304, 64), (5, 344757, 80)):
            log = (EVIDENCE / f"yosys_rd_lanes{lanes}.log").read_text(encoding="utf-8")
            self.assertIn("Printing statistics.", log)
            self.assertEqual(int(re.findall(r"^\s*(\d+)\s+MULT18X18D\s*$", log, re.M)[-1]), dsp)
            self.assertLessEqual(dsp + adaptive_dsp, 156)
            self.assertGreater(cycles / 100000, 3.1)
        self.assertGreater(96 + adaptive_dsp, 156)

    def test_routed_reports_match_logs(self):
        cases = [
            ("rd_frame_parallel", "rd_frame_parallel", "rd_frame_parallel_router1"),
            ("history_ema_gate_converged", "history_ema_gate_converged", "history_ema_gate_converged"),
            ("asym_f99_top_release_tw40", "asym_f99_top_release", "asym_f99_top_release_tw40"),
            ("gain_scorer_release", "gain_scorer_release", "gain_scorer_release"),
        ]
        cases += [(name + "_final_complete",) * 3 for name in
                  ("path_registration", "ca_cfar_2d")]
        for report_tag, synth_tag, route_tag in cases:
            with self.subTest(top=report_tag):
                report = json.loads((EVIDENCE / f"{report_tag}_pnr.json").read_text(encoding="utf-8"))
                route_log = (EVIDENCE / f"nextpnr_{route_tag}.log").read_text(encoding="utf-8")
                synth_log = (EVIDENCE / f"yosys_{synth_tag}.log").read_text(encoding="utf-8")
                self.assertIn("Program finished normally.", route_log)
                self.assertIn("Routing complete.", route_log)
                self.assertIn("Printing statistics.", synth_log)
                self.assertEqual(len(report["fmax"]), 1)
                frequency = next(iter(report["fmax"].values()))
                self.assertEqual(frequency["constraint"], 100)
                self.assertGreaterEqual(frequency["achieved"], 100)
                if report_tag == "rd_frame_parallel":
                    self.assertLessEqual(288012 / (1000 * frequency["achieved"]), 3.1)
                    self.assertGreater(358717 / (1000 * frequency["achieved"]), 3.1)
                match = re.findall(r"Max frequency for clock .+?: ([\d.]+) MHz \((PASS|FAIL) at 100\.00 MHz\)", route_log)
                self.assertTrue(match, route_tag)
                self.assertAlmostEqual(float(match[-1][0]), frequency["achieved"], places=2)
                self.assertEqual(match[-1][1], "PASS" if frequency["achieved"] >= 100 else "FAIL")
                for resource in ("MULT18X18D", "DP16KD", "TRELLIS_FF"):
                    used = report["utilization"][resource]["used"]
                    available = report["utilization"][resource]["available"]
                    self.assertLessEqual(used, available)
                    stat = re.findall(r"^\s*(\d+)\s+" + resource + r"\s*$", synth_log, re.M)
                    self.assertEqual(int(stat[-1]) if stat else 0, used)
                    self.assertRegex(route_log, rf"{resource}:\s+{used}/\s*{available}\b")
                for resource in ("TRELLIS_COMB", "TRELLIS_IO"):
                    used = report["utilization"][resource]["used"]
                    available = report["utilization"][resource]["available"]
                    self.assertLessEqual(used, available)
                    self.assertRegex(route_log, rf"{resource}:\s+{used}/\s*{available}\b")
                self.assertEqual(report["utilization"]["MULT18X18D"]["available"], 156)

if __name__ == "__main__":
    unittest.main()
