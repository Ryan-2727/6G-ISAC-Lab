"""Phase 6 generalization suite (coherence, speed/walk rate, inter-path clutter phases) and complexity."""

from collections import defaultdict
import csv
import gc
from pathlib import Path
from tempfile import TemporaryDirectory
import time

import numpy as np

import ofdm_isac_phase_boundary_replicates as shared
from ofdm_isac_background_normalization import (
    CLUTTER_BINS, CLUTTER_DB, CLUTTER_PHASE_KEY, DATA_KEY, SENSING_KEY, SENSING_SNR_DB,
    background_gain, clutter_spectrum, load_mvp, create_mvp_model, mean_power, plt, projected_detector,
    random_phases, rd_spectrum, rng, static_clutter,
)
from ofdm_isac_clutter_coherence import ALL_METHODS, SCENARIOS, WIDTH, column_power, match_spectrum, phase_model
from ofdm_isac_clutter_slope_gap import shifted_columns
from ofdm_isac_coherence_midpoint import OUTPUT_DIR, write_rows
from ofdm_isac_gate_decomposition import close_memmap, score_from_power
from ofdm_isac_independent_clutter_drift import DIAGNOSTICS, LADDER, independent_masks, shift_paths
from ofdm_isac_initial_phase import NEW, OLD, rotation_for_angle
from ofdm_isac_interframe_phase import FRAME_PERIOD_S, gate_scores
from ofdm_isac_motion_scoring import SparseCFAR, gate_history, write_walk_target
from ofdm_isac_online_background import ABSORPTION_DB, ALPHA, PHASES, SHIFT_GRID, ClutterRegistration
from ofdm_isac_per_path_registration import PathRegistration
from ofdm_isac_phase_cycle_replicates import REPLICATES
from ofdm_isac_phase_slope_guard import fit_histories
from ofdm_isac_symmetry_gated_guard import (
    ABLATION_TRI, PROPOSED, TAU_F99, symmetry_gated_history, tri_doppler_median_history,
)


PREFIX = "isac_phase6_generalization"
COHERENCE_LADDER = (0.0, 0.50, 0.70, 0.85, 0.925, 1.0)
SPEED_MULTIPLIERS = (0.5, 1.0, 1.5)
INTERPATH_PHASES = (
    ("0_0_0", (0, 0, 0)),
    ("0_90_180", (0, 90, 180)),
    ("0_180_90", (0, 180, 90)),
    ("0_270_180", (0, 270, 180)),
)
ANCHOR_ANGLES = (0, 90, 180, 270)
GEN_METHODS = (OLD, NEW, PROPOSED, ABLATION_TRI)


def _setup_base():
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
    single = ClutterRegistration(fixed_gain)
    sparse = SparseCFAR(mvp, shape)
    zero = clutter_spectrum(mvp, tx, iid, WIDTH, static)[0]
    controls = {}
    for name, drifts in (*LADDER, *DIAGNOSTICS):
        if name in SCENARIOS:
            base, _ = shift_paths(zero, shape[0], drifts)
            controls[name] = drifts, column_power(base), base[:, :, center].copy(), independent_masks(mvp, shape, drifts)
            del base
    return dict(
        mvp=mvp, shape=shape, frames=frames, center=center, tx=tx, static=static, iid=iid,
        reference_cycles=reference_cycles, noise_std=noise_std, variance=variance, scale=scale,
        fixed_gain=fixed_gain, reg=reg, single=single, sparse=sparse, controls=controls,
    )


