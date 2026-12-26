"""Diagnose clutter-locking, path-registration mismatch, and local false-alarm surges in Phase 6."""

from collections import defaultdict
import csv
import gc
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

import ofdm_isac_phase_boundary_replicates as shared
from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_coherence import ALL_METHODS, SCENARIOS, WIDTH, column_power, match_spectrum, phase_model
from ofdm_isac_clutter_initial_phase_replicates import COHERENCES, PHASE_OFFSETS, PREFIX as FIXED_PREFIX
from ofdm_isac_clutter_slope_gap import shifted_columns
from ofdm_isac_coherence_midpoint import OUTPUT_DIR, read_rows, write_rows
from ofdm_isac_gate_decomposition import close_memmap, prepare_targets, score_from_power
from ofdm_isac_history_target_guard import HISTORY_LENGTH
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_initial_phase import NEW, OLD, rotation_for_angle
from ofdm_isac_interframe_phase import FRAME_PERIOD_S
from ofdm_isac_interframe_range_walk import PREFIX as WALK_PREFIX
from ofdm_isac_motion_scoring import SparseCFAR
from ofdm_isac_online_background import ALPHA, PHASES, SHIFT_GRID
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_phase_cycle_replicates import GRID, REPLICATES
from ofdm_isac_phase_slope_guard import fit_histories


PREFIX = "isac_mismatch_diagnosis"
FIT_NAMES = (ALL_METHODS[4], OLD, NEW)  # per_path, history_guard, phase_slope_guard
REGIMES = ("empty", "fixed", "walk")
PATH_ROW_BANDS = ((34, 35, 36, 37), (38, 39, 40, 41), (42, 43, 44, 45))
DOPPLER_OFFSETS = (-5, -4, -3, -2, -1, 1, 2, 3, 4, 5)
# Disjoint path ownership of local rows for each scenario (middle_reversed rows 37, 38 are shared by paths 0 & 1).
ROW_PATH_OWNER = {
    "gap_0250": {36: "path0", 37: "path0", 38: "path0", 39: "path1", 40: "path1", 41: "path1", 43: "path2", 44: "path2", 45: "path2"},
    "gap_1125": {35: "path0", 36: "path0", 37: "path0", 39: "path1", 40: "path1", 41: "path1", 43: "path2", 44: "path2", 45: "path2"},
    "gap_1500": {34: "path0", 35: "path0", 36: "path0", 39: "path1", 40: "path1", 41: "path1", 43: "path2", 44: "path2", 45: "path2"},
    "middle_reversed": {36: "path0", 37: "path01_overlap", 38: "path01_overlap", 39: "path1", 43: "path2", 44: "path2", 45: "path2"},
}


def checkpoint(directory, kind, offset, rho, rep):
    return directory / f"{kind}_{offset}_{round(1000 * rho)}_{rep}.csv"


def profile_min_history(reg, samples, variance):
    """Causal min(-1, +1) clutter profile fed to PathRegistration.fit at each frame t."""
    profile = reg.profile.copy()
    out = np.empty((len(samples), len(reg.rows)), dtype=float)
    for t, received in enumerate(samples):
        out[t] = profile.min(axis=1)
        profile = (1 - ALPHA) * profile + ALPHA * (abs(received) ** 2 / variance - 1)
    return out


