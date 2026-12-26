"""Evaluate closed-loop detection, cell-level local flag, and absorption impact of RD front-end registration index changes."""
import csv
from collections import defaultdict
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "phase7c"))
from ofdm_isac_bittrue import prepare_targets, close_targets
from bittrue_runtime import (
    gen, RangeAudit, KernelClient, IntegerScorer, IntegerCFAR,
    compile_kernel, configs, prepare_replicate, spread_for_config, clutter_for_scenario,
)
from rd_integer import matched_codes, transform, TWIDDLE


def main():
    val_path = HERE / "rd_frame_validation.csv"
    if not val_path.exists():
        raise FileNotFoundError(val_path)

    trajectories_to_replay = defaultdict(list)
    total_rows = 0
    total_index_flips = 0
    total_gate_flips = 0
    max_index_delta = 0
    echo_totals = defaultdict(int)
    with val_path.open(newline="") as handle:
        for r in csv.DictReader(handle):
            total_rows += 1
            echo_totals[r["echo"]] += 1
            flips = int(r["history_index_flips"])
            gflips = int(r["history_gate_flips"])
            md = int(r["history_max_index_delta"])
            total_index_flips += flips
            total_gate_flips += gflips
            if md > max_index_delta:
                max_index_delta = md
            if flips > 0 or gflips > 0:
                key = (int(r["replicate"]), int(r["config"]), r["scenario"])
                trajectories_to_replay[key].append(int(r["frame"]))

    print(
        f"Loaded {total_rows} frames; total_index_flips={total_index_flips}, "
        f"total_gate_flips={total_gate_flips}, max_index_delta={max_index_delta}, "
        f"affected_trajectories={len(trajectories_to_replay)}",
        flush=True,
    )

    directory = HERE / "work" / "frames"
    prepare_targets(directory)
    executable = directory / "bittrue_kernel.exe"
    if not executable.exists():
        executable = compile_kernel(directory)

    base = gen._setup_base()
    reg = base["reg"]
    rr, pair = reg.rows[:, None], reg.doppler_pair
    all_configs = list(configs())
    controls_list = list(base["controls"].items())
    controls_map = {name: (idx, ctrl) for idx, (name, ctrl) in enumerate(controls_list)}

    by_rep = defaultdict(list)
    for rep, cfg, scen in sorted(trajectories_to_replay):
        by_rep[rep].append((cfg, scen))

    audit = RangeAudit()
    client = KernelClient(executable, reg, audit)
    scorer = IntegerScorer(reg, base["fixed_gain"], base["noise_std"], audit)
    cfar = IntegerCFAR(base["mvp"], base["shape"], audit)
    buf_ref = np.empty(base["shape"], np.int64)
    buf_open = np.empty(base["shape"], np.int64)
    buf_closed = np.empty(base["shape"], np.int64)

    changed_rows = []
    # Aggregate metrics across all 84,480 frames (unaffected trajectories have zero h vs hf difference).
    agg = {
        e: dict(
            echo=e,
            total_frames=total_rows if e == "all" else echo_totals[e],
            affected_trajectories=0,
            changed_frames=0,
            index_flips=0,
            gate_flips=0,
            shift_sq_sum=0.0,
            max_shift_bins=0.0,
            local_flag_count_diff_frames_closed_vs_ref=0,
            local_flag_count_diff_frames_closed_vs_open=0,
            local_flag_cell_xor_closed_vs_ref=0,
            local_flag_cell_xor_closed_vs_open=0,
            local_flag_net_delta_closed_vs_ref=0,
            local_flag_net_delta_closed_vs_open=0,
            detection_flips_closed_vs_ref=0,
            detection_flips_closed_vs_open=0,
            detection_net_delta_closed_vs_ref=0,
            detection_net_delta_closed_vs_open=0,
            max_abs_atten_diff_db=0.0,
            absorption_flips_closed_vs_open=0,
        )
        for e in ("all", "empty", "walk")
    }

    try:
        for rep, items in sorted(by_rep.items()):
            noise, jitter, specs = prepare_replicate(base, rep, directory)
            try:
                for cfg_no, scen_name in items:
                    rho, mult, phases, offset, _ = all_configs[cfg_no]
                    scen_no, control = controls_map[scen_name]
                    spread = spread_for_config(base, jitter, rho, phases)
                    weak, paths, phase, cycles, cell, scale, targets = specs[mult]
                    received = clutter_for_scenario(base, spread, control, cycles, offset)
                    empty = (rep + cfg_no + scen_no) % 2 == 0
                    echo = "empty" if empty else "walk"
                    target_arr = None
                    if empty:
                        received *= base["scale"]
                        received += noise
                        gates = [None] * base["frames"]
                    else:
                        rot = gen.rotation_for_angle(paths, phase, cell, received[0, cell[0], cell[1]], 0)
                        received *= scale
                        received += noise
                        received += weak
                        _, target_arr, (_, _, _, gates) = next(t for t in targets if t[0] == "walk")
                        for t in range(base["frames"]):
                            received[t] += rot * target_arr[t]

                    h_ref, a_ref = client.history(received[:, rr, pair], base["variance"])
                    front_samples = np.empty((base["frames"], len(reg.rows), 2), complex)
                    front_codes_all = np.empty((base["frames"], 512, 256, 2), np.int64)
                    for t in range(base["frames"]):
                        codes, _ = matched_codes(received[t] / base["noise_std"])
                        out, _, _, _ = transform(codes, TWIDDLE)
                        front_codes_all[t] = out
                        front_samples[t] = (out[rr, pair, 0] + 1j * out[rr, pair, 1]) * base["noise_std"] / 2048.0
                    h_front, a_front = client.history(front_samples, base["variance"])

                    for key_e in ("all", echo):
                        agg[key_e]["affected_trajectories"] += 1

                    local = np.nonzero(control[-1][-1])
                    for t in range(base["frames"]):
                        idx_flips = int(np.count_nonzero(h_ref[t] != h_front[t]))
                        g_flips = int(np.count_nonzero(a_ref[t] != a_front[t]))
                        if idx_flips == 0 and g_flips == 0:
                            continue

                        shift_err = gen.SHIFT_GRID[h_front[t]] - gen.SHIFT_GRID[h_ref[t]]
                        shift_sq = float(np.sum(shift_err ** 2))
                        max_sh = float(np.max(np.abs(shift_err)))

                        ref_re, ref_im = scorer.rd_codes(received[t])
                        ref_pow = scorer.power_codes(ref_re, ref_im)
                        fr_pow = scorer.power_codes(front_codes_all[t, ..., 0], front_codes_all[t, ..., 1])

                        sc_ref = scorer.score(ref_pow, scorer.base_score(ref_pow), h_ref[t], buf_ref)
                        sc_open = scorer.score(fr_pow, scorer.base_score(fr_pow), h_ref[t], buf_open)
                        sc_closed = scorer.score(fr_pow, scorer.base_score(fr_pow), h_front[t], buf_closed)

                        f_ref = cfar.flags(sc_ref, *local, False)
                        f_open = cfar.flags(sc_open, *local, False)
                        f_closed = cfar.flags(sc_closed, *local, False)

                        n_ref, n_open, n_closed = int(f_ref.sum()), int(f_open.sum()), int(f_closed.sum())
                        xor_cr = int(np.count_nonzero(f_closed != f_ref))
                        xor_co = int(np.count_nonzero(f_closed != f_open))

                        d_ref = bool(cfar.main_detected(sc_ref, gates[t], False)) if gates[t] is not None else False
                        d_open = bool(cfar.main_detected(sc_open, gates[t], False)) if gates[t] is not None else False
                        d_closed = bool(cfar.main_detected(sc_closed, gates[t], False)) if gates[t] is not None else False

                        atten_diff_db = 0.0
                        abs_flip = False
                        if not empty and gates[t] is not None:
                            gr, gc = gates[t]
                            # Evaluate truth-gate target power weighting under h_ref vs h_front.
                            near_mask = (gc >= reg.near.start) & (gc < reg.near.stop)
                            if np.any(near_mask):
                                tp = np.abs(target_arr[t, gr[near_mask], gc[near_mask]]) ** 2
                                g0 = scorer.near_gain(tuple(int(v) for v in h_ref[t]))[gr[near_mask], gc[near_mask] - reg.near.start] / (1 << 20)
                                g1 = scorer.near_gain(tuple(int(v) for v in h_front[t]))[gr[near_mask], gc[near_mask] - reg.near.start] / (1 << 20)
                                w0 = float(np.sum(g0 * tp))
                                w1 = float(np.sum(g1 * tp))
                                if w0 > 0 and w1 > 0:
                                    atten_diff_db = float(10.0 * np.log10(w1 / w0))
                                    abs_flip = abs(atten_diff_db) > gen.ABSORPTION_DB

                        changed_rows.append(
                            dict(
                                replicate=rep, config=cfg_no, coherence=rho, speed_bins=mult,
                                scenario=scen_name, echo=echo, frame=t,
                                h_ref="_".join(map(str, h_ref[t])),
                                h_front="_".join(map(str, h_front[t])),
                                index_flips=idx_flips, gate_flips=g_flips,
                                max_shift_bins=max_sh,
                                ref_local_flags=n_ref, open_local_flags=n_open, closed_local_flags=n_closed,
                                local_xor_closed_vs_ref=xor_cr, local_xor_closed_vs_open=xor_co,
                                ref_detected=d_ref, open_detected=d_open, closed_detected=d_closed,
                                atten_diff_db=atten_diff_db,
                            )
                        )

                        for key_e in ("all", echo):
                            a = agg[key_e]
                            a["changed_frames"] += 1
                            a["index_flips"] += idx_flips
                            a["gate_flips"] += g_flips
                            a["shift_sq_sum"] += shift_sq
                            a["max_shift_bins"] = max(a["max_shift_bins"], max_sh)
                            a["local_flag_count_diff_frames_closed_vs_ref"] += int(n_closed != n_ref)
                            a["local_flag_count_diff_frames_closed_vs_open"] += int(n_closed != n_open)
                            a["local_flag_cell_xor_closed_vs_ref"] += xor_cr
                            a["local_flag_cell_xor_closed_vs_open"] += xor_co
                            a["local_flag_net_delta_closed_vs_ref"] += (n_closed - n_ref)
                            a["local_flag_net_delta_closed_vs_open"] += (n_closed - n_open)
                            a["detection_flips_closed_vs_ref"] += int(d_closed != d_ref)
                            a["detection_flips_closed_vs_open"] += int(d_closed != d_open)
                            a["detection_net_delta_closed_vs_ref"] += int(d_closed) - int(d_ref)
                            a["detection_net_delta_closed_vs_open"] += int(d_closed) - int(d_open)
                            a["max_abs_atten_diff_db"] = max(a["max_abs_atten_diff_db"], abs(atten_diff_db))
                            a["absorption_flips_closed_vs_open"] += int(abs_flip)
            finally:
                close_targets(specs)
    finally:
        client.close()

    summary_rows = []
    for e in ("all", "empty", "walk"):
        a = agg[e]
        n_shift_cells = max(1, a["total_frames"] * 3)
        rmse = float(np.sqrt(a["shift_sq_sum"] / n_shift_cells))
        row = dict(a)
        row["registration_rmse_bins"] = rmse
        del row["shift_sq_sum"]
        summary_rows.append(row)

    if changed_rows:
        with (HERE / "closed_loop_changed_frames.csv").open("w", newline="") as handle:
            w = csv.DictWriter(handle, fieldnames=list(changed_rows[0]))
            w.writeheader()
            w.writerows(changed_rows)

    with (HERE / "closed_loop_summary.csv").open("w", newline="") as handle:
        w = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        w.writeheader()
        w.writerows(summary_rows)

    for row in summary_rows:
        print(row, flush=True)


if __name__ == "__main__":
    main()