def prepare_speed_targets(directory):
    """Build deterministic fixed & walk targets for 0.5, 1.0, and 1.5 Doppler-bin speeds."""
    base = _setup_base()
    mvp, tx, frames, reg = base["mvp"], base["tx"], base["frames"], base["reg"]
    for mult in SPEED_MULTIPLIERS:
        tag = f"v{round(10 * mult)}"
        case = shared.accepted_case(mvp, tx, mult * mvp["DELTA_V_M_S"])
        weak, scenes = shared.range_cases(mvp, tx, case)
        _, truth, full = next(s for s in scenes if s[0]["separation_label"] == "0")
        paths = shared.target_components(mvp, tx, truth, full - weak)
        phase, _ = shared.phase_history(mvp, FRAME_PERIOD_S, truth, frames)
        tw = write_walk_target(mvp, tx, truth, paths, phase, directory / f"{tag}_walk.npy")
        ts = np.broadcast_to(truth, tw.shape).copy()
        np.save(directory / f"{tag}_truth_walk.npy", tw)
        np.save(directory / f"{tag}_truth_static.npy", ts)
        ft = np.lib.format.open_memmap(directory / f"{tag}_fixed.npy", mode="w+", dtype=np.complex128, shape=tw.shape[:1] + tx.shape)
        for t in range(frames):
            ft[t] = phase[t, 0] * paths[0] + phase[t, 1] * paths[1]
        ft.flush()
        del ft
        gc.collect()
    print(f"Prepared speed targets for multipliers {SPEED_MULTIPLIERS}", flush=True)