def measure_diagnosis_slice(offset, rho, groups, directory):
    """Run microscopic registration & local-flag diagnostics for one (offset, rho, groups) slice."""
    mvp = create_mvp_model()
    shape = (mvp["N_SUBCARRIERS"], mvp["N_SYMBOLS"])
    frames = mvp["N_TRIALS"]
    center = shape[1] // 2
    tx = mvp["qpsk_map"](rng(mvp, DATA_KEY).integers(0, 2, size=(*shape, 2), dtype=np.int8))
    static = static_clutter(mvp, tx, mvp["ofdm_transmit"](tx))[list(CLUTTER_BINS), center]
    iid = random_phases(mvp, CLUTTER_PHASE_KEY, frames, shape[1])
    bins = np.arange(shape[1]) - center
    reference_cycles = (bins - 0.2 * np.sign(bins)) * FRAME_PERIOD_S / (shape[1] * mvp["T_SYM_S"])
    reference_cycles -= np.round(reference_cycles)
    noise_std = abs(mvp["ALPHA"]) * np.sqrt(10 ** (-SENSING_SNR_DB / 10))
    variance = noise_std ** 2
    scale = np.sqrt(mean_power(shared.accepted_case(mvp, tx, 25)[3]) * 10 ** (CLUTTER_DB / 10))
    fixed_gain = background_gain(mvp, tx, static, scale, noise_std)
    reg = PathRegistration(fixed_gain)
    sparse = SparseCFAR(mvp, shape)
    pair = reg.doppler_pair

    case = shared.accepted_case(mvp, tx, mvp["DELTA_V_M_S"])
    weak, scenes = shared.range_cases(mvp, tx, case)
    _, truth, full = next(s for s in scenes if s[0]["separation_label"] == "0")
    paths = shared.target_components(mvp, tx, truth, full - weak)
    phase, cycles = shared.phase_history(mvp, FRAME_PERIOD_S, truth, frames)
    r_anc, b_anc = np.unravel_index(np.argmax(abs(paths[0, reg.rows[:, None], pair])), (len(reg.rows), 2))
    cell = (reg.rows[r_anc], pair[b_anc])
    target_scale = np.sqrt(mean_power(case[3]) * 10 ** (CLUTTER_DB / 10))
    zero = clutter_spectrum(mvp, tx, iid, WIDTH, static)[0]
    controls = {}
    for name, drifts in (*LADDER, *DIAGNOSTICS):
        if name in SCENARIOS:
            base, _ = shift_paths(zero, shape[0], drifts)
            controls[name] = drifts, column_power(base), base[:, :, center].copy(), independent_masks(mvp, shape, drifts)
            del base

    fixed_target = np.load(directory / "fixed_target.npy", mmap_mode="r")
    walk_target = np.load(directory / "walk_target.npy", mmap_mode="r")
    fixed_samples = fixed_target[:, reg.rows[:, None], pair]
    walk_samples = walk_target[:, reg.rows[:, None], pair]
    band_idx = [np.array([np.flatnonzero(reg.rows == r)[0] for r in band]) for band in PATH_ROW_BANDS]
    aliased_slopes = cycles[[1, 0]]  # [-1 Doppler slope, +1 Doppler slope]
    late = PHASES["late"]
    late_frames = list(range(*late.indices(frames)))
    clutter_rot = np.exp(1j * np.deg2rad(offset))
    buf = np.empty_like(fixed_gain)

    try:
        for rep in groups:
            diag_rows = []
            cell_rows = []
            gen = shared.replicate_rng(mvp, SENSING_KEY, rep)
            noise = np.empty((frames, *shape), dtype=complex)
            for t in range(frames):
                noise[t] = rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx)
            jitter = shared.jitter_for_replicate(mvp, iid, rep)
            spread = clutter_spectrum(mvp, tx, phase_model(jitter, reference_cycles, rho), WIDTH, static)[0]

            for name, (drifts, power_ref, dc, masks) in controls.items():
                drifts_arr = np.asarray(drifts, dtype=float)
                clutter, _ = shift_paths(spread, shape[0], drifts)
                match_spectrum(clutter, power_ref, dc)
                shifted, _ = shifted_columns(clutter[:, :, pair], reference_cycles[pair], cycles[0], 0)
                clutter[:, :, pair] = shifted
                if offset:
                    clutter[:, :, :center] *= clutter_rot
                    clutter[:, :, center + 1:] *= clutter_rot
                start = clutter[0, cell[0], cell[1]]
                loc_r, loc_b = np.nonzero(masks[-1])
                loc_dv = loc_b - center
                loc_owner = np.array([ROW_PATH_OWNER[name][int(rr)] for rr in loc_r])
                rotations = [(a, rotation_for_angle(paths, phase, cell, start, a)) for a in GRID]

                # Precompute absent histories on empty and without.
                empty = scale * clutter
                np.add(noise, empty, out=empty)
                empty_s = empty[:, reg.rows[:, None], pair]
                empty_fits, empty_app, empty_slopes, empty_orig_app = fit_histories(reg, empty_s, variance)
                empty_res = empty_s / np.sqrt(variance)  # recompute residual profile via exact formula
                from ofdm_isac_phase_slope_guard import compensated_samples
                empty_res_c, _, _ = compensated_samples(empty_res)
                empty_prof_base = profile_min_history(reg, empty_s, variance)
                empty_prof_new = profile_min_history(reg, empty_res_c, 1.0)

                # Cache per-frame local flags on empty[t] (late window).
                empty_flags = np.zeros((3, len(late_frames), len(loc_r)), dtype=bool)
                for k_t, t in enumerate(late_frames):
                    p_t = abs(empty[t]) ** 2
                    f_t = p_t * fixed_gain
                    cache = {}
                    for m_i in range(3):
                        idx = empty_fits[m_i][t]
                        key = (int(idx[0]), int(idx[1]), int(idx[2]))
                        if key not in cache:
                            sc = score_from_power(reg, p_t, f_t, idx, buf)
                            cache[key] = sparse.flags(sc, loc_r, loc_b, False)
                        empty_flags[m_i, k_t] = cache[key]
                del empty

                # Summarize empty regime
                for m_i, m_name in enumerate(FIT_NAMES):
                    sh = SHIFT_GRID[empty_fits[m_i][late]]  # (56, 3)
                    err = sh - drifts_arr[None, :]
                    abs_err = abs(err)
                    row_d = dict(
                        clutter_initial_phase_deg=offset, coherence=rho, replicate=rep, scenario=name,
                        regime="empty", method=m_name, evaluations=len(late_frames),
                        local_cuts=len(late_frames) * len(loc_r),
                        local_flags=int(empty_flags[m_i].sum()),
                        local_flags_any_ge025=int(empty_flags[m_i][np.any(abs_err >= 0.25, axis=1)].sum()),
                        local_flags_any_ge050=int(empty_flags[m_i][np.any(abs_err >= 0.50, axis=1)].sum()),
                        frames_any_ge025=int(np.any(abs_err >= 0.25, axis=1).sum()),
                        frames_any_ge050=int(np.any(abs_err >= 0.50, axis=1).sum()),
                    )
                    for q in range(3):
                        row_d[f"path{q}_bias"] = float(err[:, q].mean())
                        row_d[f"path{q}_mae"] = float(abs_err[:, q].mean())
                        row_d[f"path{q}_rmse"] = float(np.sqrt(np.mean(err[:, q] ** 2)))
                        row_d[f"path{q}_ge025_frames"] = int((abs_err[:, q] >= 0.25).sum())
                        row_d[f"path{q}_ge050_frames"] = int((abs_err[:, q] >= 0.50).sum())
                        row_d[f"path{q}_perturb_mae"] = 0.0
                        if m_i == 2:
                            app_q = empty_app[late][:, band_idx[q], :]
                            sl_q = empty_slopes[late][:, band_idx[q], :]
                            hit_q = app_q & (abs((sl_q - aliased_slopes[None, None, :]) - np.round(sl_q - aliased_slopes[None, None, :])) <= 1 / HISTORY_LENGTH)
                            row_d[f"path{q}_app_neg1"] = float(app_q[:, :, 0].mean())
                            row_d[f"path{q}_app_pos1"] = float(app_q[:, :, 1].mean())
                            row_d[f"path{q}_app_either"] = float(np.any(app_q, axis=2).mean())
                            row_d[f"path{q}_slope_hit"] = float(hit_q.sum() / max(int(app_q.sum()), 1))
                            base_p = float(np.maximum(empty_prof_base[late][:, band_idx[q]], 0).mean())
                            new_p = float(np.maximum(empty_prof_new[late][:, band_idx[q]], 0).mean())
                            row_d[f"path{q}_prof_ratio"] = new_p / base_p if base_p > 0 else np.nan
                        elif m_i == 1:
                            app_q = empty_orig_app[late][:, band_idx[q], :]
                            row_d[f"path{q}_app_neg1"] = float(app_q[:, :, 0].mean())
                            row_d[f"path{q}_app_pos1"] = float(app_q[:, :, 1].mean())
                            row_d[f"path{q}_app_either"] = float(np.any(app_q, axis=2).mean())
                            row_d[f"path{q}_slope_hit"] = ""
                            row_d[f"path{q}_prof_ratio"] = ""
                        else:
                            row_d[f"path{q}_app_neg1"] = 0.0
                            row_d[f"path{q}_app_pos1"] = 0.0
                            row_d[f"path{q}_app_either"] = 0.0
                            row_d[f"path{q}_slope_hit"] = ""
                            row_d[f"path{q}_prof_ratio"] = 1.0
                    diag_rows.append(row_d)

                    # Cell breakdown by (owner, dv)
                    fl_by_cell = empty_flags[m_i].sum(axis=0)
                    for owner in sorted(set(loc_owner.tolist())):
                        for dv in DOPPLER_OFFSETS:
                            sel = (loc_owner == owner) & (loc_dv == dv)
                            if sel.any():
                                cell_rows.append(dict(
                                    clutter_initial_phase_deg=offset, coherence=rho, replicate=rep, scenario=name,
                                    regime="empty", method=m_name, path_owner=owner, doppler_offset=dv,
                                    cuts=int(sel.sum()) * len(late_frames), flags=int(fl_by_cell[sel].sum()),
                                ))

                # Now target-present streams: fixed and walk
                without = target_scale * clutter
                np.add(noise, without, out=without)
                without += weak
                del clutter, shifted
                w_samples = without[:, reg.rows[:, None], pair]
                abs_fits, *_ = fit_histories(reg, w_samples, variance)
                abs_shifts = [SHIFT_GRID[f[late]] for f in abs_fits]

                # Precompute without[t] power & fixed-scaled map for late frames once, shared by fixed & walk.
                no_power_late = [abs(without[t]) ** 2 for t in late_frames]
                no_fixed_late = [p * fixed_gain for p in no_power_late]
                no_flag_cache = [{} for _ in late_frames]

                def flags_for_without(k_t, idx):
                    key = (int(idx[0]), int(idx[1]), int(idx[2]))
                    c = no_flag_cache[k_t]
                    if key not in c:
                        sc = score_from_power(reg, no_power_late[k_t], no_fixed_late[k_t], idx, buf)
                        c[key] = sparse.flags(sc, loc_r, loc_b, False)
                    return c[key]

                for regime, t_samples in (("fixed", fixed_samples), ("walk", walk_samples)):
                    # Accumulate over all 12 relative phases
                    acc_flags = [np.zeros(len(loc_r), dtype=int) for _ in range(3)]
                    acc_flag_ge025 = [0, 0, 0]
                    acc_flag_ge050 = [0, 0, 0]
                    acc_fr_ge025 = [0, 0, 0]
                    acc_fr_ge050 = [0, 0, 0]
                    acc_bias = np.zeros((3, 3))
                    acc_mae = np.zeros((3, 3))
                    acc_sq = np.zeros((3, 3))
                    acc_q_ge025 = np.zeros((3, 3), dtype=int)
                    acc_q_ge050 = np.zeros((3, 3), dtype=int)
                    acc_perturb = np.zeros((3, 3))
                    acc_app_n = np.zeros((3, 3))
                    acc_app_p = np.zeros((3, 3))
                    acc_app_e = np.zeros((3, 3))
                    acc_hit_num = np.zeros(3)
                    acc_hit_den = np.zeros(3)
                    acc_prof_base = np.zeros(3)
                    acc_prof_new = np.zeros(3)

                    for _, rot in rotations:
                        comb = w_samples + rot * t_samples
                        fits, app, slopes, orig_app = fit_histories(reg, comb, variance)
                        res_c, _, _ = compensated_samples(comb / np.sqrt(variance))
                        prof_b = profile_min_history(reg, comb, variance)
                        prof_n = profile_min_history(reg, res_c, 1.0)
                        for q in range(3):
                            acc_prof_base[q] += float(np.maximum(prof_b[late][:, band_idx[q]], 0).mean())
                            acc_prof_new[q] += float(np.maximum(prof_n[late][:, band_idx[q]], 0).mean())
                        for m_i in range(3):
                            sh = SHIFT_GRID[fits[m_i][late]]
                            err = sh - drifts_arr[None, :]
                            abs_err = abs(err)
                            pert = abs(sh - abs_shifts[m_i])
                            any25 = np.any(abs_err >= 0.25, axis=1)
                            any50 = np.any(abs_err >= 0.50, axis=1)
                            acc_fr_ge025[m_i] += int(any25.sum())
                            acc_fr_ge050[m_i] += int(any50.sum())
                            acc_bias[m_i] += err.mean(axis=0)
                            acc_mae[m_i] += abs_err.mean(axis=0)
                            acc_sq[m_i] += (err ** 2).mean(axis=0)
                            acc_q_ge025[m_i] += (abs_err >= 0.25).sum(axis=0)
                            acc_q_ge050[m_i] += (abs_err >= 0.50).sum(axis=0)
                            acc_perturb[m_i] += pert.mean(axis=0)
                            for k_t, t in enumerate(late_frames):
                                fl = flags_for_without(k_t, fits[m_i][t])
                                acc_flags[m_i] += fl
                                if any25[k_t]:
                                    acc_flag_ge025[m_i] += int(fl.sum())
                                if any50[k_t]:
                                    acc_flag_ge050[m_i] += int(fl.sum())
                            if m_i == 2:
                                for q in range(3):
                                    app_q = app[late][:, band_idx[q], :]
                                    sl_q = slopes[late][:, band_idx[q], :]
                                    hit_q = app_q & (abs((sl_q - aliased_slopes[None, None, :]) - np.round(sl_q - aliased_slopes[None, None, :])) <= 1 / HISTORY_LENGTH)
                                    acc_app_n[m_i, q] += float(app_q[:, :, 0].mean())
                                    acc_app_p[m_i, q] += float(app_q[:, :, 1].mean())
                                    acc_app_e[m_i, q] += float(np.any(app_q, axis=2).mean())
                                    acc_hit_num[q] += float(hit_q.sum())
                                    acc_hit_den[q] += float(app_q.sum())
                            elif m_i == 1:
                                for q in range(3):
                                    app_q = orig_app[late][:, band_idx[q], :]
                                    acc_app_n[m_i, q] += float(app_q[:, :, 0].mean())
                                    acc_app_p[m_i, q] += float(app_q[:, :, 1].mean())
                                    acc_app_e[m_i, q] += float(np.any(app_q, axis=2).mean())

                    n_ang = len(rotations)
                    n_eval = n_ang * len(late_frames)
                    for m_i, m_name in enumerate(FIT_NAMES):
                        row_d = dict(
                            clutter_initial_phase_deg=offset, coherence=rho, replicate=rep, scenario=name,
                            regime=regime, method=m_name, evaluations=n_eval,
                            local_cuts=n_eval * len(loc_r),
                            local_flags=int(acc_flags[m_i].sum()),
                            local_flags_any_ge025=int(acc_flag_ge025[m_i]),
                            local_flags_any_ge050=int(acc_flag_ge050[m_i]),
                            frames_any_ge025=int(acc_fr_ge025[m_i]),
                            frames_any_ge050=int(acc_fr_ge050[m_i]),
                        )
                        for q in range(3):
                            row_d[f"path{q}_bias"] = float(acc_bias[m_i, q] / n_ang)
                            row_d[f"path{q}_mae"] = float(acc_mae[m_i, q] / n_ang)
                            row_d[f"path{q}_rmse"] = float(np.sqrt(acc_sq[m_i, q] / n_ang))
                            row_d[f"path{q}_ge025_frames"] = int(acc_q_ge025[m_i, q])
                            row_d[f"path{q}_ge050_frames"] = int(acc_q_ge050[m_i, q])
                            row_d[f"path{q}_perturb_mae"] = float(acc_perturb[m_i, q] / n_ang)
                            row_d[f"path{q}_app_neg1"] = float(acc_app_n[m_i, q] / n_ang)
                            row_d[f"path{q}_app_pos1"] = float(acc_app_p[m_i, q] / n_ang)
                            row_d[f"path{q}_app_either"] = float(acc_app_e[m_i, q] / n_ang)
                            if m_i == 2:
                                row_d[f"path{q}_slope_hit"] = float(acc_hit_num[q] / max(acc_hit_den[q], 1.0))
                                row_d[f"path{q}_prof_ratio"] = float(acc_prof_new[q] / acc_prof_base[q]) if acc_prof_base[q] > 0 else np.nan
                            elif m_i == 1:
                                row_d[f"path{q}_slope_hit"] = ""
                                row_d[f"path{q}_prof_ratio"] = ""
                            else:
                                row_d[f"path{q}_slope_hit"] = ""
                                row_d[f"path{q}_prof_ratio"] = 1.0
                        diag_rows.append(row_d)

                        for owner in sorted(set(loc_owner.tolist())):
                            for dv in DOPPLER_OFFSETS:
                                sel = (loc_owner == owner) & (loc_dv == dv)
                                if sel.any():
                                    cell_rows.append(dict(
                                        clutter_initial_phase_deg=offset, coherence=rho, replicate=rep, scenario=name,
                                        regime=regime, method=m_name, path_owner=owner, doppler_offset=dv,
                                        cuts=int(sel.sum()) * n_eval, flags=int(acc_flags[m_i][sel].sum()),
                                    ))
                del without, no_power_late, no_fixed_late, no_flag_cache
            del noise
            write_rows(checkpoint(directory, "diag", offset, rho, rep), diag_rows)
            write_rows(checkpoint(directory, "cells", offset, rho, rep), cell_rows)
            print(f"Diag | offset {offset} deg | coherence {rho} | group {rep} saved", flush=True)
    finally:
        close_memmap(fixed_target)
        close_memmap(walk_target)
        del fixed_target, walk_target
        gc.collect()