def _eval_one_replicate(rep, directory):
    """Evaluate all 3 generalization axes for one paired replicate group (1..8)."""
    base = _setup_base()
    mvp, shape, frames, center = base["mvp"], base["shape"], base["frames"], base["center"]
    tx, static, iid = base["tx"], base["static"], base["iid"]
    reference_cycles, noise_std, variance = base["reference_cycles"], base["noise_std"], base["variance"]
    scale, fixed_gain, reg, sparse = base["scale"], base["fixed_gain"], base["reg"], base["sparse"]
    controls = base["controls"]
    pair = reg.doppler_pair
    tri_cols = np.array([center - 1, center, center + 1])
    cal = 1.0 / fixed_gain - 1.0
    ref_sum = 0.5 * (
        np.maximum(cal[reg.anchors, center - 1], 0.0).sum()
        + np.maximum(cal[reg.anchors, center + 1], 0.0).sum()
    )
    tri_w = np.array([np.maximum(cal[reg.anchors, c], 0.0).sum() / ref_sum for c in tri_cols])
    tri_init = cal[np.ix_(reg.rows, tri_cols)] / tri_w[None, :]
    late = PHASES["late"]
    late_frames = list(range(*late.indices(frames)))
    buf_y, buf_n = np.empty_like(fixed_gain), np.empty_like(fixed_gain)

    def fast_tri(comb_tri):
        prof = tri_init.copy()
        prev = np.full(3, reg.center, dtype=int)
        hist = np.empty((frames, 3), dtype=int)
        for tt, rec in enumerate(comb_tri):
            if tt > 0:
                prev = reg.fit(np.partition(prof, 1, axis=1)[:, 1], prev)
            hist[tt] = prev
            prof = (1.0 - ALPHA) * prof + ALPHA * ((abs(rec) ** 2 / variance - 1.0) / tri_w[None, :])
        return hist

    def fit_four(comb_pair, comb_tri):
        fits, *_ = fit_histories(reg, comb_pair, variance)
        h99, _ = symmetry_gated_history(reg, comb_pair, variance, TAU_F99)
        htri = fast_tri(comb_tri)
        return (fits[1], fits[2], h99, htri)

    # Pre-generate noise and jitter for this replicate once.
    gen = shared.replicate_rng(mvp, SENSING_KEY, rep)
    noise = np.empty((frames, *shape), dtype=complex)
    for t in range(frames):
        noise[t] = rd_spectrum(noise_std * mvp["complex_noise"](gen, shape), tx)
    jitter = shared.jitter_for_replicate(mvp, iid, rep)

    # Load speed specs & targets.
    speed_specs = {}
    opened = []
    for mult in SPEED_MULTIPLIERS:
        tag = f"v{round(10 * mult)}"
        case = shared.accepted_case(mvp, tx, mult * mvp["DELTA_V_M_S"])
        weak, scenes = shared.range_cases(mvp, tx, case)
        _, truth, full = next(s for s in scenes if s[0]["separation_label"] == "0")
        paths = shared.target_components(mvp, tx, truth, full - weak)
        phase, cycles = shared.phase_history(mvp, FRAME_PERIOD_S, truth, frames)
        r_anc, b_anc = np.unravel_index(np.argmax(abs(paths[0, reg.rows[:, None], pair])), (len(reg.rows), 2))
        cell = (reg.rows[r_anc], pair[b_anc])
        target_scale = np.sqrt(mean_power(case[3]) * 10 ** (CLUTTER_DB / 10))
        ft = np.load(directory / f"{tag}_fixed.npy", mmap_mode="r")
        wt = np.load(directory / f"{tag}_walk.npy", mmap_mode="r")
        opened.extend((ft, wt))
        ts = np.load(directory / f"{tag}_truth_static.npy")
        tw = np.load(directory / f"{tag}_truth_walk.npy")
        speed_specs[mult] = dict(
            weak=weak, truth=truth, paths=paths, phase=phase, cycles=cycles,
            cell=cell, target_scale=target_scale, ft=ft, wt=wt, ts=ts, tw=tw,
        )

    def run_config(spread_arr, speed_mult, path_phases_deg=(0, 0, 0), eval_empty=True):
        spec = speed_specs[speed_mult]
        weak, paths, phase, cycles = spec["weak"], spec["paths"], spec["phase"], spec["cycles"]
        cell, target_scale = spec["cell"], spec["target_scale"]
        ft, wt, ts, tw = spec["ft"], spec["wt"], spec["ts"], spec["tw"]
        spread_use = spread_arr
        if any(path_phases_deg):
            rot_p = np.exp(1j * np.deg2rad(path_phases_deg))
            spread_use = spread_arr.copy()
            spread_use[:, :, :center] *= rot_p[None, :, None]
            spread_use[:, :, center + 1:] *= rot_p[None, :, None]

        agg = {
            m: dict(
                empty_cuts=0, empty_fa=0,
                fix_frames=0, fix_det=0, fix_abs=0, fix_loc_cuts=0, fix_loc=0,
                wlk_frames=0, wlk_det=0, wlk_abs=0, wlk_loc_cuts=0, wlk_loc=0,
                empty_mae0=[], fix_mae0=[], wlk_mae0=[],
            )
            for m in GEN_METHODS
        }
        for name, (drifts, power_ref, dc, masks) in controls.items():
            clutter, _ = shift_paths(spread_use, shape[0], drifts)
            match_spectrum(clutter, power_ref, dc)
            shifted, _ = shifted_columns(clutter[:, :, pair], reference_cycles[pair], cycles[0], 0)
            clutter[:, :, pair] = shifted
            start = clutter[0, cell[0], cell[1]]
            loc_r, loc_b = np.nonzero(masks[-1])
            rotations = [(a, rotation_for_angle(paths, phase, cell, start, a)) for a in ANCHOR_ANGLES]

            if eval_empty:
                empty = scale * clutter
                np.add(noise, empty, out=empty)
                eh = fit_four(empty[:, reg.rows[:, None], pair], empty[:, reg.rows[:, None], tri_cols])
                for m_i, m in enumerate(GEN_METHODS):
                    agg[m]["empty_cuts"] += len(late_frames) * len(loc_r)
                    agg[m]["empty_mae0"].append(float(np.mean(abs(SHIFT_GRID[eh[m_i][late, 0]] - drifts[0]))))
                for t in late_frames:
                    pt = abs(empty[t]) ** 2
                    fg = pt * fixed_gain
                    cache = {}
                    for m_i, m in enumerate(GEN_METHODS):
                        idx = eh[m_i][t]
                        k = (int(idx[0]), int(idx[1]), int(idx[2]))
                        if k not in cache:
                            cache[k] = int(sparse.flags(score_from_power(reg, pt, fg, idx, buf_n), loc_r, loc_b, False).sum())
                        agg[m]["empty_fa"] += cache[k]
                del empty

            without = target_scale * clutter
            np.add(noise, without, out=without)
            without += weak
            del clutter, shifted
            w_pair = without[:, reg.rows[:, None], pair]
            w_tri = without[:, reg.rows[:, None], tri_cols]
            ah = fit_four(w_pair, w_tri)
            no_p = {t: abs(without[t]) ** 2 for t in late_frames}
            no_f = {t: no_p[t] * fixed_gain for t in late_frames}

            for tag_e, tgt, trs in (("fix", ft, ts), ("wlk", wt, tw)):
                rg, bg, pg, gates = gate_history(mvp, trs, tgt, reg)
                no_w = [gate_scores(reg, rg, bg, pg, h) for h in ah]
                t_pair = tgt[:, reg.rows[:, None], pair]
                t_tri = tgt[:, reg.rows[:, None], tri_cols]
                tracks = [fit_four(w_pair + rot * t_pair, w_tri + rot * t_tri) for _, rot in rotations]
                for i in range(len(rotations)):
                    for m_i, m in enumerate(GEN_METHODS):
                        pen = 10.0 * np.log10(no_w[m_i] / gate_scores(reg, rg, bg, pg, tracks[i][m_i]))
                        agg[m][f"{tag_e}_frames"] += len(late_frames)
                        agg[m][f"{tag_e}_abs"] += int((pen[late] > ABSORPTION_DB).sum())
                        agg[m][f"{tag_e}_loc_cuts"] += len(late_frames) * len(loc_r)
                        agg[m][f"{tag_e}_mae0"].append(float(np.mean(abs(SHIFT_GRID[tracks[i][m_i][late, 0]] - drifts[0]))))
                for t in late_frames:
                    gt = gates[t]
                    p_no, f_no = no_p[t], no_f[t]
                    ncache = {}
                    for i, (_, rot) in enumerate(rotations):
                        p_yes = abs(without[t] + rot * tgt[t]) ** 2
                        f_yes = p_yes * fixed_gain
                        ycache = {}
                        for m_i, m in enumerate(GEN_METHODS):
                            idx = tracks[i][m_i][t]
                            k = (int(idx[0]), int(idx[1]), int(idx[2]))
                            if k not in ycache:
                                ycache[k] = sparse.main_detected(score_from_power(reg, p_yes, f_yes, idx, buf_y), gt, False)
                            if k not in ncache:
                                sc_n = score_from_power(reg, p_no, f_no, idx, buf_n)
                                ncache[k] = (
                                    sparse.main_detected(sc_n, gt, False),
                                    int(sparse.flags(sc_n, loc_r, loc_b, False).sum()),
                                )
                            agg[m][f"{tag_e}_det"] += int(ycache[k] and not ncache[k][0])
                            agg[m][f"{tag_e}_loc"] += ncache[k][1]
            del without, no_p, no_f
        return agg

    coh_rows, spd_rows, ip_rows = [], [], []
    try:
        # 1. Coherence ladder (v = 1.0 dv)
        spreads_hi = {}
        for rho in COHERENCE_LADDER:
            spread = clutter_spectrum(mvp, tx, phase_model(jitter, reference_cycles, rho), WIDTH, static)[0]
            if rho in (0.925, 1.0):
                spreads_hi[rho] = spread
            res = run_config(spread, 1.0, (0, 0, 0), eval_empty=True)
            for m, d in res.items():
                coh_rows.append(dict(
                    replicate=rep, coherence=rho, method=m,
                    empty_cuts=d["empty_cuts"], empty_fa=d["empty_fa"],
                    fix_frames=d["fix_frames"], fix_det=d["fix_det"], fix_abs=d["fix_abs"],
                    fix_loc_cuts=d["fix_loc_cuts"], fix_loc=d["fix_loc"],
                    wlk_frames=d["wlk_frames"], wlk_det=d["wlk_det"], wlk_abs=d["wlk_abs"],
                    wlk_loc_cuts=d["wlk_loc_cuts"], wlk_loc=d["wlk_loc"],
                    empty_mae0=float(np.mean(d["empty_mae0"])),
                    fix_mae0=float(np.mean(d["fix_mae0"])),
                    wlk_mae0=float(np.mean(d["wlk_mae0"])),
                ))
            if rho not in (0.925, 1.0):
                del spread

        # 2. Speed / walk-rate sweep (0.5, 1.0, 1.5 dv at rho = 0.925 & 1.00)
        for rho in (0.925, 1.0):
            for mult in SPEED_MULTIPLIERS:
                if mult == 1.0:
                    # Reuse exact coherence-ladder entry for 1.0 dv!
                    for r in coh_rows:
                        if r["coherence"] == rho:
                            spd_rows.append(dict(
                                replicate=rep, coherence=rho, speed_bins=mult,
                                speed_m_s=mult * mvp["DELTA_V_M_S"], method=r["method"],
                                fix_frames=r["fix_frames"], fix_det=r["fix_det"], fix_abs=r["fix_abs"],
                                fix_loc_cuts=r["fix_loc_cuts"], fix_loc=r["fix_loc"],
                                wlk_frames=r["wlk_frames"], wlk_det=r["wlk_det"], wlk_abs=r["wlk_abs"],
                                wlk_loc_cuts=r["wlk_loc_cuts"], wlk_loc=r["wlk_loc"],
                                fix_mae0=r["fix_mae0"], wlk_mae0=r["wlk_mae0"],
                            ))
                else:
                    res = run_config(spreads_hi[rho], mult, (0, 0, 0), eval_empty=False)
                    for m, d in res.items():
                        spd_rows.append(dict(
                            replicate=rep, coherence=rho, speed_bins=mult,
                            speed_m_s=mult * mvp["DELTA_V_M_S"], method=m,
                            fix_frames=d["fix_frames"], fix_det=d["fix_det"], fix_abs=d["fix_abs"],
                            fix_loc_cuts=d["fix_loc_cuts"], fix_loc=d["fix_loc"],
                            wlk_frames=d["wlk_frames"], wlk_det=d["wlk_det"], wlk_abs=d["wlk_abs"],
                            wlk_loc_cuts=d["wlk_loc_cuts"], wlk_loc=d["wlk_loc"],
                            fix_mae0=float(np.mean(d["fix_mae0"])),
                            wlk_mae0=float(np.mean(d["wlk_mae0"])),
                        ))

        # 3. Inter-path relative initial clutter phases (at rho = 0.925 & 1.00, v = 1.0 dv)
        for rho in (0.925, 1.0):
            for label, phases_deg in INTERPATH_PHASES:
                if label == "0_0_0":
                    for r in coh_rows:
                        if r["coherence"] == rho:
                            ip_rows.append(dict(
                                replicate=rep, coherence=rho, interpath_label=label,
                                phase_36_deg=0, phase_39_deg=0, phase_43_deg=0, method=r["method"],
                                empty_cuts=r["empty_cuts"], empty_fa=r["empty_fa"],
                                fix_frames=r["fix_frames"], fix_det=r["fix_det"], fix_abs=r["fix_abs"],
                                fix_loc_cuts=r["fix_loc_cuts"], fix_loc=r["fix_loc"],
                                wlk_frames=r["wlk_frames"], wlk_det=r["wlk_det"], wlk_abs=r["wlk_abs"],
                                wlk_loc_cuts=r["wlk_loc_cuts"], wlk_loc=r["wlk_loc"],
                            ))
                else:
                    res = run_config(spreads_hi[rho], 1.0, phases_deg, eval_empty=True)
                    for m, d in res.items():
                        ip_rows.append(dict(
                            replicate=rep, coherence=rho, interpath_label=label,
                            phase_36_deg=phases_deg[0], phase_39_deg=phases_deg[1], phase_43_deg=phases_deg[2],
                            method=m, empty_cuts=d["empty_cuts"], empty_fa=d["empty_fa"],
                            fix_frames=d["fix_frames"], fix_det=d["fix_det"], fix_abs=d["fix_abs"],
                            fix_loc_cuts=d["fix_loc_cuts"], fix_loc=d["fix_loc"],
                            wlk_frames=d["wlk_frames"], wlk_det=d["wlk_det"], wlk_abs=d["wlk_abs"],
                            wlk_loc_cuts=d["wlk_loc_cuts"], wlk_loc=d["wlk_loc"],
                        ))

        write_rows(directory / f"coh_{rep}.csv", coh_rows)
        write_rows(directory / f"spd_{rep}.csv", spd_rows)
        write_rows(directory / f"ip_{rep}.csv", ip_rows)
        print(f"Generalization group {rep} saved", flush=True)
    finally:
        for arr in opened:
            close_memmap(arr)
        opened.clear()
        del noise
        gc.collect()


def measure_complexity(repeats=5):
    """Benchmark single-threaded 120-frame registration + full-map CFAR runtime for all 9 methods."""
    base = _setup_base()
    mvp, shape, frames, center = base["mvp"], base["shape"], base["frames"], base["center"]
    fixed_gain, reg, single = base["fixed_gain"], base["reg"], base["single"]
    variance = base["variance"]
    ca = mvp["cfar_detections"]
    proj_ca = projected_detector(mvp, shape)

    gen = np.random.default_rng(20261224)
    seq = (gen.standard_normal((frames, *shape)) + 1j * gen.standard_normal((frames, *shape))) * base["noise_std"]
    ref = seq[:, single.rows, single.zero_column]
    pair_s = seq[:, reg.rows[:, None], reg.doppler_pair]

    def time_fn(fn):
        fn()  # warmup
        times = []
        for _ in range(repeats):
            t0 = time.perf_counter()
            fn()
            times.append(time.perf_counter() - t0)
        return float(np.median(times)), float(np.min(times)), float(np.max(times))

    # Common full-map scoring + CA-CFAR times over 120 frames
    def run_ca_only():
        for t in range(frames):
            ca(abs(seq[t]) ** 2)

    def run_avg_rem():
        for t in range(frames):
            p = abs(seq[t]) ** 2
            p[:, center] = 0
            proj_ca(p)

    def run_fixed_map():
        for t in range(frames):
            ca(abs(seq[t]) ** 2 * fixed_gain)

    def run_score_single(h):
        for t in range(frames):
            ca(single.score(seq[t], h[t], fixed_gain))

    def run_score_path(h):
        for t in range(frames):
            ca(reg.score(seq[t], h[t], fixed_gain))

    h_single = single.history(ref, variance)
    h_pp = reg.history(pair_s, variance)
    from ofdm_isac_history_target_guard import protected_history
    from ofdm_isac_phase_slope_guard import compensated_samples

    def hist_guard():
        protected_history(reg, pair_s, variance)

    def hist_slope():
        res, _, _ = compensated_samples(pair_s / np.sqrt(variance))
        reg.history(res, 1.0)

    def hist_sym():
        symmetry_gated_history(reg, pair_s, variance, TAU_F99)

    def hist_tri():
        tri_doppler_median_history(reg, seq, fixed_gain, variance)

    t_ca = time_fn(run_ca_only)
    t_avg = time_fn(run_avg_rem)
    t_fix = time_fn(run_fixed_map)
    t_sc_s = time_fn(lambda: run_score_single(h_single))
    t_sc_p = time_fn(lambda: run_score_path(h_pp))

    specs = (
        (ALL_METHODS[0], "O(N_c M)", (0.0, 0.0, 0.0), t_ca),
        (ALL_METHODS[1], "O(N_c M)", (0.0, 0.0, 0.0), t_avg),
        (ALL_METHODS[2], "O(N_c M)", (0.0, 0.0, 0.0), t_fix),
        (ALL_METHODS[3], "O(N_c M + G L_s)", time_fn(lambda: single.history(ref, variance)), t_sc_s),
        (ALL_METHODS[4], "O(N_c M + Q G L_p)", time_fn(lambda: reg.history(pair_s, variance)), t_sc_p),
        (OLD, "O(N_c M + Q G L_p + L_p W)", time_fn(hist_guard), t_sc_p),
        (NEW, "O(N_c M + Q G L_p + L_p K log K)", time_fn(hist_slope), t_sc_p),
        (PROPOSED, "O(N_c M + Q G L_p + L_p K log K)", time_fn(hist_sym), t_sc_p),
        (ABLATION_TRI, "O(N_c M + Q G L_p)", time_fn(hist_tri), t_sc_p),
    )
    rows = []
    for name, big_o, t_hist, t_score in specs:
        tot_ms = 1000.0 * (t_hist[0] + t_score[0])
        rows.append(dict(
            method=name, complexity_per_frame=big_o, frames=frames, repeats=repeats,
            history_120f_ms=1000.0 * t_hist[0], score_cfar_120f_ms=1000.0 * t_score[0],
            total_120f_ms=tot_ms, per_frame_ms=tot_ms / frames,
            history_share_pct=(100.0 * t_hist[0] / (t_hist[0] + t_score[0])) if (t_hist[0] + t_score[0]) > 0 else 0.0,
        ))
    return rows