def plot_diagnosis(diag_rows, cell_rows):
    """Visualize path tracking error, clutter cancellation, and spatial/Doppler local false alarms."""
    fig, axes = plt.subplots(2, 2, figsize=(12.4, 7.8), layout="constrained")

    # Panel A: Per-path shift MAE across (regime, coherence) for OLD vs NEW
    ax = axes[0, 0]
    x = np.arange(3)
    width = 0.13
    configs = (
        ("empty", 0.925, OLD, "Empty · OLD 0.925", "C0", "--"),
        ("empty", 1.0, NEW, "Empty · NEW 1.00", "C0", "-"),
        ("fixed", 1.0, OLD, "Fixed · OLD 1.00", "C2", "--"),
        ("fixed", 1.0, NEW, "Fixed · NEW 1.00", "C2", "-"),
        ("walk", 1.0, OLD, "Walk · OLD 1.00", "C3", "--"),
        ("walk", 1.0, NEW, "Walk · NEW 1.00", "C3", "-"),
    )
    for idx_c, (reg_name, rho, method, label, color, ls) in enumerate(configs):
        sub = [r for r in diag_rows if r["regime"] == reg_name and float(r["coherence"]) == rho and r["method"] == method]
        vals = [np.mean([float(r[f"path{q}_mae"]) for r in sub]) for q in range(3)]
        hatch = "//" if ls == "--" else ""
        ax.bar(x + (idx_c - 2.5) * width, vals, width, label=label, color=color,
               alpha=0.45 if ls == "--" else 0.9, hatch=hatch, edgecolor="0.2", linewidth=0.5)
    ax.set(title="Mean path-shift tracking error (frames 65–120)", xticks=x,
           xticklabels=("Path 0 (bin 36)", "Path 1 (bin 39)", "Path 2 (bin 43)"),
           ylabel="Mean |shift estimate − truth| (range bins)")
    ax.legend(fontsize=7.5, ncol=2)
    ax.grid(axis="y", alpha=0.25)

    # Panel B: Path-0 shift MAE & signed bias by scenario (walk vs fixed, OLD vs NEW, rho=1.00)
    ax = axes[0, 1]
    sx = np.arange(len(SCENARIOS))
    w = 0.2
    for idx_s, (reg_name, method, label, color) in enumerate((
        ("fixed", OLD, "Fixed · OLD", "C0"),
        ("walk", OLD, "Walk · OLD", "C1"),
        ("fixed", NEW, "Fixed · NEW", "C2"),
        ("walk", NEW, "Walk · NEW", "C3"),
    )):
        vals = []
        for sc in SCENARIOS:
            sub = [r for r in diag_rows if r["regime"] == reg_name and float(r["coherence"]) == 1.0
                   and r["method"] == method and r["scenario"] == sc]
            vals.append(np.mean([float(r["path0_mae"]) for r in sub]))
        ax.bar(sx + (idx_s - 1.5) * w, vals, w, label=label, color=color)
    ax.set(title="Path 0 (bin 36) tracking MAE by drift scenario (ρ = 1.00)", xticks=sx,
           xticklabels=("gap_0250\n(+0.50)", "gap_1125\n(−0.375)", "gap_1500\n(−0.75)", "mid_rev\n(+0.75)"),
           ylabel="Path 0 MAE (range bins)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel C: Local false-alarm breakdown by path owner (NEW, 0.925 vs 1.00)
    ax = axes[1, 0]
    owners = ("path0", "path01_overlap", "path1", "path2")
    ox = np.arange(len(owners))
    w = 0.19
    for idx_o, (reg_name, rho, label, color) in enumerate((
        ("fixed", 0.925, "Fixed 0.925", "C0"),
        ("fixed", 1.0, "Fixed 1.00", "C1"),
        ("walk", 0.925, "Walk 0.925", "C2"),
        ("walk", 1.0, "Walk 1.00", "C3"),
    )):
        rates = []
        for own in owners:
            sub = [r for r in cell_rows if r["regime"] == reg_name and float(r["coherence"]) == rho
                   and r["method"] == NEW and r["path_owner"] == own]
            rates.append(100.0 * sum(int(r["flags"]) for r in sub) / sum(int(r["cuts"]) for r in sub))
        ax.bar(ox + (idx_o - 1.5) * w, rates, w, label=label, color=color)
    ax.set(title="Held-out local flag rate by clutter path (phase-slope guard)", xticks=ox,
           xticklabels=("Path 0", "Path 0/1 overlap", "Path 1", "Path 2"),
           ylabel="Local cells flagged (%)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    # Panel D: Local false-alarm breakdown by Doppler offset (NEW, rho=1.00)
    ax = axes[1, 1]
    dx = np.arange(len(DOPPLER_OFFSETS))
    for reg_name, label, color, style in (
        ("empty", "Target-free (empty)", "C0", "o-"),
        ("fixed", "Held-out (fixed echo)", "C2", "s-"),
        ("walk", "Held-out (walk echo)", "C3", "D-"),
    ):
        rates = []
        for dv in DOPPLER_OFFSETS:
            sub = [r for r in cell_rows if r["regime"] == reg_name and float(r["coherence"]) == 1.0
                   and r["method"] == NEW and int(r["doppler_offset"]) == dv]
            rates.append(100.0 * sum(int(r["flags"]) for r in sub) / sum(int(r["cuts"]) for r in sub))
        ax.plot(dx, rates, style, color=color, label=label, linewidth=1.7)
    ax.set(title="Local flag rate by Doppler bin (phase-slope guard, ρ = 1.00)", xticks=dx,
           xticklabels=[f"{d:+d}" for d in DOPPLER_OFFSETS], xlabel="Doppler offset (bins)",
           ylabel="Local cells flagged (%)")
    ax.legend(fontsize=8)
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle("Phase 6 mechanism diagnosis · clutter locking, path-shift mismatch, and local false alarms")
    fig.savefig(OUTPUT_DIR / f"{PREFIX}_comparison.png", dpi=170)
    plt.close(fig)


def collect_diagnosis(directory):
    """Merge all 64 groups, verify exact local flag parity with archives, and save summaries."""
    diag_rows = []
    cell_rows = []
    for offset in PHASE_OFFSETS:
        for rho in COHERENCES:
            for rep in REPLICATES:
                with checkpoint(directory, "diag", offset, rho, rep).open(encoding="utf-8", newline="") as f:
                    diag_rows.extend(csv.DictReader(f))
                with checkpoint(directory, "cells", offset, rho, rep).open(encoding="utf-8", newline="") as f:
                    cell_rows.extend(csv.DictReader(f))

    # 1. Verify cell_rows sum == diag_rows local_flags on every (offset, rho, rep, scenario, regime, method).
    cell_sum = defaultdict(lambda: [0, 0])
    for r in cell_rows:
        k = (int(r["clutter_initial_phase_deg"]), float(r["coherence"]), int(r["replicate"]),
             r["scenario"], r["regime"], r["method"])
        cell_sum[k][0] += int(r["flags"])
        cell_sum[k][1] += int(r["cuts"])
    for r in diag_rows:
        k = (int(r["clutter_initial_phase_deg"]), float(r["coherence"]), int(r["replicate"]),
             r["scenario"], r["regime"], r["method"])
        assert cell_sum[k][0] == int(r["local_flags"]), (k, cell_sum[k][0], r["local_flags"])
        assert cell_sum[k][1] == int(r["local_cuts"]), (k, cell_sum[k][1], r["local_cuts"])

    # 2. Verify exact parity with archived target-free false alarms and held-out local flags (fixed & walk).
    fa_arch = defaultdict(int)
    for r in read_rows(OUTPUT_DIR / f"{FIXED_PREFIX}_false_alarms.csv", "false_alarms"):
        if r["phase"] == "late" and r["method"] in FIT_NAMES:
            fa_arch[(int(r["clutter_initial_phase_deg"]), float(r["coherence"]), int(r["replicate"]),
                     r["scenario"], r["method"])] += int(r["false_alarms"])

    held_arch = {}
    for reg_name, pref in (("fixed", FIXED_PREFIX), ("walk", WALK_PREFIX)):
        acc = defaultdict(int)
        for r in read_rows(OUTPUT_DIR / f"{pref}_metrics.csv", "metrics"):
            if r["phase"] == "late" and r["method"] in FIT_NAMES:
                acc[(int(r["clutter_initial_phase_deg"]), float(r["coherence"]), int(r["replicate"]),
                     r["scenario"], r["method"])] += int(r["removed_local_flags"])
        held_arch[reg_name] = acc

    for r in diag_rows:
        key = (int(r["clutter_initial_phase_deg"]), float(r["coherence"]), int(r["replicate"]),
               r["scenario"], r["method"])
        if r["regime"] == "empty":
            assert int(r["local_flags"]) == fa_arch[key], ("empty_mismatch", key, r["local_flags"], fa_arch[key])
        else:
            assert int(r["local_flags"]) == held_arch[r["regime"]][key], (
                r["regime"], key, r["local_flags"], held_arch[r["regime"]][key],
            )

    # 3. Build aggregate summary table over all 4 offsets x 8 reps (both per-scenario and pooled).
    summary_rows = []
    for regime in REGIMES:
        for rho in COHERENCES:
            for scope, sc_set in (*[(sc, (sc,)) for sc in SCENARIOS], ("all_four", SCENARIOS)):
                for m_name in FIT_NAMES:
                    sub = [r for r in diag_rows if r["regime"] == regime and float(r["coherence"]) == rho
                           and r["scenario"] in sc_set and r["method"] == m_name]
                    n_eval = sum(int(r["evaluations"]) for r in sub)
                    cuts = sum(int(r["local_cuts"]) for r in sub)
                    flags = sum(int(r["local_flags"]) for r in sub)
                    fl25 = sum(int(r["local_flags_any_ge025"]) for r in sub)
                    fl50 = sum(int(r["local_flags_any_ge050"]) for r in sub)
                    fr25 = sum(int(r["frames_any_ge025"]) for r in sub)
                    fr50 = sum(int(r["frames_any_ge050"]) for r in sub)
                    row_s = dict(
                        regime=regime, coherence=rho, scenario_scope=scope, method=m_name,
                        evaluations=n_eval, local_cuts=cuts, local_flags=flags,
                        local_flag_pct=100.0 * flags / cuts,
                        frames_any_ge025=fr25, frames_any_ge025_pct=100.0 * fr25 / n_eval,
                        frames_any_ge050=fr50, frames_any_ge050_pct=100.0 * fr50 / n_eval,
                        flags_on_ge025_frames=fl25,
                        flags_on_ge025_share_pct=(100.0 * fl25 / flags) if flags else 0.0,
                        flags_on_ge050_frames=fl50,
                        flags_on_ge050_share_pct=(100.0 * fl50 / flags) if flags else 0.0,
                    )
                    for q in range(3):
                        row_s[f"path{q}_bias"] = float(np.mean([float(r[f"path{q}_bias"]) for r in sub]))
                        row_s[f"path{q}_mae"] = float(np.mean([float(r[f"path{q}_mae"]) for r in sub]))
                        row_s[f"path{q}_rmse"] = float(np.sqrt(np.mean([float(r[f"path{q}_rmse"]) ** 2 for r in sub])))
                        row_s[f"path{q}_ge025_pct"] = 100.0 * sum(int(r[f"path{q}_ge025_frames"]) for r in sub) / n_eval
                        row_s[f"path{q}_ge050_pct"] = 100.0 * sum(int(r[f"path{q}_ge050_frames"]) for r in sub) / n_eval
                        row_s[f"path{q}_perturb_mae"] = float(np.mean([float(r[f"path{q}_perturb_mae"]) for r in sub]))
                        row_s[f"path{q}_app_neg1"] = float(np.mean([float(r[f"path{q}_app_neg1"]) for r in sub]))
                        row_s[f"path{q}_app_pos1"] = float(np.mean([float(r[f"path{q}_app_pos1"]) for r in sub]))
                        row_s[f"path{q}_app_either"] = float(np.mean([float(r[f"path{q}_app_either"]) for r in sub]))
                        if m_name == NEW:
                            row_s[f"path{q}_slope_hit"] = float(np.mean([float(r[f"path{q}_slope_hit"]) for r in sub]))
                            row_s[f"path{q}_prof_ratio"] = float(np.mean([float(r[f"path{q}_prof_ratio"]) for r in sub]))
                        else:
                            row_s[f"path{q}_slope_hit"] = ""
                            row_s[f"path{q}_prof_ratio"] = 1.0 if m_name == ALL_METHODS[4] else ""
                    summary_rows.append(row_s)

    # 4. Aggregate spatial-Doppler breakdown over all 4 offsets x 8 reps x 4 scenarios
    cell_agg = defaultdict(lambda: [0, 0])
    for r in cell_rows:
        k = (r["regime"], float(r["coherence"]), r["method"], r["path_owner"], int(r["doppler_offset"]))
        cell_agg[k][0] += int(r["flags"])
        cell_agg[k][1] += int(r["cuts"])
    spatial_rows = [
        dict(regime=k[0], coherence=k[1], method=k[2], path_owner=k[3], doppler_offset=k[4],
             cuts=v[1], flags=v[0], flag_pct=100.0 * v[0] / v[1])
        for k, v in sorted(cell_agg.items())
    ]

    write_rows(OUTPUT_DIR / f"{PREFIX}_groups.csv", diag_rows)
    write_rows(OUTPUT_DIR / f"{PREFIX}_summary.csv", summary_rows)
    write_rows(OUTPUT_DIR / f"{PREFIX}_spatial.csv", spatial_rows)
    plot_diagnosis(diag_rows, cell_rows)
    print(f"Saved {len(diag_rows)} group-scenario rows, {len(summary_rows)} summary rows, {len(spatial_rows)} spatial rows", flush=True)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        prepare_targets(directory)
        for offset in PHASE_OFFSETS:
            for rho in COHERENCES:
                measure_diagnosis_slice(offset, rho, REPLICATES, directory)
        collect_diagnosis(directory)


if __name__ == "__main__":
    main()