def plot_generalization(coh_rows, spd_rows, ip_rows, comp_rows):
    """Plot coherence ladder, speed generalization, inter-path clutter phase, and runtime."""
    fig, axes = plt.subplots(2, 2, figsize=(12.6, 7.8), layout="constrained")
    styles = (
        (OLD, "History guard (OLD)", "C0", "o-"),
        (NEW, "Phase-slope guard (NEW)", "C3", "s--"),
        (PROPOSED, "Symmetry-gated F99 (Proposed)", "C2", "D-"),
        (ABLATION_TRI, "Tri-Doppler median (Ablation)", "C4", "^:"),
    )

    # Panel A: Coherence ladder — Walk detection & Target-free FA
    ax = axes[0, 0]
    for m, label, color, st in styles:
        ys = []
        for rho in COHERENCE_LADDER:
            sub = [r for r in coh_rows if float(r["coherence"]) == rho and r["method"] == m]
            ys.append(100.0 * sum(int(r["wlk_det"]) for r in sub) / sum(int(r["wlk_frames"]) for r in sub))
        ax.plot(COHERENCE_LADDER, ys, st, color=color, label=label, linewidth=1.7)
    ax.set(title="Walk confirmed detection vs clutter coherence (1.0 Δv)", xlabel="Clutter coherence ρ",
           ylabel="Confirmed detection (%)", xticks=COHERENCE_LADDER)
    ax.legend(fontsize=7.8)
    ax.grid(alpha=0.25)

    # Panel B: Target-free local FA across coherence ladder
    ax = axes[0, 1]
    for m, label, color, st in styles:
        ys = []
        for rho in COHERENCE_LADDER:
            sub = [r for r in coh_rows if float(r["coherence"]) == rho and r["method"] == m]
            ys.append(100.0 * sum(int(r["empty_fa"]) for r in sub) / sum(int(r["empty_cuts"]) for r in sub))
        ax.plot(COHERENCE_LADDER, ys, st, color=color, label=label, linewidth=1.7)
    ax.set(title="Target-free local false alarms vs clutter coherence", xlabel="Clutter coherence ρ",
           ylabel="Local cells flagged (%)", xticks=COHERENCE_LADDER)
    ax.grid(alpha=0.25)

    # Panel C: Speed / walk-rate generalization at rho=1.00 (walk confirmed detection)
    ax = axes[1, 0]
    sx = np.arange(len(SPEED_MULTIPLIERS))
    w = 0.19
    for idx_m, (m, label, color, _) in enumerate(styles):
        ys = []
        for mult in SPEED_MULTIPLIERS:
            sub = [r for r in spd_rows if float(r["coherence"]) == 1.0 and float(r["speed_bins"]) == mult and r["method"] == m]
            ys.append(100.0 * sum(int(r["wlk_det"]) for r in sub) / sum(int(r["wlk_frames"]) for r in sub))
        ax.bar(sx + (idx_m - 1.5) * w, ys, w, label=label, color=color)
    ax.set(title="Walk detection across target speeds (ρ = 1.00)", xticks=sx,
           xticklabels=("0.5 Δv\n(1.004 m/s)", "1.0 Δv\n(2.008 m/s)", "1.5 Δv\n(3.011 m/s)"),
           ylabel="Confirmed detection (%)")
    ax.grid(axis="y", alpha=0.25)

    # Panel D: Inter-path relative initial clutter phase (rho=1.00 walk held-out local flags %)
    ax = axes[1, 1]
    ix = np.arange(len(INTERPATH_PHASES))
    for idx_m, (m, label, color, _) in enumerate(styles):
        ys = []
        for lbl, _ in INTERPATH_PHASES:
            sub = [r for r in ip_rows if float(r["coherence"]) == 1.0 and r["interpath_label"] == lbl and r["method"] == m]
            ys.append(100.0 * sum(int(r["wlk_loc"]) for r in sub) / sum(int(r["wlk_loc_cuts"]) for r in sub))
        ax.bar(ix + (idx_m - 1.5) * w, ys, w, label=label, color=color)
    ax.set(title="Walk held-out local flags vs inter-path clutter phases (ρ = 1.00)", xticks=ix,
           xticklabels=[lbl.replace("_", "/") + "°" for lbl, _ in INTERPATH_PHASES],
           ylabel="Local cells flagged (%)")
    ax.grid(axis="y", alpha=0.25)

    fig.suptitle("Phase 6 generalization across coherence, target speed/walk rate, and inter-path clutter phases (8 groups)")
    fig.savefig(OUTPUT_DIR / f"{PREFIX}_complexity.png", dpi=170)
    plt.close(fig)


def collect_generalization(directory):
    coh, spd, ip = [], [], []
    for rep in REPLICATES:
        with (directory / f"coh_{rep}.csv").open(encoding="utf-8", newline="") as f:
            coh.extend(csv.DictReader(f))
        with (directory / f"spd_{rep}.csv").open(encoding="utf-8", newline="") as f:
            spd.extend(csv.DictReader(f))
        with (directory / f"ip_{rep}.csv").open(encoding="utf-8", newline="") as f:
            ip.extend(csv.DictReader(f))
    comp = measure_complexity(repeats=5)
    write_rows(OUTPUT_DIR / f"{PREFIX}_coherence.csv", coh)
    write_rows(OUTPUT_DIR / f"{PREFIX}_speed.csv", spd)
    write_rows(OUTPUT_DIR / f"{PREFIX}_interpath_phase.csv", ip)
    write_rows(OUTPUT_DIR / "isac_phase6_complexity.csv", comp)
    plot_generalization(coh, spd, ip, comp)
    print(f"Saved {len(coh)} coherence, {len(spd)} speed, {len(ip)} inter-path, {len(comp)} complexity rows", flush=True)


def main():
    with TemporaryDirectory(dir=OUTPUT_DIR) as temporary:
        directory = Path(temporary)
        prepare_speed_targets(directory)
        for rep in REPLICATES:
            _eval_one_replicate(rep, directory)
        collect_generalization(directory)


if __name__ == "__main__":
    main()
